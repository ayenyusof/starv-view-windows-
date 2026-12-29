# StarV Space for Windows (0.1.0 diagnostic starter)

Independent Windows desktop project targeting Meizu StarV View (USB VID 2A45, PID 2050). Android baseline: [ayenyusof/starv-view-app v1.6.2](https://github.com/ayenyusof/starv-view-app/tree/cc45ee24d67d0ab1526720f34df85a9fa30e62da), derived from [xraydeath/starv-view-app](https://github.com/xraydeath/starv-view-app). GPL-3.0 retained.

## Current scope
HID enumeration, monitor listing, bounded passive USB read, offline packet decoder, quaternion fusion, protocol tests and Windows executable build. No output reports, firmware writes, driver replacement, screen capture or network upload. No live 3DoF renderer yet.

## Run on Windows 10/11 x64
In PowerShell:
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```
Scan StarV, list monitors, select a vendor-defined FF00 collection and run Passive IMU test. Copy the report. A data/video capable USB-C connection is required. Zero passive packets do not prove streaming is unavailable.

## Tests and build
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onedir --windowed --name StarV-Windows-0.1.0 --collect-all screeninfo --hidden-import hid app.py
```
Keep the entire dist folder together. GitHub Actions builds the x64 folder artifact. Hardware and Windows runtime remain unverified.

## Roadmap
1. Identify Windows control and sensor HID collections and actual report lengths.
2. Bounded frequency query, then acknowledged stream enable/disable.
3. Live fusion, recenter, drift and 1/5/15-minute stability tests.
4. GPU workspace on external monitor: single, triple mirror, ultrawide.
5. User-selected independent window capture with Windows Graphics Capture.
6. Verified brightness/volume, multilingual English/Malay/Russian UI, installer.

See [protocol notes](docs/protocol.md). The Android repository is unchanged.
