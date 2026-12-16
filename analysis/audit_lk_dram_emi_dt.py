#!/usr/bin/env python3
"""Check the boundary between boot DTB and LK-filled DRAM/EMI properties."""

from pathlib import Path
import subprocess
import sys
import tempfile


EXPECTED = {
    "/dramc@10230000": {
        "dram_type": "8",
        "support_ch_cnt": "2",
        "ch_cnt": "2",
        "rk_cnt": "2",
        "mr_cnt": "4",
        "freq_cnt": "8",
        "rk_size": "30 30",
        "mr": "ffff ffff ffff ffff ffff ffff ffff ffff",
        "freq_step": "157c 10aa e95 a6b 74a 640 4b0 320",
    },
    "/emicen@10219000": {
        "ch_cnt": "2",
        "rk_cnt": "2",
        "rk_size": "1 80000000 1 80000000",
    },
    "/emimpu@10226000": {
        "dram_start": "0 40000000",
        "dram_end": "3 3fffffff",
    },
    "/emiisu": {
        "buf_addr": "0 0",
        "buf_size": "800000",
        "ver_addr": "0 11d880",
        "con_addr": "0 11d86c",
    },
}


def get(dtb, node, prop):
    result = subprocess.run(
        ["fdtget", "-t", "x", str(dtb), node, prop],
        capture_output=True, text=True,
    )
    return result.stdout.strip() if result.returncode == 0 else None


def main():
    candidate, recovery_wrapper, runtime, lk, board_dtbo = map(Path, sys.argv[1:])
    raw = recovery_wrapper.read_bytes()
    assert raw[:4] == bytes.fromhex("d7b7ab1e"), "recovery DTBO header"
    size = int.from_bytes(raw[32:36], "big")
    assert size == len(raw) - 64, "recovery DTBO entry length"
    lk_bytes = lk.read_bytes()
    overlay_bytes = board_dtbo.read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        recovery_input = Path(tmp) / "recovery-input.fdt"
        recovery_input.write_bytes(raw[64:])
        count = 0
        for node, props in EXPECTED.items():
            for name, value in props.items():
                assert get(recovery_input, node, name) is None, (
                    "working recovery input already contains LK property", node, name
                )
                assert get(candidate, node, name) is None, (
                    "candidate input pre-populates LK property", node, name
                )
                assert get(runtime, node, name) == value, (
                    "captured recovery runtime value changed", node, name,
                    get(runtime, node, name), value
                )
                assert name.encode() + b"\0" in lk_bytes, (
                    "LK property string missing", name
                )
                assert name.encode() + b"\0" not in overlay_bytes, (
                    "board DTBO also provides property", name
                )
                count += 1
    print(f"LK DRAM/EMI DT provenance: {count} properties absent from both inputs, "
          "present with expected values at runtime")


if __name__ == "__main__":
    if len(sys.argv) != 6:
        raise SystemExit("usage: audit_lk_dram_emi_dt.py candidate.fdt "
                         "recovery-dtbo runtime.dtb lk.img board-dtbo.img")
    main()
