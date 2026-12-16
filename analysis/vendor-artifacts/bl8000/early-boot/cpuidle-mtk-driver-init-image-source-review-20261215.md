# BL8000 MediaTek cpuidle registration — Image/source review

## Authority and scope

Factory Image: `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
The exact embedded IKCONFIG is
`factory-image-ikconfig-embedded-20261215.config`, SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.
It enables `CPU_IDLE`, `DT_IDLE_STATES`, and
`ARM_MTK_NEW_ARCH_CPUIDLE`. Xiaomi's `drivers/cpuidle/cpuidle-mediatek.c`
was consulted only as a candidate source scaffold; the findings below are
anchored in the BL8000 Image and its data.

## Image evidence already present or exported

- `mtk_cpuidle_driver_init$1b991ed74fcc8df396e9a954cb256fc9`:
  `0xffffff8009c7f2c0`, Image offset `0x01bff2c0`; initcall data at
  `0xffffff8009d39ca8` is named
  `__initcall_54_162_mtk_cpuidle_driver_init6s` by factory KALLSYMS.
  Saved Ghidra export contains raw instructions, pseudocode, and references.
- `mtk_cpuidle_pm_drv_remove`: `0xffffff8008e2f6cc`; raw range and exact
  references are saved. `mtk_cpuidle_pm_drv_probe` begins at
  `0xffffff8008e2f6dc`; Ghidra has no Function object there, so the saved
  evidence is the bounded 14-instruction range, KALLSYMS boundary, and entry
  references rather than pseudocode.
- `mtk_regular_idle_state_enter` and `mtk_idle_state_enter` begin at
  `0xffffff8008e2f704` and `0xffffff8008e2f754`. The saved match table holds
  their CFI entry pointers `0xffffff800925678c` and `0xffffff8009256788`.
- Factory globals: `mtk_cpuidle_driver` at `0xffffff8009d303e8`,
  `mtk_cpuidle_pm_driver` at `0xffffff8009f1a3d0`, and
  `mtk_idle_state_match` at `0xffffff8009d31a88`.

The bounded read-only exports in this directory record the 0x3e8-byte
cpuidle descriptor, the platform-driver prefix and name pointers, both idle
state match entries, their strings and callback CFI targets. The cpuidle
descriptor has the factory `mtk_cpuidle` name, one `wfi` state (name and
description), exit latency 1, power usage `UINT_MAX`, target residency 1,
and state count 1. Its entry pointer resolves through KALLSYMS to the CFI
entry for `mtk_regular_idle_state_enter`. The match table contains
`mediatek,idle-state` → `mtk_idle_state_enter` and `arm,idle-state` →
`mtk_regular_idle_state_enter`. The platform-driver object's first callback
slots resolve to the CFI entries for the exact Image probe and remove bodies;
its name pointer resolves to `mtk_cpuidle_pm`.

Saved raw/pseudocode/xrefs also cover `mtk_regular_idle_state_enter`
(`0xffffff8008e2f704`) and `mtk_idle_state_enter`
(`0xffffff8008e2f754`). KALLSYMS resolves their direct targets to
`cpu_do_idle`, `cpu_pm_enter`, `arm_cpuidle_suspend`, and `cpu_pm_exit`; the
guarded callback address resolves to `mtk_lpm_pwr_conservation.cfi_jt`. The
regular handler's index-zero branch calls `cpu_do_idle()` and returns zero;
its nonzero branch wraps `arm_cpuidle_suspend(idx)` with CPU-PM enter/exit,
returning -1 on failure. The MediaTek handler calls PREPARE mode 0, selects
index zero on callback error, enters that state, then calls RESUME mode 1
with the effective index. A NULL callback selects index-zero idle. These
branches match the source's `CPU_PM_CPU_IDLE_ENTER` macro and callback flow.
The exact CFI guard sequence is compiler instrumentation, not a
source-written branch.

## Control-flow comparison and restoration

The active reconstruction lacked the Mediatek cpuidle registration unit,
Kconfig option, and Kbuild entry even though the factory Image contains the
initcall and the embedded config enables the driver option. Restored
`drivers/cpuidle/cpuidle-mediatek.c` from the closest available source
scaffold, then checked its bounded behavior against the factory Image:

- the init function registers the `mtk_cpuidle_pm` platform driver, iterates
  possible CPUs, duplicates the 0x3e8-byte driver descriptor, sets the
  per-CPU mask, parses DT idle states, initializes ARM idle ops, and registers
  one cpuidle driver per CPU;
- a nonpositive DT parser result becomes `-ENODEV` when zero; allocation,
  ARM-init and cpuidle-registration errors follow the Image cleanup/unwind
  edges. The register function's return is not checked before the CPU loop;
- `probe` loads `pdev->dev.platform_data`, returns `-ENODATA` for NULL or
  ERR_PTR, otherwise stores the pointed-to power-conservation callback and
  returns zero. `remove` clears that global and returns zero;
- the source's driver state and OF match tables agree with the exported
  factory data described above.

Added `ARM_MTK_NEW_ARCH_CPUIDLE` to `drivers/cpuidle/Kconfig.arm`, its object
line to `drivers/cpuidle/Makefile`, and `CONFIG_ARM_MTK_NEW_ARCH_CPUIDLE=y`
to the candidate BL8000 defconfig. No generated config, build, test, or
device operation was run.

## MTK menu governor registration edge

Factory `init_menu` is at `0xffffff8009c7f238` (body ends at
`0xffffff8009c7f2bf`). Its saved raw instructions and pseudocode show:
register the framebuffer notifier; if registration fails, log and return
that error; otherwise take the MTK menu lock, set `screen_on = true`, unlock,
call `mtk_cpuidle_framework_init()`, then return
`cpuidle_register_governor(&menu_governor)`. KALLSYMS resolves the helper
calls to blocking notifier registration, raw spin lock/unlock, and governor
registration. The called `mtk_cpuidle_framework_init()` at
`0xffffff8008e2eb44` is exactly one `ret`; its incoming call is from
`init_menu` at `0xffffff8009c7f284`.

The active tree contained only generic `governors/menu.c` and no MTK menu
source/config/build entry. Restored `governors/mtk_menu.c` and
`governors/mtk_menu.h` from the saved BL8000 source candidate, added
`CPU_IDLE_GOV_MTK_MENU` to `drivers/cpuidle/Kconfig`, its Kbuild rule to
`governors/Makefile`, and selected it in the candidate defconfig. The factory
Image confirms this init function and weak no-op framework call.

The framebuffer notifier callback at `0xffffff8008e2eb78` was then checked
against `governors/mtk_menu.c:48–84`. Image event 9 (`FB_EVENT_BLANK`) reads
the blank value: 4 (`POWERDOWN`) locks and sets `screen_on = false`; 0
(`UNBLANK`) locks and sets it true; other values and other events return zero
without changing the flag. The callback export and recorded references are
saved below. KALLSYMS labels its lock at `0xffffff800a64423c`, `screen_on` at
`0xffffff800a644240`, and callback CFI entry at `0xffffff8009265e74`; the
notifier data at `0xffffff8009f1a3b8` points at that CFI entry. The attempted
adjacent BSS byte export cannot read uninitialized storage, so this audit
does not claim the factory initial byte value of `screen_on` from Image data.
The state-selection and prediction path is compared below; the governor's
device-enable initializer remains to be checked.

## MTK menu governor reflection callback

The next bounded callback, factory `menu_reflect` at
`0xffffff8008e2f2c0` (body `0xffffff8008e2f2c0–0xffffff8008e2f303`), was
exported from the disposable copy of the saved Ghidra project. Its raw
instructions, pseudocode and direct entry references are in
`cpuidle-mtk-menu-reflect-ghidra-evidence-20261215.json`. The factory Image
SHA-256 is unchanged. KALLSYMS resolves its call at `0xffffff80082e27b4` to
`tick_nohz_idle_got_tick`, and calls at `0xffffff8008e2eb3c` / `0xffffff8008e2eb40`
to `mtk_idle_dump_cnt_in_interval` / `mcdi_heart_beat_log_dump`.

The Image stores the requested state index and `needs_update = 1` in the
per-CPU `menu_device`, calls `tick_nohz_idle_got_tick()` and stores its low
bit as `tick_wakeup`, then calls the two MTK diagnostic hooks. This matches
`governors/mtk_menu.c:564–578` and its `menu_device` field order. The incoming
reference at `0xffffff80092566d0` is the CFI entry for this callback; another
recorded DATA reference is not assigned a consumer here. No discrepancy or
source edit was found. This is static callback correspondence only; no idle
entry or diagnostic hook execution is inferred.

## MTK menu governor state selection

Factory `menu_select` is at `0xffffff8008e2ec40` (body ends at
`0xffffff8008e2f2bf`). A focused Ghidra export from the disposable copy of
the saved project contains 416 instructions, pseudocode and two recorded
entry references in `cpuidle-mtk-menu-select-ghidra-evidence-20261215.json`
(SHA-256 `686fe28eaa48cc55b31ae9bceeb4b4b23445b32c6672b2035886e63e0fbde724`).
Factory KALLSYMS labels this entry `menu_select$4798ad0fcab956075f827b1785ca3ded`;
its CFI entry is `0xffffff80092518b0`.

A read-only 0x90-byte data export beginning at `0xffffff8009da44f8` contains
both the generic `menu` governor and the factory `mtk_menu` governor. The
second object at `0xffffff8009da4540` has name `mtk_menu`, rating 100, and
callback pointers whose CFI entries resolve to MTK `menu_enable_device`,
`menu_select`, and `menu_reflect`. Thus the checked selection function is the
factory governor's registered `.select` callback, rather than an unrelated
same-named generic helper. Data export SHA-256:
`b6d157fabe1eb1beffa8568b03cc967a7c9fba9b083e015e29d9729a96b5b7e1`.

Compared with active `governors/mtk_menu.c:379–563` and its `menu_update()`
helper (`581–663`), the factory body follows the same state flow: update the
per-CPU prediction after reflection; special-case zero DMA-latency QoS;
measure the next timer/iowait bucket; apply the correction factor and
screen-off idle-hint override; use the typical-interval/variance estimator
when the all-CPU-idle predicate allows it; then select an enabled state by
target residency and latency, with the stopped-tick, polling and next-timer
adjustments controlling `stop_tick`. The active source's three `USE_*`
selection macros are defined, and these corresponding branches appear in
the factory body. No source discrepancy or patch was found in this
bounded function. This comparison does not establish a runtime prediction,
selected state, or tick decision. The broader governor enable/init path and
other cpuidle source closure remain open.

## MTK menu per-CPU enable initializer

Factory KALLSYMS identifies `menu_enable_device` at `0xffffff8008e2ebf8`,
immediately before `menu_select` at `0xffffff8008e2ec40`; its CFI entry is
`0xffffff80092525c8`, present in the `mtk_menu` governor's `.enable` slot in
the exported data above. Ghidra has no Function object at the exact start,
so this bounded read-only Listing contains raw instructions only:
`cpuidle-mtk-menu-enable-ghidra-range-20261215.txt`. There is no standalone
pseudocode or function-entry xref inventory for this address.

The checked range reads `dev->cpu`, computes that CPU's `menu_devices` slot,
zeros the state and interval fields, then writes twelve 32-bit factors with
value `0x2000` (`RESOLUTION * DECAY`, `1024 * 8`). It returns zero. This
matches `governors/mtk_menu.c:665–676`, `BUCKETS == 12`, and the `mtk_menu`
governor object's enable callback. No source discrepancy or patch was found.
The comparison does not prove that the governor's enable callback ran for any
CPU. KALLSYMS identities and the callback table establish the selected source
candidate; the missing Ghidra function object limits pseudocode/xref detail,
not the bounded instruction-to-source comparison.

Active-source SHA-256 values after this edit:

- `drivers/cpuidle/cpuidle-mediatek.c`:
  `3e433e40b860285b1d3f447800f203b0b27cf256a30e8d3fc3e3d3cfc687d584`
- `drivers/cpuidle/Kconfig.arm`:
  `d2f5019b49f7b95924aa1c0abe03f0dca9bf2aa2ce43ec0cf6e7a5d0ca80ad39`
- `drivers/cpuidle/Makefile`:
  `bc76845fb448503bdfa68ea12a70eac2862f192a4bbe507851a44a3a4a678bc0`
- `arch/arm64/configs/bl8000_initramfs_defconfig`:
  `fef699b525eedb91d974666a8ec4435da12557f23a87ecec04c7b2d693424d24`
- `drivers/cpuidle/governors/mtk_menu.c`:
  `0dfd7bbe3c0226973d9a871ed034d028cb07145ec0ee7d204373631b780cc904`
- `drivers/cpuidle/governors/mtk_menu.h`:
  `6e8e9a8c26ce745ecfcbfe98b59512c7ebd34df9883756aea731b175d720ed7a`
- `drivers/cpuidle/Kconfig`:
  `9097f26b88428209991924d5b5dd76394e12aa6284cd9ab6ad54b7e7d06d5bc3`
- `drivers/cpuidle/governors/Makefile`:
  `745171477b7f394d7cb7bc55033a2b685f44a2eff0ade32a9ca42f09bdd0fb8c`

The saved data exports are `cpuidle-data-tables-full-ghidra-export-20261215.txt`
(SHA-256 `a3a2e1324f3bf7be309891b848d2bd373eda809e8c5eb899acc7fbea8d894855`),
`cpuidle-idle-state-match-table-ghidra-export-20261215.txt` (SHA-256
`0856f3562f53c43a187502992105124b9373ef7461204dc662366419bd5470f3`), and
`cpuidle-string-targets-ghidra-export-20261215.txt` (SHA-256
`2a882f671175a5957c7ddbe69a954fcf4b59d008e9d324b8f48f4fbb66969e58`).
Their function/data links are indexed by factory Image SHA-256 and VA in
`image-export-index.json`.

Handler exports: `cpuidle-idle-state-handlers-ghidra-export-20261215.txt`
SHA-256 `15d6511bc0f03d95889f2f8be176fb592c589968546171a53fac03be310fd768`,
`cpuidle-idle-state-handlers-ghidra-xrefs-20261215.txt` SHA-256
`e715e4e5c563942a648e667cc6da289fb74c2e1dcdf88bcb52d9c1fd21aeb330`, and
`cpuidle-idle-handler-call-targets-kallsyms-20261215.txt` SHA-256
`e2e92a32486bfef8f1fd2d19c236a98186d7b8b9bdf4be07bab675a86a2e0d8e`.

MTK menu init exports: `cpuidle-mtk-menu-init-ghidra-export-20261215.txt`
SHA-256 `f2a8f773d08540c24cec9c5708fc54ac3d8be061b6a460e2ce1d78cf30aceeb7`,
`cpuidle-mtk-menu-init-ghidra-xrefs-20261215.txt` SHA-256
`62a27fe4cca7ad7c900baaa974110beae1a48bf680444ca2ac314291e4e0e654`, and
`cpuidle-mtk-menu-init-call-targets-kallsyms-20261215.txt` SHA-256
`bc6834e41b11d4d5f1deef7552d6e7774589f1bb476f81bdef7decc6da06e096`.

MTK menu notifier exports: `cpuidle-mtk-menu-fb-notifier-ghidra-export-20261215.txt`
SHA-256 `33d26af79944387315af5070138d8c91d70d3e4d8e509bdf90c835f18d954442`,
`cpuidle-mtk-menu-fb-notifier-ghidra-xrefs-20261215.txt` SHA-256
`ad72c69128616eae9e4210880ee9a3bdea5be594b144eaa1a5eb42b79a5e89bd`,
`cpuidle-mtk-menu-notifier-data-ghidra-export-20261215.txt` SHA-256
`fc0108363b2e3099bd1cff9e7fad35488a76660089619a993de7afd7fb762066`, and
`cpuidle-mtk-menu-notifier-data-kallsyms-20261215.txt` SHA-256
`95c33949265bee41b9c50364c3d766aa47eb9b6c16aabb6be467cb84f8a9b4da`.

Governor policy exports: `cpuidle-mtk-menu-select-ghidra-evidence-20261215.json`
SHA-256 `686fe28eaa48cc55b31ae9bceeb4b4b23445b32c6672b2035886e63e0fbde724`,
`cpuidle-mtk-menu-governor-data-ghidra-20261215.txt` SHA-256
`b6d157fabe1eb1beffa8568b03cc967a7c9fba9b083e015e29d9729a96b5b7e1`, and
`cpuidle-menu-policy-kallsyms-lookup-20261215.txt` SHA-256
`761815a0711ddad17751f2222f93a54cf050fb603d9ad60d1a3ab1ee618a6c38`.
The menu-reflect call-target lookup is
`cpuidle-menu-reflect-call-targets-kallsyms-20261215.txt` (SHA-256
`4d8ffc438bbf0978759f923fe3e637180454697caa509ebfddc1a53d20eee7eb`).
The bounded `menu_enable_device` Listing is
`cpuidle-mtk-menu-enable-ghidra-range-20261215.txt` (SHA-256
`cc37fab43c231ec8dd917899b6743237986d1ade1cf3d0fed55e0230dd875021`).

## Limits and next step

This establishes static Image/source correspondence only for the compared
registration, probe/remove, idle-handler, MTK menu `init_menu`, notifier,
reflection, selection and bounded device-enable slices, plus their examined
data tables. It does not prove that any initcall, platform probe, DT parser,
notifier, governor callback or idle operation ran successfully at runtime.
The active build now has the weak no-op definition in `mtk_menu.c`, matching
the factory one-instruction stub at `0xffffff8008e2eb44`; stronger
definitions in other MediaTek source directories are not selected by the
MT6877 top-level power Makefile. The compared governor callbacks match their
source at the stated scope; broader cpuidle init/probe and boot closure remain
open.

The next step is to continue a remaining Partial boot-critical source-closure
item from its factory-backed entry and retained exports. The existing MTU3
PHY provider/defer/retry chain is already source-closed at bounded static
scope; the unavailable final LK FDT/provider-list runtime state only blocks
historical first-defer attribution. This report does not close the wider boot
audit.
