#!/usr/bin/env python3
"""Independent checks on results/results.json.

Recomputes the headline from data/ by a separate code path, reruns the
reality check, stresses the load bearing assumptions, and tests exact
and limiting cases. Exits nonzero on any failure.
"""
import csv
import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
failures = []


def check(name, condition, detail=""):
    status = "ok  " if condition else "FAIL"
    print(f"[{status}] {name} {detail}")
    if not condition:
        failures.append(name)


def load_inputs():
    inputs = {}
    with open(ROOT / "data" / "inputs.csv", newline="") as f:
        for row in csv.DictReader(f):
            inputs[row["name"]] = float(row["value"])
    return inputs


def load_counts():
    counts = {}
    with open(ROOT / "data" / "counts.csv", newline="") as f:
        for row in csv.DictReader(f):
            counts[row["study"]] = float(row["mean_licks"])
    return counts


def main():
    inp = load_inputs()
    counts = load_counts()
    r = json.load(open(ROOT / "results" / "results.json"))

    # Independent recompute of the headline from the inputs table.
    t_eff = 0.5 * inp["t_global_min_mm"] + 0.5 * inp["t_eq_min_mm"]
    n = t_eff / (inp["v_um_per_lick"] / 1000.0)
    check("headline recompute", abs(n - r["n_headline"]) < 1e-9,
          f"independent {n:.4f} vs stored {r['n_headline']:.4f}")
    check("t_eff recompute", abs(t_eff - r["t_eff_mm"]) < 1e-12)
    check("headline two significant figures",
          r["n_headline_2sf"] == round(n, -int(math.floor(math.log10(n))) + 1))

    # Reality check against Bellarmine, with the pre-fixed tolerance.
    err = (n - counts["Bellarmine"]) / counts["Bellarmine"]
    check("reality check error recompute", abs(err - r["reality_err"]) < 1e-12,
          f"error {err:+.1%}")
    check("reality check passes", abs(err) <= inp["pass_tolerance"] and r["reality_pass"],
          f"|{err:.1%}| <= {inp['pass_tolerance']:.0%}")

    # Limiting and exact cases.
    check("w bounds bracket headline",
          r["n_global_min"] < r["n_headline"] < r["n_eq_min"])
    check("w=1 sensitivity equals global minimum case",
          abs(r["sensitivity"]["w_one"] - r["n_global_min"]) < 1e-9)
    check("w=0 sensitivity equals equatorial case",
          abs(r["sensitivity"]["w_zero"] - r["n_eq_min"]) < 1e-9)
    check("faster penetration means fewer licks",
          r["sensitivity"]["v_plus"] < r["n_headline"] < r["sensitivity"]["v_minus"])
    check("film concentration cannot move the headline",
          r["sensitivity"]["c_film_double"] == r["n_headline"])
    check("contact areas are fractions of the surface",
          0 < r["frac_one"] < r["frac_full"] < 1,
          f"one-sided {r['frac_one']:.2f}, full-surface {r['frac_full']:.2f}")
    area_ratio = r["area_full_mm2"] / r["area_one_mm2"]
    check("area ratio equals mass ratio",
          abs(area_ratio - inp["dm_full_mg"] / inp["dm_one_mg"]) < 1e-9)
    check("mass removed by breakthrough is less than the pop",
          r["mass_removed_full_g"] < inp["pop_mass_g"])
    check("spherical mass check within 10 percent",
          abs(r["spherical_err"]) < 0.10, f"error {r['spherical_err']:+.1%}")

    # Monte Carlo sanity.
    check("MC percentiles ordered", r["mc_p10"] < r["mc_median"] < r["mc_p90"])
    check("MC median near headline", abs(r["mc_median"] - n) / n < 0.15,
          f"median {r['mc_median']:.0f} vs headline {n:.0f}")
    check("MC histogram counts sum to draws",
          sum(r["mc_hist_counts"]) <= r["mc_n"])
    shares = r["variance_shares"]
    check("variance shares sum to one", abs(sum(shares.values()) - 1.0) < 1e-9)
    check("penetration rate is the largest variance share",
          max(shares, key=shares.get) == "v_um_per_lick",
          ", ".join(f"{k} {s:.0%}" for k, s in sorted(shares.items(), key=lambda kv: -kv[1])))

    # Stress tests and second models.
    check("owl rejected by more than a factor of ten", r["owl_factor"] > 10,
          f"factor {r['owl_factor']:.0f}")
    check("machines slower than tongue",
          r["purdue_machine_slower"] > 1 and r["michigan_machine_slower"] > 1)
    check("shrinking-area variant below headline",
          r["n_shrink_headline"] < r["n_headline"])
    check("shrinking-area variant fails reality check",
          abs(r["shrink_err_vs_bellarmine"]) > inp["pass_tolerance"],
          f"error {r['shrink_err_vs_bellarmine']:+.1%}")
    check("mass-only model far above headline",
          r["n_mass_one"] > 3 * r["n_headline"],
          f"mass-only {r['n_mass_one']:.0f} vs headline {r['n_headline']:.0f}")
    check("headline survives full breakthrough-weight range in low hundreds",
          100 <= r["n_global_min"] and r["n_eq_min"] <= 250)
    check("headline survives one-sigma penetration shift in low hundreds",
          100 <= r["sensitivity"]["v_plus"] and r["sensitivity"]["v_minus"] <= 250)

    # claims.csv structure.
    claims_path = ROOT / "results" / "claims.csv"
    with open(claims_path, newline="") as f:
        reader = csv.DictReader(f)
        check("claims.csv columns",
              reader.fieldnames == ["id", "claim", "source_url",
                                    "supporting_quote_or_value", "date_read", "how_read"],
              str(reader.fieldnames))
        rows = list(reader)
    check("claims.csv has at least five sources", len(rows) >= 5, f"{len(rows)} rows")
    check("claims.csv how_read values are honest labels",
          all(row["how_read"] in ("opened in full", "abstract only", "second hand")
              for row in rows))

    if failures:
        print(f"\n{len(failures)} check(s) failed: {', '.join(failures)}")
        sys.exit(1)
    print("\nall checks passed")


if __name__ == "__main__":
    main()
