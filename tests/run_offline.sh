#!/usr/bin/env bash
# The source archive and CI use the same local gates. No live model calls.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
python3 --version
git --version
command -v pdftotext >/dev/null || { echo 'Install Poppler for the PDF checks.' >&2; exit 2; }
for suite in deslop languages multilingual parity meaning rewrite workbench evidence skill_paths editorial review speech install_release setup_whisper install_tui; do
    echo "Running tests/test_${suite}.py"
    python3 "tests/test_${suite}.py"
done
bash tests/test_cleanse.sh
python3 tools/benchmark.py
for page in README.md SKILL.md AGENTS.md CHANGELOG.md docs/*.md references/*.md examples/*.md; do
    echo "Scoring $page"
    python3 tools/deslop.py "$page"
done
python3 tools/deslop.py examples/gate-sample.txt
python3 tools/deslop.py --lang fr examples/gate-sample.fr.txt
python3 tools/deslop.py --lang es examples/gate-sample.es.txt
