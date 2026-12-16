# Factory PSI proc and trigger file operations recovery

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Evidence collected

The saved Ghidra project was queried read-only. The batched export
`psi-file-ops-ghidra-evidence-20261214.json` (SHA-256
`e5d05f6aefcf29e3e7c2d8a61527d34efc63306c7eacebdde29df3851540fc55`)
contains raw instructions, pseudocode and direct incoming refs for 13
functions: `psi_trigger_poll` (`0xffffff800829a2d8`), `psi_io_write`
(`...a3e4`), `psi_fop_poll` (`...a3fc`), `psi_io_open` (`...a420`),
`psi_fop_release` (`...a444`), `psi_write` (`...a4bc`), `psi_io_show`
(`...a674`), `psi_memory_write` (`...a694`), `psi_memory_open` (`...a6ac`),
`psi_memory_show` (`...a6d0`), `psi_cpu_write` (`...a6f0`), `psi_cpu_open`
(`...a708`), and `psi_cpu_show` (`...a72c`). Their exact symbol spellings
are in `psi-factory-symbol-inventory-20261212.txt`; many local symbols carry
the Image's CFI hash suffix.

The separate `psi_proc_init` export
`psi-proc-init-ghidra-evidence-20261214.json` (SHA-256
`6c1fc48a5e9c1d2d213235fb67bab6fa933f475739eb1116255225a7058242b7`)
contains 30 instructions, pseudocode and two incoming refs at
`0xffffff8009c366b8..0xffffff8009c3672f`. Factory KALLSYMS maps its calls at
`0xffffff80084a4d60`/`0xffffff80084a4f8c` to `proc_mkdir`/`proc_create`. It
creates `pressure`, then `pressure/io`, `pressure/memory` and `pressure/cpu`
with mode 0, null parent and the respective fops table. The initcall descriptor
`0xffffff8009d388e8` identifies `psi_proc_init` as level-6 initcall 203;
the callback CFI target is `0xffffff80092719a4`.

Raw data for the three 0x120-byte factory tables is retained in
`psi-io-fops-data-evidence-20261214.txt`,
`psi-memory-fops-data-evidence-20261214.txt`, and
`psi-cpu-fops-data-evidence-20261214.txt` (hashes are recorded in the address
index). All three tables have the same layout: `seq_lseek.cfi_jt` at +0x08,
`seq_read.cfi_jt` at +0x10, resource-specific write CFI thunk at +0x18,
`psi_fop_poll` CFI thunk at +0x40, resource-specific open CFI thunk at +0x68,
and `psi_fop_release` CFI thunk at +0x78; the other captured slots are zero.
`psi-fileops-kallsyms-targets-20261214.txt` resolves the shared sequence
operations, PSI CFI thunks, `proc_mkdir`, `proc_create`, `single_open` and
`single_release`. The table addresses are `psi_io_fops=0xffffff8009a0d5b0`,
`psi_memory_fops=0xffffff8009a0d6d0`, and `psi_cpu_fops=0xffffff8009a0d7f0`.

## Factory behavior mapped to source

- The three open callbacks call `single_open` with their resource-specific
  show wrapper; each show wrapper calls `psi_show(&psi_system, resource)`.
- `psi_write` rejects disabled PSI, zero-length writes and user-copy errors;
  copies at most 32 bytes, terminates the buffer, creates a global PSI trigger,
  swaps `seq->private` under `seq->lock`, and returns the original byte count.
  The three write wrappers select I/O, memory or CPU.
- `psi_trigger_poll` returns `DEFAULT_POLLMASK|EPOLLERR|EPOLLPRI` when disabled
  or when no trigger is attached. Otherwise it reads the trigger under RCU,
  takes a kref, registers the wait queue, clears the event with cmpxchg and
  adds `EPOLLPRI` when an event was pending; the final kref drop may destroy
  the trigger. `psi_fop_poll` obtains the trigger from seq-file private data.
- `psi_fop_release` calls `psi_trigger_replace(..., NULL)` before
  `single_release`. The helper detaches/drops the old trigger only when PSI is
  enabled; its disabled early return leaves the pointer untouched.
- `psi_proc_init` creates the three proc paths above and returns zero; the
  Image does not branch on the return values of the individual proc calls.

These are static code/table facts. They do not prove that the initcall ran, the
proc entries were created successfully, or a userspace process read/wrote them.

## Source recovery

Restored the 13 exported functions, three `file_operations` tables, and
`psi_proc_init` in active
`sources/linux-4.19.191-stock-reconstruction/kernel/sched/psi.c`. The function
names and Linux API spellings use the BL8000 4.19 comparison tree; control
flow, arguments, table slots and pointer targets above are checked against the
factory Image. Active psi.c SHA-256:
`3343832a48dae00c0b8308a4a71f02bc5fde5e7a7716d3324c71d4b00def483c`.

This closes the reviewed PSI proc/file-operation source slice only. Full PSI
Kbuild and caller/source closure and the broader boot audit remain Partial. No
build, test, config generation, device run, boot or flash was performed.
