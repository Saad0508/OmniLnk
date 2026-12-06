# OmniLnk

**Multiple connections. One powerful link.**

A multi-network download manager for Windows and macOS, developed by **Saad Siddiqui**.

## Download for Windows

[![Download OmniLnk for Windows](https://img.shields.io/badge/Download-OmniLnk%20v1.3.0%20Preview-2563eb?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/Saad0508/OmniLnk/actions/runs/47624217448/artifacts/15977231223)

**v1.3.0 Preview · Windows x64 · No Python installation required**

The preview build is available as a ZIP from GitHub Actions (GitHub sign-in required; artifact expires March 6, 2027). Extract it to obtain `OmniLnk_Setup.exe` and `SHA256SUMS.txt`.

[Official releases](https://github.com/Saad0508/OmniLnk/releases) · [Security and verification](SECURITY.md)

**Security notice:** This installer is unsigned. Verify the checksum, scan with Microsoft Defender and review SmartScreen warnings before installation. Automated security checks are not a guarantee of safety.

## Download for macOS — v1.4.0 Preview milestone

[![Apple Silicon](https://img.shields.io/badge/Download-Apple%20Silicon-black?style=for-the-badge&logo=apple)](https://github.com/Saad0508/OmniLnk/actions/runs/47635608813/artifacts/15980888939)
[![Intel Mac](https://img.shields.io/badge/Download-Intel%20Mac-gray?style=for-the-badge&logo=apple)](https://github.com/Saad0508/OmniLnk/actions/runs/47635608813/artifacts/15981623156)

Extract the ZIP, verify SHA256SUMS.txt, open the DMG and drag OmniLnk into Applications. Both architectures passed CI on macOS 15. Minimum supported macOS version and real multi-network routing are unverified. No Developer ID signing or notarization; Gatekeeper may block installation. GitHub sign-in required; artifacts expire March 6, 2027.

## Version history

**Latest milestone: v1.4.0 macOS Preview** · **11 recorded versions (10 updates since v1.0.0)**. Windows installer remains v1.3.0.

| Version | Date (UTC) | Update | Status |
| --- | --- | --- | --- |
| [v1.4.0](https://github.com/Saad0508/OmniLnk/commit/fccb6870d18ee341a00242abced4115b03b5e08b) | 2026-12-06 | macOS Intel and Apple Silicon preview | Latest milestone |
| [v1.3.0](https://github.com/Saad0508/OmniLnk/commit/14b4166a588d9cdeede52ce23afcab81d7afb75b) | 2026-12-06 | Smart Bandwidth Allocation | Current Windows installer |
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

- Adaptive multi-network HTTP downloads with automatic chunk retries, per-interface concurrency adjustment within configured limits, and 256 KB–8 MB range sizing.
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

macOS build #3 (both architectures), Windows build #43 and CodeQL #33 passed. macOS dependency audits, regression tests and offscreen startup checks passed. Physical Mac testing remains pending.

Windows build #35 and CodeQL workflow #25 passed; all 8 regression tests passed. Synthetic mock-link throughput (MB/s): slow 82.65, fast 541.20, combined 356.96. These are local simulated results, not internet speeds; combined throughput was below the fast-only case, so improved real-world aggregation has not been established. Manual Windows benchmarking remains pending.

## Technical documentation

Windows desktop downloader with a borderless-card PySide6 frontend. Python 3.10+ recommended.

Install: `python -m pip install -r requirements.txt` then `python main.py`.
Extract into a new folder; existing local history and settings are copied from LOCALAPPDATA/BondX to LOCALAPPDATA/OmniLnk when the corresponding new files do not exist. Original files remain intact.
Overview contains network selection, speed graph, clipboard paste and destination. The transfer panel stays outside the scroll area. Downloads shows history, Networks shows live details, Settings controls theme and connections per network. Test speed uses 10 MB per selected interface. Select a direct HTTP(S) URL and a destination. Pause/resume is session-only; long pauses can time out. Cancel removes temporary parts. The retained downloader uses source-IP binding and HTTP ranges; non-range servers use one connection. Actual physical routing and speed gains depend on Windows and the server. Comparison is approximate. No system-wide bonding. ETA excludes final merging. Network contribution is cumulative payload share. The preview installer build and CodeQL workflow completed successfully; manual Qt runtime and Windows testing remain pending.

Brand assets are in assets/. Launch with Start_OmniLnk.bat or python main.py.

## Windows distribution
Install Python 3.12 x64 and Inno Setup 6 on Windows, then run `build_windows.bat`. Test `dist/OmniLnk/OmniLnk.exe` and `release/OmniLnk_Setup.exe` on Windows. The installer is per-user and includes uninstall and optional desktop shortcut. It is unsigned; Windows may display a reputation warning. No Python installation is needed on the target PC. GitHub Actions can build the installer manually or on a version tag; download the artifact and attach the extracted EXE to a GitHub Release. Review licensing before public distribution, including Qt/PySide6 and bundled dependencies. No project license has been selected.
