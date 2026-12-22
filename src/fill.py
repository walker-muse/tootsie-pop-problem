#!/usr/bin/env python3
"""Fill @@PLACEHOLDERS@@ in report.template.tex from results/results.json.

Stops on any leftover placeholder or unused key, so the prose can never
drift from the model: every number in the paper is substituted here.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

INPUT_ROWS_SPEC = [
    ("pop_mass_g", "Pop mass, stick subtracted", "g"),
    ("label_mass_g", "Label serving mass", "g"),
    ("shell_density_g_cm3", "Shell density", "g/cm$^3$"),
    ("surface_area_mm2", "Surface area", "mm$^2$"),
    ("outer_radius_mm", "Outer radius", "mm"),
    ("centre_radius_mm", "Centre radius", "mm"),
    ("t_global_min_mm", "Global minimum shell thickness", "mm"),
    ("t_eq_min_mm", "Equatorial minimum shell thickness", "mm"),
    ("t_mean_mm", "Mean shell thickness", "mm"),
    ("dm_one_mg", "Mass loss, one-sided lick", "mg"),
    ("dm_full_mg", "Mass loss, full-surface lick", "mg"),
    ("v_um_per_lick", "Penetration per lick, both styles", "$\\mu$m"),
    ("diss_quiescent_mg_s", "Dissolution, quiescent water", "mg/s"),
    ("diss_mouth_still_mg_s", "Dissolution, still mouth", "mg/s"),
    ("diss_agitated_mg_s", "Dissolution, mild agitation", "mg/s"),
    ("diss_licking_mg_s", "Removal, continuous licking", "mg/s"),
    ("participants_florida", "Florida wear study participants", "people"),
    ("rowe_sim_licks", "Rowe et al. simulation at global minimum", "licks"),
    ("huang_licks_per_cm", "Flow dissolution scaling", "licks/cm"),
    ("w_thin_spot", "Breakthrough weight on the thin spot", "--"),
    ("c_film_g_ml", "Sugar concentration in removed film", "g/mL"),
    ("centre_density_g_cm3", "Centre density", "g/cm$^3$"),
    ("pass_tolerance", "Reality check pass tolerance", "fraction"),
    ("owl_licks", "Advertising claim", "licks"),
]


def fmt(x, digits=0):
    return f"{x:,.{digits}f}"


def signed_pct(x, digits=0):
    return f"{100 * x:+.{digits}f}"


def build_values(r):
    inp = r["inputs"]
    cnt = r["counts"]
    iv = lambda name: inp[name]["value"]
    isd = lambda name: inp[name]["sd"]
    V = {
        # Sourced inputs, echoed from data/inputs.csv through results.json.
        "POP_MASS": fmt(iv("pop_mass_g"), 2), "POP_MASS_SD": fmt(isd("pop_mass_g"), 2),
        "LABEL_MASS": fmt(iv("label_mass_g")),
        "DENSITY": fmt(iv("shell_density_g_cm3"), 2), "DENSITY_SD": fmt(isd("shell_density_g_cm3"), 2),
        "SURF_AREA": fmt(iv("surface_area_mm2")), "SURF_SD": fmt(isd("surface_area_mm2")),
        "R_OUT": fmt(iv("outer_radius_mm"), 1), "R_OUT_SD": fmt(isd("outer_radius_mm"), 1),
        "R_CENTRE": fmt(iv("centre_radius_mm"), 1), "R_CENTRE_SD": fmt(isd("centre_radius_mm"), 1),
        "T_GLOBAL": fmt(iv("t_global_min_mm"), 1), "T_GLOBAL_SD": fmt(isd("t_global_min_mm"), 1),
        "T_EQ": fmt(iv("t_eq_min_mm"), 1), "T_EQ_SD": fmt(isd("t_eq_min_mm"), 1),
        "T_MEAN": fmt(iv("t_mean_mm"), 1), "T_MEAN_SD": fmt(isd("t_mean_mm"), 1),
        "DM_ONE": fmt(iv("dm_one_mg")), "DM_ONE_SD": fmt(isd("dm_one_mg")),
        "DM_FULL": fmt(iv("dm_full_mg")), "DM_FULL_SD": fmt(isd("dm_full_mg")),
        "V_RATE": fmt(iv("v_um_per_lick")), "V_SD": fmt(isd("v_um_per_lick")),
        "DISS_Q": fmt(iv("diss_quiescent_mg_s"), 1), "DISS_Q_SD": fmt(isd("diss_quiescent_mg_s"), 1),
        "DISS_MOUTH": fmt(iv("diss_mouth_still_mg_s"), 1), "DISS_MOUTH_SD": fmt(isd("diss_mouth_still_mg_s"), 1),
        "DISS_AGIT": fmt(iv("diss_agitated_mg_s"), 1), "DISS_AGIT_SD": fmt(isd("diss_agitated_mg_s"), 1),
        "DISS_LICK": fmt(iv("diss_licking_mg_s")), "DISS_LICK_SD": fmt(isd("diss_licking_mg_s"), 1),
        "PARTICIPANTS": fmt(iv("participants_florida")),
        "ROWE_SIM": fmt(iv("rowe_sim_licks")), "ROWE_SIM_SD": fmt(isd("rowe_sim_licks")),
        "HUANG_PER_CM": fmt(iv("huang_licks_per_cm")),
        "W_WEIGHT": fmt(iv("w_thin_spot"), 1),
        "C_FILM": fmt(iv("c_film_g_ml"), 2),
        "CENTRE_DENSITY": fmt(iv("centre_density_g_cm3"), 2),
        "TOLERANCE_PCT": fmt(100 * iv("pass_tolerance")),
        "OWL": fmt(iv("owl_licks")),
        # Published counts.
        "SWARTH": fmt(cnt["Swarthmore"]["mean_licks"]),
        "SWARTH_SD": fmt(cnt["Swarthmore"]["sd_licks"]),
        "BELL": fmt(cnt["Bellarmine"]["mean_licks"]),
        "BELL_N": fmt(cnt["Bellarmine"]["participants"]),
        "BELL_MIN": fmt(cnt["Bellarmine"]["mean_minutes"], 1),
        "BELL_ORANGE": fmt(cnt["Bellarmine orange"]["mean_licks"]),
        "BELL_GRAPE": fmt(cnt["Bellarmine grape"]["mean_licks"]),
        "PURDUE_HUM": fmt(cnt["Purdue volunteers"]["mean_licks"]),
        "PURDUE_HUM_N": fmt(cnt["Purdue volunteers"]["participants"]),
        "PURDUE_MACH": fmt(cnt["Purdue machine"]["mean_licks"]),
        "MICH_MACH": fmt(cnt["Michigan machine"]["mean_licks"]),
        # Derived quantities.
        "AREA_ONE": fmt(r["area_one_mm2"]), "AREA_FULL": fmt(r["area_full_mm2"]),
        "FRAC_ONE_PCT": fmt(100 * r["frac_one"]), "FRAC_FULL_PCT": fmt(100 * r["frac_full"]),
        "DM_RATIO": fmt(r["dm_ratio"], 1),
        "FILM_ONE": fmt(r["film_vol_one_ul"]), "FILM_FULL": fmt(r["film_vol_full_ul"]),
        "FILM_THICK": fmt(r["film_thick_um"]),
        "T_EFF": fmt(r["t_eff_mm"], 2),
        "N_HEAD": fmt(r["n_headline"]), "N_HEAD_2SF": fmt(r["n_headline_2sf"]),
        "N_GLOBAL": fmt(r["n_global_min"]),
        "N_GLOBAL_2SF": fmt(round(r["n_global_min"], -1)),
        "N_EQ": fmt(r["n_eq_min"]), "N_EQ_2SF": fmt(round(r["n_eq_min"], -1)),
        "N_MEAN_THICK": fmt(r["n_mean_thick"]),
        "MASS_REM_ONE": fmt(r["mass_removed_one_g"], 1),
        "MASS_REM_FULL": fmt(r["mass_removed_full_g"], 1),
        "SHELL_MASS": fmt(r["shell_mass_g"], 1),
        "CENTRE_MASS": fmt(r["centre_mass_g"], 1),
        "SPH_TOTAL": fmt(r["spherical_total_g"], 1),
        "SPH_ERR_PCT": signed_pct(r["spherical_err"]),
        "N_MASS_ONE": fmt(r["n_mass_one"]), "N_MASS_FULL": fmt(r["n_mass_full"]),
        "REALITY_ERR_PCT": fmt(abs(100 * r["reality_err"])),
        "ERR_SWARTH_PCT": signed_pct(r["err_vs_swarthmore"]),
        "ERR_PURDUE_HUM_PCT": signed_pct(r["err_vs_purdue_humans"]),
        "ERR_PURDUE_MACH_PCT": signed_pct(r["err_vs_purdue_machine"]),
        "ERR_MICH_PCT": signed_pct(r["err_vs_michigan_machine"]),
        "ERR_ROWE_PCT": signed_pct(r["err_vs_rowe_sim"]),
        "PACE": fmt(r["bellarmine_pace"]),
        "HEAD_MINUTES": fmt(r["headline_minutes"]),
        "MC_N": fmt(r["mc_n"]), "MC_MEAN": fmt(r["mc_mean"]),
        "MC_SD": fmt(r["mc_sd"]), "MC_MEDIAN": fmt(r["mc_median"]),
        "MC_P10": fmt(round(r["mc_p10"], -1)), "MC_P90": fmt(round(r["mc_p90"], -1)),
        "SHARE_V": fmt(100 * r["variance_shares"]["v_um_per_lick"]),
        "SHARE_W": fmt(100 * r["variance_shares"]["w_thin_spot"]),
        "SHARE_TG": fmt(100 * r["variance_shares"]["t_global_min_mm"]),
        "SHARE_TE": fmt(100 * r["variance_shares"]["t_eq_min_mm"]),
        "SENS_V_PLUS": fmt(r["sensitivity"]["v_plus"]),
        "SENS_V_MINUS": fmt(r["sensitivity"]["v_minus"]),
        "SENS_THICK_LO": fmt(r["sens_thickness_lo"]),
        "SENS_THICK_HI": fmt(r["sens_thickness_hi"]),
        "OWL_V": fmt(r["owl_v_um"]), "OWL_FACTOR": fmt(r["owl_factor"]),
        "OWL_DM": fmt(r["owl_dm_mg"]),
        "PURDUE_V": fmt(r["purdue_machine_v_um"], 1),
        "PURDUE_SLOWER": fmt(r["purdue_machine_slower"], 1),
        "MICH_V": fmt(r["michigan_machine_v_um"], 1),
        "MICH_SLOWER": fmt(r["michigan_machine_slower"], 1),
        "N_HUANG": fmt(r["n_huang"]), "HUANG_V": fmt(r["huang_v_um"]),
        "HUANG_RATIO": fmt(r["huang_ratio"], 1),
        "N_SHRINK_GLOBAL": fmt(r["n_shrink_global"]),
        "N_SHRINK_EQ": fmt(r["n_shrink_eq"]),
        "N_SHRINK_HEAD": fmt(r["n_shrink_headline"]),
        "SHRINK_ERR_PCT": signed_pct(r["shrink_err_vs_bellarmine"]),
        "DISSOLVE_MIN": fmt(r["dissolve_shell_min"]),
        "STRESS_FACTOR": fmt(r["stress_factor"], 1),
        "STRESS_FACTOR_Q": fmt(r["stress_factor_quiescent"], 1),
        "FLAVOUR_RATIO": fmt(r["flavour_ratio"], 2),
        "FLAVOUR_V_ORANGE": fmt(r["flavour_v_orange_um"]),
        "FLAVOUR_V_GRAPE": fmt(r["flavour_v_grape_um"]),
        "LIT_LO": fmt(r["lit_range_lo"]), "LIT_HI": fmt(r["lit_range_hi"]),
        "LIT_RATIO": fmt(r["lit_range_ratio"]),
    }

    rows = []
    for name, display, unit in INPUT_ROWS_SPEC:
        entry = inp[name]
        value = f"{entry['value']:g}"
        if entry["sd"] is not None:
            value += f" $\\pm$ {entry['sd']:g}"
        rows.append(f"{display} & {value} {unit} & {entry['label'].capitalize()} \\\\")
    V["INPUT_ROWS"] = "\n".join(rows)

    V["BASELINE_ROWS"] = "\n".join(
        f"{b['name']} & {b['licks']:,.0f} & {b['kind']} \\\\"
        for b in sorted(r["baselines"], key=lambda b: b["licks"]))

    sens = r["sensitivity"]
    sens_spec = [
        ("Penetration rate, one sigma faster", sens["v_plus"]),
        ("Penetration rate, one sigma slower", sens["v_minus"]),
        ("Breakthrough always at the thin spot", sens["w_one"]),
        ("Breakthrough always at the equator", sens["w_zero"]),
        ("Global thickness, one sigma thicker", sens["t_global_plus"]),
        ("Global thickness, one sigma thinner", sens["t_global_minus"]),
        ("Equatorial thickness, one sigma thicker", sens["t_eq_plus"]),
        ("Equatorial thickness, one sigma thinner", sens["t_eq_minus"]),
        ("Film concentration doubled", sens["c_film_double"]),
    ]
    V["SENS_ROWS"] = "\n".join(
        f"{name} & {value:,.0f} & {value - r['n_headline']:+,.0f} \\\\"
        for name, value in sens_spec)
    return V


def main():
    r = json.load(open(ROOT / "results" / "results.json"))
    values = build_values(r)
    template = (ROOT / "report.template.tex").read_text()
    used = set(re.findall(r"@@(\w+)@@", template))
    missing = used - set(values)
    unused = set(values) - used
    if missing:
        sys.exit(f"no value for placeholders: {sorted(missing)}")
    if unused:
        sys.exit(f"unused values (prose and model have drifted): {sorted(unused)}")
    filled = re.sub(r"@@(\w+)@@", lambda m: values[m.group(1)], template)
    assert "@@" not in filled
    (ROOT / "report.tex").write_text(filled)
    print(f"filled {len(used)} placeholders into report.tex")


if __name__ == "__main__":
    main()
