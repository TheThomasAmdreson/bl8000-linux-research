#!/usr/bin/env python3
"""Decode clock records from the hash-bound stock BL8000 Image."""
import hashlib
import json
import struct
from pathlib import Path

root = Path(__file__).resolve().parents[2]
image = root / "analysis/vendor-artifacts/bl8000/vendor-4.19.Image"
data = image.read_bytes()
digest = hashlib.sha256(data).hexdigest()
if digest != "d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35":
    raise SystemExit("unsupported Image hash; offsets only apply to saved BL8000 kernel")
base = 0xffffff8008080000
def u32(o):
    return struct.unpack_from("<I", data, o)[0]
def ptr(o):
    return struct.unpack_from("<Q", data, o)[0] - base
def string(o):
    if not 0 <= o < len(data):
        raise ValueError(f"string pointer outside Image: {o:#x}")
    return data[o:data.index(b"\0", o)].decode()
gates = []
for i in range(63):
    o = 0x19d7ff0 + i * 64
    gates.append(dict(offset=hex(o), id=u32(o), name=string(ptr(o+8)),
        parent=string(ptr(o+16)), registers=struct.unpack_from("<III",data,ptr(o+24)),
        bit=u32(o+32), ops=hex(ptr(o+40)), flags=hex(u32(o+48))))
factors = []
for i in range(118):
    o = 0x19d8ff0 + i * 32
    factors.append(dict(offset=hex(o), id=u32(o), name=string(ptr(o+8)),
        parent=string(ptr(o+16)), mult=u32(o+24), div=u32(o+28)))
muxes=[]
for i in range(63):
    o=0x19d9eb0+i*64
    n=data[o+56]
    muxes.append(dict(offset=hex(o),id=u32(o),name=string(ptr(o+8)),
        parents=[string(ptr(ptr(o+16)+j*8)) for j in range(n)],
        flags=hex(u32(o+24)),registers=struct.unpack_from("<IIII",data,o+28),
        shift=data[o+44],width=data[o+45],gate=data[o+46],
        update=struct.unpack_from("<b",data,o+47)[0],ops=hex(ptr(o+48))))
plls=[]
for variant, table in [('lp5',0x19d7080),('other',0x19d7838)]:
    for i in range(13):
        o=table+i*152
        plls.append(dict(variant=variant,offset=hex(o),id=u32(o),name=string(ptr(o+8)),
            reg=u32(o+16), power_reg=u32(o+20), enable_reg=u32(o+24),
            enable_mask=u32(o+28), iso_mask=u32(o+32), power_mask=u32(o+36),
            postdiv_reg=u32(o+40), tuner_reg=u32(o+44), tuner_enable_reg=u32(o+48),
            tuner_enable_bit=u32(o+52), postdiv_shift=u32(o+56), flags=u32(o+60),
            reset_reg=u32(o+72), reset_mask=u32(o+76),
            fmin=struct.unpack_from("<Q",data,o+80)[0],
            fmax=struct.unpack_from("<Q",data,o+88)[0],
            pcw_bits=u32(o+96), pcw_integer_bits=u32(o+100),
            pcw_reg=u32(o+104), pcw_shift=u32(o+108), pcw_change_reg=u32(o+112),
            raw_hex=data[o:o+152].hex()))
operations = {}
slots = {0: "prepare", 8: "unprepare", 16: "is_prepared", 24: "unprepare_unused",
         32: "enable", 40: "disable", 48: "is_enabled", 56: "disable_unused",
         64: "recalc_rate", 72: "round_rate", 88: "set_parent", 96: "get_parent",
         104: "set_rate"}
for table in (0x19d6380, 0x19d6c90, 0x19d62b0):
    entries = {}
    for slot, name in slots.items():
        raw = struct.unpack_from("<Q", data, table+slot)[0]
        if not raw:
            continue
        off = raw-base
        insn = u32(off)
        if insn & 0xfc000000 != 0x14000000:
            raise ValueError(f"expected AArch64 B at CFI stub {off:#x}")
        imm = insn & 0x3ffffff
        if imm & 0x2000000:
            imm -= 0x4000000
        entries[name] = dict(stub=hex(off), target=hex(off+imm*4))
    operations[hex(table)] = entries
consumer_errors = {}
for off in (0x178a02e, 0x1717f56, 0x19094ee, 0x18e366a, 0x16d9160):
    consumer_errors[hex(off)] = string(off)
result=dict(sha256=digest,image_base=hex(base),gate_register_order=['status','clear','set'],
    mux_register_order=['mux','set','clear','update'],gates=gates,factors=factors,muxes=muxes,plls=plls,operations=operations,consumer_errors=consumer_errors)
out=root/'analysis/vendor-artifacts/bl8000/clock-evidence/tables.json'
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(result,indent=2)+'\n')
for g in gates:
    if g['id'] in (36,45,51): print(g)
for m in muxes:
    if m['name'] in ('usb_sel','ssusb_xhci_sel','axi_sel'): print(m)
for f in factors:
    if f['name'] in ('fusb_ck','fssusb_xhci_ck','axi_ck') or f['name'].startswith('univpll_d5'): print(f)
