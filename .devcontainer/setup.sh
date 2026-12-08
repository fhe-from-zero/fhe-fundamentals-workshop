#!/usr/bin/env bash
# Runs once when the codespace is created: installs the workshop libraries (about 1–2 minutes).
set -euo pipefail
echo "▶ Installing system packages…"
sudo apt-get update -qq
sudo apt-get install -y -qq python3-venv python3-pip libgomp1 > /dev/null
echo "▶ Creating the workshop Python environment…"
python3 -m venv "$HOME/.venv"
"$HOME/.venv/bin/pip" install -q --upgrade pip
echo "▶ Installing OpenFHE and the demo libraries…"
"$HOME/.venv/bin/pip" install -q -r requirements.txt
"$HOME/.venv/bin/python" -c "import openfhe; print('✔ OpenFHE', openfhe.__version__, 'ready')"
cat .devcontainer/welcome.txt
