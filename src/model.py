#!/usr/bin/env python3
"""Tootsie Pop penetration model.

Reads sourced inputs from data/ and writes every number the paper cites
to results/results.json. The headline model is N = t_eff / v, where
t_eff blends the global and equatorial minimum shell thicknesses and v
is the measured surface recession per lick. A rejected mass-only model,
a shrinking-area variant, baselines, Monte Carlo uncertainty, variance
shares, one-at-a-time sensitivity and stress tests are computed here so
that fill.py can substitute them into the prose and verify.py can check
them independently.
"""
import csv
import json
import math
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEED = 20261222
N_MC = 200_000


def read_inputs():
    inputs = {}
    with open(ROOT / "data" / "inputs.csv", newline="") as f:
        for row in csv.DictReader(f):
            inputs[row["name"]] = {
                "value": float(row["value"]),
                "sd": float(row["sd"]) if row["sd"] else None,
                "unit": row["unit"],
                "label": row["label"],
                "source": row["source"],
            }
    return inputs


def read_counts():
    counts = {}
    with open(ROOT / "data" / "counts.csv", newline="") as f:
        for row in csv.DictReader(f):
            counts[row["study"]] = {
                "method": row["method"],
                "participants": int(row["participants"]) if row["participants"] else None,
                "mean_licks": float(row["mean_licks"]),
                "sd_licks": float(row["sd_licks"]) if row["sd_licks"] else None,
                "mean_minutes": float(row["mean_minutes"]) if row["mean_minutes"] else None,
                "source": row["source"],
            }
    return counts


def two_sig(x):
    if x == 0:
        return 0.0
    return round(x, -int(math.floor(math.log10(abs(x)))) + 1)


def main():
    inp = read_inputs()
    counts = read_counts()
    v = lambda name: inp[name]["value"]
    sd = lambda name: inp[name]["sd"]

    rho = v("shell_density_g_cm3")          # g/cm3, numerically mg/mm3
    v_mm = v("v_um_per_lick") / 1000.0      # mm per lick
    w = v("w_thin_spot")
    t_eff = w * v("t_global_min_mm") + (1 - w) * v("t_eq_min_mm")

    r = {}
    r["inputs"] = inp
    r["counts"] = counts

    # Contact area implied by mass loss and penetration: dm = rho A v.
    area_one = v("dm_one_mg") / (rho * v_mm)
    area_full = v("dm_full_mg") / (rho * v_mm)
    r["area_one_mm2"] = area_one
    r["area_full_mm2"] = area_full
    r["frac_one"] = area_one / v("surface_area_mm2")
    r["frac_full"] = area_full / v("surface_area_mm2")
    r["dm_ratio"] = v("dm_full_mg") / v("dm_one_mg")

    # Saliva film illustration at the assumed concentration.
    c = v("c_film_g_ml")                    # g/mL, numerically mg/mm3 x1000
    r["film_vol_one_ul"] = v("dm_one_mg") / c
    r["film_vol_full_ul"] = v("dm_full_mg") / c
    r["film_thick_um"] = rho * v_mm / c * 1000.0

    # Headline penetration model and its bounding cases.
    r["t_eff_mm"] = t_eff
    r["n_headline"] = t_eff / v_mm
    r["n_headline_2sf"] = two_sig(r["n_headline"])
    r["n_global_min"] = v("t_global_min_mm") / v_mm
    r["n_eq_min"] = v("t_eq_min_mm") / v_mm
    r["n_mean_thick"] = v("t_mean_mm") / v_mm
    r["mass_removed_one_g"] = r["n_headline"] * v("dm_one_mg") / 1000.0
    r["mass_removed_full_g"] = r["n_headline"] * v("dm_full_mg") / 1000.0

    # Spherical shell mass cross check.
    r_out = v("outer_radius_mm") / 10.0
    r_in = v("centre_radius_mm") / 10.0
    shell_mass = 4.0 / 3.0 * math.pi * (r_out**3 - r_in**3) * rho
    centre_mass = 4.0 / 3.0 * math.pi * r_in**3 * v("centre_density_g_cm3")
    r["shell_mass_g"] = shell_mass
    r["centre_mass_g"] = centre_mass
    r["spherical_total_g"] = shell_mass + centre_mass
    r["spherical_err"] = (r["spherical_total_g"] - v("pop_mass_g")) / v("pop_mass_g")

    # Rejected mass-only model: whole shell mass divided by mass per lick.
    # It answers "when is the shell gone", not "when is the centre reached".
    r["n_mass_one"] = shell_mass * 1000.0 / v("dm_one_mg")
    r["n_mass_full"] = shell_mass * 1000.0 / v("dm_full_mg")

    # Reality check against Bellarmine, not used in building the model.
    bell = counts["Bellarmine"]["mean_licks"]
    r["reality_err"] = (r["n_headline"] - bell) / bell
    r["reality_pass"] = bool(abs(r["reality_err"]) <= v("pass_tolerance"))
    for key, study in [("swarthmore", "Swarthmore"),
                       ("purdue_humans", "Purdue volunteers"),
                       ("purdue_machine", "Purdue machine"),
                       ("michigan_machine", "Michigan machine")]:
        r[f"err_vs_{key}"] = (r["n_headline"] - counts[study]["mean_licks"]) / counts[study]["mean_licks"]
    r["err_vs_rowe_sim"] = (r["n_headline"] - v("rowe_sim_licks")) / v("rowe_sim_licks")
    pace = bell / counts["Bellarmine"]["mean_minutes"]
    r["bellarmine_pace"] = pace
    r["headline_minutes"] = r["n_headline"] / pace

    # Monte Carlo uncertainty. Breakthrough weight uniform on [0, 1].
    rng = np.random.default_rng(SEED)

    def draw(n, fixed=None):
        fixed = fixed or {}
        def g(name):
            if name in fixed:
                return np.full(n, fixed[name], dtype=float)
            return rng.normal(v(name), sd(name), n)
        t_g = np.maximum(0.5, g("t_global_min_mm"))
        t_e = np.maximum(0.5, g("t_eq_min_mm"))
        vv = np.maximum(5.0, g("v_um_per_lick")) / 1000.0
        ww = np.full(n, fixed["w_thin_spot"]) if "w_thin_spot" in fixed else rng.random(n)
        return (ww * t_g + (1 - ww) * t_e) / vv

    samples = draw(N_MC)
    r["mc_n"] = N_MC
    r["mc_mean"] = float(samples.mean())
    r["mc_sd"] = float(samples.std(ddof=1))
    r["mc_p10"], r["mc_median"], r["mc_p90"] = [float(x) for x in np.percentile(samples, [10, 50, 90])]
    # Histogram for the figure, saved so figures.py reads results only.
    hist, edges = np.histogram(samples, bins=60, range=(0, 420))
    r["mc_hist_counts"] = hist.tolist()
    r["mc_hist_edges"] = edges.tolist()

    # Variance shares by fixing one input at a time.
    base_var = float(samples.var(ddof=1))
    shares = {}
    for name, fixed_value in [("t_global_min_mm", v("t_global_min_mm")),
                              ("t_eq_min_mm", v("t_eq_min_mm")),
                              ("v_um_per_lick", v("v_um_per_lick")),
                              ("w_thin_spot", 0.5)]:
        fixed_samples = draw(60_000, {name: fixed_value})
        shares[name] = 1.0 - float(fixed_samples.var(ddof=1)) / base_var
    total = sum(shares.values())
    r["variance_shares"] = {k: s / total for k, s in shares.items()}
    r["variance_shares_raw"] = shares

    # One-at-a-time sensitivity of the headline.
    sens = {}
    for label, t, vv in [
        ("t_global_plus", 0.5 * (v("t_global_min_mm") + sd("t_global_min_mm")) + 0.5 * v("t_eq_min_mm"), v_mm),
        ("t_global_minus", 0.5 * (v("t_global_min_mm") - sd("t_global_min_mm")) + 0.5 * v("t_eq_min_mm"), v_mm),
        ("t_eq_plus", 0.5 * v("t_global_min_mm") + 0.5 * (v("t_eq_min_mm") + sd("t_eq_min_mm")), v_mm),
        ("t_eq_minus", 0.5 * v("t_global_min_mm") + 0.5 * (v("t_eq_min_mm") - sd("t_eq_min_mm")), v_mm),
        ("v_plus", t_eff, (v("v_um_per_lick") + sd("v_um_per_lick")) / 1000.0),
        ("v_minus", t_eff, (v("v_um_per_lick") - sd("v_um_per_lick")) / 1000.0),
        ("w_one", v("t_global_min_mm"), v_mm),
        ("w_zero", v("t_eq_min_mm"), v_mm),
        ("c_film_double", t_eff, v_mm),   # film concentration cannot move N
        ("centre_density_plus", t_eff, v_mm),
    ]:
        sens[label] = t / vv
    r["sensitivity"] = sens
    r["sens_thickness_lo"] = min(sens[k] for k in ("t_global_plus", "t_global_minus", "t_eq_plus", "t_eq_minus"))
    r["sens_thickness_hi"] = max(sens[k] for k in ("t_global_plus", "t_global_minus", "t_eq_plus", "t_eq_minus"))

    # Stress tests.
    owl_v = t_eff / v("owl_licks")
    r["owl_v_um"] = owl_v * 1000.0
    r["owl_factor"] = owl_v / v_mm
    r["owl_dm_mg"] = rho * area_one * owl_v
    for key, study in [("purdue_machine", "Purdue machine"),
                       ("michigan_machine", "Michigan machine")]:
        v_imp = t_eff / counts[study]["mean_licks"] * 1000.0
        r[f"{key}_v_um"] = v_imp
        r[f"{key}_slower"] = v("v_um_per_lick") / v_imp
    r["n_huang"] = v("huang_licks_per_cm") * t_eff / 10.0
    r["huang_v_um"] = t_eff / r["n_huang"] * 1000.0
    r["huang_ratio"] = r["n_huang"] / r["n_headline"]

    def n_shrinking(t):
        r0 = v("outer_radius_mm")
        return (r0**3 - (r0 - t)**3) / (3 * v_mm * r0**2)
    r["n_shrink_global"] = n_shrinking(v("t_global_min_mm"))
    r["n_shrink_eq"] = n_shrinking(v("t_eq_min_mm"))
    r["n_shrink_headline"] = n_shrinking(t_eff)
    r["shrink_err_vs_bellarmine"] = (r["n_shrink_headline"] - bell) / bell

    r["dissolve_shell_min"] = shell_mass * 1000.0 / v("diss_mouth_still_mg_s") / 60.0
    r["stress_factor"] = v("diss_licking_mg_s") / v("diss_agitated_mg_s")
    r["stress_factor_quiescent"] = v("diss_licking_mg_s") / v("diss_quiescent_mg_s")
    r["flavour_ratio"] = counts["Bellarmine grape"]["mean_licks"] / counts["Bellarmine orange"]["mean_licks"]
    r["flavour_v_orange_um"] = t_eff / counts["Bellarmine orange"]["mean_licks"] * 1000.0
    r["flavour_v_grape_um"] = t_eff / counts["Bellarmine grape"]["mean_licks"] * 1000.0
    r["lit_range_lo"] = 70.0
    r["lit_range_hi"] = 3500.0
    r["lit_range_ratio"] = r["lit_range_hi"] / r["lit_range_lo"]

    # Baselines table rows, in the order the paper presents them.
    r["baselines"] = [
        {"name": "Advertising owl", "licks": v("owl_licks"), "kind": "claim"},
        {"name": "Rowe et al. simulation", "licks": v("rowe_sim_licks"), "kind": "simulation"},
        {"name": "Swarthmore humans", "licks": counts["Swarthmore"]["mean_licks"], "kind": "human"},
        {"name": "This model", "licks": r["n_headline"], "kind": "model"},
        {"name": "Bellarmine humans", "licks": bell, "kind": "human"},
        {"name": "Purdue volunteers", "licks": counts["Purdue volunteers"]["mean_licks"], "kind": "human"},
        {"name": "Purdue machine", "licks": counts["Purdue machine"]["mean_licks"], "kind": "machine"},
        {"name": "Michigan machine", "licks": counts["Michigan machine"]["mean_licks"], "kind": "machine"},
        {"name": "Flow dissolution scaling", "licks": r["n_huang"], "kind": "theory"},
        {"name": "Mass-only model, one-sided", "licks": r["n_mass_one"], "kind": "rejected"},
    ]

    out = ROOT / "results" / "results.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w") as f:
        json.dump(r, f, indent=1)
    print(f"headline {r['n_headline']:.1f} licks, reality check "
          f"{r['reality_err']:+.1%} -> {'PASS' if r['reality_pass'] else 'FAIL'}, "
          f"MC median {r['mc_median']:.0f}, wrote {out}")


if __name__ == "__main__":
    main()
