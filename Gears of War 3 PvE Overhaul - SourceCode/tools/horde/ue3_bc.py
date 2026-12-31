"""
Reusable UE3 (Gears of War 3 Xbox 360, ver=828) Bytecode Builder & UPK Helpers
==============================================================================
Clean standalone toolkit for COGBox Horde 2.5 (zero runtime dependency on Beast 2.0).
"""
import struct


def read_fstr(data, pos):
    n = struct.unpack_from(">i", data, pos)[0]
    pos += 4
    if n < 0:
        s = data[pos : pos + (-n) * 2].decode("utf-16-be", "replace").rstrip("\x00")
        pos += (-n) * 2
    elif n > 0:
        s = data[pos : pos + n].decode("latin1").rstrip("\x00")
        pos += n
    else:
        s = ""
    return s, pos


def build_export_entry_68(cls_i, sup_i, out_i, name_i, name_num, arch_i, flg_hi, flg_lo, ssz, soff, eflg2=1):
    return struct.pack(
        ">iiiiiiIIiiII16sI",
        cls_i, sup_i, out_i,
        name_i, name_num,
        arch_i,
        flg_hi, flg_lo,
        ssz, soff,
        eflg2, 0, b"\x00" * 16, 0,
    )


class UE3BC:
    """Exact Gears 3 Xbox 360 (UE3 ver=828) UnrealScript bytecode builder.
    Tracks disk_off and mem_off simultaneously (each 4B UObject ref is 8B in memory)."""

    def __init__(self, name_idx_fn):
        self.buf = bytearray()
        self.mem = 0
        self.labels = {}
        self.u16_fixups = []
        self.name_idx_fn = name_idx_fn

    def disk_off(self):
        return len(self.buf)

    def raw(self, b):
        self.buf.extend(b)
        self.mem += len(b)
        return self

    def op(self, code):
        return self.raw(bytes([code]))

    def ref(self, obj_idx):
        self.buf.extend(struct.pack(">i", obj_idx))
        self.mem += 8
        return self

    def fname(self, s):
        ni = self.name_idx_fn(s)
        self.buf.extend(struct.pack(">II", ni, 0))
        self.mem += 8
        return self

    def strconst(self, s):
        self.op(0x1F)
        return self.raw(s.encode("latin1") + b"\x00")

    def fltconst(self, v):
        self.op(0x1E)
        return self.raw(struct.pack(">f", v))

    def byteconst(self, v):
        return self.raw(bytes([0x24, v & 0xFF]))

    def intconst(self, v):
        self.op(0x1D)
        return self.raw(struct.pack(">i", v))

    def intconstbyte(self, v):
        return self.raw(bytes([0x2C, v & 0xFF]))

    def local_var(self, exp_id):
        self.op(0x00)
        return self.ref(exp_id)

    def inst_var(self, prop_ref):
        self.op(0x01)
        return self.ref(prop_ref)

    def obj_const(self, obj_ref):
        self.op(0x20)
        return self.ref(obj_ref)

    def name_const(self, s):
        self.op(0x21)
        return self.fname(s)

    def final_call(self, fn_ref):
        self.op(0x1C)
        return self.ref(fn_ref)

    def virt_call(self, s):
        self.op(0x1B)
        return self.fname(s)

    def dyn_cast(self, cls_ref):
        self.op(0x2E)
        return self.ref(cls_ref)

    def meta_cast(self, cls_ref):
        self.op(0x13)
        return self.ref(cls_ref)

    def mark(self, lbl):
        assert lbl not in self.labels, f"Duplicate label {lbl}"
        self.labels[lbl] = self.mem

    def u16_placeholder(self, lbl):
        pos = len(self.buf)
        self.raw(b"\x00\x00")
        self.u16_fixups.append((pos, lbl))

    def jump_if_not(self, lbl):
        self.op(0x07)
        self.u16_placeholder(lbl)

    def jump(self, lbl):
        self.op(0x06)
        self.u16_placeholder(lbl)

    def begin_context(self, emit_obj_fn, rprop_ref):
        """Matches Gears 3 ver=828 EX_Context: 19 <obj> <u16 wSkip> <pProp> <u8 0x00> <expr>."""
        self.op(0x19)
        emit_obj_fn(self)
        wskip_pos = len(self.buf)
        self.raw(b"\x00\x00")
        self.ref(rprop_ref)
        self.op(0x00)
        after_pprop_mem = self.mem
        return (wskip_pos, after_pprop_mem)

    def end_context(self, ctx):
        wskip_pos, after_pprop_mem = ctx
        wskip = self.mem - after_pprop_mem
        assert 0 <= wskip < 0x10000, f"EX_Context wSkip overflow: {wskip}"
        struct.pack_into(">H", self.buf, wskip_pos, wskip)

    def begin_class_context(self, cls_ref, rprop_ref):
        """Matches Gears 3 ver=828 EX_ClassContext: 12 <class_expr> <u16 wSkip> <pProp> <u8 0x00> <expr>."""
        self.op(0x12)
        self.obj_const(cls_ref)
        wskip_pos = len(self.buf)
        self.raw(b"\x00\x00")
        self.ref(rprop_ref)
        self.op(0x00)
        after_pprop_mem = self.mem
        return (wskip_pos, after_pprop_mem)

    def let_bool_local(self, loc_eid, val_true):
        """Matches retail Gears 3 EX_LetBool on local bool: 14 2D 00 <loc> <27|28>."""
        self.op(0x14).op(0x2D).local_var(loc_eid).op(0x27 if val_true else 0x28)
        return self

    def let_bool_inst(self, prop_ref, val_true):
        """Matches retail Gears 3 EX_LetBool on self bool: 14 2D 01 <prop> <27|28>."""
        self.op(0x14).op(0x2D).inst_var(prop_ref).op(0x27 if val_true else 0x28)
        return self

    def let_bool_ctx(self, emit_obj_fn, prop_ref, val_true):
        """Matches retail Gears 3 EX_LetBool via EX_Context: 14 19 <obj> <wSkip=00 0A> <prop> 00 2D 01 <prop> <27|28>."""
        self.op(0x14)
        ctx = self.begin_context(emit_obj_fn, prop_ref)
        self.op(0x2D).inst_var(prop_ref)
        self.end_context(ctx)
        self.op(0x27 if val_true else 0x28)
        return self

    def read_bool_ctx(self, emit_obj_fn, prop_ref):
        """Matches retail Gears 3 BoolProperty read via EX_Context: 19 <obj> <wSkip=00 0A> <prop> 00 2D 01 <prop>."""
        ctx = self.begin_context(emit_obj_fn, prop_ref)
        self.op(0x2D).inst_var(prop_ref)
        self.end_context(ctx)
        return self

    def finalize(self, return_var=None):
        if return_var is None:
            self.raw(bytes([0x04, 0x0B, 0x53]))  # EX_Return; EX_Nothing; EX_EndOfScript
        else:
            self.raw(bytes([0x04, 0x3A]))        # EX_Return; EX_ReturnNothing <ReturnValueRef>
            self.ref(return_var)
            self.op(0x53)                        # EX_EndOfScript
        for pos, lbl in self.u16_fixups:
            assert lbl in self.labels, f"Unresolved label {lbl}"
            target = self.labels[lbl]
            assert 0 <= target < 0x10000, f"Jump target overflow: {target}"
            struct.pack_into(">H", self.buf, pos, target)
        return bytes(self.buf), self.mem, len(self.buf)


def self_test_builder():
    bc = UE3BC(lambda s: {"Test": 1}[s])
    bc.jump_if_not("end")
    bc.op(0x27)
    bc.virt_call("Test").op(0x16)
    bc.mark("end")
    b, m, d = bc.finalize()
    assert b[-1] == 0x53 and d == len(b) and m >= d
