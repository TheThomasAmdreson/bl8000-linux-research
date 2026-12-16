# `get_device_parent()` — factory Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
KALLSYMS/function entry: Image offset `0x800528`, VA `0xffffff8008880528`; body ends before the next function after `0x8006c7`. The retained Ghidra project labels it `FUN_ffffff8008880528`; identity as `get_device_parent()` is confirmed by the call at `device_add` offset `0x7ffc30` and source/control-flow correspondence.  
Active source: `drivers/base/core.c:2201–2258`, SHA-256 `eb1ee88663ebe01a35ca9b14ba7ce3220a912e948e86aed64c683658eb822f71`.

## Evidence and missing facets

The address index had the caller's raw `device_add()` listing and a call
mention, but no raw body, direct xrefs or pseudocode for this callee. The
installed skill supports batch pseudocode decompilation and individual
assembly/reference queries; REA's current binary session is closed. To avoid a
Ghidra 12.1 re-import, the saved analyzed Ghidra 12.2 project was queried once
with the read-only, no-analysis single-function script. It returned 104
instructions, 3 direct incoming references (2 calls, 1 data reference), and
pseudocode. No table is consumed. Exports:
`get-device-parent-image-export-20261212.json`,
`get-device-parent-stock-disassembly-20261212.s`,
`get-device-parent-stock-xrefs-20261212.tsv`, and
`get-device-parent-stock-pseudocode-20261212.c`. JSON SHA-256:
`e2d9446d8f024c7db35a7c8b1fe8599838df31c9608e2342be2bc573320384a3`.

## Branch comparison

| Factory Image | Active source | Result |
|---|---|---|
| `0x800538..0x800568`: test `dev->class` at `dev+0x348`; if NULL, use `parent->kobj` when a parent exists, otherwise use `bus->dev_root->kobj` if present or return NULL | `get_device_parent()` classless tail, `core.c:2250–2258` | Match. The saved candidate layout places `device.class` at decimal offset 840 (`+0x348`); Image call site supplies the exact `dev`/`parent` pair. |
| `0x80056c..0x800598`: with a class and no parent, use cached virtual-device parent or create/cache the `virtual` kobject | `virtual_device_parent()` and its caller at `core.c:2222–2231` / `2139–2148` | Match in cache/create/return flow. |
| `0x800548..0x800564`: with a class and parent, return `parent->kobj` directly only when parent has a class and the child class has no namespace type; otherwise select the parent kobject and continue through glue-directory handling | `core.c:2224–2228` | Match in condition order and selected pointer. |
| `0x800598..0x8005e8`: lock `gdp_mutex`, walk `class->p->glue_dirs`, compare the existing glue object's parent, take a kobject reference on a match, and unlock on both hit/miss | `core.c:2230–2243` | Match in search, reference and lock-release flow. |
| `0x8005ec..0x800684`: on miss allocate the 0x68-byte `class_dir`, initialize class/kobject/kset/parent/name, call `kobject_add`, release the lock, and on add failure put the object and return the error | `class_dir_create_and_add()` at `core.c:2177–2197`, called at `core.c:2246–2249` | Match at bounded allocation/initialization/add/cleanup scope. The 0x68 allocation equals the candidate `struct class_dir` size (`struct kobject` plus class pointer). |

The exact factory config has `CONFIG_BLOCK=y` but leaves
`CONFIG_SYSFS_DEPRECATED` unset (`stock-config-exact-autoconf-20261205.h`,
SHA-256 `905b7089cece4bfc477032f9b4a6ad2a1b7413304ba64a8e89027d5ef417d2cb`).
The active header therefore defines `sysfs_deprecated` as constant zero;
the legacy block-class branch in the source is removed, matching its absence
from this Image body.

For the MTU3 OF allocation path, existing Image/source evidence shows
`of_device_alloc()` selects the supplied parent or `platform_bus`; the
`platform_device_alloc()` source uses `kzalloc`, and this OF path does not set
a class pointer. That makes the classless portion the relevant static branch
for this platform-device construction path. It does not prove a runtime
`device_add()` call or sysfs result.

## Limits

The checked helper control flow matches active source at bounded
source-semantic scope; no discrepancy or source patch is indicated. This does
not independently compare the internals of `kobject_get/put`, list locks,
`kobject_add`, virtual-device creation, or allocation helpers, and it does not
claim compiled-object identity or runtime MTU3 registration. The candidate
Clang field layout is corroboration, not factory object-code parity. No build,
test, config generation, device action, boot or flash was performed.
