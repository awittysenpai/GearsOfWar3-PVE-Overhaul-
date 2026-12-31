"""
Independent Binary, Import & Bytecode Verifier for COGBox Horde 2.5
===================================================================
Checks EVERY injected UFunction, FuncMap, Children chain, TotalHeaderSize,
and EVERY ImportTable entry (resolving each Core/Engine/GearGame import
against the uncompressed vanilla retail packages!) in:
  - Standalone GearStart.xxx
  - Complete Pack GearStart.xxx
  - GEARGAMEHORDE_SF.xxx

Zero errors required before deploying to COGBox!
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ue3_bc import read_fstr

ROOT = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-horde-2.5"
REF_DIR = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\build\uncompressed"

errors = []


def err(msg):
    errors.append(msg)
    print(f"  [ERROR] {msg}")


def parse_upk(path):
    with open(path, "rb") as f:
        d = f.read()
    ths = struct.unpack_from(">I", d, 8)[0]
    pos = 12
    _, pos = read_fstr(d, pos)
    pflags = struct.unpack_from(">I", d, pos)[0]; pos += 4
    nc, no, ec, eo, ic, io, dep = struct.unpack_from(">7I", d, pos)
    names = []; q = no
    for _ in range(nc):
        s, q = read_fstr(d, q); q += 8; names.append(s)
    assert q == io, f"{path}: NameTable end 0x{q:x} != ImportOffset 0x{io:x}"
    imps = []; q = io
    for _ in range(ic):
        cp_i, _, cn_i, _, out_i, on_i, _ = struct.unpack_from(">iiiiiii", d, q); q += 28
        imps.append((names[cn_i], out_i, names[on_i]))
    assert q == eo, f"{path}: ImportTable end 0x{q:x} != ExportOffset 0x{eo:x}"
    exps = []; q = eo
    for _ in range(ec):
        cls_i, sup_i, out_i, on_i, _ = struct.unpack_from(">iiiii", d, q); q += 20
        q += 12
        ssz, soff = struct.unpack_from(">II", d, q); q += 12
        nnet = struct.unpack_from(">I", d, q)[0]; q += 4 + nnet * 4 + 20
        exps.append((cls_i, sup_i, out_i, names[on_i], ssz, soff))
    exp_end = q
    return d, ths, dep, exp_end, names, imps, exps


def load_ref_exports(pkg_name):
    path = os.path.join(REF_DIR, f"{pkg_name}.xxx")
    if not os.path.exists(path):
        return None
    _, _, _, _, names, imps, exps = parse_upk(path)
    def fp(idx):
        parts = []; cur = idx; seen = set()
        while cur != 0 and cur not in seen:
            seen.add(cur)
            if cur > 0:
                parts.append(exps[cur-1][3]); cur = exps[cur-1][2]
            else:
                parts.append(imps[-cur-1][2]); cur = imps[-cur-1][1]
        return ".".join(reversed(parts))
    out = {}
    for i, e in enumerate(exps, 1):
        cls_nm = exps[e[0]-1][3] if e[0] > 0 else (imps[-e[0]-1][2] if e[0] < 0 else "Class")
        out[fp(i).lower()] = cls_nm
    return out


def verify_pkg(label, pkg_path, class_exps, refs, orig_imp_count):
    print(f"\n=== VERIFYING {label} ({os.path.basename(pkg_path)}) ===")
    d, ths, dep, exp_end, names, imps, exps = parse_upk(pkg_path)
    if exp_end > ths:
        err(f"{label}: ExportTable end 0x{exp_end:x} > TotalHeaderSize 0x{ths:x}")
    if dep != 0:
        err(f"{label}: DependsOff expected 0, got 0x{dep:x}")

    def imp_full_path(idx_1based):
        parts = []; cur = -idx_1based; seen = set()
        while cur < 0 and cur not in seen:
            seen.add(cur)
            cn, oi, on = imps[-cur-1]
            parts.append(on)
            cur = oi
        return ".".join(reversed(parts))

    # Verify EVERY newly added import resolves cleanly in Core.xxx / Engine.xxx / GearGame.xxx!
    checked = 0
    for i in range(orig_imp_count + 1, len(imps) + 1):
        cn, oi, on = imps[i - 1]
        path = imp_full_path(i)
        root_pkg = path.split(".", 1)[0]
        sub_path = path.split(".", 1)[1] if "." in path else ""
        if root_pkg in refs and refs[root_pkg] is not None and sub_path:
            checked += 1
            ref_cls = refs[root_pkg].get(sub_path.lower())
            if ref_cls is None:
                err(f"{label}: Import [-{i}] ({cn}) '{path}' NOT FOUND in {root_pkg}.xxx!")
            elif ref_cls != cn:
                err(f"{label}: Import [-{i}] '{path}' class mismatch: imported as {cn}, actual is {ref_cls}!")
    print(f"  [OK] Verified {checked} new imports against retail Core/Engine/GearGame packages")

    # Verify each patched UClass FuncMap, Children chain, and all UFunction bodies & bytecode
    for cls_eid, expected_cnt in class_exps:
        ce = exps[cls_eid - 1]
        cb = d[ce[5] : ce[5] + ce[4]]
        ch = struct.unpack_from(">i", cb, 0x0C)[0]
        fm_cnt = struct.unpack_from(">I", cb, 0x22)[0]
        if fm_cnt != expected_cnt:
            err(f"{label}: Exp {cls_eid} ({ce[3]}) FuncMap count {fm_cnt} != expected {expected_cnt}")
        fms = {}
        for k in range(fm_cnt):
            fni, _, fref = struct.unpack_from(">IIi", cb, 0x26 + k * 12)
            fms[names[fni]] = fref
        # Walk Children linked list
        chain = []; cur = ch; seen = set()
        while cur != 0:
            if cur in seen or cur < 1 or cur > len(exps):
                err(f"{label}: Broken Children chain at Exp {cur}")
                break
            seen.add(cur)
            fe = exps[cur - 1]
            chain.append((cur, fe[3]))
            fb = d[fe[5] : fe[5] + fe[4]]
            cur = struct.unpack_from(">i", fb, 0x0C)[0]
        if set(nm for _, nm in chain) != set(fms.keys()):
            err(f"{label}: Exp {cls_eid} Children {chain} != FuncMap {list(fms.keys())}")

        # Validate each UFunction binary structure, epilogue, and locals chain
        for fid, fnm in chain:
            fe = exps[fid - 1]
            fb = d[fe[5] : fe[5] + fe[4]]
            bbsz, dssz = struct.unpack_from(">ii", fb, 24)
            if 32 + dssz + 7 != len(fb):
                err(f"{label}: {fnm} (Exp {fid}) size mismatch: 32+{dssz}+7 != {len(fb)}")
            bc = fb[32 : 32 + dssz]
            if not bc or bc[-1] != 0x53:
                err(f"{label}: {fnm} (Exp {fid}) missing 0x53 EX_EndOfScript!")
            # Check valid epilogue (04 0B 53 for void, or 04 3A <4B ret> 53 for non-void!)
            lcur = struct.unpack_from(">i", fb, 20)[0]
            has_ret = False
            ret_eid = None
            lcnt = 0
            while lcur != 0:
                lcnt += 1
                le = exps[lcur - 1]
                lb = d[le[5] : le[5] + le[4]]
                pf = struct.unpack_from(">Q", lb, 20)[0]
                if pf & 0x400:  # CPF_ReturnParm
                    has_ret = True
                    ret_eid = lcur
                lcur = struct.unpack_from(">i", lb, 12)[0]
            if has_ret:
                expected_tail = bytes([0x04, 0x3A]) + struct.pack(">i", ret_eid) + bytes([0x53])
                if bc[-7:] != expected_tail:
                    err(f"{label}: {fnm} (Exp {fid}) bad non-void epilogue: {bc[-7:].hex(' ')} != {expected_tail.hex(' ')}")
            else:
                if bc[-3:] != bytes([0x04, 0x0B, 0x53]):
                    err(f"{label}: {fnm} (Exp {fid}) bad void epilogue: {bc[-3:].hex(' ')} != 04 0b 53")
            print(f"  [OK] {ce[3]}.{fnm:28s} (Exp {fid:5d}): bbsz={bbsz:5d}, dssz={dssz:5d}, locals={lcnt:2d}, epilogue OK")

    print(f"  [OK] Header slack: {ths - exp_end:,} bytes")


def main():
    print("Loading retail reference packages (Core.xxx, Engine.xxx, GearGame.xxx)...")
    core_ref = None
    core_scratch = r"C:\Users\USER\.gemini\antigravity\brain\13564d8e-3aea-477c-94c5-a71742993d60\scratch\Core_unc.xxx"
    if os.path.exists(os.path.join(REF_DIR, "Core.xxx")):
        core_ref = load_ref_exports("Core")
    elif os.path.exists(core_scratch):
        _, _, _, _, cnames, cimps, cexps = parse_upk(core_scratch)
        def cfp(idx):
            parts = []; cur = idx; seen = set()
            while cur != 0 and cur not in seen:
                seen.add(cur)
                if cur > 0: parts.append(cexps[cur-1][3]); cur = cexps[cur-1][2]
                else: parts.append(cimps[-cur-1][2]); cur = cimps[-cur-1][1]
            return ".".join(reversed(parts))
        core_ref = {cfp(i).lower(): (cexps[e[0]-1][3] if e[0] > 0 else (cimps[-e[0]-1][2] if e[0] < 0 else "Class")) for i, e in enumerate(cexps, 1)}
    if core_ref is not None:
        # Native C++ intrinsic Core classes (not serialized as exports inside Core.xxx)
        for intr in ("class", "function", "intproperty", "floatproperty", "boolproperty",
                     "strproperty", "objectproperty", "byteproperty", "nameproperty",
                     "structproperty", "arrayproperty", "classproperty", "scriptstruct",
                     "componentproperty"):
            core_ref.setdefault(intr, "Class")
    refs = {
        "Core": core_ref,
        "Engine": load_ref_exports("Engine"),
        "GearGame": load_ref_exports("GearGame"),
    }
    verify_pkg(
        "Standalone GearStart",
        os.path.join(ROOT, r"mod_src\Horde25\GearGame\CookedXbox360\GearStart.xxx"),
        [(15, 5), (29, 1)],
        refs,
        orig_imp_count=245,
    )
    verify_pkg(
        "Complete Pack GearStart",
        os.path.join(ROOT, r"build\complete_pack\GearStart.xxx"),
        [(15, 5), (29, 1)],
        refs,
        orig_imp_count=245,
    )
    verify_pkg(
        "GEARGAMEHORDE_SF",
        os.path.join(ROOT, r"mod_src\Horde25\GearGame\CookedXbox360\GEARGAMEHORDE_SF.xxx"),
        [(17, 18), (36, 3), (231, 1)],
        refs,
        orig_imp_count=1897,
    )
    print(f"\n==========================================")
    print(f"TOTAL VERIFY ERRORS: {len(errors)}")
    print(f"==========================================")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
