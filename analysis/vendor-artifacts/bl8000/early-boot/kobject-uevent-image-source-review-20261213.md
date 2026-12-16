# Factory kobject uevent environment — Image/source review

## Artifact and exports

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Ghidra 12.2 saved-project export was run once with `-readOnly -noanalysis` for the chain `kobject_uevent` → `kobject_uevent_env` → `add_uevent_var`. The batch JSON is `kobject-uevent-chain-image-evidence-20261213.json`, SHA-256 `c8b5c2bf156dca7576aa909a9c1ad0b1f558845835f89e5fb224e752f5d990b7`. It contains all 6 wrapper instructions/2 incoming refs, 420 environment-helper instructions/65 incoming refs, and 67 variable-helper instructions/95 incoming refs, plus pseudocode.
- Factory KALLSYMS resolves `kobject_uevent` at `0xffffff800922eca8`, `kobject_uevent_env` at `0xffffff800922e504`, and `add_uevent_var` at `0xffffff800922eb94`. Relevant helper targets include `kobject_get_path`, `kfree`, `mutex_lock/unlock`, `alloc_uevent_skb`, `netlink_has_listeners`, `netlink_broadcast_filtered`, and `consume_skb`; mappings are retained in `kobject-uevent-call-targets-kallsyms-lookup-20261213.txt`, SHA-256 `1c4a554b70236ab4c6117be0ae27f841b599998733a208bc3f6cce545ba42acb`.
- The 64-byte factory action pointer table at `0xffffff8009b8fc00` is exported in `kobject-actions-image-data-evidence-20261213.txt`, SHA-256 `3a380b8d48128de3fb3d422e362e3257f3c6c1e02334346b69f69e9476115c87`. Its first two pointers resolve in the same Image to `"add"` and `"remove"`, matching `KOBJ_ADD=0` and `KOBJ_REMOVE=1` in the active enum.

## Checked factory branches and source match

The six-instruction public wrapper forwards `(kobj, action, NULL)` to `kobject_uevent_env()`, matching `lib/kobject_uevent.c:638–642`.

At `kobject_uevent_env()` the factory Image:

1. Sets `state_remove_uevent_sent` before later checks when `action == KOBJ_REMOVE`; follows parent pointers until a kset is found and returns `-EINVAL` if none exists.
2. Returns success when `uevent_suppress` is set, the kset filter returns zero, or the selected subsystem name is NULL. Otherwise it selects the kset name callback or the kset kobject name.
3. Allocates a zeroed `0x1220`-byte `kobj_uevent_env`, obtains the object path, and adds `ACTION`, `DEVPATH`, and `SUBSYSTEM`, then optional caller entries and an optional kset uevent callback. Failures take the common cleanup path.
4. Sets `state_add_uevent_sent` for `KOBJ_ADD`; the `KOBJ_UNBIND` branch removes `MODALIAS` entries. Under the uevent mutex it increments the sequence and broadcasts. The observed netlink return handling converts `-ESRCH` and `-ENOBUFS` to success. It frees the path and environment before returning.

These branches match active `lib/kobject_uevent.c:455–628` at bounded control-flow scope. The bit updates also match `struct kobject` state-bit order in `include/linux/kobject.h:74–80`. This is static behavior only: runtime kset/filter/name callbacks, listener presence, allocation result and broadcast result are not inferred.

## Confirmed source discrepancy and correction

The factory allocation size and accesses establish the environment layout:

| Factory evidence | Implied layout |
|---|---|
| `kzalloc(..., 0x1220)` | `sizeof(struct kobj_uevent_env) == 0x1220` |
| env pointer array starts at `env+0x18`; index at `env+0x218` | 3 argv pointers, then 64 env pointers, then `envp_idx` |
| buffer starts at `env+0x21c`; `buflen` at `env+0x121c` | 4096-byte buffer followed by `buflen` |
| `add_uevent_var()` rejects index `> 0x3f` and computes `0x1000 - buflen` | 64 slots and 4096-byte buffer |

This did not match the active header values `UEVENT_NUM_ENVP=32` and `UEVENT_BUFFER_SIZE=2048`. Changed only those two constants in `sources/linux-4.19.191-stock-reconstruction/include/linux/kobject.h` to 64 and 4096. With the existing three-pointer `argv` prefix, the resulting source layout is 24 + 512 + 4 + 4096 + 4 = `0x1220`, matching factory offsets exactly. Active `add_uevent_var()` uses `ARRAY_SIZE(env->envp)` and `sizeof(env->buf)`, so the corrected constants also reproduce the factory helper bounds at `lib/kobject_uevent.c:652–675`.

### Captured stock-config provenance for `CONFIG_UEVENT_HELPER`

The earlier provenance caveat is resolved by the retained 2026-11-30 stock
boot capture. Its `identity.txt` records
`4.19.191+ #1 SMP PREEMPT Mon Jan 8 11:37:06 CST 2024`; the factory Image's
embedded `linux_banner` string is the same full version/build/compiler string:
`Linux version 4.19.191+ (nobody@android-build) (Android ... clang version
11.0.1 ... LLD 11.0.1 ...) #1 SMP PREEMPT Mon Jan 8 11:37:06 CST 2024`.
The capture README identifies that live kernel as the running stock kernel.
The captured `kernel-config.txt` (SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`)
explicitly has `# CONFIG_UEVENT_HELPER is not set`. Its adjacent
`identity.txt` SHA-256 is
`67b6f218830d51ada5d3c4a1beb2a81c7383ccc592d27cb0db8ce0116781a861`.
Independently, factory `kobject_uevent_env()` pseudocode at
`0xffffff800922e504` has no helper-path references (`uevent_helper`,
`init_uevent_argv`, `kobj_usermode_filter`, or
`call_usermodehelper_exec`) and ends after the netlink broadcast and common
cleanup. The captured config and Image's compiled branch therefore agree at
the stock-build identity supported by this capture. This settles the config
selector for this edge; it does not prove a runtime uevent delivery result.
No build or test was run.

## Limits

This review does not establish runtime uevent delivery, the exact kset selected for each runtime device, callback results, listener presence, allocation result or broadcast result. It closes the wrapper/environment/variable-helper source edge, confirms the disabled helper selector against the matching stock-build capture, and corrects the confirmed buffer-size mismatch. The PM sysfs checklist row remains Partial for broader `device_add()` error/unwind coverage and runtime outcomes. Static only; no generated config, build, test, device operation, boot or flash.
