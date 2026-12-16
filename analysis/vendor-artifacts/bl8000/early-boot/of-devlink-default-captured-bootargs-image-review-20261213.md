# Factory `of_devlink` default and captured bootargs — Image/source review

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Active source tree: `sources/linux-4.19.191-stock-reconstruction`.

## Selected evidence gap and Ghidra export

The saved Ghidra 12.2 project already had the `of_fwnode_add_links()` raw
listing; its incoming reference and pseudocode were not needed for this
one-byte default-value check. The missing facet was the initialized global
data. A single `-readOnly -noanalysis` export read eight bytes and references
at the KALLSYMS object `of_devlink`, Image offset `0x1e9c1e0`, Ghidra VA
`0xffffff8009f1c1e0`. Export:
`of-devlink-control-data-ghidra-20261213.txt`, SHA-256
`7c6c92b6bcbd6b87b5fb15db251f388e169764bbc49d9584dc5241bb6b9b5096`.
The bytes are `01 00 00 00 00 00 00 00`. Ghidra records an incoming read
reference from `0xffffff8008e74e30` (`ldrb w9,[x8,#0x1e0]`) in
`of_fwnode_add_links()` and a data reference from `0xffffff80093a0308`.
The existing raw listing
`of-fwnode-add-links-stock-disassembly-20261201.s` (SHA-256
`3ab71c54b8ee4db4a37baa275ac49e074d297360f95c3ccbb8f33efd2724b1f1`)
shows that the loaded byte controls the `cbz` at Image offset `0xdf4e34`:
zero returns without OF supplier parsing; nonzero enters the OF fwnode checks
and then `of_link_to_suppliers()`.

## Active-source and bootargs join

Active `drivers/of/property.c:1327–1339` initializes `static bool of_devlink
= true`, registers it with `core_param(of_devlink, of_devlink, bool, 0)`, and
returns early from `of_fwnode_add_links()` only when it is false. The
`core_param` macro in `include/linux/moduleparam.h:251–264` exposes the bool
as a core kernel parameter; active `init/main.c:599–602` passes the kernel
command line and `__start___param..__stop___param` table to `parse_args()`.
Thus a command-line override can change the default, so the initialized byte
alone does not settle a captured boot.

For the authenticated package base-plus-DTBO FDT
`lk-main-dtb-overlay0-20261130.fdt` (SHA-256
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`),
`/chosen/bootargs` is nonempty and contains no `of_devlink` token. The same is true of the same-run
post-LK factory capture `diagnostics/alpine-stock-20261125/live.dtb` (SHA-256
`335c89b66fe697eb462b7c58dfcea316b11b6e3667039b6c160d568c4c61c231`). Its
captured stock autoconf file
`stock-config-exact-autoconf-20261205.h` (SHA-256
`905b7089cece4bfc477032f9b4a6ad2a1b7413304ba64a8e89027d5ef417d2cb`)
sets `CONFIG_CMDLINE_FROM_BOOTLOADER` and leaves `CONFIG_CMDLINE_FORCE` and
`CONFIG_CMDLINE_EXTEND` unset. The existing
`early-init-dt-scan-callbacks-review-20261202.md` confirms that a nonempty FDT
command line is preserved by this configuration. These retained FDT/config
inputs therefore support the expected Image-default branch for the
2026-11-25 ordinary factory capture. The autoconf capture is not
cryptographically bound to the factory Image, so this is not a claim that the
parameter's runtime value was directly observed.

## Result and limits

The Image's static branch and initialized data agree with active source. The
retained FDT/config inputs support an enabled `of_devlink` default for the
2026-11-25 ordinary factory capture, subject to the config/Image provenance
limit above. This removes the missing command-line token from the static
input analysis; it does not establish that the T-PHY probe succeeded, a
provider record or device link was actually created, or that a historical
#103 run used the same final LK FDT/bootargs. No source discrepancy or patch
was found.
Static only; no build, test, config generation, device action, boot or flash.
