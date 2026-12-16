# Factory PSI group layout cross-check from source type composition

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Factory anchors

Saved factory `group_init()` instructions at `0xffffff8008298bf8` initialize
the group averaging mutex at +0, average timestamps at +0x50/+0x58, delayed
work callback/list at +0x60..+0x78 and timer at +0x90; initialize
`poll_scheduled` at +0x1b0; initialize the trigger mutex at +0x220 and list at
+0x240; and initialize trigger counters/mask/minimum period and polling
totals/deadlines at +0x250..+0x2a0. The complete listing is
`psi-group-init-stock-export-20261212.txt`. Additional direct field anchors
come from:

- `psi-update-averages-stock-export-20261212.txt`: `avg_total` begins +0x28,
  `total[PSI_AVGS]` begins +0xe8, and the five three-window average rows begin
  +0x138.
- `psi-collect-percpu-times-stock-export-20261212.txt`: aggregator rows in
  `total` are separated by 0x28 bytes, matching five 64-bit state totals.
- `psi-poll-work-range-and-xrefs-20261213.txt`: scheduled flag +0x1b0,
  worker +0x1b8, delayed work +0x1c0, trigger list/count/mask and polling
  fields as above.
- `psi-cgroup-structure-image-review-20261212.md` and the lifecycle exports:
  `cgroup.psi` begins at cgroup +0x388 and `psi_group.pcpu` is +0x20.

All factory addresses and listings are tied to the Image SHA above.

## Active type arithmetic

The active types explain the apparent 0x30 gap between the end of the
`avgs_work` timer and `total`: it is storage already declared inside Android's
`delayed_work`, not an unmodeled PSI field. In the active headers:

- `work_struct` has the observed data/list/function prefix at +0..+0x1f,
  followed by two 64-bit Android KABI reserves, giving 0x30 bytes. The exact
  factory autoconf lacks `CONFIG_LOCKDEP`; this agrees with the function
  pointer at work offset +0x18 and timer initialization at +0x30.
- `timer_list` has a 0x28-byte base followed by two 64-bit Android KABI
  reserves, giving 0x38 bytes.
- `delayed_work` then has its work (0x30), timer (0x38), workqueue pointer,
  CPU integer and padding, and two 64-bit KABI reserves: 0x88 bytes total.
  Starting at psi_group +0x60 therefore places the next field at +0xe8.
- `total[2][5]` occupies +0xe8..+0x137; `avg[5][3]` occupies
  +0x138..+0x1af; thus `poll_scheduled` begins at +0x1b0.
- `kthread_work` is 0x28 bytes and `timer_list` 0x38, so
  `kthread_delayed_work` is 0x60 bytes. At +0x1c0 it ends at +0x220, where
  the factory initializes the trigger mutex. The 0x20-byte mutex ends at
  +0x240, matching the trigger-list head. The exact factory autoconf enables
  `CONFIG_MUTEX_SPIN_ON_OWNER`, whose `optimistic_spin_queue` is one 32-bit
  atomic; with the owner, spinlock and list fields this gives the observed
  0x20-byte mutex when mutex debugging/lockdep fields are absent.
- `nr_triggers[5]` at +0x250, `poll_states` +0x264,
  `poll_min_period` +0x268, `polling_total[5]` +0x270, and deadlines
  +0x298/+0x2a0 then match the active member order and factory stores.

The provenance-backed exact autoconf header
`stock-config-exact-autoconf-20261205.h` (SHA-256
`905b7089cece4bfc477032f9b4a6ad2a1b7413304ba64a8e89027d5ef417d2cb`) also
selects `CONFIG_MUTEX_SPIN_ON_OWNER` and does not define `CONFIG_LOCKDEP`,
`CONFIG_DEBUG_MUTEXES` or `CONFIG_DEBUG_LOCK_ALLOC`. The active declarations in
`include/linux/psi_types.h`,
`include/linux/workqueue.h`, `include/linux/kthread.h`,
`include/linux/timer.h`, and `include/linux/android_kabi.h` therefore derive
the checked factory PSI group offsets at source-layout arithmetic scope. No
padding guess or source edit is needed.

Active header hashes: `psi_types.h`
`5c66faa7e53c890172e1327340fcf623ab76dc232254639da86a77c1e497092e`,
`workqueue.h` `a85687ac43a25b9df615fa22b007c1b12c2f442bb9f99473d640775f9582b0dc`,
`kthread.h` `7969aad32a1e54a639b0cbd386304f0b142b566aaa972ba77c13eeb80051df57`,
`timer.h` `ccaef2cc8430c9a8c9a5e66322226a3f63e36bc46e02c83406facf0335bf4cbc`,
`android_kabi.h` `b986e2fa27e44f2c8a41c5c2c61001e572df729b63a1396af4ec91f3aa1609d4`,
`mutex.h` `5315de22d2f4de5f58dec28282c95a88c97d82efd18bc35026d8c083b9c4ffe7`,
and `osq_lock.h`
`a2661ef30af34510881fd254c84972bfeae5dd6d579ffe7c174ae3c1f3cfcd10`.

## Limits

This verifies the selected `psi_group` member offsets against the Image and
the active source/header composition. It is not compiler/DWARF proof of the
complete `struct cgroup` or all build-option-dependent nested layouts. Factory
structure offsets and retained KALLSYMS do not establish runtime object
values. No build, test, generated config, device action, boot or flash was
performed.
