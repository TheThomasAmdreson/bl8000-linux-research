# Factory wakeup class creation and registration — Image/source review

## Artifact identity and focused exports

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Caller `wakeup_sources_sysfs_init()` at `0xffffff8009c5fddc` and its initcall are already recorded in `dpm-sysfs-no-pm-image-source-review-20261213.md` and `initcall-descriptor-callbacks-20261201.md`. Its factory call at `0xffffff8009c5fdf8` passes NULL owner, the string `"wakeup"`, and a lock-class key to `__class_create()`.
- Saved-project Ghidra 12.2 read-only/no-analysis export of factory `__class_create()` at `0xffffff8008888304`: `class-create-helper-image-evidence-20261213.json`, SHA-256 `44725c87edae8eb2ab5407421d7d43dfbb7afda16ddd609c2e9be29f1eb49726`. It contains 35 raw instructions, 81 incoming entry references, and pseudocode.
- Saved-project Ghidra 12.2 read-only/no-analysis export of factory `__class_register()` at `0xffffff8008888120`: `class-register-helper-image-evidence-20261213.json`, SHA-256 `b9a3b5c0aa91eaf7863923bb3e29eec4bdb108c16cb4ace6d14b85bb59be2840`. It contains 86 raw instructions, 32 incoming entry references, and pseudocode.
- Factory KALLSYMS resolves both function names and the direct helpers in `class-register-call-targets-kallsyms-lookup-20261213.txt` (SHA-256 `e6bf3774ecebce0a97b27a543cbce189ff2e2e609bc5829c120910f58c7b6633`). The decoder revalidated all 168,096 name markers. Its unrelated default PWM matches are not used.
- Factory `stock-config-exact-autoconf-20261205.h` (SHA-256 `905b7089cece4bfc477032f9b4a6ad2a1b7413304ba64a8e89027d5ef417d2cb`) has `CONFIG_BLOCK=y` and `CONFIG_SYSFS_DEPRECATED` unset.
- After resolving the chain, one consolidated Ghidra 12.2 read-only/no-analysis pass exported all three addresses into `wakeup-class-registration-chain-image-evidence-20261213.json`, SHA-256 `ddb3c752ecdac6c3a92a790cff38d1bc4e7a866f6271ed94778a3b5e12303d08`. It contains `__class_create` (35 instructions/81 refs), `__class_register` (86/32), and `kset_register` (29/5). Its raw instructions, pseudocode, and entry refs were checked equal to the three earlier focused exports. The updated index points these functions to the later five-function consolidated export described below.

## Factory behavior compared with the active source

Factory `__class_create()` allocates `0x98` bytes with flags `0x6080c0` (including `__GFP_ZERO`), writes the name and owner, installs the class-release callback, and calls exact KALLSYMS `__class_register(cls, key)` at `0xffffff800888835c`. A zero result returns the class pointer. A nonzero result frees the allocation and returns the encoded error. This matches active `drivers/base/class.c:219–242`; for the built-in wakeup class, the caller's NULL owner corresponds to the active tree's built-in `THIS_MODULE` value.

At `__class_register()` the Image optionally emits the dynamic debug message, allocates a zeroed `0x228`-byte class-private object, initializes the device klist with the class-device get/put callbacks, initializes the interface list and glue-dir kset, initializes the mutex with the supplied lock key, and names the embedded subsystem kobject from `cls->name`. The allocation and name errors return `-ENOMEM` or the name error after freeing the private object.

On the continuing branch, the Image fills `cls->dev_kobj` from exact KALLSYMS global `sysfs_dev_char_kobj` when it is NULL. It sets the private subsystem kset to `class_kset`, installs the `class_ktype` pointer, stores the class pointer in the private object, and calls exact `kset_register()`. A registration error frees the private object and returns that error. Success calls `sysfs_create_groups(class_get(cls), cls->class_groups)`, drops the class reference with `kobject_put()`, and returns the group-creation result.

This matches active `drivers/base/class.c:146–190`, including the `CONFIG_BLOCK` conditional: with `CONFIG_SYSFS_DEPRECATED` disabled, the legacy block-class exception is removed and `class_kset` is selected, as in the factory body. It also matches the active `__class_create()` error handling and `wakeup_sources_sysfs_init()` at `drivers/base/power/wakeup_stats.c:208–214`, which stores the returned class and returns `PTR_ERR_OR_ZERO()` from the postcore initcall.

For this specific wakeup class, the factory zeroed `__class_create()` allocation initializes only name, owner and release; neither helper writes `class_groups` (the third pointer field, also passed as `param_1[2]` to `sysfs_create_groups()`). It therefore remains NULL on this path. The already reviewed factory `sysfs_create_groups()` body and active `fs/sysfs/group.c:190–197` both return success immediately for a NULL groups pointer. This closes the class-groups tail for this caller without claiming the helper's non-NULL group cases.

## Factory kset registration helper

Factory `kset_register()` at `0xffffff800922d288` was exported from the same saved project in a separate read-only/no-analysis pass because its body was missing from the saved evidence. `kset-register-image-evidence-20261213.json` (SHA-256 `a11f1dc568b68a3acb064039bf5196a8974523f9996161014c848b570435b846`) contains all 29 instructions, five incoming entry references, and pseudocode. The factory body rejects a NULL kset with `-EINVAL`, performs the inlined `kset_init()` state/list/lock initialization, calls exact `kobject_add_internal()` at `0xffffff800922d2fc`, returns its error without emitting an event, and on success calls the exact KALLSYMS CFI entry `kobject_uevent.cfi_jt` at `0xffffff80092516fc` with `KOBJ_ADD`, then returns zero. The call targets and identities are in `kset-register-call-targets-kallsyms-lookup-20261213.txt` (SHA-256 `2d8c863f01a3fece52865f153b87396bd786969e7bca224de0950f1226b020fd`).

This matches active `lib/kobject.c:783–788,825–837`: `kset_init()`, `kobject_add_internal()`, error return, then `kobject_uevent(..., KOBJ_ADD)` on success. The exact `kobject_add_internal()` body has its own Image/source review, `kobject-add-internal-image-source-review-20261212.md`. This closes the `kset_register()` wrapper and branch order; the CFI thunk/event internals and lower callback table are not newly claimed here.

## Result and limits

The factory class-create allocation, field setup, registration call, error returns, class-private initialization, kset registration and class-group call order match active source at bounded control-flow/semantic scope. The helper target names and caller are factory-KALLSYMS/Image supported. No source discrepancy or patch is indicated.

## Kobject-name helper follow-up

Factory `kobject_set_name()` at `0xffffff800922c4fc` and `kobject_set_name_vargs()` at `0xffffff800922c418` were subsequently exported with the three class-registration functions in one Ghidra 12.2 `-readOnly -noanalysis` pass. The five-function JSON is `wakeup-class-registration-chain-full-image-evidence-20261213.json`, SHA-256 `9f577467b76623fcf6f0038a4ce40f9fddac16ef7ac72e60304141b439264a59`. It contains all instructions, incoming entry refs, and pseudocode: `kobject_set_name` (29/9), `kobject_set_name_vargs` (57/8), `__class_create` (35/81), `__class_register` (86/32), and `kset_register` (29/5). The exact helper names for `kvasprintf_const`, `strchr`, `kstrdup`, `kfree_const`, `strreplace`, and `__stack_chk_fail` are resolved from factory KALLSYMS in `kobject-set-name-call-targets-kallsyms-lookup-20261213.txt`; `kobject_set_name` and its vargs helper are independently resolved in `kobject-set-name-kallsyms-lookup-20261213.txt`.

The factory vargs helper first returns success if `fmt` is NULL while the object already has a name. Otherwise it calls `kvasprintf_const(GFP_KERNEL, fmt, vargs)` and returns `-ENOMEM` for a NULL result. It searches the result for `/`; only when found does it duplicate the string, release the prior const-or-allocated string, return `-ENOMEM` if duplication failed, and replace `/` with `!`. On success it releases the old `kobj->name` with `kfree_const()` and stores the new string. The public wrapper forwards its varargs to this helper, returns its result, and checks the stack canary. This matches active `lib/kobject.c:273–327` at control-flow and helper-call scope.

For the wakeup class caller, the already reviewed call supplies the `"%s"` format and class name `"wakeup"`, so the slash-replacement branch is not selected for this input. The report establishes the branch logic and caller arguments statically; it does not claim that allocation succeeds at runtime. No source discrepancy or patch is indicated.

## Factory class_ktype table follow-up

Ghidra 12.2 read-only data export at `0xffffff8009e28a38` captured 64 bytes and references in `class-ktype-image-data-evidence-20261213.txt` (SHA-256 `3e93e6175f3d62a865b55efabfa38f58e0a090c68f3ac12baf437f358246f8a5`). The six `struct kobj_type` slots, interpreted as little-endian 64-bit pointers, are:

| Offset | Factory value | Factory identity / meaning |
|---|---|---|
| `+0x00` | `0xffffff800925abd0` | CFI entry `class_release` |
| `+0x08` | `0xffffff8009a9acb0` | `class_sysfs_ops` table |
| `+0x10` | `NULL` | `default_attrs` |
| `+0x18` | `0xffffff80092533a4` | CFI entry `class_child_ns_type` |
| `+0x20` | `NULL` | `namespace` |
| `+0x28` | `NULL` | `get_ownership` |

The two callback symbols are exact factory KALLSYMS CFI names in `class-ktype-callback-targets-kallsyms-lookup-20261213.txt` (SHA-256 `1532cb1701d4d54f06b1e7930ef0030a7894cf725fe835be92879d9fd1fd9681`). The 16-byte sysfs-ops object at `0xffffff8009a9acb0` is exported in `class-sysfs-ops-image-data-evidence-20261213.txt` (SHA-256 `7e689194722995c042adcaa9a5d4368dd23d967e0edfa38f85c42826afb0e335`); its slots resolve through exact KALLSYMS to `class_attr_show` at `0xffffff80092603dc` and `class_attr_store` at `0xffffff8009266060`, documented in `class-sysfs-ops-call-targets-kallsyms-lookup-20261213.txt` (SHA-256 `443e8995742f6908127c2533aab07ad90541ed453b190ced1e7c35b8f1f66cbc`). This matches the active `drivers/base/class.c:48–84` initializer and `struct kobj_type` field order in `include/linux/kobject.h:145–151`; the factory `default_attrs` zero is also consistent with the earlier observed empty `populate_dir()` loop.

This closes the factory callback-table layout and target mapping at bounded static scope. Callback execution and non-NULL class-group behavior are not inferred. Runtime allocation/initcall success and broader `device_add()` error/unwind coverage remain open. No source discrepancy or patch was indicated for these class-table edges. Static only; no build, test, generated config, device action, boot, or flash.

## Factory class release and child namespace callbacks

Factory KALLSYMS names the table callbacks `class_release` at
`0xffffff8008888b5c` and `class_child_ns_type` at `0xffffff8008888c30`; the
matching CFI entries in the table are `0xffffff800925abd0` and
`0xffffff80092533a4`. `class-release-image-evidence-20261213.json` is the
read-only Ghidra export for the 53-instruction release body (2 entry refs,
pseudocode included). Its VA range is `0xffffff8008888b5c..0xffffff8008888c2f`.
The saved `class-release-ns-callbacks-address-range-20261213.txt` includes raw
instructions for both callbacks. Ghidra did not define a function object for
the three-instruction namespace callback, so no pseudocode is claimed; the
address-range export plus `class-child-ns-address-ref-evidence-20261213.txt`
shows its instructions and the CFI entry's unconditional branch to it.
KALLSYMS mappings are retained in `class-release-kallsyms-matches-20261213.txt`
and `class-child-ns-kallsyms-matches-20261213.txt`.

`class_release()` loads the owning class from the embedded kobject's private
object, optionally emits the debug message, reads `class->class_release`,
calls it through the checked CFI path when non-NULL, otherwise optionally logs
the missing-release warning, then frees the containing `subsys_private`
allocation (`kobj - 0x18`). This matches active `drivers/base/class.c:48–62`
and the embedding set up by `__class_register()`.

`class_child_ns_type()` loads the class through the same private-object field
and returns `class->ns_type`; its three raw instructions match
`drivers/base/class.c:64–70`. The data and code references map the `class_ktype`
slot through its exact CFI entry to this body. These are source/control-flow
findings only; neither callback's runtime invocation/result is established.
