import struct

hz_path = r'C:\Users\USER\.gemini\antigravity\scratch\gears3-elite-beast-port\mod_src\BeastModeElite\GearGame\CookedXbox360\HORDESET_LambentWithZerker_SF.xxx'
with open(hz_path, 'rb') as f:
    data = bytearray(f.read())

off = 0xdcc5a
old_val = struct.unpack_from('>f', data, off)[0]
assert old_val in (200.0, 65.0), f"Unexpected Damage float at 0x{off:x}: {old_val}"
new_val = 65.0
struct.pack_into('>f', data, off, new_val)

with open(hz_path, 'wb') as f:
    f.write(data)

# Verify readback
with open(hz_path, 'rb') as f:
    f.seek(off)
    verify = struct.unpack('>f', f.read(4))[0]
assert verify == new_val
print(f"[OK] Patched Default__GearProj_LambentPolypSpit.Damage @ 0x{off:x}: {old_val} -> {verify}")
