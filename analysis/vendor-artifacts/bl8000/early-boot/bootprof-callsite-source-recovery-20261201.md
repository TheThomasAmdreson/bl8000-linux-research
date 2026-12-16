# Bootprof callsite reconstruction against stock Image

Exact Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`  
Disassembly: `bootprof-entry-hooks-stock-image-disassembly-20261201.s`, `bootprof-proc-stock-image-disassembly-20261201.s`, `bootprof-callsite-stock-image-disassembly-20261201.s`

## Exact symbols and ABI

KALLSYMS resolves these stock bodies and boundaries:

| Image range | Stock symbol | Reconstructed signature / role |
|---|---|---|
| `0x009be314..0x009be3b8` | `bootprof_initcall` | `(initcall_t fn, u64 elapsed_ns)`; emits formatted event only above threshold |
| `0x009be3b8..0x009be50c` | `bootprof_probe` | `(u64 elapsed_ns, struct device *dev, struct device_driver *drv, unsigned long probe)` |
| `0x009be50c..0x009be5b8` | `bootprof_pdev_register` | `(u64 elapsed_ns, struct platform_device *pdev)` |
| `0x009be5b8..0x009be804` | `mt_bootprof_write` | proc write; switch on single byte `1`/`0`, otherwise append user text |
| `0x009be804..0x009be828` | `mt_bootprof_open` | `single_open(..., mt_bootprof_show, ...)` |
| `0x009be828..0x009beaa4` | `mt_bootprof_show` | prints bootloader timings and recorded entries through seq_file |

Stock `bootprof_initcall` compares elapsed nanoseconds with `15,000,001` (`0xe4e1c1`), formats the function pointer and duration into a 128-byte stack buffer, then calls `bootprof_log_boot`. `bootprof_probe` applies the same threshold and formats probe pointer, optional driver name/pointer, optional `dev->init_name`/device pointer, and duration. The two probe result branches in exact `really_probe` call the hook with ABI `(elapsed_ns, dev, drv, selected_probe_fn)`; Image callsite `0x008064fc` passes `x0=elapsed`, `x1=dev`, `x2=drv`, `x3=dev->bus->probe`. The alternate driver probe path is the adjacent branch in the same function and uses `drv->probe`.

`bootprof_pdev_register` skips durations at/below the same threshold and NULL pdev, then formats platform-device name/pointer and elapsed time. Exact direct calls are in `platform_add_devices` at `0x0080900c` and `platform_device_register` at `0x008090a8`. `bootprof_initcall` is called after each initcall in `do_one_initcall` at `0x00180628`; adjacent instructions measure elapsed time with two `sched_clock()` reads, preserve the initcall's return value, and pass `(fn, elapsed_ns)`.

The proc writer/show functions match the BL8000 candidate's 255-byte user-write cap, one-byte on/off commands, NUL termination, `bootprof_log_boot` call, seq_file output and 24-byte record traversal. Exact strings and source-level field interpretation align with the Image; the raw listings are the instruction evidence.

## Source recovery made

Comparison against `sources/bl8000-linux-4.19` found that the reconstruction already had the profiler implementation but lacked the three production callsite hooks. Restored the candidate's `CONFIG_MTPROF`-guarded timing/hook blocks and `<linux/bootprof.h>` includes in:

- `sources/linux-4.19.191-stock-reconstruction/init/main.c` (`do_one_initcall`)
- `sources/linux-4.19.191-stock-reconstruction/drivers/base/dd.c` (`really_probe`, both bus/driver probe paths)
- `sources/linux-4.19.191-stock-reconstruction/drivers/base/platform.c` (`platform_device_register`; optimized Image also contains the hook in `platform_add_devices`)

The additions match the available BL8000 candidate hook logic and are corroborated by the exact stock direct-call sites. This closes this bootprof callsite slice, not the complete bootprof subsystem/source parity or all driver-probe behavior. No build or device operation was performed.
