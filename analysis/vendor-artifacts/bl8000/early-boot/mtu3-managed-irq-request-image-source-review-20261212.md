# MTU3 managed IRQ request — factory Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Caller: `ssusb_gadget_init`, VA `0xffffff8008ca67dc`; request call at
`0xffffff8008ca6cc4`.  
Callee: `devm_request_threaded_irq`, Image VA `0xffffff80082b4760`, Image
offset `0x234760` (identified at the same target by the retained UFS
seven-argument call review).  
Active sources: `drivers/usb/mtu3/mtu3_core.c`,
`include/linux/interrupt.h`, and `kernel/irq/devres.c`.

Source SHA-256 values: `mtu3_core.c`
`32c3a7910342f12375fe8095f4cc0e6eb77da3f0d579dac02b7ddb51404ded70`,
`interrupt.h`
`c1a15d98ec39b2a3d4e8c267caba16f6032fa7b2992abbe153573ec0243216fe`, and
`devres.c`
`93c86284392a93e8530d09bf3e46dcf6b608f128cbc6ddfd67515ccc9b0f14f8`.

## Saved-evidence check and targeted export

The caller's complete raw listing already existed. There was no address-index
record or dedicated entry xref/pseudocode export for the helper. A single
read-only, no-analysis pass against the saved Ghidra 12.2 project exported
the helper's pseudocode/instructions and incoming references:

- `devm-request-threaded-irq-image-export-20261212.txt`
- `devm-request-threaded-irq-xrefs-20261212.txt`

Ghidra reports 71 incoming references (calls/data; the exported TSV-style
listing preserves each caller and reference type). The queried entry has body
`0xffffff80082b4760..0xffffff80082b482f`. No Image import or reanalysis was
performed.

## MTU3 caller arguments and branch

At `0xffffff8008ca6cc4`, the Image calls the managed threaded-IRQ helper with
`dev`, `mtu->irq`, the CFI entry for `mtu3_irq`, `thread_fn=NULL`,
`irqflags=0`, the device name, and `dev_id=mtu`. The instruction immediately
after the call branches on a nonzero return to the logged `request irq %d
failed!` path and cleanup; zero continues to `device_init_wakeup(dev, true)`
and gadget setup. This agrees with active `mtu3_core.c`:

```c
ret = devm_request_irq(dev, mtu->irq, mtu3_irq, 0, dev_name(dev), mtu);
if (ret)
        ...
```

The active inline `devm_request_irq()` in `include/linux/interrupt.h` forwards
to `devm_request_threaded_irq()` with a NULL thread handler and the same flags,
name, and cookie. The Image callee's seven-argument ABI confirms that exact
expansion.

## Helper body comparison

Factory helper behavior matches active `kernel/irq/devres.c`: it allocates a
16-byte IRQ devres record; returns `-ENOMEM` on allocation failure; substitutes
`dev_name(dev)` only if the supplied name is NULL; calls
`request_threaded_irq(irq, handler, thread_fn, flags, name, dev_id)`; frees the
record and propagates any request error; and on success stores `(irq, dev_id)`
and registers the devres record before returning zero. The MTU3 path supplies a
non-NULL name, handler, and `dev_id`, so the Image's name fallback is not taken.
No bounded Image/source discrepancy was found; no kernel source edit is
indicated.

## Bounds

This closes the MTU3 managed-IRQ call and wrapper error/ownership path at
bounded static scope. It does not prove that the GIC domain registered, that
the Linux virq was allocated, that the IRQ request succeeded on a runtime
boot, or that the IRQ handler ran. Hardware INTID 160 from the factory FDT is
not a Linux virq. No build, test, config generation, device operation, boot,
or flash was performed.
