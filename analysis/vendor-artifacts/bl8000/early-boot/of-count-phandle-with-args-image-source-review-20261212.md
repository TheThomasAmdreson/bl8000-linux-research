# `of_count_phandle_with_args()` — factory Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Active source SHA-256 (`drivers/of/base.c`): `714fcb01b76383c5a157f7973372367abbd28f0cee06fc34cec3c80a5ec50440`.  
Scope: the MTU3 `phys` phandle count call and its one Image implementation.

## Retained Ghidra evidence

The saved project `ghidra-project/bl8000-vendor-4.19-corrected.gpr`, program
`vendor-4.19.Image`, was opened with Ghidra 12.2 using `-readOnly -noanalysis`.
Only function VA `0xffffff8008e715d8` was exported. The project was not
reanalyzed or modified. Evidence files:

- `of-count-phandle-with-args-ghidra-evidence-20261212.json` — metadata, raw
  instruction bytes, operands, pseudocode and references.
- `of-count-phandle-with-args-image-export-20261212.s` — 70 raw instructions.
- `of-count-phandle-with-args-image-export-20261212.c` — Ghidra pseudocode.

Ghidra labels the function `FUN_ffffff8008e715d8`; the symbol attribution to
`of_count_phandle_with_args` is supported by the saved MTU3 call-site report,
the three arguments, and the function's behavior matching the source helper.
The previously retained `mtu3-get-ssusb-rscs-source-review-20261205.md`
records the KALLSYMS attribution. Ghidra's saved reference manager returns 29
references to the function entry: 28 direct calls and one data reference.
This describes references retained in that analyzed project; computed or
otherwise unrecorded references are not excluded.

## Caller and arguments

At Image VA `0xffffff8008ca2df8`, in `mtu3_probe`, the call passes the MTU3
node, string `phys`, and string `#phy-cells`. This is the source API's
`(np, list_name, cells_name)` order. For the authenticated factory merged FDT,
the `phys` property has two tuples: USB2 `<0xcb 3>` and USB3 `<0xd0 4>`. This
is static FDT evidence; it does not establish which exact tree LK handed to
attempt #103.

## Verified Image branches and source comparison

The Image function at `0xffffff8008e715d8` walks the node's property list
(`np + 0x58`) and compares each property name with the supplied list name. A
missing node/property or a null property value returns `-ENOENT`. On a match,
it sets up the phandle-iterator state and repeatedly calls the iterator-next
routine at `0xffffff8008e70bd0`. Each zero return increments the count. The
loop's terminal `-ENOENT` is translated to the count; any other iterator error
is propagated. The function also checks the stack canary before returning.

These branches match active `drivers/of/base.c`:

- `of_count_phandle_with_args()`, lines 1707–1724, initializes the iterator,
  returns an init error, counts successful `of_phandle_iterator_next()` calls,
  propagates errors other than `-ENOENT`, and returns the count.
- `of_phandle_iterator_init()`, lines 1233–1257, zeroes the iterator, looks up
  the property and returns `-ENOENT` if absent, then sets list bounds and
  iterator inputs. This setup is inlined in the Image function.
- `of_phandle_iterator_next()`, lines 1259–1327, advances through the tuples
  and returns `-ENOENT` at the end. Its Image target is `0xffffff8008e70bd0`;
  a separately retained iterator disassembly is
  `of-phandle-iterator-and-args-stock-disassembly-20261201.s`.

No source mismatch was found in this bounded count/termination/error mapping;
no kernel source change is indicated.

## Limits and next edge

This closes the static count helper, not the reason for the first #103 PHY
lookup defer. The exact final LK FDT for #103, provider-list contents at the
first `_of_phy_get()` lookup, and numeric first `PTR_ERR` remain unavailable.
Pstore's first defer and later successful retry remain historical runtime
observations and are not inferred from this Image/source comparison. The
`THIS_MODULE` owner review remains complete and its #103 consequence remains
conditional on whether the archived config corresponds to the loaded kernel.

Next use the saved iterator-next/provider evidence to check one still-open
provider-side branch, then continue boot-critical config/source closure and
the exact #103 LK/FDT/watchdog evidence gaps. No build, test, config
generation, device operation, boot, or flash was performed.
