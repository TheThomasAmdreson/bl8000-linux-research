#!/usr/bin/env python3
"""Classify the active literal-compatible screening queue after source review."""

import argparse
import csv
from pathlib import Path


def disposition(path: str, compatible: str) -> tuple[str, str, str]:
	if path.startswith("/cpus/cpu@"):
		return ("ARM64 CPU/PSCI", "architecture-owned CPU binding",
			"build-independent-usb110-platform-base.sh: CPU topology, PSCI and enable-method assertions")
	if path.startswith("/reserved-memory/"):
		if path.endswith("ssmr-reserved-cma_memory"):
			return ("OF reserved-memory + SSMR", "shared DMA pool and trusted-memory phandle target",
				"build script: SSMR phandle/size; memory_ssmr.c parses memory-region; dynamic/fixed range audit")
		if "/reserve-memory-" in path or path.endswith("wifi-reserve-memory") or path.endswith("gps-reserve-memory") or path.endswith("consys-reserve-memory"):
			return ("OF reserved-memory allocator", "dynamic firmware/shared-memory reservation",
				"build script: size/alignment/alloc-range bounds; SCP/SSPM/MCUPM consumer keys where selected")
		return ("OF early memory reservation", "fixed firmware/carveout reservation; compatible is descriptive",
			"drivers/of/fdt.c early_init_dt_scan_reserved_mem; build script fixed-region range and overlap audit")
	if path.startswith("/iocfg_"):
		return ("MT6877 pinctrl", "SoC-specific IOCFG register window used by pinctrl data",
			"build script: exact compatible/range; pinctrl-mt6877.c IOCFG mapping; PINCTRL_MT6877/Kbuild")
	if path == "/eint@1000b000":
		return ("MT6877 pinctrl", "parent-owned EINT subnode parsed by name, not a platform match",
			"pinctrl-mtk-common-v2.c mtk_build_eint; exact range/phandle/config/Kbuild assertions")
	if path == "/emichn@10235000":
		return ("MediaTek EMI channel service", "fallback compatible for the selected EMICEN consumer",
			"emicen_old.c follows mediatek,emi-reg and maps one emichn window per channel")
	if path == "/memory-ssmr-features":
		return ("SSMR", "name-parsed trusted-memory feature node",
			"memory_ssmr.c SSMR_FEATURES_DT_UNAME lookup/name check and trusted_mem Kbuild assertions")
	if path == "/emiisu":
		return ("MT6877 EMI ISU", "selected SoC/common fallback match pair",
			"build script exact compatible pair, consumed property table, MEDIATEK_EMI source/Kbuild assertions")
	if path == "/emimpu@10226000":
		return ("MT6877 EMI MPU", "selected SoC/common fallback match pair",
			"build script exact compatible pair and protection properties; MEDIATEK_EMI source/Kbuild assertions")
	if path == "/toprgu@10007000":
		return ("MediaTek watchdog", "selected fallback watchdog compatible",
			"mtk_wdt.c match table, MT6877 watchdog register range and built-in config/Kbuild assertions")
	if path == "/scp_clk_ctrl@10721000":
		return ("SCP DVFS", "scalar syscon clock-control compatible parsed from the SCP DVFS node",
			"scp_dvfs.c scp_clk_ctrl phandle lookup; target provider and source/Kbuild assertions")
	if path == "/sys_timer@10017000":
		return ("MediaTek GPT", "generic/vendor timer binding with a fallback compatible",
			"timer-mediatek.c TIMER_OF_DECLARE; exact register/IRQ/config/Kbuild checks")
	return ("UNCLASSIFIED", "", "")


def main() -> None:
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("queue", type=Path)
	parser.add_argument("output", type=Path)
	args = parser.parse_args()
	with args.queue.open(newline="") as source:
		rows = list(csv.DictReader(source, delimiter="\t"))
	classified = [(row["path"], row["compatible"], *disposition(row["path"], row["compatible"]))
		      for row in rows]
	unclassified = [row for row in classified if row[2] == "UNCLASSIFIED"]
	assert not unclassified, unclassified
	with args.output.open("w", newline="") as output:
		writer = csv.writer(output, delimiter="\t", lineterminator="\n")
		writer.writerow(("path", "compatible", "owner", "disposition", "evidence"))
		writer.writerows(classified)
	print(f"classified {len(classified)} active paths / "
	      f"{len({row[1] for row in classified})} compatible strings")


if __name__ == "__main__":
	main()
