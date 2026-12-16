# Factory USB role/provider driver initcall order — 2026-12-13

## Result

The factory Image places the Type-C bridge, FUSB304 driver, MTU3 driver, and
MTK extcon driver registrations in this order:

1. `typec_mux_switch_driver_init`, device-initcall level 6, descriptor at
   Image offset `0x01cb9280`.
2. `fusb304_driver_init`, level 6, descriptor at `0x01cb9288`.
3. `mtu3_driver_init`, level 6, descriptor at `0x01cb93e0`.
4. `mtk_usb_extcon_init`, late-initcall level 7, descriptor at
   `0x01cb9e40`.

Active source has the corresponding registrations: explicit
`device_initcall(typec_mux_switch_init)`, built-in
`module_platform_driver(fusb304_driver)` and `module_platform_driver(mtu3_driver)`,
and `late_initcall(mtk_usb_extcon_init)`. In the active headers, built-in
`module_platform_driver` resolves through `module_init` → `__initcall` →
`device_initcall` → level 6. The Type-C Kbuild contains `mux_switch.o` before
`fusb304.o`, matching the pair's factory descriptor subsequence. Captured stock
config enables the corresponding Type-C mux, MTU3 dual-role, and extcon options.

This verifies factory driver-registration initcall order and active source
levels. It does **not** prove that any platform device was present at a given
initcall, that a probe succeeded, that the runtime Type-C provider existed
when a consumer queried it, or that a reconstructed binary will preserve the
factory's full intra-level linked order. No source patch was indicated.

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Descriptor inventory:
  `analysis/vendor-artifacts/bl8000/early-boot/initcall-descriptor-callbacks-20261201.md`,
  SHA-256 `e20a92bb181356806e0b8b30ed81c2c46c3f6182d1ddbe2b183a383acc7d9dc1`.
  It validates 1,030 decoded descriptor records against the 168,096-symbol
  KALLSYMS table. The specific callback addresses and descriptor locations are
  shown below.
- Captured stock config:
  `diagnostics/android-stock-boot-20261130/kernel-config.txt`, SHA-256
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`;
  relevant built-in selections include `CONFIG_MTK_USB_TYPEC_U3_MUX=y`,
  `CONFIG_EXTCON_MTK_USB=y`, `CONFIG_USB_MTU3=y`, and
  `CONFIG_USB_MTU3_DUAL_ROLE=y`.
- Active Makefiles: `drivers/misc/mediatek/typec/Makefile` SHA-256
  `eb29f25720ae14bbd9c94fe79fdb5e0d83d827c57e8257edc9bb8544bb4ce87c`;
  `drivers/misc/mediatek/typec/switch/Makefile` SHA-256
  `967ca5dc4961e9bcfe83c0d0d1f17d0e742aa8d042616061ee068caa6b05aaa6`;
  `drivers/misc/mediatek/extcon/Makefile` SHA-256
  `ff3bd5e68bda7783816287b5adf13ebbfc44195b5ce394d37892db84b7014607`.
- Active initcall macro definitions:
  `include/linux/module.h:83–87,120–124,130–141`,
  `include/linux/init.h:228–233`, and
  `include/linux/platform_device.h:227–230`.

## Factory descriptor/callback ledger

| Factory descriptor offset | Level | Callback VA / identity |
|---:|---:|---|
| `0x01cb9280` | 6 | `0xffffff80092723e4`, `typec_mux_switch_driver_init` CFI entry |
| `0x01cb9288` | 6 | `0xffffff8009271438`, `fusb304_driver_init` CFI entry |
| `0x01cb93e0` | 6 | `0xffffff8009272068`, `mtu3_driver_init` CFI entry |
| `0x01cb9e40` | 7 | `0xffffff8009271ad8`, `mtk_usb_extcon_init` CFI entry |

The descriptor table establishes call order at the linker-generated initcall
level. CFI target names are taken from the retained KALLSYMS-backed inventory;
they are not inferred from nearest-symbol arithmetic.

## Source mapping and limits

- `drivers/misc/mediatek/typec/Makefile` selects `switch/` under
  `CONFIG_MTK_USB_TYPEC_U3_MUX`; its child Makefile lists `mux_switch.o` then
  `fusb304.o`. The former uses `device_initcall`; the latter uses
  `module_platform_driver`.
- `drivers/usb/mtu3/mtu3_plat.c` registers through
  `module_platform_driver(mtu3_driver)`.
- `drivers/misc/mediatek/extcon/Makefile` selects `extcon-mtk-usb.o` under
  `CONFIG_EXTCON_MTK_USB`; the source registers through `late_initcall`.

The captured config is stock-device evidence but not cryptographically bound
to the Image. Exact built-object list and reconstructed intra-level link order
remain unverified because builds are outside the current static-audit stage.
Initcall order is driver-registration order only; platform-device creation,
probe completion, provider state, role events and ACM enumeration are separate
questions. No build, test, config generation, device action, boot, or flash was
performed.

## Active Kbuild relative-order cross-check (2026-12-13)

The earlier report left reconstructed intra-level link order unverified. The
active source makefiles and link scripts now establish the relative level-6
source order for these three drivers, conditional on their built-in selectors:

1. `drivers/Makefile` places `misc/` before the later `usb/` entries.
   `drivers/misc/Makefile` reaches `mediatek/`; its Makefile places `typec/`
   before `extcon/`. Under Type-C, `switch/` is selected, and its Makefile
   lists `mux_switch.o` before `fusb304.o`.
2. `drivers/usb/Makefile` places the MTU3 subdirectory under
   `CONFIG_USB_MTU3` after the preceding driver-tree entries, hence after the
   Type-C misc subtree.
3. `scripts/Makefile.build` places `real-obj-y` into each `built-in.a` in
   makefile order. `scripts/link-vmlinux.sh` whole-archives the ordered main
   built-in archive; `include/asm-generic/vmlinux.lds.h` keeps
   `.initcall6.init` inputs without sorting them. `device_initcall` and
   built-in `module_platform_driver` both emit level-6 descriptors.

The captured stock config and active candidate defconfig both enable the
relevant Type-C mux, FUSB304/Type-C path, and MTU3 built-in selectors. Thus
active Kbuild source order is consistent with the factory descriptor order:
Type-C mux wrapper → FUSB304 → MTU3. The MTK USB extcon is a level-7 late
initcall, so it remains after the level-6 group independently of directory
order.

Source identities for this comparison: top-level `drivers/Makefile`
`1e4f3bbe9bec13d995169148ec70ad59982ebba7be196fb647277b649ddcf92a`;
`drivers/misc/Makefile`
`8a8c6a1112124c6a2bbe7504df1fc02c13c33bb4fb56e61d6541271add7d74f1`;
`drivers/misc/mediatek/Makefile`
`8da68851fad316bfd7f4c002112b495011ea53bf10df897e01a8905384fd881f`;
Type-C Makefiles `eb29f25720ae14bbd9c94fe79fdb5e0d83d827c57e8257edc9bb8544bb4ce87c`
and `967ca5dc4961e9bcfe83c0d0d1f17d0e742aa8d042616061ee068caa6b05aaa6`;
USB Makefiles `7e77632bebc6b2e51ca4e5ce58aeed0e832189d4334f3305c9ca4fb15986bf2f`
and `03964d1dea10170ffe465cb439b2acf7ed62d57aeb953ebf88ef1b6968729ee2`;
`scripts/Makefile.build`
`9befcb318754bf27a2d537aa042ff88f553222edb99402fef2eb1ead2d6b3c46`;
`scripts/link-vmlinux.sh`
`2721a2db7a489aaabe344042b78a66a641ebbbf1251287bfe23870eda8f9dd20`;
and `include/asm-generic/vmlinux.lds.h`
`d5cfb9740859db51a219cf4206721ca1d6ac3299dfd227adbcbfbc1b160b4e47`.
The captured stock config SHA-256 is
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`; the
candidate defconfig SHA-256 is
`fd96c1d8f729bc1eb2fe4860aa1021b9331ae24824d2043b5a6cd0c0e759b69e`. Neither
config is cryptographically bound to the factory Image.

This establishes relative order from active Kbuild/linker source, not a
generated candidate archive or ELF section dump. No build was run, so resolved
post-edit `.config`, final object membership and actual candidate descriptor
addresses remain unverified. It also does not establish probe success or
runtime provider/role state. The USB role checklist row remains Partial.
