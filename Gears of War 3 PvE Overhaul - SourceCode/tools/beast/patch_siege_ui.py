"""
Beast Mode Elite (V1) - GEARGAMESIEGE_SF.xxx UI & Portrait Patcher
===================================================================
1. Patches embedded UI_SiegeCharSelect.gfx (Export 19946 @ 0x3EBF110):
   - Un-hides Column 0 tiles UnitItem6, UnitItem11, UnitItem16 (CXFORM alpha 0 -> 256)
   - Aligns Column 0 tx (120 -> 180) and UnitItem16 ty (4290 -> 4305) in-place
2. Injects 11 classic Gears 1-3 era 64x64 PF_DXT5 Xbox 360 XG-tiled Texture2D portraits
   into GEARGAMESIEGE_SF.xxx with ZERO shift of existing exports (0x1CE46B..0x4954FF0 untouched).
3. Wires Default__UIScene_SiegeCharSelectContent.CharacterPortraits[0..199] so all 20 V1
   Beast units (plus PalaceGuard[47] & GeneralRaam[185]) display crisp, real portraits.
4. Self-validates the patched .xxx from disk and renders a 4x5 Beast menu contact sheet PNG.
"""
import hashlib
import os
import struct
import subprocess
import zlib

SIEGE_IN = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\build\uncompressed\GEARGAMESIEGE_SF.xxx"
STARTUP_IN = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\build\uncompressed\Startup.xxx"
FLAMER_CUSTOM_IMG = r"C:\Users\USER\.gemini\antigravity\brain\13564d8e-3aea-477c-94c5-a71742993d60\.user_uploaded\media_1797661318008_906bed0f.png"
THERON_CUSTOM_IMG = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\assets\theron_guard_portrait.png"
UPK_IN = r"E:\Gears Of War 3 -ArtOmega\OmegaManagerBeta\GearGame\Content\GFx\UI_CharacterPortraits.upk"
SIEGE_OUT = r"C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\mod_src\BeastModeElite\GearGame\CookedXbox360\GEARGAMESIEGE_SF.xxx"
PREVIEW_PNG = r"C:\Users\USER\.gemini\antigravity\brain\13564d8e-3aea-477c-94c5-a71742993d60\scratch\beast_menu_20_portraits_verified.png"

GFX_OFFSET = 0x3EBF110
GFX_LENGTH = 125646
PORTRAITS_ARRAY_DATA_OFFSET = 0x1E0288  # CharacterPortraits[0..199] (200 BE signed int32s)
BOOMER_EXP_IDX = 20296                  # 1-based export index of T_siege_boomer

# Exact V1 Beast roster order (4 rows x 5 cols = 20 slots) from beast_elite.ini
V1_ROSTER_20 = [
    # Tier 1 (Row 0)
    (116, "Wild Ticker"),
    (0,   "Drone"),
    (78,  "Lambent Polyp"),
    (82,  "Lambent Former"),
    (199, "Bloodmount"),
    # Tier 2 (Row 1)
    (46,  "Flame Grenadier"),
    (12,  "Serapede"),
    (115, "Lambent Drone"),
    (6,   "Theron Guard"),
    (35,  "Kantus"),
    # Tier 3 (Row 2)
    (47,  "Palace Guard"),
    (2,   "Boomer"),
    (45,  "Grinder"),
    (44,  "Mauler"),
    (98,  "Corpser"),
    # Tier 4 (Row 3)
    (84,  "Savage Boomer"),
    (85,  "Armored Kantus"),
    (3,   "Berserker"),
    (180, "General RAAM"),
    (77,  "Lambent Zerker"),
]

# 11 new Texture2D exports to inject -> list of (new_name, source_spec, [EAITypes indices])
NEW_PORTRAITS = [
    ("T_siege_drone",            ("upk", "T_siege_drone"),            [0]),
    ("T_siege_TheronElite",      ("theron_custom", None),             [6]),
    ("T_siege_grinder",          ("upk", "T_siege_grinder"),          [45]),
    ("T_siege_flamegrenadier",   ("flamer_composite", None),          [46]),
    ("T_siege_TheronPalace",     ("upk", "T_siege_TheronPalace"),     [47]),
    ("T_siege_Cyclops",          ("upk", "T_siege_Cyclops"),          [63]),
    ("T_siege_BerserkerLambent", ("upk", "T_siege_BerserkerLambent"), [77]),
    ("T_siege_Poly",             ("upk", "T_siege_Poly"),             [78]),
    ("T_siege_HumanLambent",     ("upk", "T_siege_HumanLambent"),     [82]),
    ("T_siege_LambentDrone",     ("upk", "T_siege_LambentDrone"),     [115]),
    ("T_siege_RaamShadow",       ("upk", "T_siege_RaamShadow"),       [180, 185]),
]


# ---------------------------------------------------------------------------
# LZO1X & Xbox 360 XG Tiling & DXT5 Helpers
# ---------------------------------------------------------------------------
def lzo1x_decompress(src, out_len):
    out = bytearray()
    ip = 0
    gt_first = False
    if src[ip] > 17:
        t = src[ip] - 17; ip += 1
        if t < 4:
            gt_first = True
        else:
            out.extend(src[ip:ip+t]); ip += t
            t = src[ip]; ip += 1
            if t < 16:
                m_pos = len(out) - (1 + 0x0800) - (t >> 2) - (src[ip] << 2); ip += 1
                for _ in range(3):
                    out.append(out[m_pos]); m_pos += 1
                lit = src[ip-2] & 3
                if lit != 0:
                    out.extend(src[ip:ip+lit]); ip += lit
                    t = src[ip]; ip += 1
                else:
                    t = -1
    else:
        t = -1

    def copy_match(m_pos, length):
        for _ in range(length):
            out.append(out[m_pos]); m_pos += 1

    if gt_first:
        out.extend(src[ip:ip+t]); ip += t
        t = src[ip]; ip += 1

    while True:
        if t == -1:
            t = src[ip]; ip += 1
            if t < 16:
                if t == 0:
                    while src[ip] == 0:
                        t += 255; ip += 1
                    t += 15 + src[ip]; ip += 1
                cnt = t + 3
                out.extend(src[ip:ip+cnt]); ip += cnt
                t = src[ip]; ip += 1
                if t < 16:
                    m_pos = len(out) - (1 + 0x0800) - (t >> 2) - (src[ip] << 2); ip += 1
                    copy_match(m_pos, 3)
                    lit = src[ip-2] & 3
                    if lit == 0:
                        t = -1; continue
                    out.extend(src[ip:ip+lit]); ip += lit
                    t = src[ip]; ip += 1
        while True:
            if t >= 64:
                m_pos = len(out) - 1 - ((t >> 2) & 7) - (src[ip] << 3); ip += 1
                m_len = (t >> 5) - 1 + 2
            elif t >= 32:
                t &= 31
                if t == 0:
                    while src[ip] == 0:
                        t += 255; ip += 1
                    t += 31 + src[ip]; ip += 1
                m_pos = len(out) - 1 - ((src[ip] | (src[ip+1] << 8)) >> 2); ip += 2
                m_len = t + 2
            elif t >= 16:
                m_pos = len(out) - ((t & 8) << 11)
                t &= 7
                if t == 0:
                    while src[ip] == 0:
                        t += 255; ip += 1
                    t += 7 + src[ip]; ip += 1
                m_pos -= (src[ip] | (src[ip+1] << 8)) >> 2; ip += 2
                if m_pos == len(out):
                    assert len(out) == out_len, f"LZO len {len(out)} != {out_len}"
                    return bytes(out)
                m_pos -= 0x4000
                m_len = t + 2
            else:
                m_pos = len(out) - 1 - (t >> 2) - (src[ip] << 2); ip += 1
                m_len = 2
            copy_match(m_pos, m_len)
            lit = src[ip-2] & 3
            if lit == 0:
                t = -1
                break
            out.extend(src[ip:ip+lit]); ip += lit
            t = src[ip]; ip += 1


def read_ue3_bulk_lzo(data):
    tag, blk_sz, tot_c, tot_u = struct.unpack_from("<4I", data, 0)
    assert tag == 0x9E2A83C1
    n_chunks = (tot_u + blk_sz - 1) // blk_sz
    p = 16
    chunks = []
    for _ in range(n_chunks):
        cc, cu = struct.unpack_from("<2I", data, p); p += 8
        chunks.append((cc, cu))
    out = bytearray()
    for cc, cu in chunks:
        out.extend(lzo1x_decompress(data[p:p+cc], cu))
        p += cc
    return bytes(out)


def xg_address_2d_tiled_offset(x, y, width, texel_pitch):
    aligned_width = (width + 31) & ~31
    log_bpp = (texel_pitch >> 2) + ((texel_pitch >> 1) >> (texel_pitch >> 2))
    macro = ((x >> 5) + (y >> 5) * (aligned_width >> 5)) << (log_bpp + 7)
    micro = (((x & 7) + ((y & 6) << 2)) << log_bpp)
    offset = macro + ((micro & ~15) << 1) + (micro & 15) + ((y & 8) << (3 + log_bpp)) + ((y & 1) << 4)
    return (((offset & ~511) << 3) + ((offset & 448) << 2) + (offset & 63) +
            ((y & 16) << 7) + (((((y & 8) >> 2) + (x >> 3)) & 3) << 6)) >> log_bpp


def pc_dxt5_to_x360_64x64(pc_dxt5):
    assert len(pc_dxt5) == 4096
    out = bytearray(0x4000)
    for y in range(16):
        for x in range(16):
            blk = pc_dxt5[(y * 16 + x) * 16 : (y * 16 + x + 1) * 16]
            swapped = bytearray(16)
            for i in range(0, 16, 2):
                swapped[i] = blk[i + 1]
                swapped[i + 1] = blk[i]
            dst_off = xg_address_2d_tiled_offset(x, y, 16, 16) * 16
            out[dst_off:dst_off+16] = swapped
    return bytes(out)


def x360_to_pc_dxt5(x360_buf, w, h):
    bw = (w + 3) // 4
    bh = (h + 3) // 4
    out = bytearray(bw * bh * 16)
    for y in range(bh):
        for x in range(bw):
            src_off = xg_address_2d_tiled_offset(x, y, bw, 16) * 16
            blk = x360_buf[src_off:src_off+16]
            unswapped = bytearray(16)
            for i in range(0, 16, 2):
                unswapped[i] = blk[i + 1]
                unswapped[i + 1] = blk[i]
            dst_off = (y * bw + x) * 16
            out[dst_off:dst_off+16] = unswapped
    return bytes(out)


def decode_dxt5(dxt5, w, h):
    bw = (w + 3) // 4
    bh = (h + 3) // 4
    stride = bw * 4
    buf = bytearray(stride * bh * 4 * 4)
    for by in range(bh):
        for bx in range(bw):
            off = (by * bw + bx) * 16
            a0, a1 = dxt5[off], dxt5[off + 1]
            abits = int.from_bytes(dxt5[off+2:off+8], "little")
            alphas = [a0, a1]
            if a0 > a1:
                for k in range(1, 7):
                    alphas.append(((7 - k) * a0 + k * a1) // 7)
            else:
                for k in range(1, 5):
                    alphas.append(((5 - k) * a0 + k * a1) // 5)
                alphas.extend([0, 255])
            c0, c1 = struct.unpack_from("<HH", dxt5, off + 8)
            cbits = struct.unpack_from("<I", dxt5, off + 12)[0]
            def rgb565(c):
                return (((c >> 11) & 31) * 255 // 31, ((c >> 5) & 63) * 255 // 63, (c & 31) * 255 // 31)
            r0, g0, b0 = rgb565(c0)
            r1, g1, b1 = rgb565(c1)
            cols = [
                (r0, g0, b0),
                (r1, g1, b1),
                ((2 * r0 + r1) // 3, (2 * g0 + g1) // 3, (2 * b0 + b1) // 3),
                ((r0 + 2 * r1) // 3, (g0 + 2 * g1) // 3, (b0 + 2 * b1) // 3),
            ]
            for py in range(4):
                for px_i in range(4):
                    idx = py * 4 + px_i
                    a = alphas[(abits >> (3 * idx)) & 7]
                    r, g, b = cols[(cbits >> (2 * idx)) & 3]
                    p_off = ((by * 4 + py) * stride + (bx * 4 + px_i)) * 4
                    buf[p_off:p_off+4] = bytes((r, g, b, a))
    out = bytearray(w * h * 4)
    for y in range(h):
        out[y*w*4:(y+1)*w*4] = buf[y*stride*4 : y*stride*4 + w*4]
    return bytes(out)


def encode_dxt5_64x64(rgba):
    """High-quality pure-Python 64x64 RGBA -> linear PC DXT5 encoder (4096 bytes)."""
    out = bytearray(4096)

    def to565(r, g, b):
        return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)

    def from565(c):
        return (((c >> 11) & 31) * 255 // 31, ((c >> 5) & 63) * 255 // 63, (c & 31) * 255 // 31)

    for by in range(16):
        for bx in range(16):
            pix = []
            for py in range(4):
                for px in range(4):
                    o = ((by * 4 + py) * 64 + (bx * 4 + px)) * 4
                    pix.append((rgba[o], rgba[o+1], rgba[o+2], rgba[o+3]))

            # Alpha block (8-level interpolation since opaque portraits have a=255 or smooth border)
            as_ = [p[3] for p in pix]
            amax, amin = max(as_), min(as_)
            if amax == amin:
                a0, a1 = amax, amin
                abits = 0
            else:
                a0, a1 = amax, amin
                pal_a = [a0, a1] + [((7 - k) * a0 + k * a1) // 7 for k in range(1, 7)]
                abits = 0
                for idx, av in enumerate(as_):
                    best_i = min(range(8), key=lambda k: abs(pal_a[k] - av))
                    abits |= (best_i << (3 * idx))

            # Color block: pick min/max luminance endpoints with slight inset for clean gradients
            # Find farthest pair in RGB space among the 16 pixels for crisp detail!
            best_d = -1
            p_max = pix[0][:3]
            p_min = pix[0][:3]
            for i in range(16):
                r1, g1, b1 = pix[i][:3]
                for j in range(i + 1, 16):
                    r2, g2, b2 = pix[j][:3]
                    d = (r1 - r2) ** 2 + (g1 - g2) ** 2 + (b1 - b2) ** 2
                    if d > best_d:
                        best_d = d
                        p_max = (r1, g1, b1)
                        p_min = (r2, g2, b2)

            c0 = to565(*p_max)
            c1 = to565(*p_min)
            if c0 < c1:
                c0, c1 = c1, c0
            if c0 == c1:
                cbits = 0
            else:
                r0, g0, b0 = from565(c0)
                r1, g1, b1 = from565(c1)
                cols = [
                    (r0, g0, b0),
                    (r1, g1, b1),
                    ((2 * r0 + r1) // 3, (2 * g0 + g1) // 3, (2 * b0 + b1) // 3),
                    ((r0 + 2 * r1) // 3, (g0 + 2 * g1) // 3, (b0 + 2 * b1) // 3),
                ]
                cbits = 0
                for idx, (pr, pg, pb, _) in enumerate(pix):
                    best_i = min(
                        range(4),
                        key=lambda k: (cols[k][0] - pr) ** 2 + (cols[k][1] - pg) ** 2 + (cols[k][2] - pb) ** 2,
                    )
                    cbits |= (best_i << (2 * idx))

            boff = (by * 16 + bx) * 16
            out[boff] = a0
            out[boff + 1] = a1
            out[boff+2:boff+8] = abits.to_bytes(6, "little")
            struct.pack_into("<HHI", out, boff + 8, c0, c1, cbits)
    return bytes(out)


def write_png(path, w, h, rgba):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw.extend(rgba[y*w*4:(y+1)*w*4])
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw))) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


# ---------------------------------------------------------------------------
# UE3 Parsing Helpers
# ---------------------------------------------------------------------------
def read_fstr(data, pos, endian="<"):
    n = struct.unpack_from(endian + "i", data, pos)[0]; pos += 4
    if n < 0:
        s = data[pos:pos+(-n)*2].decode("utf-16-le" if endian == "<" else "utf-16-be", "replace").rstrip("\x00")
        pos += (-n) * 2
    elif n > 0:
        s = data[pos:pos+n].decode("latin1").rstrip("\x00")
        pos += n
    else:
        s = ""
    return s, pos


def parse_props(buf, start, names, endian="<"):
    p = start
    props = {}
    while True:
        ni, nn = struct.unpack_from(endian + "II", buf, p); p += 8
        nm = names[ni]
        if nm == "None":
            break
        ti, tn = struct.unpack_from(endian + "II", buf, p); p += 8
        tp = names[ti]
        sz, aidx = struct.unpack_from(endian + "II", buf, p); p += 8
        if tp == "ByteProperty":
            ei, en = struct.unpack_from(endian + "II", buf, p); p += 8
            if names[ei] == "None":
                val = buf[p]; p += 1
            else:
                vi, vn = struct.unpack_from(endian + "II", buf, p); p += 8
                val = names[vi]
        elif tp == "BoolProperty":
            val = buf[p] != 0; p += 1
        elif tp == "IntProperty":
            val = struct.unpack_from(endian + "i", buf, p)[0]; p += 4
        elif tp == "NameProperty":
            vi, vn = struct.unpack_from(endian + "II", buf, p); p += 8
            val = names[vi]
        elif tp == "StructProperty":
            si, sn = struct.unpack_from(endian + "II", buf, p); p += 8
            val = buf[p:p+sz]; p += sz
        else:
            val = buf[p:p+sz]; p += sz
        props[nm] = val
    return props, p


def load_upk_dxt5_dict(upk_path, wanted_names):
    with open(upk_path, "rb") as f:
        upk = f.read()
    pos = 12
    _, pos = read_fstr(upk, pos, "<")
    pos += 4
    nc, no, ec, eo, ic, io, _ = struct.unpack_from("<7I", upk, pos)
    names = []
    p = no
    for _ in range(nc):
        s, p = read_fstr(upk, p, "<"); p += 8
        names.append(s)
    imports = []
    p = io
    for _ in range(ic):
        _, cls_i, _, obj_i = struct.unpack_from("<QQiQ", upk, p); p += 28
        imports.append(names[obj_i & 0xFFFFFFFF])
    out = {}
    p = eo
    for _ in range(ec):
        cls_i, _, _ = struct.unpack_from("<iii", upk, p); p += 12
        ni, _ = struct.unpack_from("<II", upk, p); p += 8
        p += 12
        ssz, soff = struct.unpack_from("<II", upk, p); p += 8
        p += 4
        nnet = struct.unpack_from("<I", upk, p)[0]; p += 4 + nnet * 4 + 20
        nm = names[ni]
        cn = imports[-cls_i - 1] if cls_i < 0 else ""
        if cn == "Texture2D" and nm in wanted_names:
            buf = upk[soff:soff+ssz]
            _, end_p = parse_props(buf, 4, names, "<")
            sa_flags, _, sa_sz, _ = struct.unpack_from("<4i", buf, end_p); q = end_p + 16
            if not (sa_flags & 0x20) and sa_sz > 0:
                q += sa_sz
            q += 4  # num_mips
            mf, mc, ms, _ = struct.unpack_from("<4i", buf, q); q += 16
            raw = buf[q:q+ms]
            out[nm] = read_ue3_bulk_lzo(raw) if (mf & 0x10) else raw
    return out


def build_flamer_portrait_dxt5(flamer_img_path, frame_ref_dxt5, crop_frac=0.56, cx0_frac=0.24, cy0_frac=0.0):
    """Build 64x64 Beast portrait from custom artwork, tightly framed on head & shoulders
    with the exact T_siege_* 3px outer bezel."""
    assert os.path.exists(flamer_img_path), f"Missing custom portrait source image: {flamer_img_path}"
    # Probe source dimensions and decode to raw 8-bit RGBA via ffmpeg (handles JPEG/PNG/WebP cleanly)
    probe = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height", "-of", "csv=s=x:p=0",
            flamer_img_path,
        ],
        text=True,
    ).strip()
    sw, sh = (int(v) for v in probe.split("x"))
    src_rgba = subprocess.check_output(
        [
            "ffmpeg", "-v", "error", "-i", flamer_img_path,
            "-f", "rawvideo", "-pix_fmt", "rgba", "-",
        ]
    )
    assert len(src_rgba) == sw * sh * 4

    # Tight square head-and-shoulders crop
    crop_sz = int(round(sw * crop_frac))
    cx0 = max(0, int(round(sw * cx0_frac)))
    cy0 = max(0, int(round(sh * cy0_frac)))
    if cx0 + crop_sz > sw:
        cx0 = sw - crop_sz
    if cy0 + crop_sz > sh:
        crop_sz = sh - cy0

    ref_rgba = decode_dxt5(frame_ref_dxt5, 64, 64)
    canvas = bytearray(64 * 64 * 4)

    # Box-averaged downsample into inner 60x60 (x=2..61, y=2..61) + subtle dark crimson Beast backdrop
    for dy in range(64):
        for dx in range(64):
            o = (dy * 64 + dx) * 4
            # Compute source footprint in crop box (mapped across inner 58x58, padding clamped)
            u0 = cx0 + max(0.0, (dx - 2) / 60.0) * crop_sz
            u1 = cx0 + min(1.0, (dx - 1) / 60.0) * crop_sz
            v0 = cy0 + max(0.0, (dy - 2) / 60.0) * crop_sz
            v1 = cy0 + min(1.0, (dy - 1) / 60.0) * crop_sz
            ix0, ix1 = max(0, int(u0)), min(sw - 1, int(u1))
            iy0, iy1 = max(0, int(v0)), min(sh - 1, int(v1))
            sr = sg = sb = cnt = 0
            for sy in range(iy0, iy1 + 1):
                for sx in range(ix0, ix1 + 1):
                    so = (sy * sw + sx) * 4
                    sr += src_rgba[so]
                    sg += src_rgba[so + 1]
                    sb += src_rgba[so + 2]
                    cnt += 1
            if cnt > 0:
                r = sr // cnt
                g = sg // cnt
                b = sb // cnt
            else:
                r = g = b = 0

            # Blend pure-black background subtly into warm dark crimson-ember Beast backdrop
            lum = (r * 30 + g * 59 + b * 11) // 100
            if lum < 24:
                bg_w = (24 - lum) / 24.0
                t = max(0.0, min(1.0, (dy - 3) / 57.0))
                cx = abs(dx - 31.5) / 31.5
                glow = max(0.0, 1.0 - cx * 0.55)
                br = int(22 + 78 * t * glow)
                bg = int(14 + 22 * t * glow)
                bb = int(14 + 12 * t * glow)
                r = int(r * (1.0 - bg_w) + br * bg_w)
                g = int(g * (1.0 - bg_w) + bg * bg_w)
                b = int(b * (1.0 - bg_w) + bb * bg_w)

            canvas[o:o+4] = bytes((min(255, r), min(255, g), min(255, b), 255))

    # Apply the exact outer 3px frame & alpha channel from official T_siege_drone so bezel matches 100%!
    for y in range(64):
        for x in range(64):
            o = (y * 64 + x) * 4
            if x < 3 or x >= 61 or y < 3 or y >= 61:
                canvas[o:o+4] = ref_rgba[o:o+4]
            else:
                canvas[o+3] = ref_rgba[o+3]

    return encode_dxt5_64x64(bytes(canvas))


# ---------------------------------------------------------------------------
# Step 1: Patch UI_SiegeCharSelect.gfx (in-place, exact length preserved)
# ---------------------------------------------------------------------------
def write_bits(buf, byte_pos, bit_off, val, n):
    if val < 0:
        val = (1 << n) + val
    for i in range(n - 1, -1, -1):
        bit = (val >> i) & 1
        bp = byte_pos + (bit_off >> 3)
        sh = 7 - (bit_off & 7)
        if bit:
            buf[bp] |= (1 << sh)
        else:
            buf[bp] &= ~(1 << sh)
        bit_off += 1
    return bit_off


def read_bits(buf, byte_pos, bit_off, n):
    v = 0
    for _ in range(n):
        b = (buf[byte_pos + (bit_off >> 3)] >> (7 - (bit_off & 7))) & 1
        v = (v << 1) | b
        bit_off += 1
    return v, bit_off


def read_sbits(buf, byte_pos, bit_off, n):
    v, bit_off = read_bits(buf, byte_pos, bit_off, n)
    if n > 0 and (v & (1 << (n - 1))):
        v -= (1 << n)
    return v, bit_off


def patch_gfx_left_column(siege_buf):
    gfx = bytearray(siege_buf[GFX_OFFSET : GFX_OFFSET + GFX_LENGTH])
    assert gfx[:4] == b"GFX\n", "Invalid GFX header"
    assert struct.unpack_from("<I", gfx, 4)[0] == GFX_LENGTH

    # Verify ClipActions of UnitItem6/11/16 match UnitItem1 identically (visible/disabled flags etc.)
    def get_clip_actions(name_bytes):
        idx = gfx.index(name_bytes)
        return gfx[idx + len(name_bytes) : idx + len(name_bytes) + 485]

    ca1 = get_clip_actions(b"UnitItem1\x00")
    for nb in (b"UnitItem6\x00", b"UnitItem11\x00", b"UnitItem16\x00"):
        assert get_clip_actions(nb) == ca1, f"ClipActions mismatch for {nb}"
    print("[GFX] Verified UnitItem6/11/16 ClipActions match UnitItem1 byte-for-byte.")

    # Parse Sprite 88 PlaceObject2 tags and patch UnitItem6, UnitItem11, UnitItem16 in-place
    nbits = gfx[8] >> 3
    p = 8 + ((5 + 4 * nbits + 7) // 8) + 4

    def parse_tags(buf, start, end):
        pos = start; tags = []
        while pos < end:
            hdr = struct.unpack_from("<H", buf, pos)[0]; pos += 2
            code = hdr >> 6; length = hdr & 0x3F
            if length == 0x3F:
                length = struct.unpack_from("<I", buf, pos)[0]; pos += 4
            tags.append((code, pos, length))
            pos += length
            if code == 0:
                break
        return tags

    patched = {}
    targets = {
        "UnitItem6":  (180, 1537),
        "UnitItem11": (180, 2914),
        "UnitItem16": (180, 4305),
    }
    lock_shifted = 0
    tint_scaled = 0
    prog_scaled = 0

    for code, tpos, tlen in parse_tags(gfx, p, len(gfx)):
        if code == 39:
            sid, _ = struct.unpack_from("<HH", gfx, tpos)
            if sid == 88:
                fnum = 0
                for sc, sp, sl in parse_tags(gfx, tpos + 4, tpos + tlen):
                    if sc == 1:
                        fnum += 1
                    elif sc == 26:
                        flags = gfx[sp]
                        depth = struct.unpack_from("<H", gfx, sp + 1)[0]
                        q = sp + 3
                        if flags & 0x02:
                            q += 2
                        mat_pos = q
                        if flags & 0x04:
                            bo = 0
                            hs, bo = read_bits(gfx, q, bo, 1)
                            assert hs == 0
                            hr, bo = read_bits(gfx, q, bo, 1)
                            assert hr == 0
                            m_nb, bo = read_bits(gfx, q, bo, 5)
                            tx_bo = bo
                            tx, bo = read_sbits(gfx, q, bo, m_nb)
                            ty_bo = bo
                            ty, bo = read_sbits(gfx, q, bo, m_nb)
                            q += (bo + 7) // 8
                        cx_pos = q
                        if flags & 0x08:
                            bo = 0
                            ha, bo = read_bits(gfx, q, bo, 1)
                            hm, bo = read_bits(gfx, q, bo, 1)
                            c_nb, bo = read_bits(gfx, q, bo, 4)
                            if hm:
                                bo += 4 * c_nb
                            if ha:
                                bo += 4 * c_nb
                            cx_len = (bo + 7) // 8
                            q += cx_len
                        if flags & 0x10:
                            q += 2
                        name = None
                        if flags & 0x20:
                            endz = gfx.index(0, q)
                            name = gfx[q:endz].decode("latin1")
                        if name in targets:
                            new_tx, new_ty = targets[name]
                            # Patch Matrix tx, ty in-place (exact same bit-width m_nb!)
                            assert -(1 << (m_nb - 1)) <= new_tx < (1 << (m_nb - 1))
                            assert -(1 << (m_nb - 1)) <= new_ty < (1 << (m_nb - 1))
                            write_bits(gfx, mat_pos, tx_bo, new_tx, m_nb)
                            write_bits(gfx, mat_pos, ty_bo, new_ty, m_nb)
                            # Patch CXFORM alpha_mul: 0 -> 256 (exact bytes 690040100000 -> 690040100400)
                            assert bytes(gfx[cx_pos:cx_pos+6]) == bytes.fromhex("690040100000")
                            gfx[cx_pos:cx_pos+6] = bytes.fromhex("690040100400")
                            patched[name] = (tx, ty, new_tx, new_ty)
                        elif depth in (321, 329, 337) and (flags & 0x04):
                            # Align LockCoverT2/T3/T4 padlock box left edge to UnitItem1 (tx=180)!
                            # Original world left edge of Shape 80 (-500) at cid=81 (-640) + LockCover (1830) = 690.
                            # Shift left by 510 twips (1830 -> 1320 on f=0, 1800 -> 1290 on f=10/20/30) -> world left = 180!
                            new_tx = tx - 510
                            assert -(1 << (m_nb - 1)) <= new_tx < (1 << (m_nb - 1))
                            write_bits(gfx, mat_pos, tx_bo, new_tx, m_nb)
                            lock_shifted += 1
            elif sid == 87:
                # Stretch locked-row dark tint (f=0, d=1, cid=79) right edge back to Column 5 right edge (7359)
                fnum = 0
                for sc, sp, sl in parse_tags(gfx, tpos + 4, tpos + tlen):
                    if sc == 1:
                        fnum += 1
                    elif sc == 26 and fnum == 0:
                        flags = gfx[sp]
                        depth = struct.unpack_from("<H", gfx, sp + 1)[0]
                        if depth == 1 and (flags & 0x04):
                            q = sp + 3 + (2 if (flags & 0x02) else 0)
                            bo = 0
                            hs, bo = read_bits(gfx, q, bo, 1)
                            assert hs == 1
                            s_nb, bo = read_bits(gfx, q, bo, 5)
                            sx_bo = bo
                            sx, bo = read_sbits(gfx, q, bo, s_nb)
                            new_sx = 71580  # 1320 + 5529 * (71580/65536) = 7359 (exact Col 5 right edge!)
                            assert -(1 << (s_nb - 1)) <= new_sx < (1 << (s_nb - 1))
                            write_bits(gfx, q, sx_bo, new_sx, s_nb)
                            tint_scaled += 1
            elif sid == 85:
                # Stretch UnlockProgress bar (f=0, d=2, cid=27) right edge cleanly to Column 5 right edge
                for sc, sp, sl in parse_tags(gfx, tpos + 4, tpos + tlen):
                    if sc == 26:
                        flags = gfx[sp]
                        depth = struct.unpack_from("<H", gfx, sp + 1)[0]
                        if depth == 2 and (flags & 0x04):
                            q = sp + 3 + (2 if (flags & 0x02) else 0)
                            bo = 0
                            hs, bo = read_bits(gfx, q, bo, 1)
                            assert hs == 1
                            s_nb, bo = read_bits(gfx, q, bo, 5)
                            sx_bo = bo
                            sx, bo = read_sbits(gfx, q, bo, s_nb)
                            new_sx = 73700
                            assert -(1 << (s_nb - 1)) <= new_sx < (1 << (s_nb - 1))
                            write_bits(gfx, q, sx_bo, new_sx, s_nb)
                            prog_scaled += 1

    assert len(patched) == 3, f"Expected 3 patched tiles, got {patched}"
    assert lock_shifted == 6, f"Expected 6 LockCover keyframes shifted, got {lock_shifted}"
    assert tint_scaled == 1, f"Expected 1 dark-tint scale patched, got {tint_scaled}"
    assert prog_scaled == 1, f"Expected 1 UnlockProgress scale patched, got {prog_scaled}"

    # Patch SiegeCharListItem.draw() blank-tile check in-place (59 bytes -> 59 bytes, 0 shift, exact jump targets!):
    # 1. @p+0..12 : data.Name == ""  -> data.Name == undefined (keeps `Not` at exact p+12 for short-circuit `data == undefined || ...`!)
    # 2. @p+18..58: Replaces `if (this.bIsBlank) return; this.bIsBlank=true; this.__set__disabled(true);` (41 B) with:
    #               `this.data.unselectable = true; this.bIsBlank = true; this.disabled = true;` (16 + 11 + 14 = 41 B exact!)
    #    - Sets `data.unselectable = true` ONLY on blank AIType_MAX slots so TileList completely skips them (ZERO `undefined / $0` focus!)
    #    - Never triggers on locked Tier 2/3/4 real units (their Name != undefined), so Tiers unlock immediately mid-wave without dying!
    old_blank = bytes.fromhex(
        "96 02 00 08 12 4e 96 02 00 08 13 49 12 "
        "9d 02 00 43 00 "
        "96 04 00 04 01 08 10 4e 12 12 9d 02 00 2a 00 "
        "96 06 00 04 01 08 10 05 01 4f "
        "96 0b 00 05 01 07 01 00 00 00 04 01 08 14 52 17"
    )
    new_blank = bytes.fromhex(
        "96 03 00 09 12 00 4e 96 01 00 03 49 12 "
        "9d 02 00 43 00 "
        "96 04 00 04 01 08 11 4e 96 04 00 08 2f 05 01 4f "
        "96 07 00 04 01 09 10 00 05 01 4f "
        "96 05 00 04 01 09 18 00 96 02 00 05 01 4f"
    )
    assert len(old_blank) == len(new_blank) == 59
    bpos = gfx.find(old_blank)
    assert bpos != -1 and gfx.find(old_blank, bpos + 1) == -1, f"Expected 1 blank-check hit in UI_SiegeCharSelect.gfx, got {bpos}"
    gfx[bpos : bpos + len(new_blank)] = new_blank
    print(f"[GFX] Patched SiegeCharListItem.draw() blank check @0x{GFX_OFFSET + bpos:x}: data.Name==undefined -> unselectable=true, bIsBlank=true, disabled=true, gotoAndStop('blank')!")

    print("[GFX] Patched left-column tiles in-place (alpha 0->256, aligned tx/ty) + aligned LockCoverT2/T3/T4 to x=180:")
    for k, v in sorted(patched.items()):
        print(f"      {k:10s}: pos ({v[0]}, {v[1]}) -> ({v[2]}, {v[3]}), alpha 0% -> 100%")
    siege_buf[GFX_OFFSET : GFX_OFFSET + GFX_LENGTH] = gfx


# ---------------------------------------------------------------------------
# Step 2 & 3: Inject 11 Portraits & Wire CharacterPortraits[0..199]
# ---------------------------------------------------------------------------
def main():
    print("Loading clean uncompressed GEARGAMESIEGE_SF.xxx...")
    with open(SIEGE_IN, "rb") as f:
        siege = bytearray(f.read())
    orig_len = len(siege)
    print(f"  Original size: {orig_len:,} bytes (0x{orig_len:x})")

    # 1. Patch GFX in-place
    patch_gfx_left_column(siege)

    # 2. Load PC UPK portraits & verify bit-exact Xbox 360 swizzle against T_siege_boomer
    upk_wanted = {"T_siege_boomer"} | {spec[1] for _, spec, _ in NEW_PORTRAITS if spec[0] == "upk"}
    upk_dxt5 = load_upk_dxt5_dict(UPK_IN, upk_wanted)

    # Verify against T_siege_boomer inside GEARGAMESIEGE_SF.xxx
    # Parse existing header & tables first
    ths = struct.unpack_from(">I", siege, 8)[0]
    pos = 12
    folder, pos = read_fstr(siege, pos, ">")
    pflags_off = pos; pos += 4
    hdr_counts_off = pos
    nc, no, ec, eo, ic, io, dep_off = struct.unpack_from(">7I", siege, pos); pos += 28
    ie_guids_off = struct.unpack_from(">I", siege, pos)[0]
    assert ths == 0x1CE46B and no == 0xA49 and dep_off == 0x1BA66B and ie_guids_off == 0x1CE46B

    # Read existing NameTable
    names = []
    name_flags_list = []
    q = no
    for _ in range(nc):
        s, q = read_fstr(siege, q, ">")
        nf = struct.unpack_from(">Q", siege, q)[0]; q += 8
        names.append(s)
        name_flags_list.append(nf)
    assert q == io, f"NameTable end 0x{q:x} != ImportOffset 0x{io:x}"
    name_table_raw = bytes(siege[no:io])
    import_table_raw = bytes(siege[io:eo])
    export_table_raw = bytes(siege[eo:dep_off])

    boomer_name_flags = name_flags_list[names.index("T_siege_boomer")]
    print(f"  T_siege_boomer NameFlags = 0x{boomer_name_flags:016x}")

    # Find Export 20296 (T_siege_boomer) raw table entry & serialized body
    q = eo
    boomer_entry_raw = None
    boomer_soff = boomer_ssz = None
    for i in range(ec):
        estart = q
        q += 12 + 8 + 4 + 8
        ssz, soff = struct.unpack_from(">II", siege, q); q += 8
        q += 4
        nnet = struct.unpack_from(">I", siege, q)[0]; q += 4 + nnet * 4 + 20
        if i + 1 == BOOMER_EXP_IDX:
            boomer_entry_raw = bytes(siege[estart:q])
            boomer_soff, boomer_ssz = soff, ssz
            break
    assert boomer_entry_raw is not None and len(boomer_entry_raw) == 68 and boomer_ssz == 16737
    boomer_body_tpl = bytes(siege[boomer_soff : boomer_soff + boomer_ssz])

    # Verify bit-exact Xbox 360 DXT5 swizzler on T_siege_boomer
    boomer_x360_orig = boomer_body_tpl[0x145 : 0x145 + 0x4000]
    boomer_x360_test = pc_dxt5_to_x360_64x64(upk_dxt5["T_siege_boomer"])
    assert boomer_x360_test == boomer_x360_orig, "Xbox 360 DXT5 swizzler mismatch!"
    print("[DXT5] Verified PC->X360 64x64 XG-tiling is 100% bit-exact (16,384/16,384 bytes)!")

    # Build the 11 new Xbox 360 tiled portrait payloads
    flamer_dxt5 = build_flamer_portrait_dxt5(FLAMER_CUSTOM_IMG, upk_dxt5["T_siege_drone"], 0.56, 0.24, 0.0)
    theron_dxt5 = build_flamer_portrait_dxt5(THERON_CUSTOM_IMG, upk_dxt5["T_siege_drone"], 0.49, 0.215, 0.0)
    new_names_blob = bytearray()
    new_exports_blob = bytearray()
    new_bodies_blob = bytearray()
    new_export_indices_0based = []
    ai_type_to_exp1 = {}

    cur_name_idx = nc
    cur_exp_idx_1 = ec + 1
    cur_body_off = orig_len

    for new_name, (src_kind, src_key), ai_indices in NEW_PORTRAITS:
        if new_name in names:
            name_idx = names.index(new_name)
        else:
            name_idx = cur_name_idx
            cur_name_idx += 1
            raw_s = new_name.encode("latin1") + b"\x00"
            new_names_blob.extend(struct.pack(">i", len(raw_s)))
            new_names_blob.extend(raw_s)
            new_names_blob.extend(struct.pack(">Q", boomer_name_flags))

        if src_kind == "upk":
            pc_dxt5 = upk_dxt5[src_key]
        elif src_kind == "flamer_composite":
            pc_dxt5 = flamer_dxt5
        elif src_kind == "theron_custom":
            pc_dxt5 = theron_dxt5
        else:
            raise ValueError(src_kind)
        x360_mip = pc_dxt5_to_x360_64x64(pc_dxt5)

        # Clone T_siege_boomer export table entry (68 bytes)
        ent = bytearray(boomer_entry_raw)
        struct.pack_into(">II", ent, 12, name_idx, 0)         # ObjectName
        struct.pack_into(">II", ent, 32, 16737, cur_body_off) # SerialSize, SerialOffset
        new_exports_blob.extend(ent)

        # Clone T_siege_boomer serialized Texture2D body (16,737 bytes)
        body = bytearray(boomer_body_tpl)
        # Update SourceArt.OffsetInFile (+0x121 + 12 = +0x12d) -> cur_body_off + 0x131
        struct.pack_into(">i", body, 0x12D, cur_body_off + 0x131)
        # Update Mip0.OffsetInFile (+0x135 + 12 = +0x141) -> cur_body_off + 0x145
        struct.pack_into(">i", body, 0x141, cur_body_off + 0x145)
        # Inject Xbox 360 XG-tiled 64x64 DXT5 payload
        body[0x145 : 0x145 + 0x4000] = x360_mip
        # Deterministic unique 16-byte TextureFileCacheGuid at +0x414D (right after Width=64, Height=64)
        guid = hashlib.md5(f"BeastModeElite:{new_name}".encode()).digest()
        body[0x414D : 0x415D] = guid
        new_bodies_blob.extend(body)

        new_export_indices_0based.append(cur_exp_idx_1 - 1)
        for ai in ai_indices:
            ai_type_to_exp1[ai] = cur_exp_idx_1
        print(f"  + Exp {cur_exp_idx_1} ({new_name:24s}) @ 0x{cur_body_off:x} -> EAITypes {ai_indices}")
        cur_exp_idx_1 += 1
        cur_body_off += 16737

    # Also add 'EST_Velocity' so LamBerserker_AnimTree.GearAnim_MovementNode_0 (Exp 2545)
    # switches from EST_AccelAndMaxSpeed -> EST_Velocity (fixes frozen-idle walk skating!).
    if "EST_Velocity" in names:
        est_vel_ni = names.index("EST_Velocity")
    else:
        est_vel_ni = cur_name_idx
        cur_name_idx += 1
        raw_ev = b"EST_Velocity\x00"
        new_names_blob.extend(struct.pack(">i", len(raw_ev)))
        new_names_blob.extend(raw_ev)
        new_names_blob.extend(struct.pack(">Q", boomer_name_flags))

    new_nc = cur_name_idx
    new_ec = cur_exp_idx_1 - 1

    # 3. Rebuild Summary (with updated TextureAllocations Type[1]) + Name/Import/Export tables inside [0..0x1CE46B]
    # Parse TextureAllocations at 0x7d..0xa49 and append new 0-based export indices to Type[1] (64x64 PF_DXT5)
    summary_prefix = bytearray(siege[0:0x7D])
    ta_out = bytearray()
    p = 0x7D
    ntypes = struct.unpack_from(">I", siege, p)[0]; p += 4
    ta_out.extend(struct.pack(">I", ntypes))
    found_t1 = False
    for ti in range(ntypes):
        sx, sy, nmips, fmt, tflags, cnt = struct.unpack_from(">6I", siege, p); p += 24
        idxs = list(struct.unpack_from(f">{cnt}I", siege, p)); p += cnt * 4
        if sx == 64 and sy == 64 and nmips == 1 and fmt == 7 and tflags == 0:
            idxs.extend(new_export_indices_0based)
            found_t1 = True
        ta_out.extend(struct.pack(">6I", sx, sy, nmips, fmt, tflags, len(idxs)))
        ta_out.extend(struct.pack(f">{len(idxs)}I", *idxs))
    assert found_t1 and p == no

    new_no = len(summary_prefix) + len(ta_out)
    new_name_table = name_table_raw + bytes(new_names_blob)
    new_io = new_no + len(new_name_table)
    new_eo = new_io + len(import_table_raw)
    new_export_table = export_table_raw + bytes(new_exports_blob)
    tables_end = new_eo + len(new_export_table)

    assert tables_end <= ths, f"Tables overflow TotalHeaderSize! 0x{tables_end:x} > 0x{ths:x}"
    print(f"[HDR] Rebuilt header tables cleanly inside TotalHeaderSize (0x{ths:x}):")
    print(f"      NameTable   : cnt={new_nc} @ 0x{new_no:x}")
    print(f"      ImportTable : cnt={ic} @ 0x{new_io:x}")
    print(f"      ExportTable : cnt={new_ec} @ 0x{new_eo:x} (ends 0x{tables_end:x}, {ths - tables_end:,} bytes slack left!)")
    print(f"      DependsOff  : 0 (stripped empty DependsMap; existing exports 0x{ths:x}..0x{orig_len:x} UNSHIFTED!)")

    # Update Summary fields in summary_prefix
    # hdr_counts_off: nc, no, ec, eo, ic, io, dep_off
    struct.pack_into(">7I", summary_prefix, hdr_counts_off, new_nc, new_no, new_ec, new_eo, ic, new_io, 0)
    # Generations[0] at 0x59: ExportCount, NameCount
    assert struct.unpack_from(">2I", summary_prefix, 0x59) == (ec, nc)
    struct.pack_into(">2I", summary_prefix, 0x59, new_ec, new_nc)

    # Assemble new header block [0..0x1CE46B]
    new_hdr = bytearray(ths)
    cur = 0
    for chunk in (summary_prefix, ta_out, new_name_table, import_table_raw, new_export_table):
        new_hdr[cur : cur + len(chunk)] = chunk
        cur += len(chunk)
    assert cur == tables_end
    siege[0:ths] = new_hdr

    # 4. Wire Default__UIScene_SiegeCharSelectContent.CharacterPortraits[0..199] @ 0x1E0288
    arr_count = struct.unpack_from(">I", siege, PORTRAITS_ARRAY_DATA_OFFSET - 4)[0]
    assert arr_count == 200, f"Unexpected CharacterPortraits count {arr_count}"
    for ai_idx, exp1 in sorted(ai_type_to_exp1.items()):
        old_val = struct.unpack_from(">i", siege, PORTRAITS_ARRAY_DATA_OFFSET + ai_idx * 4)[0]
        assert old_val == 0, f"EAITypes[{ai_idx}] already non-zero ({old_val})!"
        struct.pack_into(">i", siege, PORTRAITS_ARRAY_DATA_OFFSET + ai_idx * 4, exp1)
    print(f"[PORTRAITS] Wired {len(ai_type_to_exp1)} EAITypes slots in CharacterPortraits[0..199].")

    # 4b. Patch Exp 2545 (LamBerserker_AnimTree.GearAnim_MovementNode_0) in-place:
    #     SpeedType = ESpeedType.EST_Velocity (was EST_AccelAndMaxSpeed), bScaleAnimationsPlayRateBySpeed = True
    q_m = new_eo
    m2545_soff = m2545_ssz = None
    for i in range(ec):
        q_m += 12 + 8 + 4 + 8
        ssz, soff = struct.unpack_from(">II", siege, q_m); q_m += 8
        q_m += 4
        nnet = struct.unpack_from(">I", siege, q_m)[0]; q_m += 4 + nnet * 4 + 20
        if i + 1 == 2545:
            m2545_soff, m2545_ssz = soff, ssz
            break
    assert m2545_soff is not None and m2545_ssz == 1784
    old_st_ni = struct.unpack_from(">I", siege, m2545_soff + 36)[0]
    assert names[old_st_ni] == "EST_AccelAndMaxSpeed", f"Unexpected Exp 2545 SpeedType: {names[old_st_ni]}"
    struct.pack_into(">II", siege, m2545_soff + 36, est_vel_ni, 0)
    siege[m2545_soff + 68] = 1  # bScaleAnimationsPlayRateBySpeed = True
    print(f"[ZERKER-WALK] Patched Exp 2545 GearAnim_MovementNode_0 @ 0x{m2545_soff:x}: SpeedType=EST_Velocity, ScaleRate=True.")

    # 5. Append the 11 new Texture2D export bodies at EOF
    siege.extend(new_bodies_blob)

    # 5b. Patch Exp 169 (Default__GearPawn_NPCCOGBase) to set GoreSettings = Exp 2902 (StrandedLeader_GoreSettings).
    #     Without GoreSettings, GearPawn.ServerDoCQCMove forces Variant 1 (Arm-Rip) & Variant 2 (Unique Weapon Executions)
    #     back to Variant 0 (Punchface) on all Stranded NPCs!
    q_s = new_eo
    e169_sz_pos = e169_soff = e169_ssz = None
    for i in range(ec):
        entry_start = q_s
        q_s += 12
        ni_chk, _ = struct.unpack_from(">II", siege, q_s); q_s += 8 + 12
        sz_pos = q_s
        ssz, soff = struct.unpack_from(">II", siege, q_s); q_s += 8 + 4
        nnet = struct.unpack_from(">I", siege, q_s)[0]; q_s += 4 + nnet * 4 + 20
        if i + 1 == 169:
            assert names[ni_chk] == "Default__GearPawn_NPCCOGBase", f"Unexpected Exp 169: {names[ni_chk]}"
            e169_sz_pos, e169_soff, e169_ssz = sz_pos, soff, ssz
            break
    assert e169_soff is not None
    gore_ni = names.index("GoreSettings")
    objprop_ni = names.index("ObjectProperty")
    none_ni = names.index("None")
    body_169 = bytes(siege[e169_soff : e169_soff + e169_ssz])
    assert struct.unpack_from(">II", body_169, len(body_169) - 8) == (none_ni, 0), "Exp 169 does not end with None!"
    gore_prop = struct.pack(">IIIIIIi", gore_ni, 0, objprop_ni, 0, 4, 0, 2902)
    new_body_169 = body_169[:-8] + gore_prop + body_169[-8:]
    new_169_off = len(siege)
    siege.extend(new_body_169)
    struct.pack_into(">II", siege, e169_sz_pos, len(new_body_169), new_169_off)
    print(f"[STRANDED-GORE] Patched Exp 169 Default__GearPawn_NPCCOGBase @ 0x{new_169_off:x}: GoreSettings=2902 (StrandedLeader_GoreSettings).")

    print(f"[OUT] Writing {len(siege):,} bytes -> {SIEGE_OUT}")
    os.makedirs(os.path.dirname(SIEGE_OUT), exist_ok=True)
    with open(SIEGE_OUT, "wb") as f:
        f.write(siege)

    # 6. Full independent self-validation from disk + render 4x5 Beast menu contact sheet!
    validate_and_render(SIEGE_OUT, PREVIEW_PNG)

    # 7. Inject wave-scaling Locust ally bots onto GearGameSiege (Exp 55)
    import sys
    tools_dir = os.path.dirname(os.path.abspath(__file__))
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    import patch_beast_bots
    patch_beast_bots.apply_beast_bots(SIEGE_OUT)
    patch_beast_bots.self_validate(SIEGE_OUT)


def validate_and_render(pkg_path, out_png):
    print("\n=== INDEPENDENT BINARY SELF-VALIDATION ===")
    with open(pkg_path, "rb") as f:
        d = f.read()

    tag, lic, ver = struct.unpack_from(">IHH", d, 0)
    assert tag == 0x9E2A83C1 and ver == 828
    ths = struct.unpack_from(">I", d, 8)[0]
    pos = 12
    _, pos = read_fstr(d, pos, ">")
    pflags = struct.unpack_from(">I", d, pos)[0]; pos += 4
    assert (pflags & 0x02000000) == 0, "PKG_StoreCompressed must be cleared!"
    nc, no, ec, eo, ic, io, dep_off = struct.unpack_from(">7I", d, pos)
    assert ths == 0x1CE46B and dep_off == 0

    # Parse names
    names = []
    q = no
    for _ in range(nc):
        s, q = read_fstr(d, q, ">"); q += 8
        names.append(s)
    assert q == io

    # Parse exports
    exports = {}
    q = eo
    for i in range(ec):
        cls_i, sup_i, outer_i = struct.unpack_from(">iii", d, q); q += 12
        ni, nn = struct.unpack_from(">II", d, q); q += 8
        q += 12
        ssz, soff = struct.unpack_from(">II", d, q); q += 8
        q += 4
        nnet = struct.unpack_from(">I", d, q)[0]; q += 4 + nnet * 4 + 20
        exports[i + 1] = (names[ni], soff, ssz, outer_i)
    assert q <= ths
    print(f"  [OK] Parsed {nc} names, {ic} imports, {ec} exports cleanly inside TotalHeaderSize.")

    # Verify GFX left column + SiegeCharListItem unselectable blank check
    gfx = d[GFX_OFFSET : GFX_OFFSET + GFX_LENGTH]
    for nm in (b"UnitItem6\x00", b"UnitItem11\x00", b"UnitItem16\x00"):
        idx = gfx.index(nm)
        assert gfx[idx - 6 : idx] == bytes.fromhex("690040100400"), f"CXFORM not patched for {nm}"
    expected_blank = bytes.fromhex(
        "96 03 00 09 12 00 4e 96 01 00 03 49 12 "
        "9d 02 00 43 00 "
        "96 04 00 04 01 08 11 4e 96 04 00 08 2f 05 01 4f "
        "96 07 00 04 01 09 10 00 05 01 4f "
        "96 05 00 04 01 09 18 00 96 02 00 05 01 4f"
    )
    assert expected_blank in gfx, "SiegeCharListItem data.Name==undefined + unselectable blank patch missing!"
    print("  [OK] GFX UnitItem6, UnitItem11, UnitItem16 CXFORM alpha = 256 (100%) + Standard Beast blank-slot (unselectable) & Tier-unlock patch verified.")

    # Verify all 20 V1 Beast roster portraits + render 4x5 menu grid PNG!
    cell = 96
    pad = 8
    sw = 5 * (cell + pad) + pad
    sh = 4 * (cell + pad) + pad
    canvas = bytearray(sw * sh * 4)
    for i in range(0, len(canvas), 4):
        canvas[i:i+4] = b"\x18\x14\x14\xff"

    for slot, (ai_idx, label) in enumerate(V1_ROSTER_20):
        exp1 = struct.unpack_from(">i", d, PORTRAITS_ARRAY_DATA_OFFSET + ai_idx * 4)[0]
        assert exp1 > 0 and exp1 in exports, f"Slot {slot} ({label}, EAIType={ai_idx}) has invalid export {exp1}!"
        tex_name, soff, ssz, outer_i = exports[exp1]
        assert ssz == 16737 and soff + ssz <= len(d)
        body = d[soff : soff + ssz]
        sa_off = struct.unpack_from(">i", body, 0x12D)[0]
        m0_off = struct.unpack_from(">i", body, 0x141)[0]
        assert sa_off == soff + 0x131 and m0_off == soff + 0x145, f"BulkData offset mismatch on {tex_name}"
        x360_mip = body[0x145 : 0x145 + 0x4000]
        rgba = decode_dxt5(x360_to_pc_dxt5(x360_mip, 64, 64), 64, 64)
        print(f"  [OK] Slot {slot:2d} ({label:16s}, AI={ai_idx:3d}) -> Exp {exp1:5d} {tex_name}")

        r, c = divmod(slot, 5)
        ox = pad + c * (cell + pad)
        oy = pad + r * (cell + pad)
        for dy in range(cell):
            sy = dy * 64 // cell
            for dx in range(cell):
                sx = dx * 64 // cell
                so = (sy * 64 + sx) * 4
                do = ((oy + dy) * sw + (ox + dx)) * 4
                canvas[do:do+4] = rgba[so:so+4]

    # Also verify PalaceGuard[47] and GeneralRaam[185]
    for extra_ai in (47, 185):
        exp1 = struct.unpack_from(">i", d, PORTRAITS_ARRAY_DATA_OFFSET + extra_ai * 4)[0]
        assert exp1 in exports
        print(f"  [OK] Extra  (AI={extra_ai:3d})             -> Exp {exp1:5d} {exports[exp1][0]}")

    write_png(out_png, sw, sh, canvas)
    print(f"\n[DONE] Saved 4x5 verified Beast menu preview -> {out_png}")


if __name__ == "__main__":
    main()
