# Factory PSI setup and group initialization recovery

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Factory entry points

- `setup_psi`: KALLSYMS `setup_psi$5f3b665b42b6b1c9ff56950e58dcdcd8`, `0xffffff8009c36600..0xffffff8009c36623`; existing review `psi-enable-setup-image-source-review-20261212.md` verifies `kstrtobool(arg, &psi_enable) == 0`, and factory data initializes `psi_enable` to true.
- `psi_init`: `0xffffff8009c36624`, saved pseudocode/raw export `psi-init-stock-export-20261212.txt`; one factory call from `sched_init` at `0xffffff8009c35aac` is recorded in its call-site report/index.
- `group_init`: `0xffffff8008298bf8..0xffffff8008298d3f`, saved pseudocode/raw export `psi-group-init-stock-export-20261212.txt`; called by `psi_init` for system PSI. The same source-level helper is also required by the cgroup allocation path, which remains to be restored.

## Branches and fields recovered

Factory `psi_init()` checks `psi_enable`. The disabled branch enables the `psi_disabled` static key and returns. The enabled branch writes `1` to `psi_period` at `0xffffff8009d73240` and calls `group_init(&psi_system)` at `0xffffff8009dc1900`. This is a marker, not a 2-second value; prior `update_averages()` and averaging-period reports establish the fixed `0x77729d00` interval separately. The available exact autoconf artifact selects `CONFIG_PSI=y` and does not select `CONFIG_PSI_DEFAULT_DISABLED`; the factory `psi_enable` data starts true. LK's actual `psi=` argument remains unknown.

Factory `group_init()` performs these operations:

- for each possible CPU, stores zero to that group's per-CPU seqcount sequence;
- samples `sched_clock()` into `avg_last_update` at `group+0x50` and sets `avg_next_update` at `+0x58` to `now + 0x77729d00` if the `psi_period` marker is nonzero, otherwise `now`;
- initializes delayed average work at `group+0x60`, including its `psi_avgs_work` callback;
- initializes `avgs_lock`, `poll_scheduled` at `+0x1b0`, `trigger_lock`, trigger list, `nr_triggers`, `poll_states=0`, `poll_min_period=U64_MAX`, `polling_total=0`, `polling_next_update=U64_MAX`, `polling_until=0`, and `poll_kworker=NULL` at `+0x1b8`.

Restored in active `kernel/sched/psi.c`: `psi_enable` with the config-dependent default, `psi_disabled` static key, system per-CPU group/storage initializer, `setup_psi()` parser and `__setup("psi=", ...)`, `group_init()`, and `psi_init()`. `group_init()` retains the Image's `psi_period ? 2s : 0` calculation. The generic workqueue/mutex/list/seqcount/RCU initialization APIs match the observed field writes. The factory periodic callback identity is backed by the callback pointer and its recovered body, not by runtime execution.

## Limits

This restores factory setup and system group initialization only. The cgroup path that needs `group_init()`, allocation/free/migration, remaining trigger/report APIs, other PSI callers and Kbuild closure remain open. Static factory branches do not establish which path ran on a particular boot. No build, test, config generation, device action, boot, or flash was performed; checklist row 942 remains Partial.


Active `kernel/sched/psi.c` SHA-256 after this setup recovery: `7c50aaa8a1e9139d6cd8d8a63d00fd67974c6a114f1056bf2f09f75cee1e5f38`.
