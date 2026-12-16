#!/usr/bin/env python3
"""Compare reconstructed MT6877 clock descriptors with tables extracted from the exact BL8000 Image."""

import hashlib
import json
import re
import struct
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / "analysis/vendor-artifacts/bl8000/vendor-4.19.Image"
TABLES = ROOT / "analysis/vendor-artifacts/bl8000/clock-evidence/tables.json"
SOURCE = ROOT / "sources/linux-4.19.191-stock-reconstruction/drivers/clk/mediatek/clk-mt6877.c"
I2C_SOURCE = ROOT / "sources/linux-4.19.191-stock-reconstruction/drivers/clk/mediatek/clk-mt6877-i2c.c"
MTK_HEADER = ROOT / "sources/linux-4.19.191-stock-reconstruction/drivers/clk/mediatek/clk-mtk.h"
BINDINGS = ROOT / "sources/linux-4.19.191-stock-reconstruction/include/dt-bindings/clock/mt6877-clk.h"
EXPECTED_IMAGE_SHA256 = "d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35"
IMAGE_BASE = 0xFFFFFF8008080000
TOP_COMPOSITES_IMAGE_OFFSET = 0x19DAE70  # KALLSYMS: top_composites at 0xffffff8009a5ae70.
I2C_GATE_TABLES = {
    "impc_clks": (0x195ECA0, 2), "impe_clks": (0x195EC50, 1),
    "impn_clks": (0x195EC00, 1), "imps_clks": (0x195EAF0, 4),
    "impw_clks": (0x195EAA0, 1), "impws_clks": (0x195E9D0, 3),
}


def parse_int(value):
    return int(value, 0)


def parent_arrays(source):
    arrays = {}
    for match in re.finditer(r"static\s+const\s+char\s*\*\s*const\s+(\w+)\[\]\s*=\s*\{(.*?)\};", source, re.S):
        arrays[match.group(1)] = re.findall(r'"([^"]+)"', match.group(2))
    return arrays


def split_c_args(text):
    args, start, depth, quoted, escaped = [], 0, 0, False, False
    for index, char in enumerate(text):
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        elif char == "," and depth == 0:
            args.append(text[start:index].strip())
            start = index + 1
    args.append(text[start:].strip())
    return args


def main():
    image_bytes = IMAGE.read_bytes()
    image_sha = hashlib.sha256(image_bytes).hexdigest()
    if image_sha != EXPECTED_IMAGE_SHA256:
        raise SystemExit(f"factory Image hash mismatch: {image_sha}")

    extracted = json.loads(TABLES.read_text())
    if extracted.get("sha256") != EXPECTED_IMAGE_SHA256:
        raise SystemExit("clock-table extraction does not identify the expected Image")
    expected = {row["name"]: row for row in extracted["gates"] if row["name"].startswith("ifrao_")}
    expected_factors = {row["name"]: row for row in extracted["factors"]}
    expected_muxes = {row["name"]: row for row in extracted["muxes"]}

    source = SOURCE.read_text()
    i2c_source = I2C_SOURCE.read_text()
    mtk_header = MTK_HEADER.read_text()
    bindings = BINDINGS.read_text()
    ids = {
        name: parse_int(value)
        for name, value in re.findall(r"^#define\s+(CLK_IFRAO_[A-Z0-9_]+)\s+(0x[0-9a-fA-F]+|\d+)\b", bindings, re.M)
    }
    ids.update(
        {
            name: parse_int(value)
            for name, value in re.findall(r"^#define\s+(CLK_TOP_[A-Z0-9_]+)\s+(0x[0-9a-fA-F]+|\d+)\b", bindings, re.M)
        }
    )
    ids.update(
        {
            name: parse_int(value)
            for name, value in re.findall(r"^#define\s+(CLK_APMIXED_[A-Z0-9_]+)\s+(0x[0-9a-fA-F]+|\d+)\b", bindings, re.M)
        }
    )
    ids.update(
        {
            name: parse_int(value)
            for name, value in re.findall(r"^#define\s+(CLK_IMP[A-Z]+_[A-Z0-9_]+)\s+(0x[0-9a-fA-F]+|\d+)\b", bindings, re.M)
        }
    )

    regsets = {}
    for match in re.finditer(
        r"static\s+const\s+struct\s+mtk_gate_regs\s+(ifrao([0-4])_cg_regs)\s*=\s*\{(.*?)\};",
        source,
        re.S,
    ):
        fields = dict(re.findall(r"\.(sta_ofs|clr_ofs|set_ofs)\s*=\s*(0x[0-9a-fA-F]+|\d+)", match.group(3)))
        if set(fields) != {"sta_ofs", "clr_ofs", "set_ofs"}:
            raise SystemExit(f"incomplete register tuple for {match.group(1)}")
        regsets[int(match.group(2))] = [parse_int(fields[k]) for k in ("sta_ofs", "clr_ofs", "set_ofs")]

    array_match = re.search(r"static\s+const\s+struct\s+mtk_gate\s+ifrao_clks\[\]\s*=\s*\{(.*?)\};", source, re.S)
    if not array_match:
        raise SystemExit("ifrao_clks[] not found")
    rows = re.findall(
        r'GATE_IFRAO([0-4])\(\s*(CLK_IFRAO_[A-Z0-9_]+)\s*,\s*"([^"]+)"\s*,\s*"([^"]+)"\s*(?:/\*.*?\*/\s*)?,\s*(\d+)\s*\)',
        array_match.group(1),
        re.S,
    )

    mismatches = []

    pll_struct = re.search(r"struct\s+mtk_pll_data\s*\{(.*?)\};", mtk_header, re.S)
    if not pll_struct:
        raise SystemExit("struct mtk_pll_data not found")
    pll_fields = {}
    offset = 0
    struct_align = 1
    for declaration in pll_struct.group(1).splitlines():
        declaration = re.sub(r"/\*.*?\*/", "", declaration).strip()
        if not declaration or ";" not in declaration:
            continue
        field_match = re.search(r"([A-Za-z_]\w*)\s*;\s*$", declaration)
        if not field_match:
            raise SystemExit(f"could not parse PLL structure declaration: {declaration}")
        name = field_match.group(1)
        type_text = declaration[:field_match.start(1)].strip()
        size = 8 if "*" in type_text or "unsigned long" in type_text else 1 if "uint8_t" in type_text else 4
        alignment = size
        offset = (offset + alignment - 1) // alignment * alignment
        pll_fields[name] = offset
        offset += size
        struct_align = max(struct_align, alignment)
    pll_struct_size = (offset + struct_align - 1) // struct_align * struct_align
    expected_pll_offsets = {
        "id": 0, "name": 8, "reg": 16, "pwr_reg": 20, "en_reg": 24,
        "en_mask": 28, "iso_mask": 32, "pwron_mask": 36, "pd_reg": 40,
        "tuner_reg": 44, "tuner_en_reg": 48, "tuner_en_bit": 52,
        "pd_shift": 56, "flags": 60, "ops": 64, "rst_bar_reg": 72,
        "rst_bar_mask": 76, "fmin": 80, "fmax": 88, "pcwbits": 96,
        "pcwibits": 100, "pcw_reg": 104, "pcw_shift": 108,
        "pcw_chg_reg": 112, "div_table": 120, "parent_name": 128,
        "pwr_stat": 136, "pll_en_bit": 144,
    }
    pll_layout_match = pll_fields == expected_pll_offsets and pll_struct_size == 0x98
    if not pll_layout_match:
        mismatches.append({"table": "pll_struct_layout", "expected_size": 0x98, "source_size": pll_struct_size, "expected_offsets": expected_pll_offsets, "source_offsets": pll_fields})

    seen = set()
    for bank_text, id_macro, name, parent, bit_text in rows:
        bank, bit = int(bank_text), int(bit_text)
        seen.add(name)
        row = expected.get(name)
        if row is None:
            mismatches.append({"name": name, "error": "not present in exact Image table"})
            continue
        if id_macro not in ids:
            mismatches.append({"name": name, "error": f"binding {id_macro} missing"})
            continue
        actual = {
            "id": ids[id_macro],
            "name": name,
            "parent": parent,
            "registers": regsets.get(bank),
            "bit": bit,
        }
        wanted = {key: row[key] for key in actual}
        if actual != wanted:
            mismatches.append({"name": name, "expected": wanted, "source": actual})

    for missing in sorted(set(expected) - seen):
        mismatches.append({"name": missing, "error": "missing from ifrao_clks[]"})

    factor_array = re.search(
        r"static\s+const\s+struct\s+mtk_fixed_factor\s+top_divs\[\]\s*=\s*\{(.*?)\};",
        source,
        re.S,
    )
    if not factor_array:
        raise SystemExit("top_divs[] not found")
    factors = re.findall(
        r'FACTOR\(\s*(CLK_TOP_[A-Z0-9_]+)\s*,\s*"([^"]+)"\s*,\s*"([^"]+)"\s*,\s*(\d+)\s*,\s*(\d+)\s*\)',
        factor_array.group(1),
        re.S,
    )
    factor_seen = set()
    for id_macro, name, parent, mult, div in factors:
        factor_seen.add(name)
        row = expected_factors.get(name)
        if row is None:
            mismatches.append({"name": name, "error": "factor not present in exact Image table"})
            continue
        if id_macro not in ids:
            mismatches.append({"name": name, "error": f"binding {id_macro} missing"})
            continue
        actual = {"id": ids[id_macro], "name": name, "parent": parent, "mult": int(mult), "div": int(div)}
        wanted = {key: row[key] for key in actual}
        if actual != wanted:
            mismatches.append({"name": name, "expected": wanted, "source": actual})
    for missing in sorted(set(expected_factors) - factor_seen):
        mismatches.append({"name": missing, "error": "missing from top_divs[]"})

    mux_array = re.search(r"static\s+const\s+struct\s+mtk_mux\s+top_muxes\[\]\s*=\s*\{(.*?)\};", source, re.S)
    if not mux_array:
        raise SystemExit("top_muxes[] not found")
    active_muxes = re.search(r"#if\s+MT_CCF_MUX_DISABLE(.*?)#else(.*?)#endif", mux_array.group(1), re.S)
    if not active_muxes:
        raise SystemExit("could not resolve MT_CCF_MUX_DISABLE branches")
    mux_body = active_muxes.group(2)  # MT_CCF_MUX_DISABLE is source-defined as 0.
    parents_by_symbol = parent_arrays(source)
    define_values = {}
    define_files = [
        SOURCE,
        SOURCE.with_name("clk-mt6877.h"),
        SOURCE.with_name("clk-mtk.h"),
        SOURCE.with_name("clk-mux.h"),
        ROOT / "sources/linux-4.19.191-stock-reconstruction/include/linux/clk-provider.h",
    ]
    for path in define_files:
        for name, expression in re.findall(r"^#define\s+([A-Z0-9_]+)\s+([^\s/]+)", path.read_text(), re.M):
            expression = expression.strip()
            if expression.startswith("(") and expression.endswith(")"):
                expression = expression[1:-1]
            bit = re.fullmatch(r"BIT\((\d+)\)", expression)
            if bit:
                define_values[name] = 1 << int(bit.group(1))
            elif re.fullmatch(r"-?(?:0x[0-9a-fA-F]+|\d+)", expression):
                define_values[name] = parse_int(expression)
    call_re = re.compile(
        r"(MUX_GATE_CLR_SET_UPD_FLAGS|MUX_GATE_CLR_SET_UPD|MUX_CLR_SET_UPD_FLAGS|MUX_CLR_SET_UPD)\s*\((.*?)\)\s*,",
        re.S,
    )
    mux_seen = set()
    for call in call_re.finditer(mux_body):
        macro = call.group(1)
        args = re.sub(r"/\*.*?\*/", "", call.group(2), flags=re.S)
        args = [part.strip() for part in args.split(",")]
        gate_form = macro.startswith("MUX_GATE_")
        flags_form = macro.endswith("_FLAGS")
        wanted_len = 12 if gate_form and flags_form else 11 if gate_form or flags_form else 10
        if len(args) != wanted_len:
            mismatches.append({"table": "top_muxes", "error": f"{macro} parsed {len(args)} args, expected {wanted_len}"})
            continue
        id_macro = args[0]
        name = args[1].strip('"')
        parent_symbol = args[2]
        mux_seen.add(name)
        row = expected_muxes.get(name)
        if row is None:
            mismatches.append({"table": "top_muxes", "name": name, "error": "mux not present in exact Image table"})
            continue
        if id_macro not in ids or parent_symbol not in parents_by_symbol:
            missing = id_macro if id_macro not in ids else parent_symbol
            mismatches.append({"table": "top_muxes", "name": name, "error": f"source symbol missing: {missing}"})
            continue
        try:
            registers = [define_values[args[index]] for index in (3, 4, 5)]
            shift, width = parse_int(args[6]), parse_int(args[7])
            if gate_form:
                gate = parse_int(args[8])
                update_reg, update = define_values[args[9]], define_values[args[10]]
                flags_token = args[11] if flags_form else "CLK_SET_RATE_PARENT"
            else:
                gate = 0
                update_reg, update = define_values[args[8]], define_values[args[9]]
                flags_token = args[10] if flags_form else "CLK_SET_RATE_PARENT"
            flags = define_values[flags_token]
        except (KeyError, ValueError) as exc:
            mismatches.append({"table": "top_muxes", "name": name, "error": f"unresolved source value: {exc}"})
            continue
        actual = {
            "id": ids[id_macro],
            "name": name,
            "parents": parents_by_symbol[parent_symbol],
            "flags": hex(flags),
            "registers": [(value & 0xFFFFFFFF) if value < 0 else value for value in registers + [update_reg]],
            "shift": shift,
            "width": width,
            "gate": gate,
            "update": update,
        }
        wanted = {key: row[key] for key in actual}
        if actual != wanted:
            mismatches.append({"table": "top_muxes", "name": name, "expected": wanted, "source": actual})
    for missing in sorted(set(expected_muxes) - mux_seen):
        mismatches.append({"table": "top_muxes", "name": missing, "error": "missing from active top_muxes[] branch"})

    composite_array = re.search(
        r"static\s+const\s+struct\s+mtk_composite\s+top_composites\[\]\s*=\s*\{(.*?)\};",
        source,
        re.S,
    )
    if not composite_array:
        raise SystemExit("top_composites[] not found")
    composite_struct = re.search(r"struct\s+mtk_composite\s*\{(.*?)\};", mtk_header, re.S)
    if not composite_struct:
        raise SystemExit("struct mtk_composite not found")
    composite_fields = {}
    composite_offset = 0
    composite_align = 1
    for declaration in composite_struct.group(1).splitlines():
        declaration = re.sub(r"/\*.*?\*/", "", declaration).strip()
        if not declaration or ";" not in declaration:
            continue
        field_match = re.search(r"([A-Za-z_]\w*)\s*;\s*$", declaration)
        if not field_match:
            raise SystemExit(f"could not parse composite structure declaration: {declaration}")
        name = field_match.group(1)
        type_text = declaration[:field_match.start(1)].strip()
        size = 8 if "*" in type_text or "unsigned long" in type_text else 1 if "signed char" in type_text or re.search(r"\bu8\b", type_text) else 4
        composite_offset = (composite_offset + size - 1) // size * size
        composite_fields[name] = composite_offset
        composite_offset += size
        composite_align = max(composite_align, size)
    composite_struct_size = (composite_offset + composite_align - 1) // composite_align * composite_align
    expected_composite_offsets = {
        "id": 0, "name": 8, "parent_names": 16, "parent": 24, "flags": 32,
        "mux_reg": 40, "divider_reg": 44, "gate_reg": 48, "mux_shift": 52,
        "mux_width": 53, "gate_shift": 54, "divider_shift": 55,
        "divider_width": 56, "mux_flags": 57, "num_parents": 58,
    }
    composite_layout_match = composite_fields == expected_composite_offsets and composite_struct_size == 0x40
    if not composite_layout_match:
        mismatches.append({"table": "top_composites_struct_layout", "expected_size": 0x40, "source_size": composite_struct_size, "expected_offsets": expected_composite_offsets, "source_offsets": composite_fields})

    gate_struct = re.search(r"struct\s+mtk_gate\s*\{(.*?)\};", mtk_header, re.S)
    if not gate_struct:
        raise SystemExit("struct mtk_gate not found")
    gate_fields = {}
    gate_offset = 0
    gate_align = 1
    for declaration in gate_struct.group(1).splitlines():
        declaration = re.sub(r"/\*.*?\*/", "", declaration).strip()
        if not declaration or ";" not in declaration:
            continue
        field_match = re.search(r"([A-Za-z_]\w*)\s*;\s*$", declaration)
        if not field_match:
            raise SystemExit(f"could not parse gate structure declaration: {declaration}")
        name = field_match.group(1)
        type_text = declaration[:field_match.start(1)].strip()
        size = 8 if "*" in type_text or "unsigned long" in type_text else 4
        gate_offset = (gate_offset + size - 1) // size * size
        gate_fields[name] = gate_offset
        gate_offset += size
        gate_align = max(gate_align, size)
    gate_struct_size = (gate_offset + gate_align - 1) // gate_align * gate_align
    expected_gate_offsets = {
        "id": 0, "name": 8, "parent_name": 16, "regs": 24,
        "shift": 32, "ops": 40, "flags": 48, "pwr_stat": 56,
    }
    gate_layout_match = gate_fields == expected_gate_offsets and gate_struct_size == 0x40
    if not gate_layout_match:
        mismatches.append({"table": "mtk_gate_struct_layout", "expected_size": 0x40, "source_size": gate_struct_size, "expected_offsets": expected_gate_offsets, "source_offsets": gate_fields})

    def decode_image_string(pointer):
        offset = pointer - IMAGE_BASE
        if pointer == 0 or offset < 0 or offset >= len(image_bytes):
            raise ValueError(f"invalid Image string pointer 0x{pointer:x}")
        end = image_bytes.find(b"\0", offset)
        if end < 0:
            raise ValueError(f"unterminated Image string at 0x{pointer:x}")
        return image_bytes[offset:end].decode("ascii")

    i2c_regsets = {}
    for match in re.finditer(r"static\s+const\s+struct\s+mtk_gate_regs\s+(imp[a-z]+)_cg_regs\s*=\s*\{(.*?)\};", i2c_source, re.S):
        values = dict(re.findall(r"\.(sta_ofs|clr_ofs|set_ofs)\s*=\s*(0x[0-9a-fA-F]+|\d+)", match.group(2)))
        if set(values) != {"sta_ofs", "clr_ofs", "set_ofs"}:
            mismatches.append({"table": "mt6877_i2c_gates", "regset": match.group(1), "error": "incomplete source register tuple"})
            continue
        i2c_regsets[match.group(1)] = [parse_int(values[key]) for key in ("sta_ofs", "clr_ofs", "set_ofs")]

    i2c_counts = {}
    i2c_ops_seen = set()
    gate_macro_names = {"impc_clks": "IMPC", "impe_clks": "IMPE", "impn_clks": "IMPN", "imps_clks": "IMPS", "impw_clks": "IMPW", "impws_clks": "IMPWS"}
    for array_name, (image_offset, expected_count) in I2C_GATE_TABLES.items():
        array = re.search(rf"static\s+const\s+struct\s+mtk_gate\s+{array_name}\[\]\s*=\s*\{{(.*?)\}};", i2c_source, re.S)
        if not array:
            mismatches.append({"table": "mt6877_i2c_gates", "array": array_name, "error": "source array missing"})
            continue
        body = re.sub(r"/\*.*?\*/", "", array.group(1), flags=re.S)
        calls = list(re.finditer(r"GATE_(IMPC|IMPE|IMPN|IMPS|IMPW|IMPWS)\s*\((.*?)\)\s*,", body, re.S))
        i2c_counts[array_name] = len(calls)
        if len(calls) != expected_count:
            mismatches.append({"table": "mt6877_i2c_gates", "array": array_name, "expected": expected_count, "source": len(calls)})
        for index, call in enumerate(calls):
            args = split_c_args(call.group(2))
            if len(args) != 4:
                mismatches.append({"table": "mt6877_i2c_gates", "array": array_name, "row": index, "error": f"expected 4 macro arguments, got {len(args)}"})
                continue
            id_macro, name_expr, parent_expr, shift_expr = args
            source_row = {
                "id": ids.get(id_macro), "name": name_expr.strip().strip('"'),
                "parent": parent_expr.strip().strip('"'), "shift": parse_int(shift_expr),
                "regs": i2c_regsets.get(array_name.removesuffix("_clks")),
                "flags": 0, "pwr_stat": 0,
            }
            offset = image_offset + index * 0x40
            image_id = struct.unpack_from("<i", image_bytes, offset)[0]
            name_ptr, parent_ptr, regs_ptr = struct.unpack_from("<QQQ", image_bytes, offset + 8)
            image_shift = struct.unpack_from("<i", image_bytes, offset + 32)[0]
            ops_ptr = struct.unpack_from("<Q", image_bytes, offset + 40)[0]
            image_flags = struct.unpack_from("<Q", image_bytes, offset + 48)[0]
            pwr_stat_ptr = struct.unpack_from("<Q", image_bytes, offset + 56)[0]
            regs = struct.unpack_from("<3i", image_bytes, regs_ptr - IMAGE_BASE)
            image_row = {
                "id": image_id, "name": decode_image_string(name_ptr),
                "parent": decode_image_string(parent_ptr), "shift": image_shift,
                "regs": list(regs), "flags": image_flags, "pwr_stat": pwr_stat_ptr,
            }
            i2c_ops_seen.add(ops_ptr)
            if source_row != image_row:
                mismatches.append({"table": "mt6877_i2c_gates", "array": array_name, "name": source_row["name"], "expected_image": image_row, "source": source_row})

    expected_gate_ops = {
        32: 0xFFFFFF800926AB58, 40: 0xFFFFFF8009263558,
        48: 0xFFFFFF800926AB1C, 56: 0xFFFFFF800926359C,
    }
    gate_ops_match = len(i2c_ops_seen) == 1
    if gate_ops_match:
        ops_offset = next(iter(i2c_ops_seen)) - IMAGE_BASE
        image_gate_ops = {slot: struct.unpack_from("<Q", image_bytes, ops_offset + slot)[0] for slot in expected_gate_ops}
        gate_ops_match = image_gate_ops == expected_gate_ops
        if not gate_ops_match:
            mismatches.append({"table": "mtk_clk_gate_ops_setclr", "expected_image": {hex(k): hex(v) for k, v in expected_gate_ops.items()}, "source_image": {hex(k): hex(v) for k, v in image_gate_ops.items()}})
    else:
        mismatches.append({"table": "mtk_clk_gate_ops_setclr", "error": f"expected one shared ops object, found {len(i2c_ops_seen)}"})
    setclr_ops = re.search(r"const\s+struct\s+clk_ops\s+mtk_clk_gate_ops_setclr\s*=\s*\{(.*?)\};", (ROOT / "sources/linux-4.19.191-stock-reconstruction/drivers/clk/mediatek/clk-gate.c").read_text(), re.S)
    active_ops_members = dict(re.findall(r"\.(is_enabled|enable|disable|disable_unused)\s*=\s*(\w+)", setclr_ops.group(1))) if setclr_ops else {}
    expected_ops_members = {"is_enabled": "mtk_cg_is_enabled", "enable": "mtk_cg_enable", "disable": "mtk_cg_disable", "disable_unused": "mtk_cg_disable_unused"}
    if active_ops_members != expected_ops_members:
        gate_ops_match = False
        mismatches.append({"table": "mtk_clk_gate_ops_setclr", "expected_source": expected_ops_members, "source": active_ops_members})
    composite_branches = re.search(r"#if\s+MT_CCF_MUX_DISABLE(.*?)#else(.*?)#endif", composite_array.group(1), re.S)
    if not composite_branches:
        raise SystemExit("could not resolve MT_CCF_MUX_DISABLE branches in top_composites[]")
    composite_body = composite_array.group(1)[:composite_branches.start()] + composite_branches.group(2)
    composite_body = re.sub(r"/\*.*?\*/", "", composite_body, flags=re.S)
    composite_calls = list(re.finditer(r"(MUX|DIV_GATE)\s*\((.*?)\)\s*,", composite_body, re.S))

    def image_string(pointer):
        offset = pointer - IMAGE_BASE
        if pointer == 0 or offset < 0 or offset >= len(image_bytes):
            raise ValueError(f"invalid Image string pointer: 0x{pointer:x}")
        end = image_bytes.find(b"\0", offset)
        if end < 0:
            raise ValueError(f"unterminated Image string at 0x{pointer:x}")
        return image_bytes[offset:end].decode("ascii")

    def image_composite_row(index):
        offset = TOP_COMPOSITES_IMAGE_OFFSET + index * 0x40
        ident = struct.unpack_from("<i", image_bytes, offset)[0]
        name_ptr, parents_ptr, parent_ptr = struct.unpack_from("<QQQ", image_bytes, offset + 8)
        flags = struct.unpack_from("<Q", image_bytes, offset + 32)[0]
        mux_reg, divider_reg, gate_reg = struct.unpack_from("<III", image_bytes, offset + 40)
        mux_shift, mux_width, gate_shift, divider_shift, divider_width, mux_flags, num_parents = struct.unpack_from("<7b", image_bytes, offset + 52)
        parents = [image_string(struct.unpack_from("<Q", image_bytes, parents_ptr - IMAGE_BASE + i * 8)[0])
                   for i in range(num_parents)] if num_parents else []
        return {
            "id": ident,
            "name": image_string(name_ptr),
            "parents": parents,
            "parent": image_string(parent_ptr) if parent_ptr else None,
            "flags": flags,
            "mux_reg": mux_reg,
            "divider_reg": divider_reg,
            "gate_reg": gate_reg,
            "mux_shift": mux_shift,
            "mux_width": mux_width,
            "gate_shift": gate_shift,
            "divider_shift": divider_shift,
            "divider_width": divider_width,
            "mux_flags": mux_flags,
            "num_parents": num_parents,
        }

    composite_seen = set()
    def resolve_local_numeric(expression):
        expression = expression.strip()
        return define_values[expression] if expression in define_values else parse_int(expression)

    for row_index, call in enumerate(composite_calls):
        macro = call.group(1)
        args = split_c_args(call.group(2))
        try:
            if macro == "MUX" and len(args) == 6:
                id_macro, name_expr, parent_symbol, reg_expr, shift_expr, width_expr = args
                name = name_expr.strip().strip('"')
                parents = parents_by_symbol[parent_symbol]
                actual = {
                    "id": ids[id_macro], "name": name, "parents": parents,
                    "parent": None, "flags": define_values["CLK_SET_RATE_PARENT"],
                    "mux_reg": resolve_local_numeric(reg_expr),
                    "divider_reg": 0, "gate_reg": 0,
                    "mux_shift": parse_int(shift_expr), "mux_width": parse_int(width_expr),
                    "gate_shift": -1, "divider_shift": -1, "divider_width": 0,
                    "mux_flags": 0,
                    "num_parents": len(parents),
                }
            elif macro == "DIV_GATE" and len(args) == 8:
                id_macro, name_expr, parent_expr, gate_reg_expr, gate_shift_expr, div_reg_expr, div_width_expr, div_shift_expr = args
                name = name_expr.strip().strip('"')
                actual = {
                    "id": ids[id_macro], "name": name, "parents": [],
                    "parent": parent_expr.strip().strip('"'), "flags": 0,
                    "mux_reg": 0, "divider_reg": resolve_local_numeric(div_reg_expr),
                    "gate_reg": resolve_local_numeric(gate_reg_expr),
                    "mux_shift": -1, "mux_width": 0,
                    "gate_shift": parse_int(gate_shift_expr),
                    "divider_shift": parse_int(div_shift_expr),
                    "divider_width": parse_int(div_width_expr), "mux_flags": 0,
                    "num_parents": 0,
                }
            else:
                mismatches.append({"table": "top_composites", "macro": macro, "error": f"unexpected argument count: {len(args)}"})
                continue
            composite_seen.add(name)
            wanted = image_composite_row(row_index)
            if actual != wanted:
                mismatches.append({"table": "top_composites", "name": name, "expected_image": wanted, "source": actual})
        except (KeyError, ValueError, UnicodeDecodeError, struct.error) as exc:
            mismatches.append({"table": "top_composites", "error": f"could not compare row {len(composite_seen)}: {exc}"})

    if len(composite_calls) != 21:
        mismatches.append({"table": "top_composites", "error": f"expected 21 active rows, parsed {len(composite_calls)}"})

    pll_arrays = {}
    for array_name, variant in (("lp5_apmixed_plls", "lp5"), ("apmixed_plls", "other")):
        match = re.search(
            rf"static\s+const\s+struct\s+mtk_pll_data\s+{array_name}\[\]\s*=\s*\{{(.*?)\}};",
            source,
            re.S,
        )
        if not match:
            raise SystemExit(f"{array_name}[] not found")
        pll_arrays[variant] = match.group(1)
    expected_plls = {(row["variant"], row["name"]): row for row in extracted["plls"]}
    pll_seen = set()
    pll_macro_required = (".en_reg = _en_reg", ".fmin = MT6877_PLL_FMIN")
    for required_initializer in pll_macro_required:
        if required_initializer not in source:
            mismatches.append({"table": "apmixed_plls", "error": f"PLL macro omits required initializer {required_initializer}"})
    symbol_values = dict(define_values)
    for path in (SOURCE, SOURCE.with_name("clk-mt6877.h"), SOURCE.with_name("clk-mtk.h")):
        for name, expression in re.findall(r"^#define\s+([A-Z0-9_]+)\s+([^\s/]+)", path.read_text(), re.M):
            expression = expression.strip()
            if expression.startswith("(") and expression.endswith(")"):
                expression = expression[1:-1]
            bit = re.fullmatch(r"BIT\((\d+)\)", expression)
            if bit:
                symbol_values[name] = 1 << int(bit.group(1))
            elif re.fullmatch(r"-?(?:0x[0-9a-fA-F]+|\d+)", expression):
                symbol_values[name] = parse_int(expression)
    symbol_values.update({"PLL_CFLAGS": 0, "MT6877_PLL_FMIN": 1500000000, "MT6877_PLL_FMAX": 3800000000})

    def resolve_expr(expression):
        expression = expression.strip()
        if expression.startswith("(") and expression.endswith(")"):
            expression = expression[1:-1]
        if expression in symbol_values:
            return symbol_values[expression]
        bit = re.fullmatch(r"BIT\((\d+)\)", expression)
        if bit:
            return 1 << int(bit.group(1))
        if "|" in expression:
            value = 0
            for part in expression.split("|"):
                value |= resolve_expr(part)
            return value
        return parse_int(expression)

    for variant, body in pll_arrays.items():
        for call in re.finditer(r"PLL\s*\((.*?)\)\s*,", body, re.S):
            call_text = re.sub(r"/\*.*?\*/", "", call.group(1), flags=re.S)
            args = [arg.strip() for arg in split_c_args(call_text)]
            if len(args) != 16:
                mismatches.append({"table": "apmixed_plls", "variant": variant, "error": f"PLL parsed {len(args)} args, expected 16"})
                continue
            id_macro, name = args[0], args[1].strip('"')
            pll_seen.add((variant, name))
            wanted = expected_plls.get((variant, name))
            if wanted is None:
                mismatches.append({"table": "apmixed_plls", "variant": variant, "name": name, "error": "PLL not present in exact Image table"})
                continue
            try:
                actual = {
                    "id": ids[id_macro], "name": name,
                    "reg": resolve_expr(args[2]), "enable_reg": resolve_expr(args[3]),
                    "enable_mask": resolve_expr(args[4]), "power_reg": resolve_expr(args[5]),
                    "iso_mask": 0, "power_mask": 0,
                    "flags": resolve_expr(args[6]) | resolve_expr("PLL_CFLAGS"),
                    "reset_reg": 0, "reset_mask": resolve_expr(args[7]), "postdiv_reg": resolve_expr(args[8]),
                    "postdiv_shift": resolve_expr(args[9]), "tuner_reg": resolve_expr(args[10]),
                    "tuner_enable_reg": resolve_expr(args[11]), "tuner_enable_bit": resolve_expr(args[12]),
                    "pcw_reg": resolve_expr(args[13]), "pcw_shift": resolve_expr(args[14]),
                    "pcw_bits": resolve_expr(args[15]), "pcw_integer_bits": 8,
                    "pcw_change_reg": 0,
                    "fmin": resolve_expr("MT6877_PLL_FMIN"), "fmax": resolve_expr("MT6877_PLL_FMAX"),
                }
            except (KeyError, ValueError) as exc:
                mismatches.append({"table": "apmixed_plls", "variant": variant, "name": name, "error": f"unresolved source value: {exc}"})
                continue
            compared_fields = tuple(actual)
            wanted_fields = {key: wanted[key] for key in compared_fields}
            if actual != wanted_fields:
                mismatches.append({"table": "apmixed_plls", "variant": variant, "name": name, "expected": wanted_fields, "source": actual})
    for missing in sorted(set(expected_plls) - pll_seen):
        mismatches.append({"table": "apmixed_plls", "variant": missing[0], "name": missing[1], "error": "missing from PLL source array"})

    result = {
        "image_sha256": image_sha,
        "tables": {
            "ifrao_gates": {"expected": len(expected), "source": len(rows)},
            "top_fixed_factors": {"expected": len(expected_factors), "source": len(factors)},
            "top_muxes": {"expected": len(expected_muxes), "source": len(mux_seen)},
            "top_composites": {"expected": 21, "source": len(composite_seen)},
            "top_composites_struct_layout": {"expected_size": 0x40, "source_size": composite_struct_size, "field_count": len(composite_fields)},
            "mtk_gate_struct_layout": {"expected_size": 0x40, "source_size": gate_struct_size, "field_count": len(gate_fields)},
            "mt6877_i2c_gates": {"expected": sum(count for _, count in I2C_GATE_TABLES.values()), "source": sum(i2c_counts.values())},
            "mtk_clk_gate_ops_setclr": {"image_ops_objects": len(i2c_ops_seen), "cfi_slots_checked": len(expected_gate_ops)},
            "apmixed_plls": {"expected": len(expected_plls), "source": len(pll_seen)},
            "pll_struct_layout": {"expected_size": 0x98, "source_size": pll_struct_size, "field_count": len(pll_fields)},
        },
        "matched": len(expected) == len(rows) and len(expected_factors) == len(factors) and len(expected_muxes) == len(mux_seen) and len(composite_calls) == 21 and len(expected_plls) == len(pll_seen) and sum(i2c_counts.values()) == sum(count for _, count in I2C_GATE_TABLES.values()) and pll_layout_match and composite_layout_match and gate_layout_match and gate_ops_match and not mismatches,
        "mismatches": mismatches,
    }
    print(json.dumps(result, indent=2, sort_keys=True))
    raise SystemExit(0 if result["matched"] else 1)


if __name__ == "__main__":
    main()
