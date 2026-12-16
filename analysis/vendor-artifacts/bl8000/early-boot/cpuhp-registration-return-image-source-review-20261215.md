# Factory CPU-hotplug dynamic-state registration and return path — 2026-12-15

## Scope and identity

This review follows the exact CPU-hotplug call made by factory
`irq_sw_mode_init()` and compares the dynamic-state allocator/registration
result against the active Linux 4.19.191 reconstruction. It checks static
control flow only; it does not claim that a callback ran on the phone.

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`
- `irq_sw_mode_init`: `0xffffff8008be7acc`; call to
  `__cpuhp_setup_state` at `0xffffff8008be7b48`.
- `__cpuhp_setup_state_cpuslocked`: `0xffffff800822f04c`.
- `__cpuhp_setup_state`: `0xffffff800822f2f8`.
- Exact embedded config enables `CONFIG_SMP`, `CONFIG_HOTPLUG_CPU`, and
  `CONFIG_GENERIC_BUG`.

## Factory call arguments and wrapper

The saved `irq_sw_mode_init` raw listing passes state `0xae`, string
`irq_sw_mode:online`, `invoke=false`, the add callback, the remove callback,
and `multi_instance=false`. Ghidra direct-reference export records the call
at `0xffffff8008be7b48` to the wrapper at
`0xffffff800822f2f8`. The wrapper at `0xffffff800822f2f8` acquires/releases
the CPU-hotplug read lock around the internal call at
`0xffffff800822f38c`; active `__cpuhp_setup_state()` does the same at
`kernel/cpu.c:1772–1785`.

The source inline `cpuhp_setup_state_nocalls()` at
`include/linux/cpuhotplug.h:219–235` forwards `invoke=false` and
`multi_instance=false`, matching those Image arguments.

## Checked internal branches

Factory `__cpuhp_setup_state_cpuslocked()` at `0xffffff800822f04c` matches
active `kernel/cpu.c:1713–1768` in the checked paths:

1. Invalid state or NULL name returns `-EINVAL`.
2. The dynamic online range begins at `0xae` and ends at `0xcc`; the first
   empty slot is selected. Active `cpuhp_reserve_state()` scans the same
   `CPUHP_AP_ONLINE_DYN..CPUHP_AP_ONLINE_DYN_END` range at lines 1514–1537.
3. If a slot is already occupied after selection, registration returns
   `-EBUSY`.
4. The callbacks and label are stored in the chosen slot. Because the caller
   supplied `invoke=false`, the helper skips the present-CPU callback loop.
   This is registration only; it proves no CPU hotplug callback executed.
5. On successful allocation the positive state number is returned. On a
   negative error, the caller receives that negative value. The dynamic slot
   exhaustion branch warns and returns `-ENOSPC` in both the Image and active
   source.

## Warning BRK interpretation

The Image's allocator warning BRK is at `0xffffff800822f10c`; the outer
`irq_sw_mode_init` warning BRK is at `0xffffff8008be7b88`. The retained
`__bug_table` entries decode to flags `0x0901` for both addresses; bit 0 is
`BUGFLAG_WARNING`. The exact bytes and offsets are in
`cpuhp-warning-bug-table-entry-decode-20261215.txt` (SHA-256
`d8c4e3eea0c31e0c911d6c3f84ab96160885c2c28ea80df0a18f18d3f698b7e9`).
Active arm64 `traps.c:778–793` handles this warning trap by skipping the BRK
and resuming. Thus Ghidra's decompiler warning that the BRK “does not return”
is not the runtime semantics for these table entries. In particular, the
outer Image branch corresponds to recoverable `WARN_ON(ret < 0)`, not
`BUG_ON(ret < 0)`; the active GIC source has been restored to `WARN_ON`.

## Retained evidence and facets

- `cpuhp-setup-state-cpuslocked-ghidra-export-20261215.txt`: raw instructions
  and pseudocode for `0xffffff800822f04c`; SHA-256
  `a49619b7adb0daa03747335a5075dcb0b2cae0c32a128a775dbba37f6e33c192`.
- `cpuhp-setup-state-ghidra-export-20261215.txt`: raw instructions and
  pseudocode for `0xffffff800822f2f8`; SHA-256
  `f6e074ad5b03640866ac23967fc947b9b8283bcc190d8239dca48b486e522e0e`.
- `cpuhp-setup-state-xrefs-ghidra-readonly-20261215.log`: read-only direct
  incoming/outgoing references for both functions; SHA-256
  `306333a3c3ef343156ce522b85ab4578498b39d2b37950840bbdebd06e89935d`.
- `cpuhp-setup-state-kallsyms-lookup-20261215.txt`: exact Image symbol names
  for both addresses; SHA-256
  `0e02d7045dfb9d279f5a267afc2bc3236fe91adcb11de47bef91738db2de891d`.
- Factory warning-table entries: `cpuhp-warning-bug-table-entry-decode-20261215.txt`.

Ghidra incoming-reference lists are saved-project references, not proof of
complete indirect callers. They do record the direct `irq_sw_mode_init` call
to the wrapper and the wrapper call to the internal helper. The no-analysis
Ghidra project was opened read-only.

## Result and limits

No CPU-hotplug helper discrepancy was found for this caller's argument and
return path, and no patch to `kernel/cpu.c` was needed. The factory warning
path continues after BRK; it does not establish whether registration actually
returned a negative value on any boot. No runtime slot membership, callback
execution, generated config, build, test, or device operation is inferred.
