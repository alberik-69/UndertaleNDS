# Undertale DSi (TWL-Enhanced Hybrid Fork)

A Nintendo DSi LL (TWL) & Nintendo DS homebrew port of Toby Fox's *Undertale*, forked from [`C3RV1/UndertaleNDS`](https://github.com/C3RV1/UndertaleNDS) (`dev` + `main`) and built with **BlocksDS 2.0.2**.

> **Zero Copyrighted Assets Included**  
> This repository contains **only original C++ engine code, room/cutscene definitions, and Python asset-conversion scripts**. To build a playable `.nds` ROM, you must legally own *Undertale* (Steam PC v1.08) and supply your own `data.win` + `.ogg` soundtrack.

---

## What's New in This Fork

- **DSi-Enhanced Hybrid ROM (`NTR` + `TWL`)**: Boots in standard DS mode (4 MB RAM / 67 MHz) for broad emulator compatibility (melonDS, RetroArch) while unlocking DSi hardware features (16 MB RAM, 133 MHz ARM9, internal SD card) via BlocksDS.
- **Blank-SD Save Initialization Fix**: Cleanly initializes `Undertale.sav` on fresh `sd:/` or `fat:/` cards without throwing save-access exceptions.
- **Complete Ruins Progression (Rooms 0–38)**:
  - Restores Rooms 0–13 (including the Room 13 rock/spike puzzle) and adds **Rooms 14–38** (`room_ruins12A` through Toriel's House, Basement 1–5, and `room_ruinsexit`), generated directly from Steam `data.win`.
- **Toriel Boss Encounter**: Full Heartache battle (`spr_torielboss`, fireball helix & sweeping-hand attacks, mercy-avoidance at low HP, 25-turn pacifist spare flow).
- **Automated `data.win` Pipeline**: Python extractors (`work/convert_ruins.py`, `work/extract_toriel_assets.py`, `work/extract_from_datawin.py`) that pull 1:1 room BGs, solid/door colliders, sprites, fonts, and audio directly from Steam v1.08 `data.win`.
- **Headless Playtester (`work/playtest.py`)**: Scripted `ctypes` libretro runner (`melondsds_libretro.so`) for automated boot-to-gameplay regression testing and frame capture.

---

## Building from Source

### Prerequisites
- **BlocksDS 2.0.2** via [Wonderful Toolchain](https://wonderful.asie.pl/) (`arm-none-eabi-gcc`, `ndstool`, `grit`, `mmutil`, `libnds`, `maxmod`).
- **Python 3.12+** with `pillow`, `numpy`, `pycryptodome`.
- **`ffmpeg`** (for converting Steam `.ogg` music to 22.05 kHz stereo PCM `.wav`).
- A legal copy of **Undertale (Steam Windows v1.08)** (`data.win` + `*.ogg`).

### Build Steps
1. Set your BlocksDS environment:
   ```bash
   export WONDERFUL_TOOLCHAIN=/opt/wonderful
   export BLOCKSDS=/opt/wonderful/thirdparty/blocksds/core
   export BLOCKSDSEXT=/opt/wonderful/thirdparty/blocksds/external
   export PATH=/opt/wonderful/bin:/opt/wonderful/toolchain/gcc-arm-none-eabi/bin:$BLOCKSDS/tools/ndstool:$PATH
   ```
2. Extract assets from your Steam `data.win` and `.ogg` files into the gitignored `tools/` and `nitrofs/` directories.
3. Compile assets and build the `.nds` ROM:
   ```bash
   cd UndertaleNDS
   python3 tools/all.py
   make -j$(nproc)
   ```
4. Run `UndertaleNDS.nds` in **melonDS**, **RetroArch (`melondsds`)**, or on a **Nintendo DSi / DSi LL** via TWiLight Menu++.

---

## Roadmap

- **Phase 1–3 (Current)**: DSi-enhanced hybrid build, blank-SD saves, full Ruins rooms (0–38), Toriel boss battle, automated `data.win` room/sprite extraction.
- **Phase 4 (Next)**: Remaining Ruins enemies (Whimsun, Moldsmal, Loox, Vegetoid, Migosp, Napstablook) & cutscenes, plus `isDSiMode()` 16 MB RAM / 133 MHz ARM9 optimizations.
- **Phase 5**: Scale out across **Snowdin → Waterfall → Hotland / CORE → New Home** using the automated `data.win` extractor.
- **Audio & UI**: ARM7 hardware IMA-ADPCM streaming for BGM + full touchscreen battle controls on the bottom screen.

## Credits
- Original game: **Toby Fox** & *Undertale* team.
- Upstream NDS port: **[C3RV1/UndertaleNDS](https://github.com/C3RV1/UndertaleNDS)**.
- Decompilation reference: **[kittibyte/UndertaleDecomp](https://github.com/kittibyte/UndertaleDecomp)**.
