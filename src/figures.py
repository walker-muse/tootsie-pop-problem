#!/usr/bin/env python3
"""Generate figures from results/results.json only."""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main():
    r = json.load(open(ROOT / "results" / "results.json"))
    out = ROOT / "figures"
    out.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 8, "axes.spines.top": False,
                         "axes.spines.right": False})

    # Figure 1: Monte Carlo distribution with human and machine markers.
    edges = np.array(r["mc_hist_edges"])
    counts = np.array(r["mc_hist_counts"], dtype=float)
    centres = 0.5 * (edges[:-1] + edges[1:])
    density = counts / counts.sum() / (edges[1] - edges[0])
    fig, ax = plt.subplots(figsize=(3.4, 2.4))
    ax.bar(centres, density, width=edges[1] - edges[0], color="#7aa6c2",
           edgecolor="none")
    ax.axvline(r["n_headline"], color="#b03a2e", lw=1.4,
               label=f"Model headline ({r['n_headline']:.0f})")
    ax.axvline(r["counts"]["Bellarmine"]["mean_licks"], color="#1e8449",
               lw=1.4, ls="--", label="Bellarmine humans (175)")
    ax.axvline(r["counts"]["Swarthmore"]["mean_licks"], color="#1e8449",
               lw=1.0, ls=":", label="Swarthmore humans (144)")
    ax.axvline(r["counts"]["Purdue machine"]["mean_licks"], color="#616a6b",
               lw=1.2, ls="--", label="Purdue machine (364)")
    ax.axvspan(r["mc_p10"], r["mc_p90"], color="#7aa6c2", alpha=0.18)
    ax.set_xlabel("Licks to reach the centre")
    ax.set_ylabel("Probability density")
    ax.set_xlim(0, 420)
    ax.legend(frameon=False, fontsize=6.5, loc="upper right")
    fig.tight_layout(pad=0.4)
    fig.savefig(out / "distribution.pdf")
    plt.close(fig)

    # Figure 2: baselines on a log scale.
    base = sorted(r["baselines"], key=lambda b: b["licks"])
    colours = {"claim": "#b03a2e", "model": "#b03a2e", "human": "#1e8449",
               "machine": "#616a6b", "simulation": "#7d3c98",
               "theory": "#7d3c98", "rejected": "#d4ac0d"}
    fig, ax = plt.subplots(figsize=(3.4, 2.6))
    y = np.arange(len(base))
    ax.barh(y, [b["licks"] for b in base],
            color=[colours[b["kind"]] for b in base], height=0.62)
    for yi, b in zip(y, base):
        ax.text(b["licks"] * 1.08, yi, f"{b['licks']:.0f}",
                va="center", fontsize=7)
    ax.set_yticks(y, [b["name"] for b in base], fontsize=7)
    ax.set_xscale("log")
    ax.set_xlim(2, 3000)
    ax.set_xlabel("Licks to reach the centre (log scale)")
    fig.tight_layout(pad=0.4)
    fig.savefig(out / "baselines.pdf")
    plt.close(fig)

    # Figure 3: one-at-a-time sensitivity around the headline.
    sens = r["sensitivity"]
    rows = [
        ("Penetration rate $-1\\sigma$", sens["v_minus"]),
        ("Penetration rate $+1\\sigma$", sens["v_plus"]),
        ("Always equatorial ($w=0$)", sens["w_zero"]),
        ("Always thin spot ($w=1$)", sens["w_one"]),
        ("Equatorial thickness $+1\\sigma$", sens["t_eq_plus"]),
        ("Equatorial thickness $-1\\sigma$", sens["t_eq_minus"]),
        ("Global thickness $+1\\sigma$", sens["t_global_plus"]),
        ("Global thickness $-1\\sigma$", sens["t_global_minus"]),
    ]
    rows.sort(key=lambda row: abs(row[1] - r["n_headline"]))
    fig, ax = plt.subplots(figsize=(3.4, 2.5))
    y = np.arange(len(rows))
    vals = np.array([row[1] for row in rows])
    ax.barh(y, vals - r["n_headline"], left=r["n_headline"],
            color=["#b03a2e" if val > r["n_headline"] else "#2471a3"
                   for val in vals], height=0.6)
    ax.axvline(r["n_headline"], color="black", lw=1.0)
    ax.axvline(r["counts"]["Bellarmine"]["mean_licks"], color="#1e8449",
               lw=1.2, ls="--")
    ax.set_yticks(y, [row[0] for row in rows], fontsize=7)
    ax.set_xlabel("Licks to reach the centre")
    fig.tight_layout(pad=0.4)
    fig.savefig(out / "sensitivity.pdf")
    plt.close(fig)
    print("wrote figures/distribution.pdf, figures/baselines.pdf, "
          "figures/sensitivity.pdf")


if __name__ == "__main__":
    main()
