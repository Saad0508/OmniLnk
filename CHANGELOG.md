# Changelog

All recorded numbered installer milestones, newest first. Dates are UTC commit dates, not formal release dates. Current version: **v1.4.2 Preview** for Windows and macOS. Historical entries describe committed changes, not independently verified runtime support.

## Unreleased

Windows 7/8/8.1 support remains planned.

## [v1.4.2](https://github.com/Saad0508/OmniLnk/commit/6ddce9e53edd7edf1c67bf23b411fa01d5bf819f) — 2026-12-06 (Current preview)

- Removed eager file allocation, bounded pool acquisition waits, added retry status and validated single-stream fallback.
- Added real loopback HTTP range, non-range, rejection/fallback and 20 GiB metadata cancellation tests.
- Performance gate #11 passed 14 tests per platform; Windows #50, macOS #6 and CodeQL #59 passed. Physical network testing and original stall reproduction remain pending; no full 20 GiB transfer verified.

## [v1.4.1](https://github.com/Saad0508/OmniLnk/commit/ceaa5e89313ebc5928d472f1f29c098254761407) — 2026-12-06 (Previous preview)

- Persistent HTTP pools, throughput-based concurrency trials, adaptive ranges up to 16 MiB, direct disjoint range writes and throttled progress reporting.
- Slow-range recovery, independent speed measurement and local adapter counter diagnostic utility.
- Controlled benchmark gate passed on all three platforms, with 10 regression tests each. Windows combined 7.064 MB/s versus 5.622 fast-only; Intel 6.213 versus 4.846; Apple Silicon 5.694 versus 4.459. Simulated maximum 8 MB/s. Older unthrottled mock results remain mixed.
- Windows #48, macOS #4 and CodeQL #50 passed. Physical network testing, signing and notarization remain pending.

## [v1.4.0](https://github.com/Saad0508/OmniLnk/commit/fccb6870d18ee341a00242abced4115b03b5e08b) — 2026-12-06 (macOS preview milestone)

- Native Intel and Apple Silicon DMG builds, macOS application data directory and optional Dock badge.
- Corrected Intel Python architecture identifier and upgraded certifi before strict audit.
- Both macOS jobs, Windows #43 and CodeQL #33 passed. Real-world routing and minimum OS version remain unverified; no Developer ID notarization. Windows installer version remains v1.3.0; macOS milestone label is documentation, not verified embedded bundle version.

## [v1.3.0](https://github.com/Saad0508/OmniLnk/commit/14b4166a588d9cdeede52ce23afcab81d7afb75b) — 2026-12-06 (Previous Windows preview)

**Smart Bandwidth Allocation**

- Adaptive per-interface concurrency within configured worker limits; retry cooldown and shorter read timeout.
- Range sizing up to 8 MB and smaller end-of-transfer chunks.
- Separate live speed, session average, cumulative contribution and throughput-based health labels.
- Added synthetic throughput and concurrent retry tests. Windows build #35, CodeQL #25 and all eight tests passed. Combined synthetic throughput was 356.96 MB/s versus 541.20 MB/s fast-only; real-world improvement remains unproven.

## [v1.2.3](https://github.com/Saad0508/OmniLnk/commit/3b4a22f91689202e44279f9558c06f00673539bc) — 2026-12-06

**Speed Stability**

- Rolling two-second speed measurement and adaptive EMA for individual and combined throughput.
- Improved ETA, pause/resume measurement reset and speed regression tests; actual byte progress retained.

## [v1.2.2](https://github.com/Saad0508/OmniLnk/commit/6bfc905a359156c83ad281f380c7300b731e81b3) — 2026-12-06

**Taskbar Progress**

- Native Windows ITaskbarList3 integration for downloading, paused, failed and unknown-size transfers; clears on completion or cancellation. Manual taskbar testing pending.

## [v1.2.1](https://github.com/Saad0508/OmniLnk/commit/9a2794b145602f32ff817dca74dbb3fb53df6ca9) — 2026-12-06

**UI Refinement**

- Borderless dropdown styling, subtle splitter handles, graphical navigation icons and single-layer network cards.
- Improved spacing and speed typography; priority controls enabled only in Custom Priority mode.

## [v1.2.0](https://github.com/Saad0508/OmniLnk/commit/d968c116542ea7919c86ba49c4cc0f88438e3a15) — 2026-12-06

**Modular Dashboard**

- Collapsible sidebar with Ctrl+B, adjustable speed panel, two-column network cards and persistent layout settings.
- Initial per-network priority and weighted worker allocation. Dedicated Data Saver and Failover not implemented.

## [v1.1.3](https://github.com/Saad0508/OmniLnk/commit/2e41f824d8f3fa8c4da24018d9d74ccae1d37e06) — 2026-12-06

**Publisher Metadata**

- Set installer publisher metadata to Saad Siddiqui; installer remained unsigned.

## [v1.1.2](https://github.com/Saad0508/OmniLnk/commit/622cc5f19efbe3aeec0ba2d9a0f585a2d1c73dce) — 2026-12-06

**Security & Build Verification**

- Dependency audit, SHA-256 checksums, build provenance, draft-release automation and Python CodeQL.
- Added security and responsible disclosure documentation.

## [v1.1.1](https://github.com/Saad0508/OmniLnk/commit/a915eed49c2b1001d8c1e26eeff4f81778b133a0) — 2026-12-06

**Live Dashboard**

- Pinned combined speed dashboard and increased measured progress refresh frequency.

## [v1.1.0](https://github.com/Saad0508/OmniLnk/commit/0771b3b00438bbb07c92e7dee13d37a60a046a59) — 2026-12-06

**Adaptive Download Engine**

- Shared adaptive range scheduling, bounded retries and preservation of original worker failures.
- Regression tests for adaptive transfers and retry recovery added during this development milestone.

## [v1.0.0](https://github.com/Saad0508/OmniLnk/commit/7f3d4f22d253deee2ec9e6accf82f76191e623e1) — 2026-12-05

**Initial Windows Version**

- Initial application upload and Windows installation wizard.
- Windows installer automation and branding asset generation followed.

## Distribution notes

Older CI artifacts may expire. These milestones are not necessarily tagged GitHub Releases. Current installer is unsigned; manual Windows testing remains pending. See [README](README.md) and [security guidance](SECURITY.md).
