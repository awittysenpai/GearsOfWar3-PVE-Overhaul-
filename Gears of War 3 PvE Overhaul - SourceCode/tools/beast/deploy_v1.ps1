param(
    [string]$SrcMod = "C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\mod_src\BeastModeElite",
    [string]$CogBoxMods = "D:\gears of war pc project\COGBox\Gears3\mods\Beast"
)

$DstCooked = Join-Path $CogBoxMods "GearGame\CookedXbox360"
if (Test-Path $DstCooked) {
    Remove-Item (Join-Path $DstCooked "*") -Force
}
New-Item -ItemType Directory -Force -Path $CogBoxMods | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $CogBoxMods "config") | Out-Null
New-Item -ItemType Directory -Force -Path $DstCooked | Out-Null

Copy-Item (Join-Path $SrcMod "mod.ini") (Join-Path $CogBoxMods "mod.ini") -Force
Copy-Item (Join-Path $SrcMod "config\beast_elite.ini") (Join-Path $CogBoxMods "config\beast_elite.ini") -Force
Copy-Item (Join-Path $SrcMod "GearGame\CookedXbox360\*") $DstCooked -Force

Write-Host "Deployed Beast 2.0 (INI + Native Menu + Patched Packages) to $CogBoxMods"
Get-ChildItem $CogBoxMods -Recurse -File | Select-Object FullName, Length
