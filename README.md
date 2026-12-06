# OmniLnk

**Multiple connections. One powerful link.**

A multi-network download manager for Windows and macOS, developed by **Saad Siddiqui**.

## Download OmniLnk

**Choose your operating system:**

| Windows | macOS — Apple Silicon | macOS — Intel |
| :---: | :---: | :---: |
| [![Download Windows](https://img.shields.io/badge/Download-Windows-0078D4?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/Saad0508/OmniLnk/actions/runs/47640479523/artifacts/15983838019) | [![Download Mac ARM](https://img.shields.io/badge/Download-Mac%20M--series-000000?style=for-the-badge&logo=apple&logoColor=white)](https://github.com/Saad0508/OmniLnk/actions/runs/47640479557/artifacts/15983349859) | [![Download Mac Intel](https://img.shields.io/badge/Download-Mac%20Intel-555555?style=for-the-badge&logo=apple&logoColor=white)](https://github.com/Saad0508/OmniLnk/actions/runs/47640479557/artifacts/15984315569) |
| Windows 10/11 x64 | Apple M-series | Intel x86-64 |
| v1.4.2 Preview · EXE | v1.4.2 Preview · DMG | v1.4.2 Preview · DMG |

No separate Python installation required. GitHub sign-in is required to download these ZIP artifacts; they expire March 6, 2027.

**Windows:** Extract the ZIP, verify SHA256SUMS.txt and run OmniLnk_Setup.exe. Installer is unsigned; review SmartScreen warnings.

**Mac:** Check Apple menu > About This Mac to identify your chip. Extract the ZIP, verify SHA256SUMS.txt, open the DMG and drag OmniLnk into Applications. Both architectures passed CI on macOS 15; minimum OS compatibility and physical multi-network routing remain unverified. No Developer ID signing or notarization; Gatekeeper may block installation.

Windows 7/8/8.1 support is planned, not available. Automated security checks do not guarantee safety.

[Official releases](https://github.com/Saad0508/OmniLnk/releases) · [Security and verification](SECURITY.md)

## Version history

**Current version: v1.4.2 Preview (Windows and macOS)** · **13 recorded versions (12 updates since v1.0.0)**

| Version | Date (UTC) | Update | Status |
| --- | --- | --- | --- |
| [v1.4.2](https://github.com/Saad0508/OmniLnk/commit/6ddce9e53edd7edf1c67bf23b411fa01d5bf819f) | 2026-12-06 | Download Reliability Update | Current preview |
| [v1.4.1](https://github.com/Saad0508/OmniLnk/commit/ceaa5e89313ebc5928d472f1f29c098254761407) | 2026-12-06 | Download Engine Overhaul | Previous |
| [v1.4.0](https://github.com/Saad0508/OmniLnk/commit/fccb6870d18ee341a00242abced4115b03b5e08b) | 2026-12-06 | macOS Intel and Apple Silicon preview | Previous |
| [v1.3.0](https://github.com/Saad0508/OmniLnk/commit/14b4166a588d9cdeede52ce23afcab81d7afb75b) | 2026-12-06 | Smart Bandwidth Allocation | Previous |
| [v1.2.3](https://github.com/Saad0508/OmniLnk/commit/3b4a22f91689202e44279f9558c06f00673539bc) | 2026-12-06 | Speed Stability | Previous |
| [v1.2.2](https://github.com/Saad0508/OmniLnk/commit/6bfc905a359156c83ad281f380c7300b731e81b3) | 2026-12-06 | Taskbar Progress | Previous |
| [v1.2.1](https://github.com/Saad0508/OmniLnk/commit/9a2794b145602f32ff817dca74dbb3fb53df6ca9) | 2026-12-06 | UI Refinement | Previous |
| [v1.2.0](https://github.com/Saad0508/OmniLnk/commit/d968c116542ea7919c86ba49c4cc0f88438e3a15) | 2026-12-06 | Modular Dashboard | Previous |
| [v1.1.3](https://github.com/Saad0508/OmniLnk/commit/2e41f824d8f3fa8c4da24018d9d74ccae1d37e06) | 2026-12-06 | Publisher Metadata | Previous |
| [v1.1.2](https://github.com/Saad0508/OmniLnk/commit/622cc5f19efbe3aeec0ba2d9a0f585a2d1c73dce) | 2026-12-06 | Security & Build Verification | Previous |
| [v1.1.1](https://github.com/Saad0508/OmniLnk/commit/a915eed49c2b1001d8c1e26eeff4f81778b133a0) | 2026-12-06 | Live Dashboard | Previous |
| [v1.1.0](https://github.com/Saad0508/OmniLnk/commit/0771b3b00438bbb07c92e7dee13d37a60a046a59) | 2026-12-06 | Adaptive Download Engine | Previous |
| [v1.0.0](https://github.com/Saad0508/OmniLnk/commit/7f3d4f22d253deee2ec9e6accf82f76191e623e1) | 2026-12-05 | Initial Windows Version | Previous |

[View the full changelog and changes in every version](CHANGELOG.md). Dates refer to installer version commits, not formal release publication. macOS preview builds are available; legacy Windows support remains planned.

## Features

- Adaptive multi-network HTTP downloads with automatic chunk retries, per-interface concurrency adjustment within configured limits, and 256 KiB–16 MiB range sizing, persistent pools and direct range writes.
- Separate live speed, session-average throughput, cumulative contribution and throughput-based health indicators.
- Live combined and per-network transfer speeds.
- Download progress, ETA, history and session-only pause/resume.
- Light and dark themes.
- Collapsible sidebar, adjustable speed panel and two-column network cards.
- Saved layout preferences and initial per-network worker priorities.
- Rolling two-second throughput measurement, adaptive EMA smoothing and smoothed ETA; actual byte progress unchanged.
- Native Windows taskbar progress for downloading, paused, failed and unknown-size transfers; clears on completion or cancellation.
- Refined borderless dropdowns, graphical sidebar icons and priority controls enabled only in Custom Priority mode.

**Preview limitations:** Manual Windows runtime testing is pending. Data Saver, dedicated Failover, real-time priority switching, speed limits, download queue and mini monitor are not yet implemented. Backup priority currently allocates one worker rather than acting as standby.

## Verification

v1.4.2 Windows #50, macOS #6 and CodeQL #59 passed on the same packaging commit. Performance gate #11 passed 10 regression and 4 loopback HTTP tests per platform, including 20 GiB metadata cancellation and rejected-range fallback. Median fast-only / combined MB/s: Windows 5.742 / 7.017; Intel Mac 4.073 / 4.713; Apple Silicon 4.319 / 5.412. Original real-world stall remains unverified; no full 20 GiB transfer tested.

v1.4.1 Windows #48, macOS #4 and CodeQL #50 passed on the same packaging commit. Performance gate #7 on the engine commit passed 10 tests per platform. Median controlled throughput (fast-only / combined MB/s): Windows 5.622 / 7.064; Intel Mac 4.846 / 6.213; Apple Silicon 4.459 / 5.694. Simulated aggregate limit 8 MB/s; efficiency 88.3%, 77.7%, 71.2% respectively. These are not physical network measurements. Unthrottled mock benchmarks still showed regressions on Windows and Apple Silicon. Adapter diagnostics include background traffic; physical routing remains unverified.

macOS build #3 (both architectures), Windows build #43 and CodeQL #33 passed. macOS dependency audits, regression tests and offscreen startup checks passed. Physical Mac testing remains pending.

Windows build #35 and CodeQL workflow #25 passed; all 8 regression tests passed. Synthetic mock-link throughput (MB/s): slow 82.65, fast 541.20, combined 356.96. These are local simulated results, not internet speeds; combined throughput was below the fast-only case, so improved real-world aggregation has not been established. Manual Windows benchmarking remains pending.

## Technical documentation

Windows and macOS desktop downloader with a borderless-card PySide6 frontend. Python 3.10+ recommended.

Install: `python -m pip install -r requirements.txt` then `python main.py`.
Extract into a new folder; existing local history and settings are copied from LOCALAPPDATA/BondX to LOCALAPPDATA/OmniLnk when the corresponding new files do not exist. Original files remain intact.
Overview contains network selection, speed graph, clipboard paste and destination. The transfer panel stays outside the scroll area. Downloads shows history, Networks shows live details, Settings controls theme and connections per network. Test speed uses 10 MB per selected interface. Select a direct HTTP(S) URL and a destination. Pause/resume is session-only; long pauses can time out. Cancel removes temporary parts. The retained downloader uses source-IP binding and HTTP ranges; non-range servers use one connection. Actual physical routing and speed gains depend on Windows and the server. Comparison is approximate. No system-wide bonding. Range downloads write directly to a temporary output file without final merging. Network contribution is cumulative payload share. The preview installer build and CodeQL workflow completed successfully; manual Qt runtime and Windows testing remain pending.

Brand assets are in assets/. Launch with Start_OmniLnk.bat or python main.py.

## Windows distribution
Install Python 3.12 x64 and Inno Setup 6 on Windows, then run `build_windows.bat`. Test `dist/OmniLnk/OmniLnk.exe` and `release/OmniLnk_Setup.exe` on Windows. The installer is per-user and includes uninstall and optional desktop shortcut. It is unsigned; Windows may display a reputation warning. No Python installation is needed on the target PC. GitHub Actions can build the installer manually or on a version tag; download the artifact and attach the extracted EXE to a GitHub Release. Review licensing before public distribution, including Qt/PySide6 and bundled dependencies. No project license has been selected.
