# Factory CMDQ MDP initcalls — 2026-12-03

## Object-path resolution

Factory `.config` selects `MTK_CMDQ=y` and `MTK_CMDQ_MBOX_EXT=y`, while
`MTK_CMDQ_V3` and `MTK_FB` are unset. Those latter values do not explain the
factory `cmdq_init` and `cmdq_core_late_init` initcalls. In Xiaomi
`ruby-s-oss` comparison Kbuild, `drivers/misc/mediatek/Makefile` adds `mdp/`
under `CONFIG_MTK_CMDQ`; the MDP Makefile builds `mdp_driver.o` and
`cmdq_helper_ext.o` under `CONFIG_MTK_CMDQ_MBOX_EXT`.

The factory descriptors match this path:

| Function | Factory initcall entry | Factory descriptor line | Comparison source marker |
| --- | --- | ---: | --- |
| `cmdq_init` | level 4, callback `0xffffff8009271ee0` | 1452 | `mdp/mdp_driver.c:1452` |
| `cmdq_core_late_init` | level 7, callback `0xffffff8009271e2c` | 5132 | `mdp/cmdq_helper_ext.c:5098` |

The level, name, and line-number metadata for the first function are an exact
match. The core late-init marker differs by 34 lines, but its CFI target body
matches the candidate's logging and conditional-message path. This resolves
the earlier apparent need for `MTK_CMDQ_V3` or `MTK_FB`: the selected MDP path
is controlled by `MTK_CMDQ` and `MTK_CMDQ_MBOX_EXT`.

## `cmdq_init`

The CFI callback points to body `0xffffff8009c69668` (file offset
`0x1be9668`); the body ends at `0xffffff8009c69760`. Listing:
`cmdq-init-stock-disassembly-20261203.s`, SHA-256
`fd34265e26bca38720e659dc435bc34b1e01fcf970d980b672898eba557ec947`.

The no-argument init function returns an int in `w0`. The Image sequence is:

1. Emit the MDP “CMDQ driver init begin” log.
2. Call the virtual and platform MDP function setup helpers.
3. Register task-cycle callback pairs for group IDs 1 and 0, loading each
   callback pair from static storage at `0xffffff800a1cd5f8` and
   `+0x10`.
4. Call `platform_driver_register` at `0xffffff8008889768` with the driver
   object at `0xffffff8009e62d40`. On error, log and return `-ENODEV`.
5. Call the PM-notifier registration path. On error, log and return
   `-ENODEV`; otherwise emit the end log and return 0.

The sequence, error normalization and initcall level match comparison
`mdp_driver.c::cmdq_init`. The compared source file is Xiaomi `ruby-s-oss`,
not Blackview source; this bounded Image match applies to this function only.

## `cmdq_core_late_init`

The CFI callback points to body `0xffffff8009c69798` (file offset
`0x1be9798`); the body ends at `0xffffff8009c697dc`. Listing:
`cmdq-core-late-init-stock-disassembly-20261203.s`, SHA-256
`3a36f9ee46d0c2275340c3ade2b2688d21727ba8e5b54ae4dbfdd790f9cdaae9`.

The body emits the late-init begin message, reads a byte at
`0xffffff800a1d6018`, tests bit 1, emits the late-init end message only when
that bit is set, and returns 0 on either edge. This agrees with the comparison
source's unconditional `CMDQ_LOG` plus `CMDQ_MSG` gated by
`cmdq_core_should_print_msg()` (`cmdq_ctx.logLevel & BIT(CMDQ_LOG_LEVEL_MSG)`).
There is no visible call in this body to the optional DEVAPC callback; its
compile-time selection remains unset for the observed path.

## Active-tree change and remaining scope

Imported the Xiaomi comparison `drivers/misc/mediatek/mdp/` subtree and added
`obj-$(CONFIG_MTK_CMDQ) += mdp/` to the active MediaTek Makefile. The
`cmdq_drv_init` mailbox correction is separately recorded in
`cmdq-driver-init-image-review-20261203.md`. These changes restore the
observed initcall source graph but do not establish full MDP/CMDQ Image
equivalence. Other callbacks, platform tables, request/device paths, headers,
error unwinds, and transitive owner dependencies remain open. No build, test,
device operation, boot, or flash was performed.
