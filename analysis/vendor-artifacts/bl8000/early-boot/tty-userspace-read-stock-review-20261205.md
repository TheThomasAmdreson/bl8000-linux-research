# TTY/N_TTY userspace read path in factory Image

## Evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Active source root: `sources/linux-4.19.191-stock-reconstruction`.
- Preceding RX/line-discipline slice:
  `acm-rx-tty-to-ntty-stock-review-20261205.md`.
- Raw disassembly:
  `tty-userspace-read-stock-disassembly-20261205.s`, SHA-256
  `442fd003afd3430d1489d1831d2892355538a6a2e4f999fecfbeaa5892981f85`.

## Symbols, pointers, and ABI

| Object/function | Factory Image VA | Image offset | Evidence |
|---|---:|---:|---|
| `tty_fops` | `0xffffff8009a66a48` | `0x19e6a48` | Kallsyms object |
| `tty_read` | `0xffffff8008700424` | `0x680424` | Kallsyms function; next symbol at `0x680570` |
| `tty_read.cfi_jt` | `0xffffff800926c914` | `0x11ec914` | Kallsyms CFI entry |
| `n_tty_ops` | `0xffffff8009e18c00` | `0x1d98c00` | Kallsyms object |
| `n_tty_ops.read` slot | object `+0x30` | `0x1d98c30` | `tty_ldisc_ops` field layout in active header |
| `n_tty_read` | `0xffffff80087014b8` | `0x6814b8` | Kallsyms function; next symbol at `0x681ebc` |
| `n_tty_read.cfi_jt` | `0xffffff8009252adc` | `0x11d2adc` | Kallsyms CFI entry |

`tty_fops` has the normal file operation `.read = tty_read` in active
`drivers/tty/tty_io.c`. At Image file offset `0x19e6a58`, the observed function
pointer is `0xffffff800926c914`, the exact `tty_read.cfi_jt` address. The
`n_tty_ops.read` slot is at `+0x30` according to the active
`struct tty_ldisc_ops` declaration (`open`, `close`, `flush_buffer`, then
`read`). At Image file offset `0x1d98c30`, the stored pointer is
`0xffffff8009252adc`, the exact `n_tty_read.cfi_jt` address. This is direct
binary confirmation of both dispatch targets, not a pointer inferred solely
from pseudocode.

## Reconstructed path

1. A userspace `read(fd, user_buffer, count)` on a tty file enters the file
   operation table, whose Image `.read` pointer resolves to `tty_read`.
2. `tty_read(file, buf, count, ppos)` resolves the tty from the file, checks
   tty/error state, waits for a live line-discipline reference, reads
   `ld->ops->read`, and invokes it with `(tty, file, buf, count)`. The Image
   assembly loads the read slot at ops `+0x30`, checks its CFI target, then
   makes the indirect call. The `n_tty_ops.read` pointer above resolves to
   `n_tty_read.cfi_jt`.
3. `n_tty_read(tty, file, user_buffer, count)` serializes readers, holds the
   termios read lock, waits on `tty->read_wait` when input is unavailable, and
   consumes committed N_TTY data. Its canonical path uses
   `canon_copy_from_read_buf`; its noncanonical path uses `copy_from_read_buf`.
   These paths copy to the userspace destination and advance the read tail.
   It releases wait/lock state and returns bytes copied (or a negative error).
4. This joins the previously reconstructed QMU RX → gserial completion → TTY
   flip buffer → N_TTY receive/commit/wakeup path to the generic tty userspace
   read dispatch.

## Scope and limits

The source dispatch and function-pointer targets agree with the exact factory
Image. The saved disassembly contains complete symbol ranges for `tty_read`
and `n_tty_read`; this report does not claim exhaustive instruction-by-
instruction equivalence for every N_TTY branch. Static reachability proves
that the factory kernel provides this consumer path. Separately,
`diagnostics/usb103-acm-live-capture.raw.txt` contains a same-attempt terminal
exchange: the host sends `echo USB103_LIVE_CAPTURE; cat /proc/uptime;
dmesg | tail -n 180`, and output includes the marker, uptime `25.52 203.30`,
and the #103 kernel log (raw capture lines 10–15; the attached boot log
identifies the `ttyGS0` shell and ACM+RNDIS High-Speed at lines 161–170). This
is direct runtime evidence of bidirectional ACM userspace I/O at approximately
25.5 s in #103, beyond enumeration or a shell-start log alone.

The saved record does not instrument individual USB packets or prove exactly
which userspace read syscall consumed each packet. It also does not prove that
the connection remained functional until the later loss/reset near 29 s, or
that the factory Image itself was running: #103 ran the reconstructed
`4.19.191-bl8000-usb103-force-vbus` candidate. No build, test, device
operation, boot, reboot, or flash was performed in this audit step.
