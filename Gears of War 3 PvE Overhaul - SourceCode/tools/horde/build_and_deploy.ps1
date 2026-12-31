# =============================================================================
# COGBox Horde 2.5 - Full Build, Bytecode Verify & Deploy Pipeline
# Deploys BOTH:
#   1. Standalone Horde 2.5  -> D:\gears of war pc project\COGBox\Gears3\mods\Horde
#   2. Complete Pack (All-in-One Beast 2.0 + Horde 2.5)
#                            -> D:\gears of war pc project\COGBox\Gears3\mods\PvE_Overhaul
# NEVER touches your published Beast 2.0 folder (mods\Beast)!
# =============================================================================
$ErrorActionPreference = "Stop"

$HordeRoot   = "C:\Users\USER\.gemini\antigravity\scratch\gears3-horde-2.5"
$BeastModDir = "D:\gears of war pc project\COGBox\Gears3\mods\Beast"
$DstHorde    = "D:\gears of war pc project\COGBox\Gears3\mods\Horde"
$DstComplete = "D:\gears of war pc project\COGBox\Gears3\mods\PvE_Overhaul"

Write-Host "=== [1/5] Generating horde_25.ini ==="
python "$HordeRoot\tools\gen_horde_ini.py"
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host "=== [2/5] Patching GearStart.xxx (Standalone + Complete Pack) ==="
python "$HordeRoot\tools\patch_horde_menu.py" --both
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host "=== [3/5] Patching GEARGAMEHORDE_SF.xxx ==="
python "$HordeRoot\tools\patch_horde_core.py"
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host "=== [4/5] Running Independent Import & Bytecode Verifier ==="
python "$HordeRoot\tools\verify_horde.py"
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host "=== [5/5] Staging Boss Packages & Deploying to COGBox ==="
$SrcCooked = "$HordeRoot\mod_src\Horde25\GearGame\CookedXbox360"
foreach ($f in @("RAAM_Beast_SF.xxx", "RAAM_Beast_SF_LOC_INT.xxx", "PalaceGuard_Beast_SF.xxx", "PalaceGuard_Beast_SF_LOC_INT.xxx", "HORDESET_LambentWithZerker_SF.xxx")) {
    $srcBoss = "$BeastModDir\GearGame\CookedXbox360\$f"
    if (Test-Path $srcBoss) {
        Copy-Item $srcBoss "$SrcCooked\$f" -Force
    } else {
        Write-Warning "Boss package missing: $srcBoss"
    }
}
# Tune Horde staged copy of RAAM_Beast_SF.xxx (NEVER modifies mods\Beast!)
python "$HordeRoot\tools\patch_raam_theron_buckets.py" "$SrcCooked\RAAM_Beast_SF.xxx"
if ($LASTEXITCODE -ne 0) { exit 1 }
# Stage & reparent DLC MPCH_LocustSavMarauderMP_SF.xxx as non-colliding MPCH_SavMarauderH25Mod_0_SF.xxx
# (NEVER modifies installed DLC or mods\Beast!)
Remove-Item "$SrcCooked\MPCH_LocustSavMarauderMP_SF.xxx","$DstHorde\GearGame\CookedXbox360\MPCH_LocustSavMarauderMP_SF.xxx","$DstComplete\GearGame\CookedXbox360\MPCH_LocustSavMarauderMP_SF.xxx" -Force -ErrorAction SilentlyContinue
python "$HordeRoot\tools\patch_mpch_savage.py" "$SrcCooked\MPCH_SavMarauderH25Mod_0_SF.xxx"
if ($LASTEXITCODE -ne 0) { exit 1 }

# --- Deploy 1: Standalone Horde 2.5 -> mods\Horde ---
New-Item -ItemType Directory -Force -Path "$DstHorde\config", "$DstHorde\GearGame\CookedXbox360" | Out-Null
Copy-Item "$HordeRoot\mod_src\Horde25\mod.ini" "$DstHorde\mod.ini" -Force
Copy-Item "$HordeRoot\mod_src\Horde25\config\horde_25.ini" "$DstHorde\config\horde_25.ini" -Force
Copy-Item "$SrcCooked\*" "$DstHorde\GearGame\CookedXbox360\" -Force
Write-Host "[OK] Deployed Standalone Horde 2.5 -> $DstHorde (enabled = true)"

# --- Deploy 2: Complete Pack (Beast 2.0 + Horde 2.5) -> mods\PvE_Overhaul ---
New-Item -ItemType Directory -Force -Path "$DstComplete\config", "$DstComplete\GearGame\CookedXbox360" | Out-Null
$completeEnabled = "false"
if (Test-Path "$DstComplete\mod.ini") {
    $existingIni = Get-Content "$DstComplete\mod.ini" -Raw
    if ($existingIni -match "(?m)^\s*enabled\s*=\s*(true|false)\s*$") {
        $completeEnabled = $Matches[1].ToLower()
    }
}
$completeIni = @"
[mod]
name = Gears of War 3 PvE Overhaul
version = 1.0
author = A Witty Senpai
description = Complete All-in-One PvE Overhaul combining Beast 2.0 (20-unit roster, playable Lambent Zerker & General RAAM, Locust ally bots) AND Horde 2.5 (4 Horde modes, all 38 COG bot allies, Vulcan Co-Op bot AI, W5 mini-bosses, 7 random boss waves incl. General RAAM, and exclusive Wave 50 Queen Myrrah's Final Stand). Enable this single mod instead of Beast and Horde separately!
priority = 0
enabled = $completeEnabled
side = everyone
"@
[System.IO.File]::WriteAllText("$DstComplete\mod.ini", $completeIni, (New-Object System.Text.UTF8Encoding $false))

# Copy Beast 2.0 configs & exclusive packages (NEVER modifies mods\Beast!)
Copy-Item "$BeastModDir\config\beast_elite.ini" "$DstComplete\config\beast_elite.ini" -Force
Copy-Item "$HordeRoot\mod_src\Horde25\config\horde_25.ini" "$DstComplete\config\horde_25.ini" -Force
Copy-Item "$BeastModDir\GearGame\CookedXbox360\GEARGAMESIEGE_SF.xxx" "$DstComplete\GearGame\CookedXbox360\" -Force
# Inject dynamic BEAST vs BEAST 2.0 scoreboard/banner headers into PvE Overhaul's staged copy ONLY!
python "$HordeRoot\tools\patch_siege_headers.py" "$DstComplete\GearGame\CookedXbox360\GEARGAMESIEGE_SF.xxx"
if ($LASTEXITCODE -ne 0) { exit 1 }
Copy-Item "$BeastModDir\GearGame\CookedXbox360\HORDESET_LambentWithZerker_SF.xxx" "$DstComplete\GearGame\CookedXbox360\" -Force
foreach ($f in @("RAAM_Beast_SF.xxx", "RAAM_Beast_SF_LOC_INT.xxx", "PalaceGuard_Beast_SF.xxx", "PalaceGuard_Beast_SF_LOC_INT.xxx", "MPCH_SavMarauderH25Mod_0_SF.xxx")) {
    Copy-Item "$SrcCooked\$f" "$DstComplete\GearGame\CookedXbox360\$f" -Force
}
# Copy unified GearStart.xxx (Screen 32 Horde + Screen 33 Beast!) & GEARGAMEHORDE_SF.xxx
Copy-Item "$HordeRoot\build\complete_pack\GearStart.xxx" "$DstComplete\GearGame\CookedXbox360\GearStart.xxx" -Force
Copy-Item "$SrcCooked\GEARGAMEHORDE_SF.xxx" "$DstComplete\GearGame\CookedXbox360\GEARGAMEHORDE_SF.xxx" -Force
Write-Host "[OK] Deployed Complete Pack (Beast 2.0 + Horde 2.5) -> $DstComplete"

Write-Host "`n=== DEPLOYED COGBOX MODS SUMMARY ==="
Get-ChildItem "$DstHorde" -Recurse -File | ForEach-Object { "  [Horde]        $($_.Name) ($([math]::Round($_.Length/1MB,2)) MB)" }
Get-ChildItem "$DstComplete" -Recurse -File | ForEach-Object { "  [PvE_Overhaul] $($_.Name) ($([math]::Round($_.Length/1MB,2)) MB)" }
