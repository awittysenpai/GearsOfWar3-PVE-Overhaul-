# Gears of War 3 — PvE Overhaul (All-in-One Final Source Code & Modding Toolkit)
**by A Witty Senpai** — *Sharing is caring! Feel free to learn from, inspect, and build on these scripts.*

Complete combined source code, Coalesced INI overrides, UE3 bytecode patchers, Scaleform GFx AS2 patchers, package reparenting tools, bytecode verifier, and Xbox 360 LZX decompressor source used to build the final **Gears of War 3 PvE Overhaul** (`Gears of War 3 PvE Overhaul.zip`, v1.0) combining **Beast 2.0** AND **Horde 2.5** into a single COGBox mod.

> **Note:** Compiled binaries (`ue3_lzx.exe`) and personal dev/cheat tools are excluded. Compile `tools/horde/ue3_lzx.cs` (identical to `tools/beast/ue3_lzx.cs`) with C# (`csc.exe`) before running `patch_mpch_savage.py`.

## Folder Layout
- `manifests/`
  - `PvE_Overhaul_mod.ini` — Exact manifest from `Gears of War 3 PvE Overhaul.zip` (`version = 1.0`, `side = everyone`).
  - `Horde25_mod.ini` — Exact manifest from standalone `Horde 2.5.zip`.
  - `Beast20_mod.ini` — Exact manifest from standalone `Beast 2.0.zip`.
- `config/`
  - `beast_elite.ini` — Beast 2.0 Coalesced INI overrides (20-unit roster, pricing, tier unlocks, Lambent Zerker tuning, 25-map DLC preload).
  - `horde_25.ini` — Horde 2.5 Coalesced INI overrides (lowercase `+MapName=` & offset `+Package=` casing so it never deduplicates against `beast_elite.ini`).
- `assets/theron_guard_portrait.png` — Source portrait image used for Beast 2.0 custom Scaleform DXT5 portrait authoring.
- `tools/beast/` — Complete **Beast 2.0** toolchain (`patch_gameplay_fixes.py`, `patch_polyp_spit_damage.py`, `patch_horde_ribbons.py`, `patch_raam_balance.py`, `patch_gearstart_menu.py`, `patch_siege_ui.py`, `patch_beast_bots.py`, `deploy_v1.ps1`, `repack_siege_lzx.py`, `ue3_lzx.cs`, and reverse-engineering utilities).
- `tools/horde/` — Complete **Horde 2.5 + Complete Pack** toolchain:
  - `gen_horde_ini.py`, `patch_horde_menu.py` (`--both` builds unified Screen 32 Horde + Screen 33 Beast `GearStart.xxx`), `patch_horde_core.py`, `patch_raam_theron_buckets.py`, `patch_mpch_savage.py`, `patch_siege_headers.py` (dynamic `BEAST` vs `BEAST 2.0` headers on `GEARGAMESIEGE_SF.xxx`), `verify_horde.py`, `ue3_bc.py`, `ue3_lzx.cs`, `build_and_deploy.ps1`.

## Full End-to-End Rebuild Order (Vanilla TU6 -> All-in-One PvE Overhaul)
Requires Python 3 (standard library only), Windows PowerShell 5.1+, `csc.exe` (to compile `ue3_lzx.cs` -> `ue3_lzx.exe`), clean uncompressed Gears of War 3 TU6 Xbox 360 packages (`GearStart.xxx`, `GEARGAMEHORDE_SF.xxx`, `GEARGAMESIEGE_SF.xxx`, etc.), retail reference packages (`Core.xxx`, `Engine.xxx`, `GearGame.xxx`), and the installed TU6/DLC `MPCH_LocustSavMarauderMP_SF.xxx`.

### Stage 1 — Build Beast 2.0 Base Packages (`tools/beast/`)
1. `python patch_gameplay_fixes.py`
2. `python patch_polyp_spit_damage.py`
3. `python patch_horde_ribbons.py`
4. `python patch_raam_balance.py`
5. `python patch_gearstart_menu.py` *(for standalone Beast 2.0 `GearStart.xxx`)*
6. `python patch_siege_ui.py` *(automatically runs `patch_beast_bots.py`)*

### Stage 2 — Build Horde 2.5 & Unified Complete Pack (`tools/horde/`)
Update hardcoded local paths in `gen_horde_ini.py`, `patch_horde_menu.py`, `patch_horde_core.py`, `patch_mpch_savage.py`, `verify_horde.py`, and `build_and_deploy.ps1` to match your workspace/COGBox installation, then run:
1. Compile `csc /out:ue3_lzx.exe ue3_lzx.cs`
2. `python gen_horde_ini.py`
3. `python patch_horde_menu.py --both` *(builds both standalone Horde and unified Screen 32+33 `GearStart.xxx`)*
4. `python patch_horde_core.py`
5. `python verify_horde.py` *(expects `TOTAL VERIFY ERRORS: 0`: `GearStart` Exp 15=5 / Exp 29=1; `GEARGAMEHORDE_SF` Exp 17=18 / Exp 36=3 / Exp 231=1)*
6. Stage `RAAM_Beast_SF.xxx` (+ `_LOC_INT.xxx`), `PalaceGuard_Beast_SF.xxx` (+ `_LOC_INT.xxx`), and `HORDESET_LambentWithZerker_SF.xxx` from Stage 1, then run:
   - `python patch_raam_theron_buckets.py <staged>/RAAM_Beast_SF.xxx` *(staged Horde/PvE copy ONLY)*
   - `python patch_mpch_savage.py <staged>/MPCH_SavMarauderH25Mod_0_SF.xxx`
7. Copy Stage 1 `GEARGAMESIEGE_SF.xxx` into the staged PvE Overhaul folder and run:
   - `python patch_siege_headers.py <staged>/GEARGAMESIEGE_SF.xxx` *(injects dynamic `BEAST` vs `BEAST 2.0` titles; idempotent)*
8. Combine `config/beast_elite.ini` + `config/horde_25.ini`, `manifests/PvE_Overhaul_mod.ini` (renamed to `mod.ini`), unified `GearStart.xxx`, `GEARGAMEHORDE_SF.xxx`, header-patched `GEARGAMESIEGE_SF.xxx`, `HORDESET_LambentWithZerker_SF.xxx`, `RAAM_Beast_SF.xxx` (+ `_LOC_INT.xxx`), `PalaceGuard_Beast_SF.xxx` (+ `_LOC_INT.xxx`), and `MPCH_SavMarauderH25Mod_0_SF.xxx`.

*(Or run `powershell -ExecutionPolicy Bypass -File build_and_deploy.ps1` once Stage 1 outputs exist in `mods\Beast` and paths are updated.)*

## Notes for Fellow Modders
- **Never overlay startup-hashed packages** (`GearGame.xxx`, `Engine.xxx`, `Core.xxx`, `Startup.xxx`) in COGBox.
- **Keep `DependsMap` offset at `0`** when appending new exports inside `TotalHeaderSize`.
- **Disable standalone Beast 2.0 & Horde 2.5** when enabling the combined **Gears of War 3 PvE Overhaul**.
- **Both host and client must install the exact same release zip** so COGBox co-op/System Link mod fingerprints match.
- `patch_siege_headers.py` runs on the final `Beast 2.0.zip` and `Gears of War 3 PvE Overhaul.zip` (`GEARGAMESIEGE_SF.xxx` SHA-256 `5752f41e1737c0372e268f9d44401faef3fee29065074ea90b627ec87e715177`).
