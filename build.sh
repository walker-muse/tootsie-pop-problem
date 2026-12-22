#!/usr/bin/env bash
# Rebuild the paper end to end: model, figures, verify, fill, compile.
# Needs python3 with numpy and matplotlib, plus pdflatex with IEEEtran.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p figures results
python3 src/model.py
python3 src/figures.py
python3 src/verify.py
python3 src/fill.py
PDFLATEX="${PDFLATEX:-$HOME/.TinyTeX/bin/x86_64-linux/pdflatex}"
"$PDFLATEX" -interaction=nonstopmode -halt-on-error report.tex >/dev/null
"$PDFLATEX" -interaction=nonstopmode -halt-on-error report.tex >/dev/null
rm -f report.aux report.log report.out
echo "built report.pdf"
