# MTU3 non-control endpoint stall helper review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS names `mtu3_ep_stall_set` at `0xffffff8008ca5668`.
- Bounded raw Image listing: `mtu3-ep-stall-set-stock-disassembly-20261205.s`, entry `0xffffff8008ca5668`, next function at `0xffffff8008ca57e4`; listing SHA-256 `e52220e0dcd3cfc8991a7365a40193f3d74d73b20f0f606fe7d05860e040bf4c`.
- Candidate: `drivers/usb/mtu3/mtu3_core.c`, `mtu3_ep_stall_set()` and inlined `mtu3_ep_reset()`.
- Candidate hashes: `mtu3_core.c` `32c3a7910342f12375fe8095f4cc0e6eb77da3f0d579dac02b7ddb51404ded70`, `mtu3.h` `0c5db65c46f7e031c429604ff056a56228d58a0514f6fdfb4192a4faa87a3bf6`, `mtu3_hw_regs.h` `39eee406ee646021bb66e6cab218d6576d61e8f638e51e975b35c2d8c13d479f`.

The listing was recovered from the exact raw factory Image using a temporary ELF wrapper for `llvm-objdump`; no Ghidra re-import was needed. A single-function REA decompilation and a subsequent instruction-read request each hit the MCP client's 450-second wait limit; neither result was treated as evidence.

## Image-to-source mapping

- Arguments are `(mep=x0, set=w1)`. The Image reads `mep->mtu` from `+0x60`, `epnum` from `+0x68`, and `is_in` from `+0x6a`. `mtu->mac_base` is loaded from `mtu+0x18`.
- For IN/TX, it addresses `mac_base + 0x100 + epnum*0x10`, equivalent to `MU3D_EP_TXCR0(epnum)`. For OUT/RX, it uses `mac_base + 0x200 + epnum*0x10`, equivalent to `MU3D_EP_RXCR0(epnum)`.
- The set path clears the relevant W1C/control bits, then writes SENDSTALL (bit 21). The clear path writes SENTSTALL (bit 22), which acknowledges the status while removing SENDSTALL. For RX, the preserved/cleared mask also acknowledges RXPKTRDY (bit 16). The resulting CSR effects match `TX_W1C_BITS` / `RX_W1C_BITS` and the source's explicit clear of SENDSTALL.
- On clear only, the Image toggles `U3D_EP_RST` at `mac_base+0x804`: RX uses `1<<epnum`; TX uses `1<<(16+epnum)`. It then clears `MTU3_EP_STALL` (bit 1) in `mep->flags` at `+0xd0`. On set, it only sets that flag. This matches the source's `mtu3_ep_reset()` and flag handling.
- Dynamic-debug logging is behind the same static-key branch and is after the state/register updates. It does not change the helper's return behavior (void).

No register/flag semantic mismatch was found in the bounded helper. The Image includes several repeated read/barrier instruction sequences around MMIO accesses; their compiler-level origin was not established here. Whole-driver compiler parity and runtime attribution of a host-issued CLEAR_FEATURE/SET_FEATURE remain open. No build, test, device, boot, reboot, or flash operation was performed.
