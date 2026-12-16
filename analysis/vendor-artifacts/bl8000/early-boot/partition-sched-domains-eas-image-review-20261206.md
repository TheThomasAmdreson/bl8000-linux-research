# Factory EAS performance-domain setup in `partition_sched_domains`

Date: 2026-12-06

## Evidence identity

- Binary source: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`
- Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Exact raw range listing: `partition-sched-domains-image-disassembly-20261206.s`
- Listing SHA-256: `907432b2acecdee6063d8c299a0f829904f9079e0e09033b17eb575cc42f5c72`
- Function: `partition_sched_domains`, `0xffffff800828efc4..0xffffff800828f960`
- Exact factory `em_cpu_get`: `0xffffff80082a6048`
- Exact factory `schedutil_gov`: `0xffffff8009dc1778`
- Exact factory `sysctl_sched_energy_aware`: `0xffffff8009dbf578`
- Exact factory `sched_energy_present`: `0xffffff800a0e4e78`

The listing was generated from the exact Image bytes using the project raw-range
disassembler. Symbol boundaries come from the Image's recovered kallsyms, not a
donor ELF.

## Recovered behavior

The partition routine first serializes on the sched-domain mutex, unregisters
the sched-domain sysctl, updates CPU topology, and then destroys/reuses/builds
regular scheduling domains. The EAS block follows that regular-domain build.
It is enabled only when both `CONFIG_ENERGY_MODEL` and
`CONFIG_CPU_FREQ_GOV_SCHEDUTIL` are compiled in.

For each new CPU partition, factory code searches already built partitions for
an unchanged domain whose root domain already has a performance-domain list.
If found and no energy-model refresh is pending, it reuses that EAS state.
Otherwise it scans CPUs in the partition, skipping CPUs already covered by a
previously collected EM mask. For each uncovered CPU it gets the cpufreq
policy, requires its governor pointer to equal the factory `schedutil_gov`,
releases the policy reference, and calls `em_cpu_get(cpu)`. Missing policy,
wrong governor, missing EM, or allocation failure takes the cleanup path.

Each accepted performance-domain node is a zeroed 0x20-byte allocation
(`GFP_KERNEL | __GFP_ZERO`); the EM pointer is at node offset `+0`, and the
next pointer at `+8`. The node's CPU coverage is obtained from the EM domain
mask at `em_pd +0x10`, consistent with the previously recovered
`struct perf_domain { em_pd, next, rcu }` shape. Factory counts domains and
capacity states and rejects complexity above 0x800 (2048), consistent with
the comparison-tree constant `EM_MAX_COMPLEXITY`.

On success the new list is published to `root_domain::pd` at `+0x728` with a
release store. A replaced old list is retired through RCU. On failure the
temporary list is freed, the root-domain pointer is cleared, and any old list
is RCU-retired. Across all partitions, the routine tracks whether at least
one domain is EAS-capable, then enables or disables the `sched_energy_present`
static key to match. The exact variable identities are independently present
in factory kallsyms.

The recovered `sched_init_domains` listing also confirms the initial route:
it calls `build_sched_domains(mask, NULL)` after intersecting the default
partition with `housekeeping_cpumask(HK_FLAG_DOMAIN)`, then registers sched
domain sysctls. The EAS list construction is inlined in
`partition_sched_domains`; there is no separate factory `build_perf_domains`
symbol.

## Source comparison and current gap

The active target is
`sources/linux-4.19.191-stock-reconstruction`. Before this pass its
`kernel/sched/topology.c` lacked the factory EAS state, builder, sysctl,
partition reuse and root-domain teardown. Those source gaps have now been
restored in bounded form as described below.

The old `sources/bl8000-linux-4.19` comparison tree contains a substantially
matching EAS implementation and sysctl plumbing. It is not factory provenance
and includes extra MTK/debug hooks. It served only as a scaffold for bounded
source restoration. The raw
listing confirms the principal control flow, list node size/field offsets,
governor and EM calls, complexity threshold, root-domain field offset,
RCU replacement, and static-key outcome. It does not by itself establish every
branch's source-level semantics or compiler/type layout. The Image confirms
the asym-capacity diagnostic is debug-only and does not reject the root domain.

## Follow-up Image ranges and restoration

- `sched_energy_aware_handler` at
  `0xffffff800828da24..0xffffff800828dafc`, listing SHA-256
  `60199eadcb7778115fdd8bc71963cb1655c40b20e2ee89da8dc4fc88a8d4185d`:
  admin capability check (`capable(21)`), `proc_dointvec_minmax`, comparison
  with static-key state, mutex, refresh flag, domain rebuild, clear and unlock.
- `sched_cpufreq_governor_change` at
  `0xffffff8008297614..0xffffff8008297660`, listing SHA-256
  `d848507f6f76edb4ca78b36125b377d203bf4639b40177dae4909ea2253d91db`:
  schedule work if old or new governor is factory `schedutil_gov`.
- `rebuild_sd_workfn` at `0xffffff80082985b4..0xffffff80082985f8`, listing
  SHA-256 `b0380cf83c4ff3d0bbf205142880b2c1df7688441087a34409a8e14b8f4bb957`:
  lock, set refresh flag, rebuild domains, clear flag and unlock.
- Factory `cpufreq_set_policy` calls the callback on successful governor
  change at `0xffffff8008e261f0`; full function listing is
  `cpufreq-set-policy-image-disassembly-20261206.s`, SHA-256
  `566ce320abf3828256ef47f42c1b698bf75256cc37244a7546f918940520b6d8`.

Restored these paths in active `topology.c`, `sysctl.c`, `sched.h`,
`cpufreq_schedutil.c`, `cpufreq.c`, `include/linux/cpufreq.h`, and
`include/linux/sched/sysctl.h`. The active tree now has the EAS state/builder,
sysctl entry/handler, partition reuse and static-key transition, root-domain
teardown, global schedutil linkage, and governor-change work path. This source
recovery remains uncompiled: C structure layout, sysctl wiring and linkage
have not received compiler verification. `select_task_rq_fair` still does not
call `compute_energy`, and the selected MTK scheduler-extension subtree is
still incomplete. The overall boot audit is open.

Active source hashes after this restoration:

- `kernel/sched/topology.c`:
  `26886fc72c0b70fb96ef248d74d0259d6c4372fcee7f284308f51fdfd6fd2a5d`
- `kernel/sched/sched.h`:
  `23226c99eb636e55c117917423d61b5e2744792ecdb63927d3d4dfcd666c6ffc`
- `kernel/sched/cpufreq_schedutil.c`:
  `db705f53e5e3e4a3b67ffda8651474ea84f25e3dfa1cb9a7bf6f31931f81e112`
- `kernel/sysctl.c`:
  `0112e604cd6858d3a43d59fc4bc74aca227678d07067e68cddb7accf00528858`
- `drivers/cpufreq/cpufreq.c`:
  `255d160c6f122a9d8c255c29c55fee104863f88247e29afe08d47cf01aa268d7`
- `include/linux/cpufreq.h`:
  `414ac4680923748e97c211b3cb12b442dee1a095d7d2c8aad08c3091753eb8d3`
- `include/linux/sched/sysctl.h`:
  `9c1e8f2f6650e79af1eb38b0e77d70f1d0eafb27ae13761f4eec13f7e537eca9`

No build, test, device operation, or flash was performed.
