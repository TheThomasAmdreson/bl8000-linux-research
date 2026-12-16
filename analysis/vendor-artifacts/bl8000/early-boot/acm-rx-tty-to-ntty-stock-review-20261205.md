# ACM RX: TTY flip worker to N_TTY

## Evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Active source: `sources/linux-4.19.191-stock-reconstruction`.
- Raw stock instruction slices and SHA-256 are listed below.
- Related upstream-in-path reconstruction:
  `acm-qmu-rx-giveback-chain-20261205.md`.

## Function and symbol map

| Function | Factory Image VA | Image offset | Role |
|---|---:|---:|---|
| `tty_schedule_flip` | `0xffffff8008709e0c` | `0x689e0c` | Release-commit current buffer and enqueue flip work |
| `tty_flip_buffer_push` | `0xffffff8008709fc8` | `0x689fc8` | Wrapper to `tty_schedule_flip` |
| `flush_to_ldisc` | `0xffffff800870a074` | `0x68a074` | Drain committed flip data and invoke client callback |
| `tty_port_default_receive_buf` | `0xffffff800870a2a4` | `0x68a2a4` | Acquire line-discipline reference and dispatch data |
| `tty_ldisc_receive_buf` | `0xffffff8008709ec4` | `0x689ec4` | Dispatch `receive_buf2` or legacy `receive_buf` |
| `n_tty_receive_buf2` | `0xffffff8008702dc8` | `0x682dc8` | N_TTY callback wrapper |
| `n_tty_receive_buf_common` | `0xffffff8008703554` | `0x683554` | N_TTY input processing and read-buffer publication |
| `queue_work_on` | `0xffffff800824e1b8` | `0x1ce1b8` | Workqueue enqueue target |

## Reconstructed path

1. `tty_flip_buffer_push(port)` calls `tty_schedule_flip(port)`.
   `tty_schedule_flip` release-stores `tail->used` into `tail->commit`, then
   calls `queue_work_on(cpu, system_unbound_wq, &buf->work)`.
2. The Image passes `w0=8` to `queue_work_on`. This is `WORK_CPU_UNBOUND`,
   not a request to pin work to CPU 8: the retained resolved factory config
   sets `CONFIG_NR_CPUS=8`, and `include/linux/workqueue.h` defines
   `WORK_CPU_UNBOUND = NR_CPUS`. Source `queue_work(system_unbound_wq, ...)`
   expands to the same call. The apparent CPU-affinity mismatch is resolved.
3. `flush_to_ldisc` acquires the flip-buffer mutex, observes committed data,
   advances/frees empty buffers, calls `tty_port_client_operations.receive_buf`
   and advances the read cursor only by the callback's accepted byte count.
   The default port client is installed by `tty_port_init()`.
4. `tty_port_default_receive_buf` loads `port->itty`, takes a line-discipline
   reference, calls `tty_ldisc_receive_buf`, then drops the reference. The
   generic dispatcher prefers `.receive_buf2`; otherwise it clamps to
   `receive_room` and uses legacy `.receive_buf`.
5. Factory `n_tty_ops` has `.receive_buf2 = n_tty_receive_buf2` at ops offset
   `+0x80`. The Image's indirect target resolves through the CFI entry
   `n_tty_receive_buf2.cfi_jt` at `0xffffff8009251d38`; the ops pointer slot at
   Image file offset `0x1d98c80` contains that same address. The wrapper calls
   `n_tty_receive_buf_common`.
6. Active N_TTY source processes accepted characters under `termios_rwsem`,
   updates its read/commit cursors and receive-room accounting, and wakes
   readers when data is committed. The disassembly includes the whole common
   function range, but no complete instruction-by-instruction semantic proof
   of every inlined N_TTY branch is claimed here.

## Source comparison and limits

The active TTY source matches the observed wrapper, workqueue argument,
default-client dispatch and N_TTY callback selection. `tty_insert_flip_string()`
from the preceding ACM RX slice resolves to the same fixed-flag helper used by
the Image, with `TTY_NORMAL=0`. Together these establish a static byte path
from the QMU RX completion chain to N_TTY's read-buffer handling.

The matching runtime artifact `diagnostics/usb103-acm-live-capture.raw.txt`
records a host command entered into the `ttyGS0` interactive shell and the
shell's returned output at uptime 25.52 s, proving bidirectional ACM userspace
I/O in #103. This complements the static RX/read path but does not trace
individual USB packets/syscalls or prove continued I/O through the later
disconnect/reset. The attempt ran the reconstructed #103 candidate, not the
factory Image. No build, test, device operation, boot, reboot or flash was
performed during this audit step.

## Disassembly artifact

`tty-buffer-to-ldisc-stock-disassembly-20261205.s` contains the exact slices
listed in the function map plus `tty_ldisc_receive_buf`. SHA-256:
`bdb9947489ce48e5d9cd8453bafd058d9620bee6035aac5a1f9985cfc9ee3bae`;
1158 lines.
