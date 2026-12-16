#!/usr/bin/env python3
"""Compare reconstructed MT6877 peripheral gate tables with exact BL8000 Image records."""

import hashlib
import json
import re
import struct
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / "analysis/vendor-artifacts/bl8000/vendor-4.19.Image"
DRIVERS = ROOT / "sources/linux-4.19.191-stock-reconstruction/drivers/clk/mediatek"
BINDINGS = ROOT / "sources/linux-4.19.191-stock-reconstruction/include/dt-bindings/clock/mt6877-clk.h"
KCONFIG = DRIVERS / "Kconfig"
MAKEFILE = DRIVERS / "Makefile"
DEFCONFIG = ROOT / "sources/linux-4.19.191-stock-reconstruction/arch/arm64/configs/bl8000_initramfs_defconfig"
STOCK_DT = ROOT / "diagnostics/hardware/device-tree-live.dts"
EXPERIMENTAL_USB_SOURCE = DRIVERS / "clk-mt6877-usb.c"
EXPERIMENTAL_USB_ARCHIVE = ROOT / "analysis/vendor-artifacts/bl8000/clock-evidence/candidate/clk-mt6877-usb-incomplete-experimental.c"
EXPECTED_IMAGE_SHA256 = "d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35"
EXPECTED_STOCK_DT_SHA256 = "98929fe92be126321e4df6bd0e2ec4c9d674beabf5ff1b0a57bb6930d2e4e9e4"
EXPECTED_EXPERIMENTAL_USB_SHA256 = "1146e965bdbd5f444c3dffbed0e53310aae7807121fe3b47c495c091c0281ebe"
IMAGE_BASE = 0xFFFFFF8008080000

# Array VAs and record counts are independently established from each stock probe.
PROVIDERS = {
    "AUDSYS": ("clk-mt6877-audsys.c", "COMMON_CLK_MT6877_AUDIOSYS", [("audsys_clks", 0xFFFFFF80099DD0F8, 23)]),
    "CAM": ("clk-mt6877-cam.c", "COMMON_CLK_MT6877_CAM", [
        ("cam_m_clks", 0xFFFFFF80099DDB90, 16),
        ("cam_ra_clks", 0xFFFFFF80099DDAC0, 3),
        ("cam_rb_clks", 0xFFFFFF80099DD9F0, 3),
    ]),
    "IMG": ("clk-mt6877-img.c", "COMMON_CLK_MT6877_IMG", [
        ("imgsys1_clks", 0xFFFFFF80099DE388, 3),
        ("imgsys2_clks", 0xFFFFFF80099DE1F8, 6),
    ]),
    "MSDC": ("clk-mt6877-msdc.c", "COMMON_CLK_MT6877_MSDC", [("msdc0_clks", 0xFFFFFF80099E02D0, 1)]),
    "IPESYS": ("clk-mt6877-ipe.c", "COMMON_CLK_MT6877_IPESYS", [("ipe_clks", 0xFFFFFF80099DEEC0, 8)]),
    "MDPSYS": ("clk-mt6877-mdp.c", "COMMON_CLK_MT6877_MDPSYS", [("mdp_clks", 0xFFFFFF80099DF260, 19)]),
    "MFGCFG": ("clk-mt6877-mfgcfg.c", "COMMON_CLK_MT6877_MFGCFG", [("mfgcfg_clks", 0xFFFFFF80099DF8C8, 1)]),
    "DISPSYS": ("clk-mt6877-mm.c", "COMMON_CLK_MT6877_DISPSYS", [("mm_clks", 0xFFFFFF80099DFAA8, 26)]),
    "VDE": ("clk-mt6877-vde.c", "COMMON_CLK_MT6877_VDE", [("vde2_clks", 0xFFFFFF80099E0690, 1)]),
    "VEN": ("clk-mt6877-ven.c", "COMMON_CLK_MT6877_VEN", [("ven1_clks", 0xFFFFFF80099E0870, 4)]),
    "SCP_ADSP": ("clk-mt6877-scp_par.c", "COMMON_CLK_MT6877_SCP_ADSP", [("scp_par_clks", 0xFFFFFF80099E04B0, 1)]),
    "APU": ("clk-mt6877-apu.c", "COMMON_CLK_MT6877_APU", [
        ("apu0_clks", 0xFFFFFF80099DCE98, 3),
        ("apu1_clks", 0xFFFFFF80099DCDC8, 3),
        ("apuv_clks", 0xFFFFFF80099DCCB8, 4),
        ("apu_conn1_clks", 0xFFFFFF80099DCB68, 5),
        ("apu_conn2_clks", 0xFFFFFF80099DC6D8, 18),
        ("apum0_clks", 0xFFFFFF80099DC308, 15),
    ]),
}

# Order decoded from Image initcall descriptors 0x1cb82a0..0x1cb8300.
# These objects register their platform drivers at arch_initcall level 3.
EXPECTED_INITCALL_ORDER = [
    ("APU", "clk-mt6877-apu.c", "clk_mt6877_apu_init"),
    ("AUDIOSYS", "clk-mt6877-audsys.c", "clk_mt6877_audsys_init"),
    ("CAM", "clk-mt6877-cam.c", "clk_mt6877_cam_init"),
    ("IMG", "clk-mt6877-img.c", "clk_mt6877_img_init"),
    ("I2C", "clk-mt6877-i2c.c", "clk_mt6877_i2c_init"),
    ("IPESYS", "clk-mt6877-ipe.c", "clk_mt6877_ipe_init"),
    ("MDPSYS", "clk-mt6877-mdp.c", "clk_mt6877_mdp_init"),
    ("MFGCFG", "clk-mt6877-mfgcfg.c", "clk_mt6877_mfgcfg_init"),
    ("DISPSYS", "clk-mt6877-mm.c", "clk_mt6877_mm_init"),
    ("MSDC", "clk-mt6877-msdc.c", "clk_mt6877_msdc_init"),
    ("SCP_ADSP", "clk-mt6877-scp_par.c", "clk_mt6877_scp_par_init"),
    ("VDE", "clk-mt6877-vde.c", "clk_mt6877_vde_init"),
    ("VEN", "clk-mt6877-ven.c", "clk_mt6877_ven_init"),
]

# Onecell allocation counts read from the stock probe instructions and names
# of the active binding constants consumed by each source probe.
ARRAY_NR_MACROS = {
    "audsys_clks": "CLK_AUDSYS_NR_CLK",
    "cam_m_clks": "CLK_CAM_M_NR_CLK", "cam_ra_clks": "CLK_CAM_RA_NR_CLK", "cam_rb_clks": "CLK_CAM_RB_NR_CLK",
    "imgsys1_clks": "CLK_IMGSYS1_NR_CLK", "imgsys2_clks": "CLK_IMGSYS2_NR_CLK",
    "msdc0_clks": "CLK_MSDC0_NR_CLK", "ipe_clks": "CLK_IPE_NR_CLK", "mdp_clks": "CLK_MDP_NR_CLK",
    "mfgcfg_clks": "CLK_MFGCFG_NR_CLK", "mm_clks": "CLK_MM_NR_CLK", "vde2_clks": "CLK_VDE2_NR_CLK",
    "ven1_clks": "CLK_VEN1_NR_CLK", "scp_par_clks": "CLK_SCP_PAR_NR_CLK",
    "apu0_clks": "CLK_APU0_NR_CLK", "apu1_clks": "CLK_APU1_NR_CLK", "apuv_clks": "CLK_APUV_NR_CLK",
    "apu_conn1_clks": "CLK_APU_CONN1_NR_CLK", "apu_conn2_clks": "CLK_APU_CONN2_NR_CLK", "apum0_clks": "CLK_APUM0_NR_CLK",
}
I2C_NR_MACROS = {
    "impc_clks": ("CLK_IMPC_NR_CLK", 2), "impe_clks": ("CLK_IMPE_NR_CLK", 1),
    "impn_clks": ("CLK_IMPN_NR_CLK", 1), "imps_clks": ("CLK_IMPS_NR_CLK", 4),
    "impw_clks": ("CLK_IMPW_NR_CLK", 1), "impws_clks": ("CLK_IMPWS_NR_CLK", 3),
}

# Image-derived OF match data. None means the stock match entry has no callback
# pointer and the driver uses its own direct probe.
MATCH_TABLES = {
    "clk-mt6877-apu.c": ("of_match_clk_mt6877_apu", [
        ("mediatek,mt6877-apu0", "clk_mt6877_apu0_probe"),
        ("mediatek,mt6877-apu1", "clk_mt6877_apu1_probe"),
        ("mediatek,mt6877-apu_vcore", "clk_mt6877_apuv_probe"),
        ("mediatek,mt6877-apu_conn1", "clk_mt6877_apu_conn1_probe"),
        ("mediatek,mt6877-apu_conn2", "clk_mt6877_apu_conn2_probe"),
        ("mediatek,mt6877-apu_mdla0", "clk_mt6877_apum0_probe"),
    ]),
    "clk-mt6877-audsys.c": ("of_match_clk_mt6877_audsys", [("mediatek,mt6877-audiosys", None)]),
    "clk-mt6877-cam.c": ("of_match_clk_mt6877_cam", [
        ("mediatek,mt6877-camsys_main", "clk_mt6877_cam_m_probe"),
        ("mediatek,mt6877-camsys_rawa", "clk_mt6877_cam_ra_probe"),
        ("mediatek,mt6877-camsys_rawb", "clk_mt6877_cam_rb_probe"),
    ]),
    "clk-mt6877-img.c": ("of_match_clk_mt6877_img", [
        ("mediatek,mt6877-imgsys1", "clk_mt6877_imgsys1_probe"),
        ("mediatek,mt6877-imgsys2", "clk_mt6877_imgsys2_probe"),
    ]),
    "clk-mt6877-msdc.c": ("of_match_clk_mt6877_msdc", [("mediatek,mt6877-msdc0sys", "clk_mt6877_msdc0_probe")]),
    "clk-mt6877-ipe.c": ("of_match_clk_mt6877_ipe", [("mediatek,mt6877-ipesys", None)]),
    "clk-mt6877-mdp.c": ("of_match_clk_mt6877_mdp", [("mediatek,mt6877-mdpsys", None)]),
    "clk-mt6877-mfgcfg.c": ("of_match_clk_mt6877_mfgcfg", [("mediatek,mt6877-mfgcfg", None)]),
    "clk-mt6877-mm.c": ("of_match_clk_mt6877_mm", [("mediatek,mt6877-dispsys", None)]),
    "clk-mt6877-vde.c": ("of_match_clk_mt6877_vde", [("mediatek,mt6877-vdecsys", "clk_mt6877_vde2_probe")]),
    "clk-mt6877-ven.c": ("of_match_clk_mt6877_ven", [("mediatek,mt6877-vencsys", "clk_mt6877_ven1_probe")]),
    "clk-mt6877-scp_par.c": ("of_match_clk_mt6877_scp_par", [("mediatek,mt6877-scp_adsp", None)]),
}
I2C_MATCH_TABLE = ("of_match_clk_mt6877_i2c", [
    ("mediatek,mt6877-imp_iic_wrap_c", "clk_mt6877_impc_probe"),
    ("mediatek,mt6877-imp_iic_wrap_e", "clk_mt6877_impe_probe"),
    ("mediatek,mt6877-imp_iic_wrap_n", "clk_mt6877_impn_probe"),
    ("mediatek,mt6877-imp_iic_wrap_s", "clk_mt6877_imps_probe"),
    ("mediatek,mt6877-imp_iic_wrap_w", "clk_mt6877_impw_probe"),
    ("mediatek,mt6877-imp_iic_wrap_ws", "clk_mt6877_impws_probe"),
])

OPS_POINTERS = {
    "mtk_clk_gate_ops_setclr": 0xFFFFFF8009A56380,
    "mtk_clk_gate_ops_no_setclr": 0xFFFFFF8009A566C0,
    "mtk_clk_gate_ops_setclr_inv": 0xFFFFFF8009A56520,
    "mtk_clk_gate_ops_no_setclr_inv": 0xFFFFFF8009A56790,
}


def c_int(expression, values):
    expression = expression.strip()
    if expression in values:
        return values[expression]
    bit = re.fullmatch(r"BIT\((\d+)\)", expression)
    if bit:
        return 1 << int(bit.group(1))
    return int(expression, 0)


def split_args(text):
    args, start, depth, quoted, escaped = [], 0, 0, False, False
    for i, char in enumerate(text):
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
            args.append(text[start:i].strip())
            start = i + 1
    args.append(text[start:].strip())
    return args


def strip_comments(text):
    return re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.S)


def image_cstr(image, address):
    offset = address - IMAGE_BASE
    end = image.index(b"\0", offset)
    return image[offset:end].decode("ascii")


def image_gate(image, address):
    offset = address - IMAGE_BASE
    ident = struct.unpack_from("<i", image, offset)[0]
    name_ptr, parent_ptr, regs_ptr = struct.unpack_from("<QQQ", image, offset + 8)
    shift = struct.unpack_from("<i", image, offset + 32)[0]
    ops_ptr, flags, pwr_ptr = struct.unpack_from("<QQQ", image, offset + 40)
    registers = struct.unpack_from("<III", image, regs_ptr - IMAGE_BASE)
    power = None
    if pwr_ptr:
        pwr_offset = pwr_ptr - IMAGE_BASE
        power = struct.unpack_from("<IIiII", image, pwr_offset)
    return {
        "id": ident,
        "name": image_cstr(image, name_ptr),
        "parent": image_cstr(image, parent_ptr),
        "registers": list(registers),
        "shift": shift,
        "ops": ops_ptr,
        "flags": flags,
        "power": list(power) if power else None,
    }


def source_arrays(text):
    arrays = {}
    for match in re.finditer(r"static\s+const\s+struct\s+mtk_gate\s+(\w+)\[\]\s*=\s*\{(.*?)\};", text, re.S):
        arrays[match.group(1)] = match.group(2)
    return arrays


def source_gate_macros(text):
    macros = {}
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        if not re.match(r"\s*#define\s+GATE_\w+", lines[i]):
            i += 1
            continue
        block = [lines[i]]
        while block[-1].rstrip().endswith("\\") and i + 1 < len(lines):
            i += 1
            block.append(lines[i])
        joined = " ".join(line.rstrip().rstrip("\\") for line in block)
        name = re.match(r"\s*#define\s+(GATE_\w+)", joined).group(1)
        regs = re.search(r"\.regs\s*=\s*&([A-Za-z_]\w*)", joined)
        ops = re.search(r"\.ops\s*=\s*&([A-Za-z_]\w*)", joined)
        power = re.search(r"\.pwr_stat\s*=\s*&([A-Za-z_]\w*)", joined)
        macros[name] = {
            "regs": regs.group(1) if regs else None,
            "ops": ops.group(1) if ops else None,
            "power": power.group(1) if power else None,
        }
        i += 1
    return macros


def source_match_entries(text, array_name):
    match = re.search(
        rf"static\s+const\s+struct\s+of_device_id\s+{re.escape(array_name)}\[\]\s*=\s*\{{(.*?)\}}\s*;",
        strip_comments(text), re.S,
    )
    if not match:
        return None
    entries = []
    for body in re.findall(r"\{(.*?)\}", match.group(1), re.S):
        compatible = re.search(r"\.compatible\s*=\s*\"([^\"]+)\"", body)
        if not compatible:
            continue
        data = re.search(r"\.data\s*=\s*&?(\w+)", body)
        entries.append((compatible.group(1), data.group(1) if data else None))
    return entries


def main():
    image = IMAGE.read_bytes()
    image_sha = hashlib.sha256(image).hexdigest()
    if image_sha != EXPECTED_IMAGE_SHA256:
        raise SystemExit(f"factory Image hash mismatch: {image_sha}")

    bindings_text = BINDINGS.read_text()
    ids = {
        name: int(value, 0)
        for name, value in re.findall(r"^#define\s+(CLK_[A-Z0-9_]+)\s+(0x[0-9a-fA-F]+|\d+)\b", bindings_text, re.M)
    }
    kconfig_text, makefile_text, defconfig_text = KCONFIG.read_text(), MAKEFILE.read_text(), DEFCONFIG.read_text()
    archived_usb_sha = hashlib.sha256(EXPERIMENTAL_USB_ARCHIVE.read_bytes()).hexdigest()
    if archived_usb_sha != EXPECTED_EXPERIMENTAL_USB_SHA256:
        raise SystemExit(f"archived incomplete USB-only clock candidate hash mismatch: {archived_usb_sha}")
    stock_dt_bytes = STOCK_DT.read_bytes()
    stock_dt_sha = hashlib.sha256(stock_dt_bytes).hexdigest()
    if stock_dt_sha != EXPECTED_STOCK_DT_SHA256:
        raise SystemExit(f"captured Android stock-DT text hash mismatch: {stock_dt_sha}")
    stock_dt_text = stock_dt_bytes.decode("utf-8")
    providers = {}
    mismatches = []
    total_expected = total_source = 0

    for provider, (filename, config, table_specs) in PROVIDERS.items():
        path = DRIVERS / filename
        text = path.read_text()
        src_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        clean = strip_comments(text)
        arrays = source_arrays(clean)
        macros = source_gate_macros(text)
        regs = {}
        for match in re.finditer(r"static\s+const\s+struct\s+mtk_gate_regs\s+(\w+)\s*=\s*\{(.*?)\};", clean, re.S):
            fields = dict(re.findall(r"\.(sta_ofs|clr_ofs|set_ofs)\s*=\s*(-?(?:0x[0-9a-fA-F]+|\d+))", match.group(2)))
            if set(fields) == {"sta_ofs", "clr_ofs", "set_ofs"}:
                regs[match.group(1)] = [int(fields[key], 0) for key in ("sta_ofs", "clr_ofs", "set_ofs")]

        values = {"INV_OFS": -1, "INV_BIT": -1}
        powers = {}
        for match in re.finditer(r"static\s+struct\s+pwr_status\s+(\w+)\s*=\s*GATE_PWR_STAT\((.*?)\);", clean, re.S):
            args = split_args(match.group(2))
            if len(args) == 5:
                powers[match.group(1)] = [c_int(arg, values) for arg in args]

        block_rows = []
        for array_name, array_va, count in table_specs:
            expected_rows = [image_gate(image, array_va + i * 0x40) for i in range(count)]
            nr_macro = ARRAY_NR_MACROS[array_name]
            if ids.get(nr_macro) != count:
                mismatches.append({"provider": provider, "array": array_name, "nr_macro": nr_macro, "expected": count, "source_binding": ids.get(nr_macro), "error": "onecell binding count differs from Image probe count"})
            if not re.search(rf"mtk_alloc_clk_data\s*\(\s*{re.escape(nr_macro)}\s*\)", clean):
                mismatches.append({"provider": provider, "array": array_name, "nr_macro": nr_macro, "error": "probe does not allocate its onecell table using the expected count"})
            source_body = arrays.get(array_name)
            if source_body is None:
                mismatches.append({"provider": provider, "array": array_name, "error": "source gate array missing"})
                continue
            source_rows = []
            for call in re.finditer(r"\b(GATE_\w+)\s*\(([^()]*)\)", source_body, re.S):
                macro_name = call.group(1)
                args = split_args(strip_comments(call.group(2)))
                macro = macros.get(macro_name)
                if len(args) != 4 or macro is None:
                    mismatches.append({"provider": provider, "array": array_name, "macro": macro_name, "error": "unparsed gate macro invocation"})
                    continue
                id_macro, name_expr, parent_expr, shift_expr = args
                try:
                    source_rows.append({
                        "id": ids[id_macro],
                        "name": name_expr.strip().strip('"'),
                        "parent": parent_expr.strip().strip('"'),
                        "registers": regs[macro["regs"]],
                        "shift": c_int(shift_expr, values),
                        "ops": OPS_POINTERS[macro["ops"]],
                        "flags": 0,
                        "power": powers.get(macro["power"]) if macro["power"] else None,
                    })
                except (KeyError, ValueError) as exc:
                    mismatches.append({"provider": provider, "array": array_name, "macro": macro_name, "error": f"unresolved source field: {exc}"})

            total_expected += len(expected_rows)
            total_source += len(source_rows)
            if len(source_rows) != count:
                mismatches.append({"provider": provider, "array": array_name, "expected_count": count, "source_count": len(source_rows)})
            for index, (wanted, actual) in enumerate(zip(expected_rows, source_rows)):
                if wanted != actual:
                    mismatches.append({"provider": provider, "array": array_name, "index": index, "image": wanted, "source": actual})
            block_rows.append({"array": array_name, "image_va": f"0x{array_va:x}", "expected": count, "source": len(source_rows)})

        wiring = {
            "kconfig": bool(re.search(rf"^config\s+{re.escape(config)}\s*$", kconfig_text, re.M)),
            "makefile": bool(re.search(rf"^obj-\$\(CONFIG_{re.escape(config)}\)\s\+=\s+{re.escape(path.stem)}\.o\s*$", makefile_text, re.M)),
            "defconfig": bool(re.search(rf"^CONFIG_{re.escape(config)}=y\s*$", defconfig_text, re.M)),
        }
        for item, present in wiring.items():
            if not present:
                mismatches.append({"provider": provider, "wiring": item, "symbol": config, "error": "missing active Kconfig/Makefile/defconfig entry"})
        providers[provider] = {"source": filename, "source_sha256": src_hash, "tables": block_rows, "wiring": wiring}
        match_table_name, expected_matches = MATCH_TABLES[filename]
        actual_matches = source_match_entries(text, match_table_name)
        if actual_matches != expected_matches:
            mismatches.append({"provider": provider, "match_table": match_table_name, "expected": expected_matches, "source": actual_matches, "error": "active compatible/callback mapping differs from Image-derived match data"})
        providers[provider]["match_table"] = {"name": match_table_name, "expected": expected_matches, "source": actual_matches, "matched": actual_matches == expected_matches}

    i2c_source = (DRIVERS / "clk-mt6877-i2c.c").read_text()
    i2c_match_name, i2c_expected_matches = I2C_MATCH_TABLE
    i2c_actual_matches = source_match_entries(i2c_source, i2c_match_name)
    if i2c_actual_matches != i2c_expected_matches:
        mismatches.append({"provider": "I2C", "match_table": i2c_match_name, "expected": i2c_expected_matches, "source": i2c_actual_matches, "error": "active compatible/callback mapping differs from Image-derived match data"})
    i2c_matches = {"name": i2c_match_name, "expected": i2c_expected_matches, "source": i2c_actual_matches, "matched": i2c_actual_matches == i2c_expected_matches}
    all_stock_matches = [item for _, rows in MATCH_TABLES.values() for item in rows] + i2c_expected_matches
    dt_presence = {compatible: compatible in stock_dt_text for compatible, _ in all_stock_matches}
    expected_dt_missing = ["mediatek,mt6877-msdc0sys"]
    actual_dt_missing = sorted(compatible for compatible, present in dt_presence.items() if not present)
    if actual_dt_missing != expected_dt_missing:
        mismatches.append({"stock_dt_missing_compatibles": {"expected": expected_dt_missing, "source": actual_dt_missing}, "error": "captured stock DT compatible coverage differs from audited inventory"})
    i2c_counts = {}
    for array_name, (nr_macro, expected_count) in I2C_NR_MACROS.items():
        binding_count = ids.get(nr_macro)
        i2c_counts[array_name] = {"binding": binding_count, "expected": expected_count}
        if binding_count != expected_count:
            mismatches.append({"provider": "I2C", "array": array_name, "nr_macro": nr_macro, "expected": expected_count, "source_binding": binding_count, "error": "onecell binding count differs from Image probe count"})
        if not re.search(rf"mtk_alloc_clk_data\s*\(\s*{re.escape(nr_macro)}\s*\)", strip_comments(i2c_source)):
            mismatches.append({"provider": "I2C", "array": array_name, "nr_macro": nr_macro, "error": "probe does not allocate its onecell table using the expected count"})

    expected_order = [filename for _, filename, _ in EXPECTED_INITCALL_ORDER]
    initcall_rows = []
    for provider, filename, init_function in EXPECTED_INITCALL_ORDER:
        source = (DRIVERS / filename).read_text()
        if not re.search(rf"\barch_initcall\s*\(\s*{re.escape(init_function)}\s*\)", strip_comments(source)):
            mismatches.append({"provider": provider, "initcall": init_function, "error": "expected arch_initcall registration missing"})
        initcall_rows.append({"provider": provider, "source": filename, "function": init_function, "level": "3"})

    actual_order = []
    makefile_pattern = re.compile(r"^obj-\$\(CONFIG_COMMON_CLK_MT6877_(\w+)\)\s\+=\s+(clk-mt6877-[\w]+\.o)\s*$", re.M)
    source_to_config = {filename: config.removeprefix("COMMON_CLK_MT6877_") for filename, config, _ in PROVIDERS.values()}
    source_to_config["clk-mt6877-i2c.c"] = "I2C"
    for config, object_name in makefile_pattern.findall(makefile_text):
        filename = object_name[:-1] + "c"
        if filename in source_to_config and source_to_config[filename] == config:
            actual_order.append(filename)
    if actual_order != expected_order:
        mismatches.append({"initcall_order": {"expected": expected_order, "source": actual_order}, "error": "active Makefile order differs from stock Image initcall order"})

    root_source = (DRIVERS / "clk-mt6877.c").read_text()
    if not re.search(r"\barch_initcall_sync\s*\(\s*clk_mt6877_init\s*\)", strip_comments(root_source)):
        mismatches.append({"initcall": "clk_mt6877_init", "error": "root clock arch_initcall_sync registration missing"})
    if not re.search(r"^CONFIG_COMMON_CLK_MT6877=y$", defconfig_text, re.M):
        mismatches.append({"config": "COMMON_CLK_MT6877", "error": "complete MT6877 root clock provider is not selected"})
    if re.search(r"^CONFIG_COMMON_CLK_MT6877_USB=y$", defconfig_text, re.M):
        mismatches.append({"config": "COMMON_CLK_MT6877_USB", "error": "experimental USB-only clock subset must not replace the complete provider"})
    if re.search(r"^config\s+COMMON_CLK_MT6877_USB\s*$", kconfig_text, re.M) or re.search(r"^obj-\$\(CONFIG_COMMON_CLK_MT6877_USB\)", makefile_text, re.M) or EXPERIMENTAL_USB_SOURCE.exists():
        mismatches.append({"config": "COMMON_CLK_MT6877_USB", "error": "experimental USB-only branch is still present in the active reconstruction"})
    of_platform_source = ROOT / "sources/linux-4.19.191-stock-reconstruction/drivers/of/platform.c"
    if not re.search(r"\barch_initcall_sync\s*\(\s*of_platform_default_populate_init\s*\)", strip_comments(of_platform_source.read_text())):
        mismatches.append({"initcall": "of_platform_default_populate_init", "error": "OF population arch_initcall_sync registration missing"})

    result = {
        "image_sha256": image_sha,
        "providers": providers,
        "i2c_match_table": i2c_matches,
        "stock_android_live_dt": {
            "path": str(STOCK_DT.relative_to(ROOT)),
            "sha256": stock_dt_sha,
            "authority_scope": "captured Android stock DT text; not attributed to attempt #103 final FDT",
            "compatible_presence": dt_presence,
            "expected_missing": expected_dt_missing,
        },
        "single_stock_reconstruction_path": {
            "experimental_usb_branch_active": EXPERIMENTAL_USB_SOURCE.exists() or bool(re.search(r"^config\s+COMMON_CLK_MT6877_USB\s*$", kconfig_text, re.M)) or bool(re.search(r"^obj-\$\(CONFIG_COMMON_CLK_MT6877_USB\)", makefile_text, re.M)),
            "archived_candidate": str(EXPERIMENTAL_USB_ARCHIVE.relative_to(ROOT)),
            "archived_candidate_sha256": archived_usb_sha,
        },
        "i2c_onecell_counts": i2c_counts,
        "initcall_order": {"expected": expected_order, "source": actual_order, "peripheral_callbacks": initcall_rows, "matched": actual_order == expected_order and not any("initcall" in str(item) for item in mismatches)},
        "table_records": {"expected": total_expected, "source": total_source},
        "matched": total_expected == total_source and len(PROVIDERS) == 12 and not mismatches,
        "mismatches": mismatches,
    }
    output_path = ROOT / "analysis/vendor-artifacts/bl8000/clock-evidence/peripheral-clock-table-parity-20261202.json"
    output_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({
        "image_sha256": image_sha,
        "matched": result["matched"],
        "provider_count": len(providers),
        "table_records": result["table_records"],
        "initcall_order": result["initcall_order"],
        "stock_android_live_dt": {
            "sha256": stock_dt_sha,
            "present_compatible_count": sum(dt_presence.values()),
            "missing_compatibles": actual_dt_missing,
        },
        "single_stock_reconstruction_path": result["single_stock_reconstruction_path"],
        "mismatches": mismatches,
        "report": str(output_path.relative_to(ROOT)),
    }, indent=2))
    raise SystemExit(0 if result["matched"] else 1)


if __name__ == "__main__":
    main()
