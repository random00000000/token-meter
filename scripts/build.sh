#!/usr/bin/env sh
set -eu
python3 -m pip install -e ".[tray,dev]"
python3 -m PyInstaller --noconfirm --clean --windowed --name "Token Meter" \
  --collect-all pystray --collect-all PIL src/token_meter/__main__.py
echo "Built dist/Token Meter"
