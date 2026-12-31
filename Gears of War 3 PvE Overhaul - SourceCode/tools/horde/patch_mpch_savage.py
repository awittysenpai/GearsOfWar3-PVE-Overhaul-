r"""
Stages & reparents the DLC package MPCH_LocustSavMarauderMP_SF.xxx
as a non-colliding package (MPCH_SavMarauderH25Mod_0_SF.xxx)
for COGBox Horde 2.5 & PvE Overhaul:
  GearPawn_LocustSavMarauderMP (+ CDO): GearGameDLC (44) -> GearGameContent (43)
  NameTable package stem renamed in-place (exact byte lengths!) so COGBox's
  4 DLC containers (4D5308AB\00000002\...) NEVER shadow the reparented class!
so GearGameHorde_Base.GetEnemyPawnClass() finds it natively!
NEVER modifies installed game/DLC files or published mods\Beast!
"""
import os
import struct
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ue3_bc import read_fstr

LZX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ue3_lzx.exe")
SRC_DLC = (
    r"D:\gears of war pc project\COGBox\Gears3\user\0000000000000000\4D5308AB"
    r"\00000002\34585BDDDF18CF96034199DC9145A0F3E5A099A54D\GearGame\CookedXbox360"
    r"\MPCH_LocustSavMarauderMP_SF.xxx"
)
REPARENT_TO_CONTENT = {
    "GearPawn_LocustSavMarauderMP",
    "Default__GearPawn_LocustSavMarauderMP",
}


def patch_sav_marauder(dst_path):
    assert os.path.exists(SRC_DLC), f"Missing DLC package: {SRC_DLC}"
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    r = subprocess.run([LZX, SRC_DLC, dst_path], capture_output=True, text=True)
    assert r.returncode == 0, f"LZX decompress failed: {r.stdout} {r.stderr}"

    with open(dst_path, "rb") as f:
        data = bytearray(f.read())

    pos = 12
    _, pos = read_fstr(data, pos)
    pos += 4  # pflags
    nc, no, ec, eo, ic, io, dep = struct.unpack_from(">7I", data, pos)

    names = []
    q = no
    for _ in range(nc):
        s, q = read_fstr(data, q)
        q += 8
        names.append(s)
    assert q == io

    imps = []
    q = io
    for _ in range(ic):
        _, _, cn_i, _, out_i, on_i, _ = struct.unpack_from(">iiiiiii", data, q)
        q += 28
        imps.append((names[cn_i], out_i, names[on_i]))
    assert q == eo

    exp_entries = []
    ggc_eid = None
    q = eo
    for i in range(ec):
        est = q
        cls_i, sup_i, out_i, on_i, _ = struct.unpack_from(">iiiii", data, q)
        nnet = struct.unpack_from(">I", data, q + 44)[0]
        q += 48 + nnet * 4 + 20
        nm = names[on_i]
        cls_nm = (
            imps[-cls_i - 1][2]
            if cls_i < 0
            else (exp_entries[cls_i - 1][2] if 0 < cls_i <= len(exp_entries) else "Class")
        )
        if nm == "GearGameContent" and out_i == 0 and cls_nm == "Package":
            ggc_eid = i + 1
        exp_entries.append((est, on_i, nm, out_i))

    assert ggc_eid is not None, "Package GearGameContent not found in MPCH_LocustSavMarauderMP_SF.xxx!"

    reparented = 0
    for idx, (est, on_i, nm, out_i) in enumerate(exp_entries, 1):
        if nm in REPARENT_TO_CONTENT:
            struct.pack_into(">i", data, est + 8, ggc_eid)
            reparented += 1
            print(f"  [OK] {os.path.basename(dst_path)} Exp {idx:3d} {nm:40s}: Outer {out_i} -> {ggc_eid} (GearGameContent)")
    assert reparented == len(REPARENT_TO_CONTENT), f"Expected {len(REPARENT_TO_CONTENT)} reparents, got {reparented}"

    # Rename package stem in-place (exact byte lengths!) so DLC containers never shadow us
    for old_s, new_s in (
        (b"MPCH_LocustSavMarauderMP_SF\x00", b"MPCH_SavMarauderH25Mod_0_SF\x00"),
        (b"MPCH_LocustSavMarauderMP\x00",    b"MPCH_SavMarauderH25Mod_0\x00"),
    ):
        assert len(old_s) == len(new_s)
        cnt = data.count(old_s)
        assert cnt == 1, f"Expected 1 occurrence of {old_s!r}, found {cnt}"
        off_s = data.index(old_s)
        data[off_s : off_s + len(new_s)] = new_s
        print(f"  [OK] {os.path.basename(dst_path)} NameTable {old_s[:-1].decode()} -> {new_s[:-1].decode()} (@0x{off_s:X})")

    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    with open(dst_path, "wb") as f:
        f.write(data)


if __name__ == "__main__":
    assert len(sys.argv) == 2, "Usage: patch_mpch_savage.py <dst/MPCH_SavMarauderH25Mod_0_SF.xxx>"
    patch_sav_marauder(sys.argv[1])
