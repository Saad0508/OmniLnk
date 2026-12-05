# OmniLnk Qt edition
Windows desktop downloader with a borderless-card PySide6 frontend. Python 3.10+ recommended.

Install: `python -m pip install -r requirements.txt` then `python main.py`.
Extract into a new folder; existing local history and settings are copied from LOCALAPPDATA/BondX to LOCALAPPDATA/OmniLnk when the corresponding new files do not exist. Original files remain intact.
Overview contains network selection, speed graph, clipboard paste and destination. The transfer panel stays outside the scroll area. Downloads shows history, Networks shows live details, Settings controls theme and connections per network. Test speed uses 10 MB per selected interface. Select a direct HTTP(S) URL and a destination. Pause/resume is session-only; long pauses can time out. Cancel removes temporary parts. The retained downloader uses source-IP binding and HTTP ranges; non-range servers use one connection. Actual physical routing and speed gains depend on Windows and the server. Comparison is approximate. No system-wide bonding. ETA excludes final merging. Network contribution is cumulative payload share. This rebrand has been syntax checked; Qt runtime and Windows icon rendering have not been tested in this environment.

Brand assets are in assets/. Launch with Start_OmniLnk.bat or python main.py.

## Windows distribution
Install Python 3.12 x64 and Inno Setup 6 on Windows, then run `build_windows.bat`. Test `dist/OmniLnk/OmniLnk.exe` and `release/OmniLnk_Setup.exe` on Windows. The installer is per-user and includes uninstall and optional desktop shortcut. It is unsigned; Windows may display a reputation warning. No Python installation is needed on the target PC. GitHub Actions can build the installer manually or on a version tag; download the artifact and attach the extracted EXE to a GitHub Release. Review licensing before public distribution, including Qt/PySide6 and bundled dependencies. No project license has been selected.
