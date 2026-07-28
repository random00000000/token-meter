$ErrorActionPreference = "Stop"
python -m pip install -e ".[tray,dev]"
python -m PyInstaller --noconfirm --clean --windowed --name "Token Meter" --collect-all pystray --collect-all PIL src/token_meter/__main__.py
Write-Host "Built dist/Token Meter"
