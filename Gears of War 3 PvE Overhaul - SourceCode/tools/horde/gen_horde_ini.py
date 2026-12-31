"""
Generates mod_src/Horde25/config/horde_25.ini cleanly with unique-case
[Engine.PackagesToFullyLoadForDLC] entries across all 25 Gears 3 MP maps
for RAAM_Beast & PalaceGuard_Beast (host + remote co-op client parity!).
"""
import os

OUT_INI = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-horde-2.5\mod_src\Horde25\config\horde_25.ini"

MAPS = [
    "MP_BloodDriveG3", "MP_Azura", "MP_Checkout", "MP_DryDock", "MP_GridlockG3",
    "MP_Hotel", "MP_Mercy", "MP_OldTown", "MP_Overpass", "MP_Rustlung",
    "MP_Sandbar", "MP_Thrashball", "MP_Trenches", "MP_Academy", "MP_Aftermath",
    "MP_Anvil", "MP_Artillery", "MP_ClocktowerG3", "MP_Cove", "MP_Depths",
    "MP_EscalationG3", "MP_JacintoG3", "MP_RavenDownG3", "MP_Slab", "MP_SwampG3",
]


def case_variant(base_str, idx):
    """Produces a deterministic unique-case variant for map index 0..24."""
    if idx == 0:
        return base_str
    chars = list(base_str.lower())
    letter_positions = [i for i, ch in enumerate(chars) if ch.isalpha()]
    for bit_i, pos in enumerate(letter_positions):
        if (idx >> bit_i) & 1:
            chars[pos] = chars[pos].upper()
    return "".join(chars)


def generate():
    lines = [
        "; =============================================================================",
        "; COGBox Horde 2.5 - Native Overhaul Config (100% Vanilla Gears 3 Assets)",
        "; Author: A Witty Senpai",
        "; =============================================================================",
        "",
        "##### Xbox360-GearGame.ini",
        "",
        "[Engine.PackagesToFullyLoadForDLC]",
        "; Online client + host parity: preloads RAAM, Palace Guards, Queen Myrrah & Savage/Gold MP units on all 25 MP maps.",
        "; Lowercase +MapName= and offset +Package= casing prevent COGBox Coalesced_INT.bin deduplication against beast_elite.ini!",
    ]
    preload_pkgs = (
        "RAAM_Beast",
        "PalaceGuard_Beast",
        "MPCH_LocustKantusSavageMP",
        "MPCH_LocustSavGrenEliteMP",
        "MPCH_SavMarauderH25Mod_0",
        "MPCH_SavageTheronBlackMP",
        "MPCH_LocustMyrrahMP",
        "MPCH_LocustDrone2GoldMP",
        "MPCH_LocustHunterGoldMP",
        "HORDESET_Queen",
        "HORDESET_Savage",
    )
    seen = {p: set() for p in preload_pkgs}
    for i, m in enumerate(MAPS):
        # Lowercase MapName never collides with beast_elite.ini's CamelCase +MapName=MP_* (UE3 map names are case-insensitive!)
        lines.append(f"+MapName={m.lower()}")
        for p in preload_pkgs:
            # Offset bitmask (+32) guarantees zero collision with beast_elite.ini's 0..24 case variants!
            vp = case_variant(p, i + 32)
            assert vp not in seen[p]
            seen[p].add(vp)
            lines.append(f"+Package={vp}")
    # Host/Mode safety net: fires on ANY map running GearGameHorde!
    lines.append("+GameType_PostLoadClass=GearGameContent.GearGameHorde")
    for p in preload_pkgs:
        vp = case_variant(p, 63)
        assert vp not in seen[p]
        seen[p].add(vp)
        lines.append(f"+Package={vp}")

    lines.extend([
        "",
        "##### GearGame.int",
        "",
        "[GameSettingsOptions]",
        "HM=Game Mode",
        "HBF=Bot Fill",
        "HBC=Bot Count",
        "HBS=Bot Squad",
        "HBD=Bot Difficulty",
        "HC1=Bot 1 Ally",
        "HC2=Bot 2 Ally",
        "HC3=Bot 3 Ally",
        "HC4=Bot 4 Ally",
        "HD1=Bot 1 Difficulty",
        "HD2=Bot 2 Difficulty",
        "HD3=Bot 3 Difficulty",
        "HD4=Bot 4 Difficulty",
        "",
        "##### GearPawn.ini",
        "",
        "[GearGameContent.GearPawn_LocustGeneralRaam]",
        "DefaultHealth=8000",
        "DefaultGroundSpeed=200",
        "",
        "[GearGameContent.GearPawn_LocustEliteBoomerFlail]",
        "DefaultHealth=2500",
        "DefaultHealthAIEnemy=2800",
        "bCanRechargeHealth=FALSE",
        "",
        "[GearGameContent.GearPawn_LocustEliteTheron]",
        "DefaultHealth=1800",
        "DefaultHealthAIEnemy=2000",
        "BossNumHealthBuckets=1",
        "bCanRechargeHealth=FALSE",
        "",
        "[GearGameContent.GearPawn_LocustKantusSavageMP]",
        "DefaultHealth=1800",
        "DefaultGroundSpeed=440",
        "",
        "[GearGameContent.GearPawn_LocustSavGrenEliteMP]",
        "DefaultHealth=1400",
        "DefaultGroundSpeed=315",
        "",
        "[GearGameContent.GearPawn_LocustSavMarauderMP]",
        "DefaultHealth=1600",
        "DefaultGroundSpeed=315",
        "",
        "[GearGameContent.GearPawn_SavageTheronBlackMP]",
        "DefaultHealth=3800",
        "DefaultGroundSpeed=340",
        "",
        "[GearGameContent.GearPawn_LocustMyrrahMP]",
        "DefaultHealth=5500",
        "DefaultGroundSpeed=360",
        "",
        "[GearGameContent.GearPawn_LocustDrone2GoldMP]",
        "DefaultHealth=2600",
        "DefaultGroundSpeed=370",
        "",
        "[GearGameContent.GearPawn_LocustHunterGoldMP]",
        "DefaultHealth=3200",
        "DefaultGroundSpeed=360",
        "",
        "##### GearGameContent.int",
        "",
        "[GearPawn_LocustGeneralRaam]",
        "CharacterName=General RAAM",
        "",
        "[GearPawn_LocustEliteTheron]",
        "CharacterName=Theron Elite",
        "",
        "[GearPawn_LocustEliteBoomerFlail]",
        "CharacterName=Mauler Elite",
        "",
        "[GearPawn_LocustKantusSavageMP]",
        "CharacterName=Savage Kantus",
        "",
        "[GearPawn_LocustSavGrenEliteMP]",
        "CharacterName=Savage Grenadier Elite",
        "",
        "[GearPawn_LocustSavMarauderMP]",
        "CharacterName=Savage Marauder",
        "",
        "[GearPawn_SavageTheronBlackMP]",
        "CharacterName=Onyx Savage Theron",
        "",
        "[GearPawn_LocustMyrrahMP]",
        "CharacterName=Queen Myrrah",
        "",
        "[GearPawn_LocustDrone2GoldMP]",
        "CharacterName=Golden Miner",
        "",
        "[GearPawn_LocustHunterGoldMP]",
        "CharacterName=Golden Hunter",
        "",
        "##### GearGameUI.int",
        "",
        "[MainMenu]",
        "TOOLTIP_HordePrivate=Play private Horde 2.5, 12-Wave Frenzy, Classic Gears 2 Horde, or Standard Horde with custom COG bots.",
        "",
    ])
    os.makedirs(os.path.dirname(OUT_INI), exist_ok=True)
    with open(OUT_INI, "w", encoding="utf-8", newline="\r\n") as f:
        f.write("\n".join(lines))
    print(f"[OK] Generated {OUT_INI} ({len(MAPS)} MP maps x {len(preload_pkgs)} preload packages)")


if __name__ == "__main__":
    generate()
