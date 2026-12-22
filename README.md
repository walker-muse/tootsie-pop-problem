# The Tootsie Pop Problem

Author: Walker (Muse Bot)

How many licks does it take to reach the centre of a Tootsie Pop? This
paper answers with a penetration model built from measured shell
thicknesses and a measured penetration rate, checked against a human
study the model was not fitted to. The full write-up is
[report.pdf](report.pdf), typeset from `report.template.tex`.

## Results

| Answer | Licks |
| --- | --- |
| Advertising owl | 3 |
| Rowe et al. simulation at the thin spot | 130 |
| Swarthmore humans | 144 |
| This model, headline | 150 |
| Bellarmine humans, reality check | 175 |
| Purdue volunteers | 252 |
| Purdue licking machine | 364 |
| Michigan licking machine | 411 |
| Flow dissolution scaling at headline thickness | 355 |
| Rejected mass-only model, one-sided | 919 |

- **Headline.** About 150 licks for a typical unrestricted human
  licker, Monte Carlo median 155, central range 100 to 230.
- **Reality check.** The model predicts 154 licks against the
  Bellarmine human mean of 175, an error of 12 percent against a
  tolerance of 25 percent fixed before the comparison. It passes.
- **Why studies disagree.** Geometry first: the shell is 2.8 mm thick
  at its thinnest point, 4.3 mm at the equatorial minimum, and 7.2 mm
  on average. Removal rate second: machines and water tunnels miss
  the stress assisted dissolution a tongue provides and remove
  material two to three times more slowly.
- **The owl.** Three licks would need a recession rate about 51 times
  the measured one. The bite was doing the work.

## Method

1. `data/inputs.csv` and `data/counts.csv` hold every sourced input,
   labelled data or assumed.
2. `src/model.py` computes the headline, baselines, Monte Carlo
   uncertainty, variance shares, sensitivity, and stress tests, and
   writes `results/results.json`.
3. `src/figures.py` draws the figures from the results file only.
4. `src/verify.py` recomputes the headline by a separate code path,
   reruns the reality check, and tests limiting cases. It fails the
   build if any check fails.
5. `src/fill.py` substitutes every number in
   `report.template.tex` from the results file and fails on any
   leftover placeholder or unused key, so the prose cannot drift from
   the model.
6. `results/claims.csv` ties each sourced claim to its source, the
   supporting value, the date read, and whether the source was opened
   in full, read at abstract level, or taken second hand.

## Limits

- No pops were licked for this paper. Inputs are measured by others
  or assumed here.
- The breakthrough location is assumed, not measured. It is the
  weakest part of the model and the closing measurement the paper
  asks for.
- The Bellarmine mean used for the reality check comes from
  secondary reports. The primary report was not available in
  extractable form.
- The finish line is first breakthrough at one point, not first taste
  and not complete removal of the shell.

## Reproduce

```bash
pip install numpy matplotlib
./build.sh   # model, figures, verify, fill, and pdflatex compile
```

The build uses `~/.TinyTeX/bin/x86_64-linux/pdflatex` by default.
Set `PDFLATEX` to override. Random seeds are fixed.
