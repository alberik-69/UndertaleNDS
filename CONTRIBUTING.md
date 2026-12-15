# Contributing to Undertale DSi

Contributions are very welcome! Whether you write C++17 for BlocksDS, Python for asset extraction, or test on real DSi hardware, there is plenty of impactful work to pick up.

---

## Ground Rules

1. **Never commit copyrighted assets.**  
   Do not commit `.png`, `.wav`, `.ogg`, `.cbgf`, `.cspr`, `.cfnt`, `.room`, `.cscn`, `.cbnk`, `data.win`, or `.nds` files. Keep all extracted/compiled files in gitignored `tools/bg/`, `tools/fnt/`, `tools/txt/`, `nitrofs/`, or `work/`.
2. **Keep `dsi-port` building cleanly.**  
   Verify `python3 tools/all.py` and `make -j$(nproc)` succeed with zero errors before opening a PR.
3. **Test in an emulator (or real DSi LL).**  
   Use `work/playtest.py` (RetroArch `melondsds_libretro.so`) or melonDS to verify your changes don't introduce `CAUGHT EXCEPTION` or softlocks.

---

## High-Impact Areas for Contributors

### 1. Expanding the Game (Snowdin → Waterfall → Hotland → New Home)
- **Room Extraction**: Extend `work/convert_ruins.py` to cover Snowdin (`room_tundra*`), Waterfall (`room_water*`), Hotland/CORE (`room_fire*`), and New Home (`room_castle*`) directly from Steam `data.win` + `UndertaleDecomp`.
- **Cutscenes**: Port room cutscenes to `tools/cutscenes/r<id>/c<id>.py` (`CSCN` bytecode) using `UndertaleDecomp` trigger/dialogue logic.

### 2. Ruins Enemies & Cutscene Polish
- **Missing Ruins Encounters**: Implement `Enemy` subclasses and `BattleAttack` patterns for **Whimsun**, **Moldsmal**, **Loox**, **Vegetoid**, **Migosp**, and **Napstablook** (`source/Battle/Enemies/` + `source/Battle/BattleAttacks/`).
- **Ruins Cutscenes**: Wire remaining Ruins interactions (Monster Candy `r9`, Napstablook `r15`, Spider Bake Sale `r16`, Toriel's House `r27–r32`, Ruins Exit Flowey `r38`).

### 3. DSi (TWL) Hardware Optimization
- **16 MB RAM Caching (`isDSiMode()`)**: Keep whole room tilemaps, `DataBank` strings, and larger audio ring buffers in main RAM on DSi while preserving the 4 MB NTR fallback.
- **ARM7 Hardware IMA-ADPCM Streaming**: Offload BGM playback from 22 kHz PCM to 4-bit IMA-ADPCM decoded on ARM7 (`source/Engine/WAV_IMA_ADPCM.cpp`) to cut `.nds` size by ~4× and reduce SD I/O.

### 4. Controls & Dual-Screen UI
- **Touchscreen Battle Controls**: Add bottom-screen touch hitboxes for `FIGHT`, `ACT`, `ITEM`, `MERCY`, and menu navigation.
- **DSi Hardware Testing**: Test save/load, audio streaming, and VRAM paging on physical DSi / DSi LL consoles and report profiling results.

---

## Codebase Quick Map

- `UndertaleNDS/source/Engine/` — BlocksDS 3D/2D rendering (`MODE_0_3D` top, `MODE_0_2D` bottom), `Audio2` WAV streamer, `Font`, `OAMManager`, `Sprite3DManager`.
- `UndertaleNDS/source/Room/` — `Room`, `Camera`, `Player`, `InGameMenu`.
- `UndertaleNDS/source/Battle/` — `Battle`, `Enemy` subclasses, `BattleAttack` bullet patterns, `BattleAction`.
- `UndertaleNDS/source/Cutscene/` — `CSCN` bytecode interpreter & dialogue renderer.
- `UndertaleNDS/tools/` — Python asset compilers (`jsonToRoom.py`, `jsonToCspr.py`, `pngToCbgf.py`, `compileCutscenes.py`, `compileBanks.py`).
