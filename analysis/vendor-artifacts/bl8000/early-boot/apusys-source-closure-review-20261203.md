# APUSYS source-closure review — 2026-12-03

## Factory Image and config evidence

The manifest-paired phone config enables `CONFIG_MTK_APUSYS_SUPPORT=y`,
`CONFIG_MTK_APUSYS_RT_SUPPORT=y`, `CONFIG_MTK_APUSYS_MDLA_SUPPORT=y`, and
`CONFIG_MTK_APUSYS_VPU=y`; it also enables `CONFIG_MTK_VPU_SUPPORT=y` and
`CONFIG_COMMON_CLK_MT6877_APU=y`. The active reconstruction currently selects
only the generic `MTK_APUSYS_SUPPORT` flag and the APU clock provider. The
active `drivers/misc/mediatek/apusys/` implementation tree had no source or
Kbuild before this review.

The exact factory initcall descriptor list contains:

| Level | Initcall | Descriptor VA | CFI callback VA |
|---:|---|---:|---:|
| 3 | `clk_mt6877_apu_init` | `0xffffff8009d382a0` | `0xffffff8009271308` |
| 6 | `apu_power_drv_init` | `0xffffff8009d38fc8` | `0xffffff8009271c30` |
| 6 | `reviser_init` | `0xffffff8009d38fd0` | `0xffffff80092723a8` |
| 6 | `mnoc_init` | `0xffffff8009d38fd8` | `0xffffff800927195c` |
| 6 | `mdw_init` | `0xffffff8009d38fe0` | `0xffffff800927214c` |
| 6 | `amms_init` | `0xffffff8009d39000` | `0xffffff80092719a0` |
| 7 | `mdla_mod_init` | `0xffffff8009d39de8` | `0xffffff80092723b8` |
| 7 | `vpu_init` | `0xffffff8009d39df0` | `0xffffff8009272230` |
| 7 | `apusys_devapc_init` | `0xffffff8009d39df8` | `0xffffff80092724a8` |

The level/name/source-line rows are in
`initcall-descriptor-callbacks-20261201.md`; matching full KALLSYMS for
`apusys_power_check` includes its body at
`0xffffff80089eab6c`, CFI entry at `0xffffff8009262dd8`, and exported-symbol
record `__ksymtab_apusys_power_check` at `0xffffff8009b9cf48`. The Image bytes
at function offset `0x0096ab6c` are `0x52800020, 0xd65f03c0`, AArch64
`mov w0, #1; ret`. ABI: `bool apusys_power_check(void)`; no arguments, true
return. The bounded listing is
`apusys-power-check-stock-disassembly-20261203.s`, SHA-256
`51e5e11d22404b3b46574e1b353d36b83c5da565cb815752c7c7bc7283d2014a`.
This direct binary body, KALLSYMS name, and export record establish a tiny
exact helper independent of any donor implementation.

## Active-source impact and restored helper

The active v2 provider has:

```c
#if defined(APU_IOMMU_INDEX) && \
    defined(IOMMU_POWER_CLK_SUPPORT) && \
    defined(CONFIG_MTK_APUSYS_SUPPORT)
#include "apusys_power.h"
#endif
```

Its MT6877 include chain defines `APU_IOMMU_INDEX=1` and
`IOMMU_POWER_CLK_SUPPORT`; the active defconfig defines
`CONFIG_MTK_APUSYS_SUPPORT=y`. The provider therefore needs this header and
the exported `apusys_power_check` implementation in the active build. The
header and symbol implementation were missing. Restored only this exact
Image-bounded function and its narrow Kbuild path:

- `drivers/misc/mediatek/apusys/power/2.0/apusys_power.h`
- `drivers/misc/mediatek/apusys/power/2.0/apusys_power_check.c`
- APUSYS directory Makefiles and the IOMMU include path

The function is deliberately the observed `return true` implementation for
this target. The Xiaomi `ruby-s-oss` tree also has a larger function whose
non-MT6885 branch returns true, but that tree is only a comparison aid and was
not used as source provenance. `sources/bl8000-linux-4.19` is likewise
documented in the project README as the misnamed Xiaomi worktree.

This closes one exported helper and the direct IOMMU include/link source gap;
it does **not** reconstruct the APUSYS power driver, VPU/MDLA, Reviser, MNOC,
MDW, AMMS, Device APC, their DT bindings, or the eight missing initcall bodies.
Those remain source/config closure gaps for factory parity. Their absence
does not by itself prove that Linux fails before USB or `/init`; factory probe
and #103 runtime reachability are not established here. No build, test,
device operation, or flash was performed.

## Initcall-entry slices

Captured stock config has `CONFIG_LTO=y`, `CONFIG_THINLTO=y`,
`CONFIG_LTO_CLANG=y`, and `CONFIG_CFI_CLANG=y`. This matters for the APUSYS
entry points: candidate source has `apusys_power_check()` gates in Reviser,
MDW, and VPU init, while the exact helper is constant-true in this Image.
Those gates are absent from the final callback bodies, consistent with
ThinLTO folding them away. This is a compiler/source-flow explanation, not
proof that the candidate source tree is correct.

Bounded callback bodies are retained in
`apusys-initcalls-stock-disassembly-20261203.s`. Factory KALLSYMS bodies and
observed behavior:

The listing is tied to Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35` and has SHA-256
`f95d59d19e5a4f136a0f2eee6c9ed86cf86598228112155d14a5b3543f26ee23`.

| Callback | Image body VA | Exact entry behavior |
|---|---:|---|
| `apu_power_drv_init` | `0xffffff8009c6981c` | Calls `__platform_driver_register` for driver object `0xffffff8009e64370`; returns its status. |
| `reviser_init` | `0xffffff8009c69c74` | Registers object `0xffffff8009e65840`; success returns 0; failure logs and returns `-ENODEV`. The LTO-folded true power gate is absent. |
| `mnoc_init` | `0xffffff8009c69cb4` | Reads `mnoc_log_level` at `0xffffff800a220904` for the conditional debug log, then registers object `0xffffff8009e65950`; registration failure logs and returns `-ENODEV`. |
| `mdw_init` | `0xffffff8009c69d5c` | Registers the platform driver, then platform device; device-registration failure logs, unregisters the driver, and returns `-ENODEV`. The true power gate is absent. |
| `vpu_init` | `0xffffff8009c6a2c0` | Allocates `0x168` bytes and stores the pointer at `0xffffff800a222560`; initializes an embedded reference field, calls `vpu_init_algo` at `0xffffff8008a2fc8c`, and has allocation/init cleanup paths before the remaining VPU setup/registration. |
| `apusys_devapc_init` | `0xffffff8009c6a8c0` | Clears pointer `0xffffff800a2225a0`, registers driver object `0xffffff8009e69628`, returns status. |
| `amms_init` | `0xffffff8009c6a9b4` | Registers driver object `0xffffff8009e6b890`; logs on failure and returns the helper status. |
| `mdla_mod_init` | `0xffffff8008a181a4` | Inlines the `mdla_init(NULL)` registration path: sets an initial error status, registers the driver, calls the exit cleanup on failure and returns `-1`; on success logs and returns 0. |

The callback rows remain tied to the exact level-6/7 descriptor and CFI
pointer table above. Candidate source spots were inspected only as comparison
material: `apu_power_driver.c`, `reviser_drv.c`, `mnoc_drv.c`, `mdw_drv.c`,
`vpu_main.c`, `dapc.c`, and `mdla_main.c` in the README-identified Xiaomi
worktree. The bounded call order/error branches are structurally consistent
with those sources after allowing for ThinLTO, but this does not establish
whole-driver parity, DT match/resource parity, or runtime execution. The
APUSYS owner source/Kbuild subtree is still absent except for the exact helper
added above. No Image callback was used as evidence of a successful probe.

An additional REA/Ghidra `analyze_function` request for
`apusys_devapc_init` at `0xffffff8009c6a8c0` exceeded the host's 450-second
tool-call deadline and returned no Evidence. The unchanged request was not
repeated. The saved bounded disassembly remains directly inspectable; this
timeout does not add semantic evidence or alter the source-closure findings.

## Device APC driver object and probe/remove flow

The factory KALLSYMS resolves `apusys_devapc_driver` at
`0xffffff8009e69628`, its OF-match table at `0xffffff8009ac8118`, and callback
CFI entries to bodies:

| Role | CFI entry | Body / ABI |
|---|---:|---|
| probe | `0xffffff800926f2ac` | `apusys_devapc_probe` at `0xffffff8008a3c480`; `int(struct platform_device *pdev)` |
| remove | `0xffffff800926f4f4` | `apusys_devapc_remove` at `0xffffff8008a3c674`; `int(struct platform_device *pdev)` |

Both CFI stubs branch directly to the named KALLSYMS body. The bounded Image
listing is `apusys-devapc-probe-remove-stock-disassembly-20261203.s`, SHA-256
`352ab801dc69096c8b0252100c6249d57a0574864ecaea5a0b9706ea13e5c79c`.

Image-observed `probe` order and ABI details:

1. `x0` is the platform device; `x19` is `&pdev->dev` (`pdev + 0x10`). The
   Image emits the entry log, reads `pdev->dev.of_node` at `pdev + 0x308`,
   and returns `-ENODEV` if it is null.
2. It checks singleton `0xffffff800a2225a0`; an existing instance returns
   `-ENODEV`. It calls `of_device_get_match_data(&pdev->dev)` and returns
   `-ENODEV` for no config match.
3. It calls `kmem_cache_alloc_trace` at `0xffffff80083ecddc` with size
   `0x40` and allocation flags `0x006080c0`, publishes the returned pointer
   in the singleton, stores match data at private `+0x38`, then maps resource
   index 0 into private `+0` with `of_iomap` (`0xffffff8008e77b14`). A
   missing mapping returns `-ENOMEM` after freeing and clearing the singleton.
4. It maps IRQ index 0 into private `+8`; `request_irq` uses the
   `apusys_devapc_isr` CFI callback (`0xffffff800926ee44`), the low four
   trigger bits from `irq_get_trigger_type` ORed with `IRQF_SHARED` (`0x80`),
   name `apusys-devapc`, and the private object as `dev_id`. The actual call
   target is `request_threaded_irq` at `0xffffff80082afde4` with a NULL thread
   function. A failed request is normalized to `-EFAULT`; the map, object,
   and singleton are unwound.
5. It sets the adjacent `enable_ke` and `enable_aee` integers at private
   `+0x10/+0x14` to 1. It reads config `irq_enable`; private `+0x18` receives
   1 when enabled, otherwise 0 and `disable_irq(irq)` is called. It invokes
   `apusys_devapc_start`, then calls `apu_power_callback_device_register`
   at `0xffffff80089eb688` with user ID 3 (`DEVAPC`),
   `apusys_devapc_start`, and NULL data. Registration
   failure is logged but is nonfatal. It zeroes the debug flag, initializes
   debugfs, stores private data at `pdev->dev.driver_data` (`+0xc8`), and
   returns 0.

`remove` obtains the private pointer from `pdev->dev.driver_data`, then
performs `free_irq(irq, private)`, `iounmap(reg)`, debug teardown, power
callback unregister for user 3, `kfree(private)`, clears the singleton, and
returns 0. There is no visible null guard on the stored private pointer.

This field map and the source flow are structurally consistent with the
comparison-only Xiaomi `drivers/misc/mediatek/apusys/devapc/dapc.c`, including
its `dapc_driver` fields and error handling. Its `apusys_power_check()` gate
is absent from the final Image body, consistent with the exact helper's
constant-true return under the captured LTO/ThinLTO config; this is not proof
of donor provenance or whole-file parity. The active reconstruction still
does not contain this driver.

The separate captured live stock DTB (`diagnostics/hardware/device-tree-live.dtb`,
SHA-256 `44f29a20fca188932955bf6db6ec6699462e32cd5aaf40ea0cc809b2f254d854`)
contains
`apusys_devapc@19064000`, compatible
`mediatek,mt6877-apusys_devapc`, `reg = <0x00 0x19064000 0x00 0x1000>`, and
`interrupts = <0x00 0x1ee 0x04>`. The embedded LK main DTB also contains this
node/compatible (SHA-256
`f98edb3ae5b5d973550e7736da13ade7b8dbbaa841d84e51dbd89c49f3b85882`). The live capture is from another boot and the embedded file
is not the final LK-passed FDT; neither proves that this driver probed during
#103. The exact #103 FDT and probe result remain unknown. No source was copied,
and no build, test, device operation, or flash was performed.

## MT6877 register configuration and IRQ/start paths

Factory KALLSYMS places `dapc_cfg_mt6877` at `0xffffff8009e6b130` and its
slave table at `0xffffff8009e6aa30`. The recovered 0x80-byte config has
`irq_enable=1`, `slv_cnt=47`, and CFI callbacks:

| Config offset | Field | Image value |
|---:|---|---|
| `+0x18` | `vio_mask` | `vio_mask_v1` CFI `0xffffff8009269254` |
| `+0x20` | `vio_sta` | `vio_sta_v1` CFI `0xffffff8009269130` |
| `+0x28` | `excp_info` | `excp_info_v1` CFI `0xffffff8009251e88` |
| `+0x30/+0x34` | APC control offset/value | `0xf00 / 0x80000100` |
| `+0x38/+0x3c/+0x40` | shift status/select/control | `0xf20 / 0xf30 / 0xf10` |
| `+0x44` | shift enable/done mask | `0x3` |
| `+0x48/+0x4c/+0x50` | debug registers | `0x900 / 0x904 / 0x908` |
| `+0x54/+0x58` | slaves per bank / max shift bit | `32 / 9` |
| `+0x5c..+0x78` | exception masks/shifts | domain `0x3f/0`, write `0x40/6`, read `0x80/7`, address `0xf00/8` |
| `+0x7c` | `ut_base` | `0x19021000` |

`apusys-devapc-mt6877-config-table-20261203.txt` contains the full decoded
config and all 55 32-byte slave records, including names and the sentinel. A
record-by-record comparison against the Xiaomi MT6877 candidate initializer
matched every field and string. This is corroboration only; the table values
were decoded from the Image. A notable boundary remains explicit: the table
has data records 0..54, but the Image config sets `slv_cnt=47`; the observed
`start` and ISR loops use `i < slv_cnt`, so they scan indices 0..46. Separate
`slv_irq`/status helpers reject only `i > slv_cnt`, allowing index 47. Records
48..54 are outside that checked range. Whether this reflects intentional
reserved entries or a stock off-by-one/unused tail is unresolved; no source
change was made. The decoded table artifact SHA-256 is
`9ed749a5429397851d8fbce596894a60dab58f3dee3bfb42d27a28c11901e8b2`.

The three short helper bodies are retained in
`apusys-devapc-config-helpers-stock-disassembly-20261203.s` (SHA-256
`25d1fb192a4ae135344b483e1ba0e8f0c5b38d7c08cc2855bd816677669bc878`).
They establish `vio_mask_v1(i) = 4*i`, `vio_sta_v1(i) = 0x400 + 4*i`, and
`excp_info_v1(d, ex)` returns `-EINVAL` for either NULL argument, otherwise
reads debug offsets `+0x48/+0x4c/+0x50` and extracts domain/write/read/high-
address fields into exception offsets `+0x0c/+0x04/+0x00/+0x08`; transaction
ID and address are stored at `+0x10/+0x14`. These register offsets and bit
fields match the MT6877 config table above.

The exact `apusys_devapc_start(void *data)` body is at
`0xffffff8008a3cff4` (CFI entry `0xffffff800926237c`). It reads the singleton
driver/config, writes `apc_con_vio` to `reg+apc_con`, then scans the bounded
slave list. For each non-sentinel record with `vio_irq_en`, it calls the
`vio_sta` callback and writes `1 << (i % 32)` to clear that status bit, then
calls `vio_mask`, reads the mask register, clears that bit, and writes it back
to unmask the slave IRQ. The function issues the observed `dsb st/ld` barriers
around MMIO, emits begin/end debug calls, and returns void. The order and
read/modify/write behavior match the comparison candidate's
`clear_vio_status()` followed by `slv_irq(i, true)`. Listing SHA-256:
`37558a04ad9a9109d6d89163a5f95645aaed179ec3aabfcfa6f3d0aef41bd640`.

The ISR ABI is `irqreturn_t apusys_devapc_isr(int irq_number, void *data)` at
`0xffffff8008a3c724`, CFI entry `0xffffff800926ee44`; full bounded listing
SHA-256 `5ce39e1c9cc4230247a3cea979c494dfe7390ba941bef93c9322962af8247d61`.
Its Image control flow is:

1. Check four status banks through `vio_sta_v1(0..3)` first; when all are
   zero, return `IRQ_NONE` before validating the supplied `data` pointer.
2. Validate driver/register (including error-pointer range), compare IRQ to
   the stored IRQ, and reject a zero IRQ; each rejection returns `IRQ_NONE`.
3. Zero the 24-byte exception record, call `disable_irq_nosync`, and start
   shift decoding. For shift bits `0..vio_shift_max_bit` inclusive, a set
   status bit invokes the inlined shift operation, polls `shift_con & mask`
   up to 100 reads, disables/clears the shift registers on success, calls
   `excp_info_v1`, and emits the decoded violation log. Timeout follows the
   logged `-EFAULT` path.
4. Scan the slave table using its `sys_idx < 0` sentinel and `i < slv_cnt`
   bound. For enabled entries with a set status, clear status, log the slave,
   mask its IRQ, apply the `enable_ke`/`enable_aee` exception path (including
   the AEE call when selected), and unmask the IRQ.
5. Emit the end debug call, `enable_irq(irq_number)`, and return
   `IRQ_HANDLED`.

These bounded flows and the static MT6877 table are structurally consistent
with the candidate `dapc.c`/`dapc_cfg.c`, including the unusual count/tail
boundary above. This does not establish that the IRQ fires or the driver
probes in #103, nor does it establish that the candidate is whole-file source
parity. Reconstructed the bounded MT6877 config slice in active
`drivers/misc/mediatek/apusys/devapc/dapc_cfg.c` and its `dapc.h`/
`dapc_cfg.h` layouts from the Image observations; the 55 table records were
cross-checked field-by-field against the candidate. These files are not yet
Kbuild-integrated because the consuming platform driver and its remaining
callbacks have not been reconstructed. No candidate driver code was copied;
no build, tests, device operation, or flash was performed.

## APUSYS power callback registry and DEVAPC lifetime

The factory `apu_power_callback_device_register` body is at
`0xffffff80089eb688` and `apu_power_callback_device_unregister` at
`0xffffff80089eb87c`; the bounded bodies are preserved in
`apusys-power-callback-reg-stock-disassembly-20261203.s` (SHA-256
`175e9c88fb7f9a141ab508d46000eea4eb752c3b33d5535d32c3e1f931f0fca8`).
The register ABI is `(enum apu_power_callback_user user,
void (*on)(void *para), void (*off)(void *para))`. It allocates a 0x28-byte node with user at +0, callback
pointers at +8/+0x10, and list node at +0x18; it initializes these fields,
locks `power_device_list_mtx` (`0xffffff800a21eb30`), appends to
`power_callback_device_list` (`0xffffff8009e64360`), and unlocks. Allocation
failure returns `-1`; success returns 0. Registration does not invoke either
callback. The same user enumeration used by the candidate assigns DEVAPC ID 3.

Unregister scans the global list for the first matching user before taking
the mutex, then removes and frees that node while holding the mutex. The
Image has no not-found guard before it derives and dereferences the list-node
address, and the pre-lock search leaves a scan/remove race. These are observed
factory behaviors; they must not be silently repaired in a reconstruction
that aims to preserve boot behavior. The DEVAPC probe treats registration
failure as nonfatal; remove invokes unregister before freeing its private
object, matching the callback node's stored `on` function pointer lifetime.

The exact `power_callback_caller(int power_on)` body starts at
`0xffffff80089eb094`; its actual body ends at `0xffffff80089eb1ec` (the
disassembly artifact header's broader symbol interval includes subsequent
adjacent power functions). Listing:
`apusys-power-callback-caller-stock-disassembly-20261203.s`, SHA-256
`b9a5f1e0a397bb63b3c42106505f7b5cbe187cba98cd2046321915bbaa0633ed`.
It traverses the same list without taking `power_device_list_mtx`, selects
the +8 callback for nonzero `power_on` or +0x10 callback for zero, skips NULL
callbacks, checks the indirect target through the kernel CFI slow path, and
calls it with one argument set to NULL. Thus the registration is operationally relevant:
the power transition invokes the DEVAPC `start` callback on the on path and
has no off callback for this client. List mutation and traversal are not
serialized by the same lock at the call sites visible in these bodies; that
concurrency/lifetime detail is preserved as an audit finding. Candidate
APUSYS power code is only a comparison for the surrounding call context; the
callback ABI/layout and registry behavior above come from the factory Image.

This closes the callback node layout and function ABI needed by the
DEVAPC probe/remove slice, but not the rest of APUSYS power management,
call-site ordering, or the full driver/Kbuild closure. No build, test, device
operation, or flash was performed.

### HAL dispatcher command route map

The `hal_config_power` body is bounded by KALLSYMS at
`0xffffff80089efddc..0xffffff80089f1044`. Its saved listing SHA-256 is
`3ef27dffb704ab6ec9ffe573032cf9f7d73c69a2afcda9b5457cc0c5c51de334`.
It accepts a three-register ABI `(command, user, param)` and checks a
14-entry halfword relative jump table at `0xffffff8009ac61e0`. Each signed
halfword is scaled by four and added to the common base `0xffffff80089efe54`.
Decoded Image targets are:

| Selector | Image target |
|---:|---:|
| 0 | `0xffffff80089f0108` |
| 1 | `0xffffff80089efe54` |
| 2 | `0xffffff80089f050c` |
| 3 | `0xffffff80089f05fc` |
| 4 | `0xffffff80089f0414` |
| 5 | `0xffffff80089f0640` |
| 6 | `0xffffff80089f0680` |
| 7 | `0xffffff80089f062c` |
| 8 | `0xffffff80089f06f4` |
| 9 | `0xffffff80089f04b0` |
| 10 | `0xffffff80089f06b8` |
| 11 | `0xffffff80089f00b0` |
| 12 | `0xffffff80089f0424` |
| 13 | `0xffffff80089eff98` |

The named `apusys_power_on/off` callers pass selectors 1 and 2 respectively.
Selector 9 enters the regulator/QoS/clock cleanup block documented below.
Two exact `power_callback_caller` callsites at
`0xffffff80089eb48c` and `0xffffff80089eb530` pass `(selector=12,user=0,param=NULL)`
to the dispatcher. The selector-12 target is `0xffffff80089f0424`; its body
copies selected words from the global block at `0xffffff800a21edb4` and
formats a 128-byte stack buffer via Image `snprintf` (`0xffffff8009237cd4`).
The formatted string is then logged; exact format-field interpretation
remains open.
The examined on/off and callback caller bodies contain no selector-9 call;
the broader KALLSYMS caller census is not complete, so selector-9 runtime
reachability remains open.
The remaining selector targets still need branch-by-branch helper and caller
reconciliation; no source enum names are assigned from a donor tree.

### HAL selector 1/2 direct helper census

The selector-1 path has conditional direct calls to factory KALLSYMS bodies:
`dump_voltage` (`0xffffff80089f39d8`), `buck_control`
(`0xffffff80089f1ec8`, at one visible site arguments are `(user, 2)`),
`set_power_mtcmos` (`0xffffff80089f2984`, with a stack value initialized to
1), `enable_apu_device_clock` (`0xffffff80089f49d4`),
`enable_apu_vcore_clksrc` (`0xffffff80089f3ff8`),
`enable_apu_conn_clksrc` (`0xffffff80089f4044`), `acc_init`
(`0xffffff80089f4334`), `rpc_power_status_check`
(`0xffffff80089f2128`), `enable_apu_device_clksrc`
(`0xffffff80089f4514`), `disable_apu_device_clksrc`
(`0xffffff80089f4d10`), `pm_qos_register` (`0xffffff80089f2f20`), and
`prepare_apu_clock` (`0xffffff80089f3bbc`). This is a direct-call census,
not an unconditional linear order: branches and return checks select which
calls execute. The caller also performs MMIO through a base saved in APUSYS
global state, with explicit `dsb ld/sy` barriers; the exact register values
are retained in the bounded listing.

Selector 2 checks the selected user's counter at global array
`0xffffff800a21ed64 + 4*user`; for users 0..2, a nonzero count enters a
bounded 50-iteration polling/log path. It calls
`disable_apu_device_clock(user)` (`0xffffff80089f4af0`), then
`set_power_mtcmos(user, &zero)` (`0xffffff80089f2984`); conditional cleanup
also calls `buck_control(user, 0)` (`0xffffff80089f1ec8`). On success it
decrements global state at `0xffffff800a21eed0`. These addresses, arguments,
and conditional branches come from the exact Image listing, not from inferred
MT6877 source labels. The dedicated helper listings are
`apusys-hal-set-mtcmos-stock-disassembly-20261203.s` (SHA-256
`ae34875d32760a30df57d5f8aab41cfb7a4444382add0fbcb17b10907b5e35e2`),
`apusys-hal-buck-control-stock-disassembly-20261203.s` (SHA-256
`8a86fc689ab2ffb104095c8545eb181acc4aed674e4b32eb596090294d090c3e`), and
`apusys-hal-disable-device-clock-stock-disassembly-20261203.s` (SHA-256
`9718a8b2ab2f41d78f0dd56c79030b5560ae55bc403ec18c238440b45ad2f91c`).
The main dispatcher listing is
`apusys-hal-config-power-stock-disassembly-20261203.s` (SHA-256
`3ef27dffb704ab6ec9ffe573032cf9f7d73c69a2afcda9b5457cc0c5c51de334`).
The helper bodies and any lower hardware/register sequencing they call remain
to be audited before reconstructing a complete APUSYS power source.

### `set_power_mtcmos` exact ABI and RPC path

The bounded helper is `int set_power_mtcmos(enum DVFS_USER user, void *param)`
at `0xffffff80089f2984..0xffffff80089f3020`; it reads the enable word from
`*param`. For user indices 0..2 the Image indexes the four-word table at
`0xffffff8009ac621c`, whose decoded values are `{2,3,6,0}`. Other user values
follow separate fallback paths; do not extend that 0..2 mapping to them.

The Image uses state bytes `force_pwr_on` (`0xffffff800a21eed4`) and
`force_pwr_off` (`0xffffff800a21eed8`), state word `conn_mtcmos_on`
(`0xffffff800a21edac`), and RPC MMIO base pointer
`g_APU_RPCTOP_BASE` (`0xffffff800a21ee58`). In the enable path, when the
connection state flag requires setup, it calls `enable_apu_conn_clksrc`,
`enable_apu_mtcmos(1)`, `rpc_power_status_check(0,1)`, and
`enable_apu_conn_vcore_clock`, then sets the connection state fields. For a
supported device user with no prior error, it enables that device's clock
source, polls RPC status register `g_APU_RPCTOP_BASE + 0` for bit 31 to clear
(at most 50 reads with the Image's delay), then writes
`domain_idx | BIT(4)` to `g_APU_RPCTOP_BASE + 8`. It retries
`rpc_power_status_check(domain_idx, enable)` at most three times; the failure
edge disables that device clock source and returns an error.

In the disable path for supported users, it submits `domain_idx` to the same
FIFO register and polls the same bit-31-ready state, then disables the device
clock source and restores the domain's default clock. RPC status checking is
retried up to three times. When the connection shutdown state requests the final
stage, it disables APU MTCMOS, checks the RPC/SPM transition, updates RPC
control/sleep-request registers, disables the connection clock source, and
restores the default connection clock. These MMIO writes/readbacks and
barriers are visible in the saved bounded listing; exact timeout/unwind
branches should be reconstructed from that listing, not simplified from this
summary. The helper agrees in broad CFG shape with the BL8000 MT6877 candidate
`hal_config_power.c`, used only as a comparison aid. No hardware actions were
run.

### `rpc_power_status_check` poll and validation

Factory body `int rpc_power_status_check(int domain_idx, unsigned int mode)`
is bounded at `0xffffff80089f2128..0xffffff80089f25a4`; listing SHA-256
`b6b3b2b90a0d2f68f9f785ff7011b164aa9751b9fad4f2aa4a661a36836c3c27`.
It directly reads the initial SPM value from `g_APU_SPM_BASE + 0x670`
(`g_APU_SPM_BASE` pointer `0xffffff800a21eea8`), then reads RPC status at
`g_APU_RPCTOP_BASE + 0x44`. (`check_spm_register` is called on diagnostic
failure paths, not for this initial sample.) The bit under inspection is
`1 << domain_idx`. For domain 0 and nonzero mode, the polling source is SPM;
otherwise it is RPC status. Mode 1 waits for the selected bit to clear; other
modes wait for it to set. The loop allows 50 rounds and calls `udelay(10)`
between pending reads.

After the bit transition, domain 0 receives additional consistency checks:
mode 0 requires the full RPC status word to equal `0x2`; mode 1 requires
`0x3`; modes other than 2 require the SPM value to equal RPC bit 0. It also
rejects a status with nonzero upper bits when the selected polling value
equals the RPC value. Timeout records power-failure state, calls
the `check_spm_register` and `check_if_rpc_alive` diagnostic helpers, then returns `-1`;
post-transition consistency failures run the same diagnostic helpers and
return `-1`. Exact logger/AEE edges and status variables are in the raw
listing. This establishes helper semantics, not that any particular mode or
domain was reached during attempt #103.

The diagnostic helpers used on those error edges are bounded in
`apusys-hal-spm-rpc-diagnostic-helpers-stock-disassembly-20261203.s` (SHA-256
`8981efaf5a06b50cfff2c04c18267ee2e4e652d57fb9256d550f8933b4d2a7a3`).
`check_spm_register` at `0xffffff80089f25a4` reads SPM offsets `+0x670`,
`+0x178`, and `+0xeec`, with logging gated by the power log level. The normal
status-check sample at `+0x670` is performed inline by
`rpc_power_status_check`; it does not call this diagnostic helper first.
`check_if_rpc_alive` at `0xffffff80089f2664` reads RPC `+4`, temporarily ORs
`0xe8000000`, reads it back, clears the upper six bits with `0x03ffffff`, and
returns whether the observed upper-bit field equaled `0xe8000000`. Both are
static diagnostic behavior; no powered hardware state was sampled.

### `enable_apu_mtcmos` clock wrapper

Factory body `enable_apu_mtcmos(int enable)` is bounded at
`0xffffff80089f3aa8..0xffffff80089f3bbc`; listing SHA-256
`21f87d34711db8235c15cf043307cf6de40df540f4e0e4a9a34624aa265b9032`.
It uses the clock pointer stored in KALLSYMS object `mtcmos_scp_sys_vpu`
(`0xffffff800a21f000`). For nonzero enable, it calls `clk_prepare`, then
`clk_enable`; a failed enable unprepares the clock and returns the enable
error. For zero, it calls `clk_disable` then `clk_unprepare` and returns 0.
On an error it logs and returns the saved error. This wrapper confirms the
connection MTCMOS path's clock-framework operations but does not establish
the actual power-domain electrical state or regulator sequencing.

### APUSYS clock-source secure-call slice

The clock-source wrappers are bounded from the factory Image and their raw
listings are `apusys-hal-enable-vcore-conn-clksrc-stock-disassembly-20261203.s`
(SHA-256 `65d4bcc44a6ca3fd4dee4afb6a7168baf940aaff4554d241a2c03275fa347daf`),
`apusys-hal-enable-device-clksrc-stock-disassembly-20261203.s` (SHA-256
`0e7b690b1b2c9ec13e35610c4d21c22b09a08a8e8d6a4caf0225194e71441acb`), and
`apusys-hal-disable-device-clksrc-stock-disassembly-20261203.s` (SHA-256
`4745cfe59676842920b07dff94f1d96d815c4232f38bbe2b2b72f75478ea8741`).

`enable_apu_vcore_clksrc` (`0xffffff80089f3ff8..0xffffff80089f4044`) first
checks two global words at `0xffffff800a21eb20` and `0xffffff800a21ea9c`.
When its branch condition is met it calls the logging helper; the loop is
bounded by the `0xffffff800a21ea9c` threshold and returns zero. No clock or
SMC operation is visible in this body.

`enable_apu_conn_clksrc` (`0xffffff80089f4044..0xffffff80089f4334`) obtains
two clock handles from the objects at `0xffffff800a21f008` and
`0xffffff800a21f028`, then runs `clk_prepare` and `clk_enable` on each with
error cleanup. Its two visible `__arm_smccc_smc` calls use `x0=0xc2000526`,
`x1=1`, `x2=3` then `4`, `x3=1`, `x4..x7=0`; the stack argument at `sp+0`
points to a zeroed result word at `sp+0x18`. The result word is checked and
logged, subject to the global log threshold. This proves the SMC function ID,
register arguments, result storage and call order; it does not prove symbolic
SIP/APUPWR names or hardware meaning. In this wrapper the return accumulator
combines the two clock-enable return values; the SMC result is separately
reported and does not overwrite that accumulator.

`enable_apu_device_clksrc(user)` (`0xffffff80089f4514..0xffffff80089f4954`)
accepts `user` in `w0` and only has an in-range branch for values 0, 1 and 2;
other values take the error/log path. The body selects clock-handle objects
at `0xffffff800a21f010`, `+0x18`, and `+0x20`, performs prepare/enable with
unwind, and dispatches secure calls with the same function ID `0xc2000526`,
`x1=1`, `x3=1`, zero `x4..x7`, and a stack result pointer. The observed
`x2` values are selected by the branch: user 0 issues `0`, user 1 issues `1`,
and user 2 issues `2`. Preserve this exact branch map in source
reconstruction; it must not be replaced by donor enum names without
resolving the callsite sequence. The code checks/logs secure result words and
unwinds clock state on errors.

`disable_apu_device_clksrc(user)` (`0xffffff80089f4d10..0xffffff80089f4f94`)
uses the same SMC function ID and maps users 0, 1, 2 to `x2=0,1,2`, while
`x1=1`, `x3..x7=0`; it supplies the same stack result-buffer pointer form as
the enable wrapper. It calls the secure service before disabling the selected clock handles in
reverse order with `clk_disable` and `clk_unprepare`; per-user SMC result words
are checked and logged. Invalid users take the error path. This establishes
the factory's secure-call ABI slice, not the secure firmware implementation
or boot-time reachability of any user branch.

### Buck control and voltage helper edge

KALLSYMS resolves the repeated target `0xffffff80089f1044` in
`buck_control` to `set_power_voltage`, a separate function following the
dispatcher, rather than back into `hal_config_power`. Its exact bounded
listing is `apusys-hal-set-power-voltage-stock-disassembly-20261203.s` (SHA-256
`aa5a416e3ae177cf328398aadcde705450a992a13df5e0b55a345e168eb5d16a`). The
helper ABI is `(user, u32_pair*)`; it reads selector from `*pair` and value
from `pair+4`. A signed selector greater than 2 is rejected/logged. Selector
2 compares the value with four words at `0xffffff8009e64c50..0xffffff8009e64c5c`,
maps a match to indices 1..4, then calls `config_vcore(user,index)` at
`0xffffff80089f3890`; unmatched values select an index through a separate
flag-controlled branch. Other selectors return success immediately for a
negative value, otherwise call `config_normal_regulator(user,value)` at
`0xffffff80089f3508`, then `voltage_constraint_check()` at
`0xffffff80089f6a80`.

`buck_control(user, control)` at `0xffffff80089f1ec8` builds these pairs on
its stack and conditionally routes them through `set_power_voltage`; it also
has explicit SPM MMIO updates at `g_APU_SPM_BASE+0xeec` using masks `~0x25`
and `0x24`, with `dsb ld/sy`. It aggregates helper return values and calls
`dump_voltage` with a stack word initialized to 1000. The Image proves this
control flow and constants, but not the units or physical rail meaning of
the opaque pair values. Full buck listing SHA-256:
`8a86fc689ab2ffb104095c8545eb181acc4aed674e4b32eb596090294d090c3e`. The
underlying helpers `config_vcore`, `config_normal_regulator`,
`voltage_constraint_check`, and `dump_voltage` still require individual
source-level reconstruction before this path is complete.

The two config helpers have now been bounded. `config_normal_regulator`
(`0xffffff80089f3508..0xffffff80089f3890`; listing SHA-256
`865f0ffb332020492a8e129699d81e9f51b08e50607c37e47abe774c734087a4`)
accepts `(user, target)` and obtains devinfo index 183, taking bits 20..21
to adjust its requested value. It chooses a regulator handle from global
slots `0xffffff800a21efd0` for user 0 or `0xffffff800a21eff0` for user -1;
other users take an error path. It calls Image `regulator_set_voltage`
(`0xffffff80086f03dc`) and, when that succeeds, `regulator_set_voltage_time`
(`0xffffff80086f0d60`), then updates a per-user cached value at
`0xffffff800a21eff8` or `+0xffc`. It computes a delay from the prior/new
value, then calls `__udelay` using the computed wait (bounded at 200 us on
the observed high-value branch); exact bounds and error paths are in the listing.
The values occupy the regulator API's min/max arguments; this does not
establish a physical rail label.

`config_vcore` (`0xffffff80089f3890..0xffffff80089f3904`; listing SHA-256
`360e256bc69a6f99ff53adea86df76dbd88b6a27dc57e5ac12a4247e6e0f4d89`)
indexes an 0x50-byte per-user request at `0xffffff800a21eee0 + 0x50*user`
and calls `mtk_pm_qos_update_request(request,index)`. The debug-level branch
logs the supplied index; the normal path returns zero. PM-QoS request
initialization and the table contents still need tracing.

### HAL regulator/clock initialization and release blocks

The dispatcher Image CFG contains a bounded first-time setup block at
`0xffffff80089f0398..0xffffff80089f03f0`: it calls `prepare_regulator(2, dev)`,
then `prepare_regulator(-1, dev)`, then `prepare_regulator(0, dev)`; after all
three return zero it calls `pm_qos_register()`, then
`prepare_apu_clock(dev)`, and sets byte `0xffffff800a21ed60` to 1 only after
clock preparation succeeds. Each regulator/clock error edge branches to the
dispatcher epilogue with the current error. No local reverse-unwind calls
appear on these immediate error edges, so partially acquired resources may
remain in globals; their later lifetime is not resolved here.

A cleanup route selected directly by command 9 enters
`0xffffff80089f04b0..0xffffff80089f0508` and calls
`buck_control(0,0)`, waits using the Image's rate-derived delay, calls the
log-only `unprepare_apu_clock`, then `unprepare_regulator(0)`,
`unprepare_regulator(-1)`, `unprepare_regulator(2)`, `pm_qos_unregister()`,
and clears the byte at `0xffffff800a21ed60`. This closes the static selector
route; which runtime caller issues selector 9 remains to be established.

### APUSYS regulator acquisition and gate lifecycle

The four regulator wrappers have separate raw listings: `prepare_regulator`
(`0xffffff80089f3020..0xffffff80089f3128`, SHA-256
`8780cf65d8ad597634d0a5373506d478cc784ef98bf82085962df79593a25d24`),
`enable_regulator` (`..0xffffff80089f325c`, SHA-256
`f9ce4f2ae33b04c49192061b0c9f86b41cab94c52f0045d3be9a53166201307b`),
`disable_regulator` (`..0xffffff80089f3390`, SHA-256
`0dab6fd23135ea309a390c5bcdda026b6c51da46c2bf26be794d6f8224930591`), and
`unprepare_regulator` (`..0xffffff80089f3508`, SHA-256
`24a8ebaf6b6f8820d5fdbf1bdf0ea158edd30ba47efc793eed9bef737331d2a7`).

The Image string operands identify three regulator names: `vvpu` for user 0,
`vsram_apu` for user -1, and `vcore` for user 2. Their handles are stored at
`0xffffff800a21efd0`, `+0xff0`, and `+0xfd8` respectively. User 1 and all
other values are rejected. `prepare_regulator(user,dev)` calls the Image
`_regulator_get` path, stores its result (including error pointers), logs an
error result and returns its encoded error; invalid user returns `-EINVAL`.

`enable_regulator(user)` and `disable_regulator(user)` call the regulator
framework on the selected stored handle, propagate/log errors, and after a
successful transition execute a rate-derived `__delay`; missing handles
return `-ENOENT`. `unprepare_regulator(user)` serializes `regulator_put`
under the mutex at `0xffffff8009e180c8`, clears the corresponding handle
slot, then logs. The exact branch and error edges remain in the four raw
listings. This identifies regulator names from the Image's own string table,
but the selected user branches and electrical timing must still be matched
against the dispatcher/caller path before claiming boot-time behavior.

### APUSYS PM-QoS request removal

`pm_qos_unregister()` (`0xffffff80089f2f90..0xffffff80089f3020`; listing
SHA-256 `100cb8cb0e367472aa1c78447b14fc27c57a3b19129cac3941b30c569355e09c`)
uses the same three gates and request addresses as registration. For each
enabled gate it calls `mtk_pm_qos_update_request(request,16)` and then
`mtk_pm_qos_remove_request(request)`. It returns void and does not clear the
gate bytes in this body.

### Regulator mode selector

`config_regulator_mode(user, mode)` (`0xffffff80089f3904..0xffffff80089f39d8`,
listing SHA-256 `1057f1d986c855925f42be6f6b143dc67215beb473276e412d544a1eaa5e0aeb`)
accepts mode values 0 or 1; values >=2 log and return `-1`. The valid path
requires `user==0`, selects regulator handle `0xffffff800a21efd0`, and calls
`regulator_set_mode(handle, mode+1)`. It saves/returns that result and then
executes an `__delay` using a value derived from a global rate word. Other
users log and return `-1`. Neither regulator mode enum labels nor rail name
are inferred from this wrapper.

### APUSYS voltage diagnostics and constraint check

`dump_voltage(struct result*)` (`0xffffff80089f39d8..0xffffff80089f3aa8`,
listing SHA-256 `604197f8dafd351ae01fae58df334a8597ab41d30239fb65b344ab6777185a9b`)
reads regulator handles from global slots `0xffffff800a21efd0`, `+0xfd8`,
and `+0xff0` with `regulator_get_voltage`; invalid/error pointers produce
zero for that slot. It reads a divisor from `result+0`, substitutes 1 when
zero, divides the three readbacks by it and stores them at `+4,+8,+0xc`.
The caller-owned structure is therefore at least 16 bytes. At elevated log
level it logs the first two unscaled readbacks.

`voltage_constraint_check(void)` (`0xffffff80089f6a80..0xffffff80089f6c08`,
listing SHA-256 `95107c0bc8af9d3a148f08e12e36b8ce354368f6bc79e80ffb68920840c8ccf1`)
zeros a local result structure, sets divisor `0x000b71b0`, and calls
`dump_voltage`. It checks the three normalized fields against
`0x000b71b0`, with an additional special-case comparison of the last field
to `0x000c3500`; selected constraint violations pass through `___ratelimit`
and may issue `aee_kernel_warning_api_func`.
The function returns void; it is a diagnostic check, not a voltage setter.
The raw listing preserves each exact relational edge; no rail names or
physical units are inferred here.

### APUSYS clock handle preparation

`prepare_apu_clock(dev)` (`0xffffff80089f3bbc..0xffffff80089f3df8`, listing
SHA-256 `7a7d168dec0c096ec6258ebc854615ebeaac76af17af0892c4d7c04eb5bee597`)
calls `devm_clk_get(dev, name)` nine times. It stores the returned values,
including error pointers, at `0xffffff800a21f000` in 8-byte steps through
`+0x40`. The observed names in order are `mtcmos_scp_sys_vpu`,
`clk_top_dsp_sel`, `clk_top_dsp1_sel`, `clk_top_dsp2_sel`,
`clk_top_dsp5_sel`, `clk_top_ipu_if_sel`, `clk_top_mainpll_d4_d2`,
`clk_top_univpll_d4_d2`, and `clk_top_univpll_d6_d2`. Failed lookups are
logged, set the returned status to `-2`, and do not stop later lookups; the
function returns the accumulated status. The device-managed release belongs
to the devres path, not a local unwind visible here.

### Clock-provider closure for the nine handles

The factory live DT's nine `<clocks>` specifiers resolve as follows. The
`clock-names` strings are consumer-side lookup labels; they are not the
provider output names. In particular, the vendor labels `clk_top_dsp5_sel`
and `clk_top_ipu_if_sel` do not mean provider outputs named `dsp5_sel` and
`ipu_if_sel`.

| Consumer label | Provider phandle | Provider ID | Exact output represented in Image tables |
|---|---:|---:|---|
| `mtcmos_scp_sys_vpu` | `0x39` SCPSYS | `0x14` (20) | `PG_APU` power-domain clock |
| `clk_top_dsp_sel` | `0x47` topckgen | `0x55` (85) | `dsp_ck`, parent `dsp_sel` |
| `clk_top_dsp1_sel` | `0x47` topckgen | `0x56` (86) | `dsp1_ck`, parent `dsp1_sel` |
| `clk_top_dsp2_sel` | `0x47` topckgen | `0x57` (87) | `dsp2_ck`, parent `dsp2_sel` |
| `clk_top_dsp5_sel` | `0x47` topckgen | `0x58` (88) | `dsp4_ck`, parent `dsp4_sel` |
| `clk_top_ipu_if_sel` | `0x47` topckgen | `0x59` (89) | `dsp7_ck`, parent `dsp7_sel` |
| `clk_top_mainpll_d4_d2` | `0x47` topckgen | `0x03` (3) | `mainpll_d4_d2` |
| `clk_top_univpll_d4_d2` | `0x47` topckgen | `0x16` (22) | `univpll_d4_d2` |
| `clk_top_univpll_d6_d2` | `0x47` topckgen | `0x1d` (29) | `univpll_d6_d2` |

Phandle `0x39` is `mediatek,mt6877-scpsys` at `0x10006000`; phandle `0x47`
is `mediatek,mt6877-topckgen` at `0x10000000`. The exact Image clock-table
extract in `clock-evidence/tables.json` contains factor outputs IDs 85–89,
including `dsp4_ck` and `dsp7_ck`, and the corresponding mux records. The
active `clk-mt6877.c` has matching entries; prior text claiming that `dsp5_sel`
and `ipu_if_sel` were absent was a false positive caused by treating the
consumer labels as provider names. Topckgen's APUSYS clock closure is now
statically matched.

The remaining source gap is the SCPSYS provider. Exact Image
`clk_mt6877_scpsys_probe` at `0xffffff80086ca5f0` iterates 21 records in
`scp_clks` at `0xffffff8009e067a8` (stride `0x30`), constructs/registers the
clock objects and adds a one-cell OF clock provider. Record ID `0x14` is
`PG_APU` (domain index 10), which explains the APUSYS consumer label
`mtcmos_scp_sys_vpu`. The Image's match table is at
`0xffffff8009a5c178` and its driver initcall is level 3-sync at
`0xffffff8009d38370`. Reconstructed generic `drivers/soc/mediatek/mtk-scpsys.c`
does not match `mediatek,mt6877-scpsys`; this is a real reconstruction gap.
Existing platform-driver snapshots show `10006000.power-controller` bound to
`clk-mt6877-scpsys`, corroborating the factory binding in those captured
boots. This does not establish that the APUSYS work callback executed in #103.

The gate-object path is now bounded further. `mt_power_gate_ops` at
`0xffffff8009a5c0a8` points to `pg_prepare` (`0xffffff80086c753c`),
`pg_unprepare` (`0xffffff80086c7cd8`), and `pg_is_enabled`
(`0xffffff80086c7a4c`); the CCF ops object has no other non-NULL slots in the
observed first 24 bytes. These callbacks use the record's index at
`hw+0x28` to select one of 21 `syss` records at `0xffffff8009e06b98`, stride
`0x28`. `syss[10]` is named `SYS_APU` and points to `APU_sys_ops` at
`0xffffff8009e07070`. Its first four callback pointers resolve in order to
`APU_sys_prepare_op` (`0xffffff80086c97a8`), `APU_sys_unprepare_op`
(`0xffffff80086c97b0`), `APU_sys_enable_op` (`0xffffff80086c97b8`), and
`APU_sys_disable_op` (`0xffffff80086c97d4`); the fifth is shared
`sys_get_state_op` (`0xffffff80086c9160`; CFI entry
`0xffffff800926896c`). `enable_subsys(id,1)` dispatches the ops vector's
`enable` slot (`APU_sys_enable_op`). The `pg_unprepare` path dispatches
`disable_subsys(id,0)` to the `unprepare` slot and reaches
`disable_subsys(id,1)` to dispatch `APU_sys_disable_op`. Thus the
APUSYS clock prepare/unprepare path maps statically to `PG_APU` → `SYS_APU` →
these exact callbacks. Listing
`mt6877-scpsys-power-gate-stock-disassembly-20261203.s` has SHA-256
`e710a6049bfb2045c85a818e94122b0598d171a15bb4c1064e170f07807d8bf4`;
the 21 raw domain records are in the table dump cited above. Electrical and
runtime execution remain separate questions.

The APU operation bodies clarify the physical edge. `APU_sys_prepare_op` and
`APU_sys_unprepare_op` are each `mov w0,#0; ret`. `APU_sys_enable_op` calls
`spm_mtcmos_ctrl_apu_pwr(1)`, ignores its return and returns zero.
`spm_mtcmos_ctrl_apu_pwr(enable)` uses the SCPSYS SPM base held at global
`0xffffff800a184d20`. On enable it clears bits 2 and 5 at base+`0xeec`, sets
bit 0 at base+`0x670`, polls base+`0x178` until bit 5 is set, then writes
`0x0f`, `0x37`, and `0x7fffe` to +8 of the mapped APU-vcore, connection-1,
and connection-2 bases held at globals `0xffffff800a184d48/0xd50/0xd58`.
On its zero branch it clears bit 0 at base+`0x670`. Exact bounded listings:
`mt6877-apu-sys-power-on-stock-disassembly-20261203.s` (SHA-256
`0c7fb6d9af5dc2c64cdfbd6103f4efa522455ac5956ba994d9ada3f7c761814c`) and
`mt6877-apu-sys-callbacks-stock-disassembly-20261203.s` (SHA-256
`d3200f290f9fc12db4b560014e5308d8a0cbb9e27b397cd98b13090d4103d070`).
This proves the Image's register writes and poll, not the physical meaning of
every bit/value or that APUSYS invoked the path in #103.

The shared state callback is now fully bounded and compared with the
comparison source. `sys_get_state_op(struct subsys *sys)` is the direct body at
`0xffffff80086c9160..0xffffff80086c91e8` (CFI entry
`0xffffff800926896c`), ABI `int(sys*)`; listing SHA-256
`c604cdf1fa2167e8706bc3910b0d3b17c5b5bc6ab4fbe8b4f385d13d86367533`. It
loads signed status offsets from `sys+0x0c/+0x10`. If both differ from -1, it
reads `*(u32 *)(spm_base + offset)` at both offsets; if either is -1, it
instead reads the fixed `spm_base+0xef0` and `spm_base+0xef4`. It ANDs each
read with `sys->sta_mask` (`+0x08`) and returns 1 only when both masked values
are nonzero. For `SYS_APU`, both offsets are `0x178`, so it reads the same
status word twice and tests bit `0x20`. This matches Xiaomi's
`sys_get_state_op` source flow, now independently confirmed by Image.

### APU power-gate prepare/unprepare order

The exact `pg_prepare` and `pg_unprepare` bodies in
`mt6877-scpsys-power-gate-stock-disassembly-20261203.s` were traced through
their CCF helper calls. Both take `struct clk_hw *hw`, recover the enclosing
0x30-byte power-gate object (`pre_clk1 +0x18`, `pre_clk2 +0x20`, domain ID
`+0x28`), and hold the global MTCMOS lock across the sequence. `pg_prepare`
first calls the domain state callback. If already on, it skips the domain
power and bus-protection callbacks but still processes clock lists. Otherwise
it processes `pre_clk1` normal then low-power names, enables domain power via
`enable_subsys(id, 1)`, processes `pre_clk2` normal then low-power names, and
calls `enable_subsys(id, 0)`. On success it releases only the temporary
low-power entries from `pre_clk2` then `pre_clk1`; normal entries stay enabled
for the prepared clock. Each list walks at most ten pointers and stops at its
first NULL. A missing clock lookup is logged and terminates that list without
returning an error. A failed `clk_prepare` or `clk_enable` returns that error
after unlocking; the Image shows no rollback of earlier successful entries on
that failure path.

`pg_unprepare` similarly checks state and skips domain callbacks if already
off. It temporarily enables low-power entries for both lists, calls
`disable_subsys(id, 0)` when the domain is on, disables `pre_clk2` normal and
low-power entries, calls `disable_subsys(id, 1)`, and finally disables
`pre_clk1` normal and low-power entries. The Image ignores return values from
these disable-side operations. Failure while acquiring temporary low-power
clocks exits through unlock; because the CCF unprepare callback has a void ABI,
that error is not propagated to its caller, and no rollback of an already
acquired low-power entry is visible. This confirms the order visible in the
comparison source without assuming that source is the factory source.

For `PG_APU`, exact `scp_clks` data points `pre_clk1` at `apu_cg` and has a
NULL `pre_clk2`. At `0xffffff8009e06708`, the first two `cg_list.cg[]`
entries are `dsp_sel` and `dsp7_sel`, followed by NULLs; its ten low-power
entries are all NULL. Therefore the static Image path prepares/enables those
two clocks before the APU power-on callback and leaves them enabled until the
unprepare path powers APU down and releases them. This is static call/data
flow only; it does not establish that #103 entered the path.

### Domain dispatcher and callback-list side effects

The same Image listing bounds the common dispatchers. `enable_subsys(id,
action)` rejects IDs above 20 with `-EINVAL`, reads `allow[id]` and returns 0
without side effects if disabled, then takes the MTCMOS lock. Action 1 calls
the selected domain's `enable` callback; action 0 calls `prepare`. It emits a
WARN path for a nonzero callback result, unlocks, then for action 0 walks the
registered power-gate callback list forward and calls each non-NULL
`after_on(id)` hook. It returns the domain callback result.

`disable_subsys(id, action)` has the same ID/allow checks. For action 0 it
first walks the registered callback list in reverse and invokes non-NULL
`before_off(id)` hooks, then takes the MTCMOS lock. Action 0 dispatches
`unprepare`; action 1 first calls the subsystem software-clock check and then
dispatches `disable`. It warns on callback error, unlocks and returns that
error. All 21 `allow[]` words at `0xffffff8009e05ad0` are 1 in the Image.
Consequently `PG_APU` transitions invoke these dispatcher/list side effects
if reached: prepare's action-0 call reaches APU's no-op `prepare` callback
and then `after_on` hooks; unprepare's action-0 call runs `before_off` hooks
and then APU's no-op `unprepare`. This is static control flow; the runtime
callback-list contents and #103 invocation are unknown.

### Static callers and callback records

A 4-byte-aligned direct-branch scan of the exact Image found four `BL`
call-sites to `register_pg_callback` (`0xffffff80086c1e78`). Each was checked
in its enclosing KALLSYMS function; no additional direct call was found.
The call ABI passes a `struct pg_callbacks *` in `x0`. The static records
have the list head at `+0x00/+0x08`, `before_off` at `+0x10`, `after_on` at
`+0x18`, and `debug_dump` at `+0x20`.

| Caller / call-site | Record VA | Image-non-NULL hooks |
|---|---:|---|
| `mtk_iommu_probe`, `0xffffff800873a4d8` (guarded by global `total_iommu_cnt == 1`) | `0xffffff8009e1be08` | before `mtk_iommu_pg_before_off` (`0xffffff800873c8dc`); after `mtk_iommu_pg_after_on` (`0xffffff800873cee4`); debug `mtk_iommu_pg_debug_dump` (`0xffffff800873d48c`) |
| `md_cd_get_modem_hw_info`, `0xffffff800899fd78` (two global bit-2 gates precede call) | `0xffffff8009e5ff10` | debug `md1_subsys_debug_dump` (`0xffffff800899ef6c`) |
| `smi_register`, `0xffffff8008a5fa80` | `0xffffff8009e6ed68` | before `smi_subsys_before_off` (`0xffffff8008a60450`); after `smi_subsys_after_on` (`0xffffff8008a605e4`) |
| `ISP_probe`, `0xffffff8008afb490` | `0xffffff8009e78398` | before `cam_subsys_before_off` (`0xffffff8008b07414`); after `cam_subsys_after_on` (`0xffffff8008b07418`); debug `cam_subsys_debug_dump` (`0xffffff8008b0741c`) |

These are Image-resident records and static call paths, not proof that any
caller ran or registered its record in #103. They do identify likely
`after_on`/`before_off` side effects on an APU domain transition when these
drivers are active. The list's runtime order and actual debug-dump invocation
remain unresolved.

`register_pg_callback` itself is bounded at
`0xffffff80086c1e78..0xffffff80086c1ef8`, ABI
`struct pg_callbacks *register_pg_callback(struct pg_callbacks *cb)` with `cb`
in `x0`; exact listing SHA-256
`1b8aa1e7c99d485223ff33d9dc588dcd6e26b89fe3ade8380fcb56f4597867a0`. It
takes the global callback-list spinlock, initializes `cb->list` as a
self-linked list head, checks the add operation, inserts the record at the
head of `pgcb_list`, unlocks and returns the same `cb` pointer. Thus, once
registered, `after_on` forward traversal visits newer registrations first,
while `before_off` reverse traversal visits older registrations first. The
actual registration/probe order still cannot be derived from these static
call-sites alone.

### IOMMU hook selected by `SYS_APU`

The callback census exposed a direct cross-subsystem path. Exact Image data
at `iommu_mtcmos_subsys` (`0xffffff8009e1ba30`) is the two-word vector
`{7, 10}`. `SYS_DISP` is index 7 and `SYS_APU` is index 10, so the second
IOMMU controller is associated with the APU domain. The IOMMU callback record
at `0xffffff8009e1be08` is registered from `mtk_iommu_probe` only when global
`total_iommu_cnt` equals 1. The function materializes the counter base in
`x21` as `0xffffff800a186000`; the count is at `[x21+0x254]`, VA
`0xffffff800a186254`. After inserting the per-device IOMMU list node, it
increments this global counter, then tests it at `0xffffff800873a4c0..
0xffffff800873a4d8`. Therefore the callback is registered for the first
successfully initialized controller, not based on a field in the probe
object. This agrees with the candidate source's `total_iommu_cnt == 1`
branch; the Image remains authoritative.

Immediately after the optional callback registration, the Image calls
`mtk_iommu_power_switch(data, false, "iommu_probe")` at
`0xffffff800873a4e8` (target body `0xffffff8008736df0`) and logs a notice on
nonzero return, then emits the probe summary. The reconstructed source has
the same ordering under `MTK_IOMMU_LOW_POWER_SUPPORT` at
`drivers/iommu/mtk_iommu_v2.c:4562-4568`. This means the factory path attempts
to power down each IOMMU after registration, including the first controller;
for controller 1, the registered callback is what later brackets SYS_APU
power transitions. The static call path does not prove the probe succeeds or
that hardware accepts this power-off request during #103.

Image `mtk_iommu_pg_after_on` at `0xffffff800873cee4` loops over both
controllers, compares this vector to the dispatched subsystem ID, and for a
match obtains that controller's provider data. For APU (`sys=10`) this
selects controller 1. If its data pointer is null the callback logs and
continues; otherwise it checks power-control support, takes the controller
register lock and restores state only when its `poweron` flag was false.
`mtk_iommu_pg_before_off` at `0xffffff800873c8dc` uses the same map; for a
matching, powered-on controller it waits for outstanding ISR references,
backs up registers, then clears its power flag. Bounded hook listing SHA-256
`a7407c87fa57f735c0b79d364d05d0f6faabb700575eaf02faac5a129f69878e`.
This establishes that a reached `PG_APU` transition can also restore/back up
IOMMU1 state if its hook was registered and provider data exists. It does not
prove that `mtk_iommu_probe`'s guard passed or that the APU clock was prepared
in #103. These hook bodies were compared against Xiaomi's same-named
implementation as a logic aid; the complete helper-level source parity is
still open.

Factory initcall rows are in `initcall-descriptor-callbacks-20261201.md`;
clock table extraction and probe addresses are in `clock-evidence/`. The
next source task is to recover the non-APU callback semantics and complete the
provider registration/error path against the Image before restoring a provider.

### Image-derived SCPSYS subsystem table

Decoded the `syss` table itself from the exact Image at
`0xffffff8009e06b98`; records are `0x28` bytes. This is direct Image evidence,
not an import from the Xiaomi comparison tree. The target's in-memory layout
is observed as `name* +0x00`, `sta_mask +0x08`, signed status offsets at
`+0x0c/+0x10`, SRAM power-down/ack bits at `+0x14/+0x18`, bus-protection mask
at `+0x1c`, and ops pointer at `+0x20`.

| Index | Name | Status registers / mask | SRAM bits | Ops vector |
|---:|---|---|---|---:|
| 0 | `SYS_MD` | `0xef0/0xef4`, `0x00000001` | 8/12 | `0xffffff8009e06ee0` |
| 1 | `SYS_CONN` | `0xef0/0xef4`, `0x00000002` | 8/12 | `0xffffff8009e06f08` |
| 2 | `SYS_ISP0` | `0xef0/0xef4`, `0x00000200` | 8/12 | `0xffffff8009e06f30` |
| 3 | `SYS_ISP1` | `0xef0/0xef4`, `0x00000400` | 8/12 | `0xffffff8009e06f58` |
| 4 | `SYS_IPE` | `0xef0/0xef4`, `0x00000800` | 8/12 | `0xffffff8009e06f80` |
| 5 | `SYS_VDEC` | `0xef0/0xef4`, `0x00001000` | 8/12 | `0xffffff8009e06fa8` |
| 6 | `SYS_VENC` | `0xef0/0xef4`, `0x00004000` | 8/12 | `0xffffff8009e06fd0` |
| 7 | `SYS_DISP` | `0xef0/0xef4`, `0x00040000` | 8/12 | `0xffffff8009e06ff8` |
| 8 | `SYS_AUDIO` | `0xef0/0xef4`, `0x00200000` | 8/12 | `0xffffff8009e07020` |
| 9 | `SYS_ADSP_DORMANT` | `0xef0/0xef4`, `0x00400000` | 8/12 | `0xffffff8009e07048` |
| 10 | `SYS_APU` | `0x178/0x178`, `0x00000020` | 0/0 | `0xffffff8009e07070` |
| 11 | `SYS_CAM` | `0xef0/0xef4`, `0x00800000` | 8/12 | `0xffffff8009e07098` |
| 12 | `SYS_CAM_RAWA` | `0xef0/0xef4`, `0x01000000` | 8/12 | `0xffffff8009e070c0` |
| 13 | `SYS_CAM_RAWB` | `0xef0/0xef4`, `0x02000000` | 8/12 | `0xffffff8009e070e8` |
| 14 | `SYS_CSI` | `0xef0/0xef4`, `0x40000000` | 8/12 | `0xffffff8009e07110` |
| 15 | `SYS_MFG0` | `0xef8/0xefc`, `0x00000001` | 8/12 | `0xffffff8009e07138` |
| 16 | `SYS_MFG1` | `0xef8/0xefc`, `0x00000002` | 8/12 | `0xffffff8009e07160` |
| 17 | `SYS_MFG2` | `0xef8/0xefc`, `0x00000004` | 8/12 | `0xffffff8009e07188` |
| 18 | `SYS_MFG3` | `0xef8/0xefc`, `0x00000008` | 8/12 | `0xffffff8009e071b0` |
| 19 | `SYS_MFG4` | `0xef8/0xefc`, `0x00000010` | 8/12 | `0xffffff8009e071d8` |
| 20 | `SYS_MFG5` | `0xef8/0xefc`, `0x00000020` | 8/12 | `0xffffff8009e07200` |

All 21 bus-protection-mask fields are zero in the Image. `SYS_APU` is the
special row: it reads the secondary/XPU status register at `0x178` for both
status offsets, uses mask `0x20`, and has no SRAM bits. This independently
supports the earlier `PG_APU` index-10 relation. Xiaomi's `clk-mt6877-pg.c`
uses the same field model and names, which is useful to interpret the decoded
layout; its register constants and operation bodies remain comparison-only
until checked against the Image. The row table narrows reconstruction, but
does not close the provider source: all callback destinations are now named,
but non-APU callback behavior plus the complete clock registration/error
paths and source/Kbuild integration still need Image-based recovery.

The next extraction pass decoded all 105 ops-vector entries from the Image.
Each entry is a CFI jump-table address whose first instruction is an
unconditional AArch64 `B`; the destination is now included in
`mt6877-scpsys-domain-ops-stock-20261203.tsv` (SHA-256
`8d05cfffd95d83f055eed6c06a6ece7fd1530d4ab59d24cdb040a5c02945df93`). The
hash-guarded decoder is `analysis/scripts/extract_bl8000_scpsys_domains.py`.
It also decodes the `allow[]` gate at `0xffffff8009e05ad0`; all 21 entries are
1, including `SYS_APU`, so the static dispatcher does not suppress any domain
callback on the allow-table branch.
For all domains, slot 4 resolves to the shared state body
`0xffffff80086c9160`. For `SYS_APU`, slots 0–3 resolve to the already bounded
four APU callbacks. All 84 domain-specific destinations resolve to named
KALLSYMS bodies in the exact Image; the bounded KALLSYMS range is retained in
`mt6877-scpsys-domain-callback-kallsyms-20261203.txt` (SHA-256
`4475cff48515ced317348957d98af17afab14c471ce0c02be484e783fc26a0a8`). Their
names and entry addresses are now established, while full function bounds and
behavior for the non-APU domains remain to be recovered.

### Power-gate clock constructor ABI

The exact Image constructor `mt_clk_register_power_gate` is bounded at
`0xffffff80086c8950..0xffffff80086c8a50`; listing SHA-256
`f2454801b15c9bc81879b792a15b516e1e963271346f8a7aca01e016e923910a`.
Observed ABI matches the comparison declaration:
`struct clk *fn(const char *name, const char *parent_name,
struct cg_list *pre_clk1, struct cg_list *pre_clk2, enum subsys_id pd_id)`
(`x0..x4`). It allocates `0x30` bytes, initializes the gate object's
pre-clock pointers at `+0x18/+0x20` and domain index at `+0x28`, constructs a
stack `clk_init_data` with the exact name, zero or one parent, and
`mt_power_gate_ops` at `0xffffff8009a5c0a8`, points `clk_hw.init` (`+0x10`) at
that stack object, and calls `clk_register(NULL, &pg->hw)` at
`0xffffff80086b3c48`. Allocation failure returns `ERR_PTR(-ENOMEM)`; a
registration error frees the gate object and passes the error pointer back.
This agrees with Xiaomi `clk-mt6877-pg.c`'s constructor and helps recover the
Image ABI/layout, but it does not establish the remaining callback semantics
or full provider parity.

`unprepare_apu_clock()` (`0xffffff80089f3df8..0xffffff80089f3e34`, listing
SHA-256 `5e4d1206a80e853b4f24edd918b596c70df216edda69474d664140fc26799a6c`)
has no clock API operation: it only emits a debug log when the APUSYS log
level is at least 3 and returns. This is an Image fact even though the symbol
name suggests a teardown helper.

### ACC secure initialization calls

`acc_init()` at `0xffffff80089f4334..0xffffff80089f4514` has raw listing
`apusys-hal-acc-init-stock-disassembly-20261203.s` (SHA-256
`36a9ad0f2db0a6c76d6b5a68edb2c89536d8a6fc59f22c6929b5b3fe354a7adb`). It
issues five `__arm_smccc_smc` calls with function ID `0xc2000526`; `x1=0`,
`x3..x7=0`; and `x2` in order `3,0,1,2,4`. Each call passes a stack result
word at `sp+0x18`, checks it, and logs a nonzero result, but continues to the
next operation. The function's final return register is the `x0` result from
the fifth SMC. This proves the secure-call sequence and error-reporting
behavior only; it does not name the SIP service operation or establish that
this helper ran during #103.

### Device clock gate helpers

`enable_apu_device_clock(user)` at `0xffffff80089f49d4..0xffffff80089f4ab4`
(listing SHA-256 `68d7558aca06ee2f550640193ac5a9c4523bc58040fc8fe8789f43aba2df596b`)
has explicit cases 0, 1, and 2. Case 0 stores `0xffffffff` to the word at
`*(u64*)0xffffff800a21ee90 + 0x108`; case 1 uses
`*(u64*)0xffffff800a21ee98 + 0x108`; case 2 uses
`*(u64*)0xffffff800a21eea0 + 8`. Each write is followed by `dsb sy` and
returns zero. Other user values log and return `-1`. The Image shows these
MMIO writes; it does not identify their register names or clock-tree meaning.

`disable_apu_device_clock(user)` at `0xffffff80089f4af0..0xffffff80089f4b5c`
(listing SHA-256 `9718a8b2ab2f41d78f0dd56c79030b5560ae55bc403ec18c238440b45ad2f91c`)
checks that `user < 3` and only performs gated logging for valid/invalid
inputs. No MMIO write, CCF call, or state update is present in this body.

### APUSYS PM-QoS request registration

`pm_qos_register()` (`0xffffff80089f2f20..0xffffff80089f2f90`; listing
SHA-256 `0e9426e261df114c8f57b50a9f4ef76e5944958f60f7cbf80ce558833f6b3ec3`)
conditionally calls `mtk_pm_qos_add_request` at `0xffffff80086cf500` for
three request objects at `0xffffff800a21eee0`, `+0xf30`, and `+0xf80`.
Each call passes QoS class 5 and initial value 16. The corresponding gates
are bytes at `0xffffff8009e64b88..0xffffff8009e64b8a`. Together with
`config_vcore`'s `0x50` stride from `0xa21eee0`, this confirms each request
object occupies at least 0x50 bytes, but does not identify the source-level
QoS class enum or which request belongs to which physical rail.

### Connection vcore clock gate helpers

`enable_apu_conn_vcore_clock()` at `0xffffff80089f4954..0xffffff80089f49d4`
(listing SHA-256 `e357a36efb076839e1006a366817d341a6d4a19c4b01d0a778ca558e34a75d5d`)
stores `0xffffffff` to three pointer-based words at offsets `+8` from the
pointers stored in globals `0xffffff800a21ee68`, `0xffffff800a21ee80`, and
`0xffffff800a21ee88`, with
`dsb sy` after each. It returns 0; only logging is gated on log level.
`disable_apu_conn_vcore_clock()` (`0xffffff80089f4ab4..0xffffff80089f4af0`,
listing SHA-256 `1d029ada897d9b1791919dc295480797c57cd9ef66af3a5db52cac47076c22ea`)
is a gated log-only stub with no MMIO or framework operation. Register
identities and electrical direction remain unproven by these bodies.

### Power backend call ordering

The two lower helpers have bounded KALLSYMS ranges: `apusys_power_on` at
`0xffffff80089ee32c..0xffffff80089ee45c` and `apusys_power_off` at
`0xffffff80089ee45c..0xffffff80089ee618`. Combined disassembly SHA-256:
`2124496bc444cade9530caa786ca2e77345a11c36583e9a6322cb77832d6c000`.
On calls the HAL dispatcher at `0xffffff80089efddc` with operation 1, the
selected user, and a stack output pointer. If the dispatcher succeeds, it
updates per-user power state and the user bitmask, then returns success. The
outer `apu_device_power_on` runs callback-on after the success path when the
new count is 1, and also from its failure path when the existing count was
already 1. On passes operation 2 and similarly
updates state only on success; outer suspend invokes off callbacks before
calling this helper, and restores its counter after failure. Thus DEVAPC's
start callback follows the APUSYS power-on operation, while the last-user
off callback precedes the power-off operation.

This closes ordering at the HAL-dispatch boundary only. The dispatcher and
MT6877 HAL implementation still need their own Image-first audit before
assigning regulator, clock, or MTCMOS semantics to these operation IDs. The
comparison code's HAL command labels are not treated as proof of the actual
hardware sequence. No build, test, device operation, or flash was performed.

## APUSYS power transition call context

The previous section's call context is now bounded against the factory Image.
`apu_device_power_suspend(user, is_suspend)` is at
`0xffffff80089eace8`, ending at the next KALLSYMS body `power_callback_caller`
at `0xffffff80089eb094`. Listing SHA-256:
`e3d866d15b9e25283d7673ac271ae6e5b6b5042fb163f7ff6cbd5eaca2f85539`.
The exported `apu_device_power_off(user)` wrapper at
`0xffffff80089eb1ec` sets its second argument to zero and tail-calls this
path. The `is_suspend` argument does not change callback selection in the
bounded body.

The callback list is traversed while `power_ctl_mtx`
(`0xffffff800a21ead8`) is held, but the traversal does not take the distinct
list mutex `power_device_list_mtx` (`0xffffff800a21eb30`). The transition
counter is `power_callback_counter` at `0xffffff800a21eb28`. On power-on, the
body calls `apusys_power_on(user)` at `0xffffff80089ee32c`. On success it
marks the device on, increments the counter, and calls
`power_callback_caller(1)` if the resulting counter is 1. The failure branch
also checks the existing counter and calls `power_callback_caller(1)` if it
was already 1. Preserve both branches: callback-on is not restricted to
successful HAL power-on or a newly incremented counter. Both callback paths
run before `power_ctl_mtx` is released.

On suspend/off, the body decrements the counter first. If it reaches zero, it
calls `power_callback_caller(0)` before calling `apusys_power_off(user)` at
`0xffffff80089ee45c`. If hardware power-off fails, the counter is incremented
back, but the callback traversal has already happened. DEVAPC's off callback
is NULL, so its own handler does not disable the APC block here. Its on
callback runs on the first-user power-on path and runs under
`power_ctl_mtx`; it may touch the mapped APC registers. The bounded body also
shows failure/duplicate/broken-state exits before the relevant counter/callback
operations. This narrows the concrete APUSYS dependency but does not prove
that APUSYS is powered during boot or that DEVAPC probe ran in attempt #103.

The function body structurally agrees with the Xiaomi MT6877 comparison at
`apusys_power_driver.c` lines 288–390 and 398–492, including first-user/last-
user callback timing. That comparison remains corroboration; Image addresses,
register flow, and branch order are the source of the statements above. Full
hardware `apusys_power_on/off` helper parity, user-device registration state,
and the rest of the APUSYS power driver remain open. No build, test, device
operation, or flash was performed.

## `hal_config_power` direct callers in the factory Image

An aligned-word scan for AArch64 `BL` instructions targeting
`hal_config_power` (`0xffffff80089efddc`) found 35 hits. Each was checked
against `.data` disassembly and its enclosing KALLSYMS range. All 35 are
actual direct calls in APUSYS text, including the call at
`0xffffff80089f6368` in `apu_power_dump_curr_status`.

| Command | Caller callsites | Observed user and parameter |
|---|---|---|
| 1 | `apusys_power_on` `0xffffff80089ee358` | user is caller argument; stack output/local state at `sp+4` |
| 2 | `apusys_power_off` `0xffffff80089ee4c0` | user is caller argument; stack state at `sp+4` |
| 3 | `apusys_buck_up_check` `0xffffff80089ed0fc`, `...ed1c0`, `...ed1e8`, `...ed230`, `...ed26c`, `...ed288`, `...ed2c0`; `apusys_buck_down_check` `...ed5b4`, `...ed5ec`, `...ed604`, `...ed634`, `...ed65c`, `...ed68c` | user=0; pointer to two-word stack pair. Pairs derive from compared runtime/table values; one branch explicitly passes first word -1. |
| 5 | `apusys_buck_up_check` `0xffffff80089ed438` | user=0; pointer to one stack word |
| 6 | `apu_power_suspend` `0xffffff80089ebdcc`; `apu_power_resume` `0xffffff80089ebea4` | user=0; pointer to one-byte stack flag, respectively 1 and 0 |
| 7 | `d_work_power_info_func` `0xffffff80089ebaf8`; `apusys_power_task` `...ec0f4`; `apu_power_dump_curr_status` `...9f6368` | user=0; pointer to local diagnostic/status records; task call is loop-conditional |
| 8 | `apu_power_reg_dump` `0xffffff80089eac0c` | `(8,0,NULL)` |
| 9 | `apusys_power_uninit` `0xffffff80089ee8d0` | user is wrapper argument; param=NULL. This is the cleanup route. |
| 10 | `apusys_power_fail_show` `0xffffff80089eee04` | user=0; pointer to one stack word assembled from runtime values |
| 11 | `apusys_power_init` `0xffffff80089ee674`, `...ee6f0`, `...ee75c`, `...ee7c0`, `...ee854` | user=0; pointers to local init records/words; exact C structure field names unresolved |
| 12 | `apu_device_power_suspend` `0xffffff80089eaf80`, `...eb02c`; `power_callback_caller` `...eb48c`, `...eb530` | `(12,0,NULL)` at all four sites. |
| 13 | `apusys_power_init` `0xffffff80089ee6c0` | `(13,0,NULL)` after storing a selected value globally |

Selectors 0 and 4 have valid switch destinations but no direct callsite was
found in the Image scan; the 14th switch slot is the default route. This
closes static reachability for selectors 1–3 and 5–13, not runtime branch
execution during attempt #103. Selector 9's named `apusys_power_uninit`
caller confirms who can request cleanup, but does not establish whether it
ran during #103 or how removal ordering is reached. Selector 3's stack pairs
are visible, while their table-to-rail meaning remains unresolved. Exact
instructions for all 35 calls are preserved in
`apusys-hal-config-power-callers-stock-disassembly-20261203.s`.

### `apusys_power_init` command-11/13 data flow

The complete Image body at `0xffffff80089ee618..0xffffff80089ee8bc` is saved
as `apusys-power-init-stock-disassembly-20261203.s` (SHA-256
`2fdc743b176a313d300f20faabf2b7fcd11e14a75cf9ad1da1bff926445c9f2f`). The
function preserves its two incoming arguments (`w0` and `x1`); `w0` is used as
an index into per-user state, and `x1` is forwarded to the final command-0
call. The command-11 calls use user 0.

The initial `(11,0,sp+8)` call starts with a zeroed qword and zeroed word at
`sp+0x10`. On success, the word returned at `sp+0x10` selects one of three
global pointer values (index 0 selects `0xffffff8009e64c60`, index 2 selects
`0xffffff8009e653e0`, all other values select `0xffffff8009e65020`); the
chosen pointer is stored at `0xffffff800a21ec60`. The function then issues
command 13 with `(13,0,NULL)`.
Any nonzero result from the first or command-13 call branches to the shared
return path.

After command 13 succeeds, three command-11 calls pass a stack word set to
0, then 1, then 2. Each reads a byte at `sp+0xc` after return and stores it
into a per-index byte table; further initialization depends on a byte looked
up using the saved input user. If that byte is nonzero, the Image writes a
fixed record into one of three globals (`0xa21ec68`, `0xa21ec78`,
`0xa21ec88`) and issues another command 11 on that record. It then fills a
larger record rooted at `0xa21ec98` with repeated constants `0x0008c618`,
`0x00086470`, `0x000b71b0`, and `0x07070707...`, and calls command 11 on it.
These are exact dataflow observations; the enum/field meanings and source C
structure types are not inferred from the donor tree.

Finally command 0 is called with `(0, saved_w0, saved_x1)`; its result is the
function result unless the final shared guard path takes over. The body
therefore establishes that command 11 and command 13
are reached when the APUSYS init callback is run. The exact Image route from
driver initcall through probe to the initial work queue is recorded below;
whether the driver matched/probed and this callback ran in attempt #103 remains
unproven.

### Attempt #103 log cross-check

A bounded case-insensitive search of
`diagnostics/pstore-after-independent-boot.txt` and
`diagnostics/usb103-acm-live-capture.raw.txt` finds no `apu_power` or
`apusys` log lines. This is not evidence that the probe did not run: the
attempt used an independent candidate kernel, successful APUSYS paths may be
quiet, and those captures are not a factory Image runtime trace. It leaves
attempt #103 execution of this factory driver chain unknown.

The preserved regenerated #103 build tree provides stronger scope context:
its `.config` has no APUSYS option, `drivers/misc/mediatek/apusys` is absent,
and its `System.map` has no `apu_power`/`apusys_power` symbol. Its saved
`dtb-usb2-only.fdt` does contain `/apusys_power@0x190f0000` with the same
`mediatek,apusys_power` compatible and the same three `reg-names` and nine
clock names as the factory live-DT capture. Thus the retained build snapshot
contains an APUSYS node but no corresponding driver implementation; its USB
success does not validate the factory APUSYS probe/init chain. The exact
flashed #103 artifact hash differs from the later regenerated image, so this
is evidence about the preserved source/build snapshot, not byte-for-byte
proof of the flashed kernel or final FDT.

The captured factory live DT at `diagnostics/hardware/device-tree-live.dts`
has that same APUSYS node and compatible; it omits a `status` property, so
the node is not explicitly disabled in that capture. The matching resources,
supplies, and clocks make the factory probe prerequisites concrete, but do
not prove successful regulator/clock acquisition or probe execution.

### Factory probe resource mapper

The probe's `init_platform_resource(pdev, ctx)` body is bounded at
`0xffffff80089f597c..0xffffff80089f5eb8`; full listing SHA-256
`ab09d2fd2f86d7d414bd5adec79db602a2757557fde461e2650c6d5e406bae51`.
It stores `pdev->dev` (`pdev+0x10`) at `ctx+0`, then fills these context
pointer slots:

| Source lookup | Context offset | Image call path |
|---|---:|---|
| `platform_get_resource_byname(pdev, IORESOURCE_MEM, "apusys_rpc")` → `devm_ioremap_resource` | `+0x08` | platform resource |
| same, `"apusys_pcu"` | `+0x10` | platform resource |
| same, `"apusys_vcore"` | `+0x18` | platform resource |
| OF compatible `mediatek,infracfg_ao` → `of_iomap(node,0)` | `+0x20` | global OF lookup |
| `mediatek,infra_bcrm` → `of_iomap(node,0)` | `+0x28` | global OF lookup |
| `mediatek,sleep` → `of_iomap(node,0)` | `+0x30` | global OF lookup; later error text calls it `spm_base_addr` |
| `mediatek,mt6877-apu_conn2` → `of_iomap(node,0)` | `+0x38` | global OF lookup |
| `mediatek,mt6877-apu_conn1` → `of_iomap(node,0)` | `+0x40` | global OF lookup |
| `mediatek,mt6877-apu0` → `of_iomap(node,0)` | `+0x48` | global OF lookup |
| `mediatek,mt6877-apu1` → `of_iomap(node,0)` | `+0x50` | global OF lookup |
| `mediatek,mt6877-apu_mdla0` → `of_iomap(node,0)` | `+0x58` | global OF lookup |
| `mediatek,mt6877-apmixedsys` → `of_iomap(node,0)` | `+0x60` | global OF lookup |
| `mediatek,mt6877-apu_pll_ctrl` → `of_iomap(node,0)` | `+0x68` | global OF lookup |
| `mediatek,mt6877-apu_acc` → `of_iomap(node,0)` | `+0x70` | global OF lookup |

Every listed OF-compatible node is present in the captured factory live DT;
the three platform resource names and their address ranges match its
`apusys_power@0x190f0000` node. The matching candidate build-tree DTB also
contains the same node/resources/clock names.

Control-flow details that matter for source reconstruction: an absent node
from `of_find_compatible_node` selects an explicit `-ENODEV` (`-19`) branch.
The return checks after `of_iomap` are error-pointer checks; no explicit
`NULL` test is visible there. Error paths log, clear all mapped-base `ctx` slots,
and converge on the function epilogue. The resource-map error branches set
the return accumulator to zero before that cleanup, whereas missing-node
branches set `-19`. Thus these branches do not all report failure uniformly.
The Image body contains no `iounmap` call in the observed cleanup. This is
static control flow; it does not establish which branch was taken on a real
boot or the behavior of mappings after their slots are cleared.

### Deferred APUSYS initialization retry

The work callback `d_work_power_init_func` at
`0xffffff80089ec184..0xffffff80089ec21c` directly calls
`apusys_power_init(user=0, param=0xffffff800a21ebe8)`. It compares the return
to `-517` (`-EPROBE_DEFER`); only that exact result takes the retry branch.
That branch initializes the embedded timer/work state and calls
`queue_delayed_work_on(cpu=8, wq=*0xffffff800a21eab8,
dwork=0xffffff800a21eb58, delay=25)`. Other results return without this
retry. The helper target is KALLSYMS `queue_delayed_work_on` at
`0xffffff800824e814`. Listing SHA-256:
`608cff070a4005496a6d8f0faeee20337f352d13685522673491acca36dbb995`.

This establishes the callback's retry condition and arguments in the Image;
the initial work scheduling call and driver registration chain are now also
bounded below. It still does not prove the APUSYS probe/provider state that
would make #103 execute this callback.

### Driver registration and initial power work queue

The initcall descriptor named
`__initcall_60_922_apu_power_drv_init6` is at `0xffffff8009d38fc8`; its first
qword is CFI thunk `0xffffff8009271c30`. That thunk is one branch directly to
`apu_power_drv_init` at `0xffffff8009c6981c`. The init function calls
`__platform_driver_register(&apu_power_driver, NULL)`; the driver object is
at `0xffffff8009e64370`. Its observed callback slots are probe CFI entry
`0xffffff800926f75c` (`apu_power_probe`), remove entry
`0xffffff800926f5d4` (`apu_power_remove`), NULL shutdown, suspend entry
`0xffffff800925fef4` (`apu_power_suspend`), resume entry
`0xffffff800926f4b4` (`apu_power_resume`), and driver name string
`apusys_power` at `0xffffff8009766aa6`.

In `apu_power_probe`, the Image allocates a workqueue and stores its pointer
at `0xffffff800a21eab8`. After successful platform resource initialization
and the wakeup-source registration attempt, it calls `queue_work_on` twice
with CPU argument 8 and that queue (the wakeup-source failure branch also
joins this queueing path): first work object
`d_work_power_init` at `0xffffff8009e64450`, then `d_work_power_info` at
`0xffffff8009e642d0`. Their `work_struct.func` fields at object offset
`+0x18` contain CFI entries `0xffffff8009268220` and `0xffffff8009268044`,
which resolve exactly to `d_work_power_init_func` and
`d_work_power_info_func`. Thus the init callback is initially queued by the
platform probe; on `-EPROBE_DEFER` it schedules its own retry using the
separate embedded delayed-work object described above.

The initcall suffix identifies this as level-6 registration; the function
only registers the platform driver. Probe and work execution remain
conditional on device matching/probe success and are not proven for attempt
#103. Combined thunk, registration wrapper, and full probe listing SHA-256:
`38337f1b58d2403f2afe0b6d422ee7b3fb346b34f037448f4f716b53b9bf259a`.
