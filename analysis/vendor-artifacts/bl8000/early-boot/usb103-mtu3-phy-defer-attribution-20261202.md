# #103 MTU3 first PHY lookup failure and later deferred success

## Attributed runtime evidence

The retained `console-ramoops-0` in `diagnostics/pstore-after-independent-boot.txt`
identifies kernel `4.19.191-bl8000-usb103-force-vbus #103`; the matching
unfiltered live serial capture is
`diagnostics/usb103-acm-live-capture.raw.txt` (SHA-256
`8b9edae2593c92daedbc5d1ba2d172f39f3e9a08dce54ff6bd08d46f1f7579eb`). The
test report records the flashed boot-image SHA-256
`ec21899ae9b148ab6a5f365d941ba94d8353db0f90f1f43354d12a419696e4bb`.

The console's relevant sequence is:

| Uptime | Observation |
|---:|---|
| `0.125626` | `mtk_tphy_driver_init` begins |
| `0.126689` | `probe of usb-phy0@11e40000 returned 1` |
| `0.127178` | `of_fixed_clk_driver_init` begins |
| `0.563179` | `mtu3_driver_init` begins |
| `0.564164` | MTU3 reports missing `vusb33`, using the dummy regulator |
| `0.566059` | MTU3 reports `failed to get phy-0` |
| `0.567453` | MTU3 probe attempt returns `0` to the driver core |
| `0.705314` | `deferred_probe_initcall` begins |
| `0.706049` | MTU3 retries; missing `vusb33` again resolves to dummy |
| `0.712474` | T-PHY emits the PHY startup register log during MTU3 setup |
| `0.738400` | MTU3 probe returns `1` (bound) |
| `2.201799` | Host configures the USB gadget at high speed |

The first MTU3 failure is therefore specifically at the PHY acquisition loop,
before clock enable/PHY initialization. `vusb33` lookup had already succeeded
through the dummy regulator path and is not the failing dependency. The
subsequent deferred-probe pass succeeds and is followed by working USB ACM.

## Source meaning and unresolved attribution

### Cross-check constraint from the provider tree

The generic 4.19.191 source narrows the apparent contradiction. The T-PHY
probe sets `tphy->nphys = of_get_child_count(np)`, creates one PHY for every
direct child of the T-PHY device node, then calls
`devm_of_phy_provider_register(dev, mtk_phy_xlate)` and returns
`PTR_ERR_OR_ZERO(provider)`. The generic provider helper substitutes
`dev->of_node` when `children == NULL`; `of_phy_provider_lookup()` searches
that provider node and each of its direct children. In the saved live DT and
the archived #103 candidate DTB, `usb2-phy0` is a direct child of
`usb-phy0`, and MTU3 `phys` points to that `usb2-phy0` phandle. Therefore, if
the #103 final FDT had this same relationship, the T-PHY probe really
registered successfully, and the factory lookup path matches the reviewed
4.19.191 implementation, a later MTU3 lookup should find the provider; simple
initcall ordering alone does not explain the first deferred lookup.

This is a constraint, not a root-cause attribution. At least one premise is
not yet established for the exact #103 execution: the candidate DTB is not
cryptographically tied to the flashed image/final LK FDT; the exact first
`PTR_ERR` was not logged; and full runtime provider-list state is unavailable.
The existing serial `probe ... returned 0` followed by a deferred retry is
consistent with defer but does not expose its errno. The result strengthens
the requirement to recover the exact handed-off FDT or exact #103 artifact
before claiming why the first lookup failed.

Source locations for reproducibility: `phy-core.c` functions
`of_phy_provider_lookup`, `_of_phy_get`, and `__of_phy_provider_register`;
`phy-mtk-tphy.c` function `mtk_tphy_probe`; `mtu3_plat.c` function
`ssusb_rscs_init`. The exact factory Image bounded listings remain the
authority for the reconstructed target, while these source files define the
candidate implementation being checked.

The exact factory Image resolves the same relevant functions and edges:

- Inlined `mtu3_probe` calls `devm_of_phy_get_by_index(dev, node, index)` at
  VA `0xffffff8008ca2e44` (target `0xffffff8008685058`) and branches to the
  `failed to get phy-%d` error path on an error pointer.
- `devm_of_phy_get_by_index` calls `_of_phy_get` at Image offset `0x604998`,
  frees its devres allocation and propagates that error. If provider lookup
  succeeds but `try_module_get(phy->ops->owner)` fails, it returns
  `-EPROBE_DEFER` (`-517`).
- `_of_phy_get` parses `phys`/`#phy-cells`; parse failure becomes `-ENODEV`.
  Under `phy_provider_mutex` it searches the provider list for either a direct
  provider node or the requested node among provider children. No provider
  match, or failure to get the provider owner, returns `-EPROBE_DEFER`; a
  matching provider dispatches its `of_xlate` callback.
- `__of_phy_provider_register` turns a NULL `children` argument into
  `dev->of_node`, allocates the provider object and appends it to the provider
  list. `__devm_of_phy_provider_register` wraps this in devres. The T-PHY
  factory probe calls this managed registration at its success tail.

Exact bounded listings are `mtu3-probe-stock-disassembly-20261202.s`,
`of-phy-get-stock-disassembly-20261202.s`,
`devm-of-phy-get-by-index-stock-disassembly-20261202.s`,
`of-phy-provider-register-stock-disassembly-20261202.s`, and
`devm-of-phy-provider-register-stock-disassembly-20261202.s`.

### Exact PHY provider lookup source closure (2026-12-04)

Rechecked the complete bounded Image lookup and registration entries against
the current `drivers/phy/phy-core.c` after the QMU and MMIO audit passes:

| Image function | VA / offset | ABI and bounded behavior |
|---|---|---|
| `_of_phy_get` | `0xffffff8008684998` / `0x604998` to `devm_of_phy_get` | `x0=node`, `w1=index`; parse `phys` and `#phy-cells`; parse failure and `usb-nop-xceiv` return `-ENODEV`; under `phy_provider_mutex`, search providers for provider-node equality or one direct child; no provider / provider-owner ref failure returns `-EPROBE_DEFER`; disabled node returns `-ENODEV`; otherwise CFI-dispatch `of_xlate`; release lock and parsed-node reference on exit. |
| `devm_of_phy_get_by_index` | `0xffffff8008685058` / `0x605058` | `x0=requester`, `x1=node`, `w2=index`; allocate one pointer-sized devres record; call `_of_phy_get`; free/propagate lookup errors; acquire PHY ops owner ref or defer; get PHY device ref, store in devres, and return PHY. |
| `__of_phy_provider_register` | `0xffffff8008685418` / `0x605418` | `x0=provider device`, `x1=children`, `x2=owner`, `x3=of_xlate`; NULL children resolves to `dev->of_node`; allocate provider, fill dev/children/owner/callback, append under mutex. |
| `__devm_of_phy_provider_register` | `0xffffff80086854f8` / `0x6054f8` | `x0=dev`, `x1=children`, `x2=owner`, `x3=of_xlate`; allocate pointer devres, call registration helper, attach on success or free the devres and propagate error. |

These exact transitions match the active 4.19 source semantically, including
the direct-child-only lookup, both independent module-owner checks, and error
distinction between malformed/unavailable phandles (`-ENODEV`) and an absent
registered provider (`-EPROBE_DEFER`). T-PHY registers with `children=NULL`
and built-in `owner=NULL`; with the one-cell direct child in the saved
candidate FDT, its translator is then reached and any translator rejection is
`-EINVAL`, not defer. This confirms the current source reproduces the
documented generic defer mechanism. It still cannot identify the first #103
lookup's actual provider list or final LK FDT; no root-cause claim is added.

Listings and SHA-256: `of-phy-get-stock-disassembly-20261202.s`
`feef8ceb0daeaa13ffa830d6f35342a44665ef8926371e3ed9300417ad6b5775`,
`devm-of-phy-get-by-index-stock-disassembly-20261202.s`
`eefb20463e46b298a4f8ca33b5305207484200cf48883b9e40f145b96a9e640b`,
`of-phy-provider-register-stock-disassembly-20261202.s`
`e6180cd771f38572b842e588e6a818c647d0b456248aa7fe0be012c8bebf650c`,
and `devm-of-phy-provider-register-stock-disassembly-20261202.s`
`0bd73f36b1774e82505328a89759c889a2106435734fe1a77be8685e98f88ad5`.

### T-PHY child-node object creation cross-check (2026-12-04)

The probe passes each `child_np` as argument 2 to `devm_phy_create` at Image
VA `0xffffff80086852b0` (`0x6052b0`); the managed wrapper calls `phy_create`
at `0xffffff8008685110` (`0x605110`). The factory `phy_create` allocates and
zeroes a 0x400-byte `struct phy`, obtains an ID, initializes the embedded
device and mutex, sets its class and parent, and stores `node ?: dev->of_node`
at `phy+0x2f8`. It then stores ID at `+0x3b8` and ops at `+0x3c0`, sets the
device name, gets optional `phy-supply` (only `-EPROBE_DEFER` aborts; other
regulator errors become NULL), adds the device, and conditionally enables
runtime PM. `devm_phy_create` allocates a pointer-sized devres record, frees
it on error, or stores the resulting PHY and registers the devres on success.

This matches current `phy-core.c::phy_create()` and `devm_phy_create()` at the
source-semantic level. Combined with the T-PHY probe passing the child node,
the resulting `phy->dev.of_node` is the exact node later compared by
`mtk_phy_xlate` with parsed `args->np`. Therefore a successful provider lookup
with the saved candidate direct-child phandle reaches xlate; failure inside
xlate is `-EINVAL`, while the observed first-attempt defer remains attributable
to the earlier lookup/provider-owner gate. This does not recover the exact
#103 child node or provider list from its missing final FDT.

Raw listings and SHA-256: `phy-create-stock-disassembly-20261204.s`
`0ccec93f8d0273613daeb1bc2e35ac404deabcea3dd11ac20ef5c8fd4705251b`, and
`devm-phy-create-stock-disassembly-20261204.s`
`87ea890a0d493ccea4d660a18577ac612ec3e1efb6832bced38a00dc67a48981`.

### Additional constraint from the exact T-PHY translator (2026-12-03)

KALLSYMS resolves the factory translator to
`mtk_phy_xlate$0ae67f2d6b707bc6d41bca9e28dbff1d` at Image offset `0x605b44`
(VA `0xffffff8008685b44`). Its complete body ends at the next KALLSYMS
function, `mtk_phy_init` at `0x605e38`; the adjusted raw listing is
`mtk-phy-xlate-stock-disassembly-20261203.s`, SHA-256
`e22348438ece499bf5df8d108cdb710e91577e7dec218ccf51663bb6375b9f77`.
The translator rejects a non-one-cell argument, a child node that does not
match an instantiated `tphy->phys[]` entry, an unsupported PHY type, or an
unsupported T-PHY version with `-EINVAL` (`0x605c2c`). On a valid child/type
it initializes the bank pointers, parses PHY properties, and returns the PHY
object. There is no `-EPROBE_DEFER` return in this translator. Thus a
translator-level mismatch cannot by itself explain the deferred first MTU3
probe; it would be an ordinary `-EINVAL` error.

The captured factory config enables both `CONFIG_PHY_MTK_TPHY=y` and
`CONFIG_USB_MTU3=y`; the archived #103 generated config has the same built-in
settings and `CONFIG_MODULES` disabled. For the factory config, even though
`CONFIG_MODULES=y`, these drivers are built in: `THIS_MODULE` expands to NULL
outside module compilation, and `try_module_get(NULL)` succeeds. The exact
T-PHY probe also calls `__devm_of_phy_provider_register` with a NULL owner and
only returns success after that registration. Combining these conditions with
the generic `_of_phy_get()` flow narrows the documented defer path: if the
first MTU3 result was `-EPROBE_DEFER`, and the exact #103 binary followed this
same code/config, the provider lookup did not find a registered provider for
the parsed phandle. A valid provider found in the list would proceed through
the translator, whose failures return `-EINVAL`, while the built-in owner
references cannot cause a module-reference defer.

This is a stronger constraint, not a root-cause attribution. The exact flashed
#103 image is not retained (its recorded SHA-256 differs from the later
rebuild), and its final LK-handed-off FDT is unavailable. The archived
candidate FDT has the expected direct-child phandle relationship, but that
does not prove the flashed/final tree had it. Keep the exact runtime provider
absence unexplained until the original image or handoff FDT/list state is
recovered; do not attribute it to simple initcall order, invalid PHY type, or
a clock/module-owner race.

### Meaning of the #103 `probe returned` lines (2026-12-03)

The exact Image `driver_probe_device` listing
(`driver-probe-device-stock-disassembly-20261201.s`, `0x805e44..0x805f80`)
checks the `initcall_debug` flag and, when enabled, measures a call to
`really_probe` then prints that exact return value and elapsed time. The raw
`really_probe` listing (`really-probe-stock-disassembly-20261201.s`,
`0x805f80..0x806748`) and the C source agree: a successful bind reaches
`driver_bound()` and returns `1`; a probe returning `-EPROBE_DEFER` is queued,
then normalized to `0` without the generic “probe failed with error” warning;
other probe errors also normalize to `0`, but ordinary errors warn and are not
queued for deferred retry.

Applying that contract to the #103 `console-ramoops-0` sequence:

- At `0.126689 s`, `usb-phy0@11e40000` returns `1`. The T-PHY driver therefore
  bound successfully; its Image probe's final operation is managed provider
  registration, so that registration also succeeded.
- At `0.566059 s`, MTU3 logs `failed to get phy-0`, releases its dummy
  regulator devres, and at `0.567453 s` returns `0`. There is no generic
  “probe failed with error” warning.
- The level-7 `deferred_probe_initcall` starts at `0.705314 s`, retries the
  same MTU3 device, and it returns `1` at `0.738400 s`.

The combined log contract confirms the first MTU3 attempt was deferred, not a
terminal `-EINVAL` from the PHY translator. Since the error message is emitted
inside the MTU3 PHY-get loop, the defer arose there rather than in the earlier
driver-core supplier-link gate. This identifies the failing subsystem edge
more strongly; it still does not reveal the first `PTR_ERR` or which exact
provider node list/FDT was present. Runtime excerpts and offsets are in
`diagnostics/pstore-after-independent-boot.txt`; Image listings remain the
authority for the return contract. No device operation was performed for this
review.

### Runtime-log provenance cross-check (2026-12-04)

Rechecked the two retained #103 console artifacts rather than treating them
as independent captures of the initial probe. The complete retained
`console-ramoops-0` in `diagnostics/pstore-after-independent-boot.txt`
contains the sequence at 0.125626 s (T-PHY init), 0.126689 s (T-PHY bound,
return 1), 0.566059 s (`failed to get phy-0`), 0.567453 s (MTU3 first probe
return 0), and 0.738400 s (deferred retry bound, return 1). Its SHA-256 is
`2713b07868b5bcd3042c384bf029d31e68d14f1818113908dce19b54f321f2cd`.

By contrast, `diagnostics/usb103-acm-live-capture.raw.txt` starts after ACM
has appeared, runs `cat /proc/uptime; dmesg | tail -n 180`, and records uptime
25.52 s. Its captured tail begins around 0.688 s and contains the deferred
retry, not the initial 0.566 s failure. The raw file SHA-256 is
`8b9edae2593c92daedbc5d1ba2d172f39f3e9a08dce54ff6bd08d46f1f7579eb`; the
normalized text SHA-256 is
`8ee49dd4ed0a62f6cc59c41db2a2fb3798a766f477f7a0dc644170dd844eeeb7`.
Therefore, the initial defer and its return-value interpretation rest on the
retained pstore plus exact Image driver-core return contract; the ACM tail is
only a later corroboration of the retry/success. Neither source exposes the
first PHY lookup's numeric `PTR_ERR`, provider-list contents, or final FDT
identity. No new runtime cause is inferred.

No code, image, or device state was changed; no build, test, boot, or flash was
run.

The active reconstruction's `drivers/usb/mtu3/mtu3_plat.c` loop calls
`devm_of_phy_get_by_index(dev, node, i)` and logs `failed to get phy-%d` before
returning `PTR_ERR(phys[i])`. The generic 4.19 `drivers/phy/phy-core.c`
`_of_phy_get()` returns `-EPROBE_DEFER` when the parsed PHY phandle has no
registered provider. `really_probe()` later normalizes a failed callback to
zero after queuing `-EPROBE_DEFER`; this is consistent with the observed first
`probe ... returned 0` followed by retry in `deferred_probe_initcall`.

The archived #103 source bundle
`../independent-kernel103-source.tar.zst` was checked read-only. Its
`drivers/usb/mtu3/mtu3_plat.c` contains the same indexed PHY-get/error return;
its `drivers/phy/mediatek/phy-mtk-tphy.c` ends probe with
`devm_of_phy_provider_register(dev, mtk_phy_xlate)`; and its generic
`drivers/phy/phy-core.c` has the same `of_phy_provider_lookup()` child-node
search and `_of_phy_get()` defer branch as the current 4.19.191 reconstruction.
The generic core has unrelated `phy_set_mode_ext` deltas, but not in this
lookup path. This rules out a simple difference in these three source call
sites as the explanation.

An archived #103 build-output DTB is also present at
`build/independent-kernel103-force-vbus/dtb-usb2-only` (wrapped DTBO-table
SHA-256 `194ac82b86c2f34058138f03494e539d358e2bd6c3816ce13d0920d0160f9167`,
inner FDT SHA-256 `356fddc0fad696845234905d74e5858b247eb1209282598f56b19d2b7f463272`).
The build recipe derives it from the #88 USB2 DTB, adds FUSB340 pinctrl data,
and passes it to `mkbootimg`; current output checks show MTU3 `phys = <0xcb 3>`,
the matching `usb2-phy0` child has phandle `0xcb` and `#phy-cells = <1>`, and
the provider is `mediatek,generic-tphy-v2`. This candidate DTB has no obvious
malformed USB2 PHY phandle. The build script was rerun after the successful
flash to materialize source snapshots, and the current boot-image hash differs
from the recorded flashed-image hash, so this DTB is strong #103 build-output
evidence but is not yet byte-attributed to the exact flashed #103 artifact.

However, the same #103 log says the T-PHY device probe returned success roughly
437 ms before MTU3's first `failed to get phy-0`. A successful T-PHY probe
normally registers its provider at the end of probe. The generic helper can
defer if the phandle's node is not found under a registered provider or if
the PHY owner reference cannot be acquired. The log does not include the first
PHY lookup errno, the exact `phys` phandles/child nodes supplied in the #103
final FDT, or a trace of provider registration/list lookup. The available
saved live-DT capture is not proven identical to that final FDT. Thus the
failing API stage and source-level defer mechanism are known, but which
condition occurred despite the earlier T-PHY success remains an unresolved
runtime/FDT delta. Do not claim a specific supplier or silently explain it as
a clock/regulator race.

This is a hard follow-up for the static audit: tie the archived candidate DTB
to the exact flashed #103 image or recover the final handoff FDT, then explain
why the provider lookup deferred despite the matching earlier T-PHY success.
Until that identity is established, keep the discrepancy explicitly open;
the candidate build DTB is not proof of the exact LK handoff or flashed bytes.

### Conditional failure-stage matrix from exact #103 logs and source — 2026-12-11

Recomposed the evidence without treating the candidate DTB as the final
handoff tree. The retained pstore SHA-256 is
`2713b07868b5bcd3042c384bf029d31e68d14f1818113908dce19b54f321f2cd`; current
source hashes are `phy-core.c`
`96f9843155d48f1a6d05855db2ab350586f61738d2bd084d51d1be04982ba649`,
`phy-mtk-tphy.c`
`45dbe6ba85d5c1615b7c64019eb9b7a95e0e3d263e8e8c91b4c9d0672e3fc34d`, and
`mtu3_plat.c`
`956944f0b1b1b9f8b65ac09a9becb38cf69ceba2dbaa69498ccfd200dfce3953`.

| Candidate explanation | Evidence result | Scope |
|---|---|---|
| T-PHY probe never completed / provider add failed | Inconsistent with `probe of usb-phy0@11e40000 returned 1` at `0.126689`; exact `really_probe` return path uses 1 for successful bind, and `mtk_tphy_probe` adds the managed provider at its success tail. | Strongly excludes this for the observed #103 boot if its probe code follows the reviewed Image/source path. |
| Ordinary initcall ordering race | Inconsistent with T-PHY bound at `0.126689` and first MTU3 lookup at `0.566059`. The T-PHY provider-list insertion occurs before its probe returns, so on the logged same-boot state the provider registration had completed before MTU3 logged its first PHY-get error. | Simple “MTU3 ran first” explanation is excluded; does not exclude provider removal/list corruption or different code/FDT. |
| T-PHY translator rejected a matched provider | Translator rejection is `-EINVAL`, whereas the first MTU3 probe was queued for deferred retry; the `-EPROBE_DEFER` path is the provider lookup/no-owner path. | Rejected conditionally on the saved exact driver-core return semantics; no first numeric errno was logged. |
| Built-in module owner reference failed | Source macro and inline implementation checked below: a built-in T-PHY has `.owner = THIS_MODULE` expanded to NULL, and with `CONFIG_MODULES` unset `try_module_get()` is an unconditional `return true` stub. | Excludes owner-get defer under the archived #103 config/source combination; that config still is not cryptographically tied to the flashed #103 Image. |
| #103 final `phys` phandle did not resolve to the registered T-PHY provider node or one of its direct child PHY nodes | This is the remaining ordinary lookup explanation: `_of_phy_get()` returns `-EPROBE_DEFER` when it finds no matching provider. The retained candidate DTB has a valid one-cell direct-child route, but it is not tied to the flashed image/final LK tree. | Plausible and source-consistent, not confirmed for #103. |

Thus, *if* the shipped Image semantics, archived #103 config and earlier
successful T-PHY probe all apply, the first PHY defer points to a provider-node
lookup mismatch (most directly the exact LK final-FDT phandle/topology),
rather than a slow T-PHY initcall, translator `-EINVAL`, regulator failure, or
module-owner delay. This is a conditional deduction, not an attribution:
current evidence still lacks the exact flashed #103 bytes, final FDT, first
lookup errno and runtime provider-list contents. Do not edit the reconstructed
factory source to match this historical experimental run without that
missing evidence. No build, test, config generation, device, boot or flash
operation was performed.

### Built-in T-PHY owner reference source check — 2026-12-11

Resolved the remaining `try_module_get(phy->ops->owner)` alternative against
the retained 4.19 reconstruction source and archived #103 config:

- `drivers/phy/mediatek/phy-mtk-tphy.c::mtk_tphy_ops` explicitly sets
  `.owner = THIS_MODULE` (active source line 1842).
- `include/linux/export.h` defines `THIS_MODULE` as
  `((struct module *)0)` whenever `MODULE` is not defined. `MODULE` is the
  per-object marker for a separately built loadable module; the retained #103
  config has `# CONFIG_MODULES is not set` and selects both MTU3 and MTK T-PHY
  built in (`=y`). Thus the T-PHY ops owner is NULL for this configuration.
- With `CONFIG_MODULES` disabled, `include/linux/module.h` supplies the inline
  `try_module_get(struct module *module) { return true; }`; the NULL owner
  cannot make the owner-acquisition branch defer. `module_put()` is likewise
  an empty stub, so the matching release path is harmless.

The examined active-source hashes are `phy-mtk-tphy.c`
`45dbe6ba85d5c1615b7c64019eb9b7a95e0e3d263e8e8c91b4c9d0672e3fc34d`,
`include/linux/export.h` `0d509bb61d36e8faea04742893c684ed9df99dc790197182aec3771914b3f7e7`,
and the retained config hash is
`a2bc8c12524185605159d7817270a63c71d5db3b7d9351beb6dba0272b99ef59`.
This closes the owner-ref explanation for that archived built-in config; it
does not prove that the config is byte-provenance-matched to the flashed
#103 Image. Consequently the remaining ordinary source-level defer candidate
is failure to match the actual parsed `phys` node against the registered
provider/child topology, still unconfirmed without #103's final LK FDT and
provider-list state. No build, config generation, test or device operation.

### Exact-image workspace search (2026-12-03)

A read-only SHA-256 census of all 285 workspace files ending in
`.img`, `.bin`, `.fdt`, or `.dtb` found no match for the recorded flashed #103
digest `ec21899ae9b148ab6a5f365d941ba94d8353db0f90f1f43354d12a419696e4bb`.
The only named #103 boot image in that set is the retained rebuild, whose hash
is `03407382e578d566057f8fb30cbc6de78591ff1e429dae8a21a24e78c44f2a6c`.
This search is bounded to those suffixes and the project workspace; it does not
rule out extensionless files or external backups. It confirms the exact
flashed image cannot currently be used to recover its packaged base FDT, so
the missing final LK handoff FDT remains the specific evidence gap.

No build, test, boot, flash, or device operation was performed for this
review.

### #103 runtime maximum-speed cross-check — 2026-12-11

The retained pstore's successful deferred MTU3 probe logs
`max_speed: high-speed` at `0.717288 s` (same init sequence as the earlier
`failed to get phy-0`). Source tracing shows this is the *effective* speed,
not an unambiguous readback of the DT property. The retained #103
`patched-sources/mtu3_core.c` initially assigns `mtu->max_speed =
usb_get_maximum_speed(dev)`; `drivers/usb/common/common.c::usb_get_maximum_speed`
reads `maximum-speed` and maps the string. But `mtu3_set_speed()` then clamps
any value above HIGH to HIGH when `mtu->is_u3_ip` is false. That flag is
initialized from `SSUSB_IP_DEV_U3_PORT_NUM(cap_dev)` in `mtu3_core.c`. A
missing/invalid speed property instead becomes UNKNOWN and is normalized to
SUPER_PLUS before the clamp. The log therefore proves the resulting effective
speed was HIGH, while leaving two source-level routes possible: the property
already said HIGH, or a faster property was clamped because the capability
register reported no U3 device port. The pstore does not expose the original
property value or that capability bit.

The retained #103 candidate DTB `build/independent-kernel103-force-vbus/
dtb-usb2-only.fdt` independently reports `maximum-speed = "high-speed"` and
`phys = <0xcb 3>`; its SHA-256 is
`356fddc0fad696845234905d74e5858b247eb1209282598f56b19d2b7f463272`. The
authenticated factory merged USB FDT instead has `maximum-speed =
"super-speed"` and two PHY specifiers (`<0xcb 3 0xd0 4>`), as recorded in
`mtu3-stock-resource-provider-defer-graph-20261211.md`. The retained hardware
live-DT dump also says `super-speed`, but is not claimed to be #103's final
handoff tree.

The retained #103 candidate DTB's `high-speed` property is consistent with
the runtime log, but is not uniquely implied by it; neither that candidate's
one-PHY route nor the factory tree's two-PHY/superspeed route can be assigned
to the final #103 handoff from this speed line alone. The candidate DTB is not
byte-attributed to the flashed image: the recorded flashed #103 image digest
differs from the retained rebuild, and the final LK handoff FDT remains
unavailable. The candidate's single USB2 PHY specifier is valid in that DTB,
yet the initial runtime lookup still deferred despite the earlier successful
T-PHY bind. Keep the provider-list/FDT discrepancy open; the effective-speed
observation does not resolve it.

Evidence hashes: pstore `2713b07868b5bcd3042c384bf029d31e68d14f1818113908dce19b54f321f2cd`;
candidate source `patched-sources/mtu3_core.c`
`c442218f66062c1f2e18f5945c5146b3972213319c253ba1d0abc9278a55087a`;
active `drivers/usb/common/common.c`
`b78ba3e6ae7f60b6905a22dba45cdb1ce4ea75c8ef2b16f8b31ce1f4bc13a1ed`;
hardware live-DT binary SHA-256
`44f29a20fca188932955bf6db6ec6699462e32cd5aaf40ea0cc809b2f254d854`.
No build, test, config generation, device operation, boot, or flash was
performed.

A bounded full-file search of that retained pstore finds one T-PHY driver
probe result (`usb-phy0@11e40000 returned 1` at `0.126689 s`) and no second
T-PHY bind record around the deferred MTU3 retry. The later `USB103 PHY0`
register diagnostics at `0.712474 s` and `0.908472 s` are emitted by the
USB2-PHY power-on path in the retained #103 T-PHY source, not a second driver
probe record. This narrows the visible event sequence: MTU3's first
`devm_of_phy_get_by_index()` deferred; on retry the PHY operation was reached;
the log shows no intervening T-PHY rebind. It still cannot reveal provider-list
contents, silent list changes, or the final FDT; the cause remains unresolved.
The inspected T-PHY source snapshot is
`build/independent-kernel103-force-vbus/patched-sources/phy-mtk-tphy.c`,
SHA-256 `9a2948d41f86c49057a1d9b228badcf1e8828c7da98ef3fd3ddc913ae386b06a`.

### Evidence-attribution guard for the `THIS_MODULE` owner check — 2026-12-12

The static Image/source review of the PHY `ops->owner` gate is complete; it is
not rerun here. Its conclusion for #103 is conditional: the archived #103
generated config records built-in MTU3/T-PHY and `CONFIG_MODULES=n`, but that
config is not independently tied to the exact kernel binary loaded in the
captured run. Therefore it cannot, by itself, exclude the `try_module_get()`
defer branch for that run. Keep factory Image/config behavior, archived #103
config, and actual #103 loaded-kernel provenance as three distinct facts. The
missing final LK FDT/provider-list evidence remains the primary unresolved
lookup attribution.

### Evidence-attribution guard for the `THIS_MODULE` owner check — 2026-12-12

The static Image/source review of the PHY `ops->owner` gate is complete; it is
not rerun here. Its conclusion for #103 is conditional: the archived #103
generated config records built-in MTU3/T-PHY and `CONFIG_MODULES=n`, but that
config is not independently tied to the exact kernel binary loaded in the
captured run. Therefore it cannot, by itself, exclude the `try_module_get()`
defer branch for that run. Keep factory Image/config behavior, archived #103
config, and actual #103 loaded-kernel provenance as three distinct facts. The
missing final LK FDT/provider-list evidence remains the primary unresolved
lookup attribution.
