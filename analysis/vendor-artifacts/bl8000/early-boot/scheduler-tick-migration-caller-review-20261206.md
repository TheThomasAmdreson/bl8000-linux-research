# Factory `scheduler_tick()` caller for `check_for_migration()`

Factory artifact: `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

Primary evidence:

- Raw AArch64: `scheduler-tick-image-disassembly-20261206.s`, function
  `0xffffff80082690d0..0xffffff8008269240`.
- Decompiled listing: `scheduler-tick-image-pseudocode-20261206.c`.
- Active source: `sources/linux-4.19.191-stock-reconstruction/kernel/sched/core.c`,
  `scheduler_tick()`.

## Recovered order and call contract

1. The Image resolves current CPU from `TPIDR_EL1` (`0x82690e4..0x82690f0`),
   obtains its rq through `__per_cpu_offset` (`0x8269100..0x8269108`), and
   saves `rq->curr` from rq `+0x9b0` into `x20` (`0x826910c`).
2. It locks the rq at `0x8269114`, calls the rq clock updater
   `0xffffff800826409c`, then indirect-dispatches `curr->sched_class->task_tick`
   from class vtable offset `+0x70` with `(rq, curr, 0)` in `x0/x1/w2`
   (`0x826912c..0x8269158`).
3. It calls `cpu_load_update_active` at `0xffffff8008272b38` and the global load
   tick helper at `0xffffff8008270d78` (`0x826915c..0x8269168`), releases the rq
   lock (`0x8269180`), then runs the performance/tick and load-balance path.
   KALLSYMS resolves `0xffffff8008273b60` to `trigger_load_balance`; the call is
   at `0x82691bc`.
4. After load balancing, it compares `curr->sched_class` (task `+0x88`) with
   `fair_sched_class` (`0xffffff8009a0d0f8`) at `0x82691c0..0x82691d0`. Only on
   equality does it call `check_for_migration` (`0xffffff8008274384`) at
   `0x82691d8`, with the saved `curr` task pointer in `x0`. It then invokes
   `qos_prefetch_tick` (`0xffffff8008263f34`) and returns.

The final QoS call is unconditional with respect to the fair-class branch:
both the taken and skipped checker paths converge at `0x82691dc`, and
`qos_prefetch_tick(cpu)` is called at `0x82691e0` with the saved CPU in `w0`.
Factory autoconf sets `CONFIG_MTK_QOS_FRAMEWORK` (line 751 of
`stock-config-exact-autoconf-20261205.h`). Active `core.c` lacked this call;
it now has an Image-guarded declaration and invokes it after the SMP/load-
balance block, matching the factory order. The function body is present in
active `drivers/misc/mediatek/base/power/qos/mtk_qos_prefetch.c:407`, but the
MT6877 QoS Makefile did not enable its object through
`QOS_PREFETCH_SUPPORT`; that platform Makefile now sets the flag, matching the
linked factory symbol/call. Other target/platform QoS Makefiles and the donor
common header corroborate the build-variable/prototype pattern but do not
establish factory source identity.

This confirms active `core.c::scheduler_tick()`'s caller order and argument:
`task_tick()` → accounting → `trigger_load_balance()` → fair-class guard →
`check_for_migration(curr)`. A stale sentence in `SESSION_CONTEXT.md` had said
that the checker preceded `task_tick()`; that was incorrect and has been
corrected. The added source comment already describes the post-tick ordering.

This is a bounded caller audit; it does not prove scheduler object parity or
the whole kernel boot path. No build, test, device action or flash was done.
