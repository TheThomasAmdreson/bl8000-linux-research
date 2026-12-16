# Factory FunctionFS descriptor callbacks — 2026-12-05

## Artifact identity and callback boundaries

Source Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Exact KALLSYMS function spans:

| Callback | Body VA and span | Image offset | CFI thunk → body |
|---|---|---:|---|
| `__ffs_func_bind_do_descs` | `0xffffff8008cf17a8..0xffffff8008cf195c` | `0xc717a8..0xc7195c` | `0xffffff80092554a0` → body; branch `0x17ea70c2` |
| `__ffs_func_bind_do_nums` | `0xffffff8008cf195c..0xffffff8008cf1a54` | `0xc7195c..0xc71a54` | `0xffffff80092554a8` → body; branch `0x17ea712d` |
| `__ffs_func_bind_do_os_desc` | `0xffffff8008cf1a54..0xffffff8008cf1c0c` | `0xc71a54..0xc71c0c` | `0xffffff8009258a38` → body; branch `0x17ea6407` |

Raw bounded listings are `ffs-bind-do-descs-stock-disassembly-20261205.s`,
`ffs-bind-do-nums-stock-disassembly-20261205.s`, and
`ffs-bind-do-os-desc-stock-disassembly-20261205.s`. The callback targets and
CFI thunks are independently named in
`functionfs-stock-kallsyms-20261205.txt`. These callbacks correspond to active
`f_fs.c` at lines 2708, 2797, and 2852.

## `__ffs_func_bind_do_descs`

The exact body follows the active callback arguments `(type, valuep, desc,
priv)` in AArch64 registers `w0, x1, x2, x3` and returns `w0`. It immediately
returns zero unless entity `type==FFS_DESCRIPTOR`. For descriptors it stores
the descriptor pointer in the current speed's descriptor array selected in
order super-speed, high-speed, then full-speed. Null or non-endpoint
descriptors return zero after storage.

For `USB_DT_ENDPOINT` (`bDescriptorType==5`), the body searches the 30
configured endpoint addresses `eps_addrmap[1..30]`, matching the source's
`FFS_MAX_EPS_COUNT==31` loop. A missing address returns `-3`: the inlined
`ffs_ep_addr2idx()` returns `-ENOENT` (`-2`), then the caller subtracts one to
convert to zero-based `idx`. It selects the descriptor slot for the active
speed and returns `-EINVAL` (`-22`) if that slot is already occupied.

For an endpoint already allocated in another speed's pass, it rewrites the
current descriptor address from the full-speed endpoint descriptor, and copies
the full-speed packet size when the current packet-size field is zero. For a
new endpoint it calls `usb_ep_autoconfig(gadget, desc)`, returns
`-ENOTSUPP` (`-524`) if autoconfig fails, stores the endpoint's `driver_data`,
allocates a request with the exact `GFP_KERNEL` mask `0x006000c0`, and returns
`-ENOMEM` (`-12`) on allocation failure. On success it records endpoint and
request pointers, builds the endpoint-number reverse map, and restores the
original descriptor address only when `FUNCTIONFS_VIRTUAL_ADDR` is set. This
matches active source branch-for-branch at the semantic level.

## `__ffs_func_bind_do_nums`

The exact body dispatches by entity type as in the active switch:

- Descriptor entity: return zero because endpoint descriptors were handled in
  the preceding pass.
- Interface entity: use `*valuep` as index into the signed short interface map;
  if unset, call `usb_interface_id(conf, &func->function)`, propagate a
  negative result, store it, then replace the source value with the assigned
  interface ID.
- String entity: replace the source value with
  `stringtabs[0]->strings[*valuep - 1].id`.
- Endpoint entity: endpoint descriptors return zero. Other endpoint-related
  descriptor entities use `(endpoint_number & 0x0f) - 1`; missing endpoint
  state returns `-EINVAL`. The rewritten endpoint address comes from the
  full-speed descriptor when present, otherwise the high-speed descriptor.

On non-error paths the function writes the replacement byte and returns zero.
The output preserves the source's byte truncation and signed-interface checks.

## `__ffs_func_bind_do_os_desc`

The body dispatches OS descriptor entity 1 to extended compatible IDs and
entity 2 to extended properties. Compatible-ID handling copies the combined
CompatibleID/SubCompatibleID bytes, binds the interface ID through
`interfaces_nums`, and returns the fixed descriptor size. Extended-property
handling allocates the next property/name/data slices from the pre-sized
`ffs_data` regions, decodes little-endian type/name/data lengths, copies name
and value bytes, converts the four Unicode property types to byte lengths
reported as WCHAR counts (multiply stored lengths by two), updates total
property length/count, links the property into its list, and returns the
descriptor length byte. Other entity types return zero after the source's
debug-only unknown-type branch. This agrees with active source's `u8 length`
and property conversion logic.

## Conclusion and limits

The three descriptor callbacks and their Image CFI thunks are source-represented
by the active reconstruction at the semantic level. The check includes speed
descriptor selection, endpoint allocation/reuse, duplicate/error paths,
interface/string/endpoint number rewriting, OS-compatible-ID/property handling,
and callback CFI target identity. This closes the callback handlers, not the
entire caller's VLA allocation, all `ffs_do_descs()` traversal/error cleanup,
per-configuration refcount unwind, mount/data lifecycle, or actual factory
runtime function list. No compiler-byte parity is asserted; Ghidra timed out
and this finding is based on exact Image KALLSYMS/raw disassembly against the
active source. No build, test, flash, boot, reboot, or device operation was
performed.
