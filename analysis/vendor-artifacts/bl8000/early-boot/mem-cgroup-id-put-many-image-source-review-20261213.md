# Factory `mem_cgroup_id_put_many()` Image/source review — 2026-12-13

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact factory KALLSYMS: `mem_cgroup_id_put_many` at
  `0xffffff80083fb404`; checked call from
  `mem_cgroup_uncharge_swap()` is `0xffffff80083fa310`.
- Read-only Ghidra export:
  `mem-cgroup-id-put-many-ghidra-evidence-20261213.json`; 86 instructions,
  pseudocode and four incoming calls plus one data ref. Only the swap-uncharge
  call is followed here. Exact direct target identities are in
  `mem-cgroup-id-put-many-kallsyms-lookup-20261213.txt`.
- Active source: `mm/memcontrol.c:4415–4424`; the CSS/percpu-ref path uses
  `include/linux/cgroup.h` and `include/linux/percpu-refcount.h`. The batched
  CSS release has a separate bounded review in the row-845 memcg uncharge
  report.

## Checked release path

The factory body matches `mem_cgroup_id_put_many(memcg, nr_pages)` at bounded
scope:

1. Subtract `nr_pages` from the memcg ID reference count and test for zero.
   Only on the final reference does the Image remove a nonzero ID from the IDR
   via exact `idr_remove()` at `0xffffff800922aa00`, then clear the stored ID.
2. Unless the CSS carries `CSS_NO_REF`, drop its CSS reference. The inlined
   body handles the per-CPU reference mode with the local preemption/refcount
   sequence; otherwise it performs atomic subtract-and-test and invokes the
   registered release callback only on the zero transition. The release
   callback is reached through the CSS reference's function pointer and is not
   assumed to execute on a particular runtime path.

This matches active `mem_cgroup_id_put_many()` followed by `css_put()` and
`percpu_ref_put()`. The exact memcg ID refcount, `CSS_NO_REF` state, refcount
mode and zero-transition/callback result are runtime state and remain unknown.

## Disposition and limits

No confirmed Image/source discrepancy was found; no source patch is justified.
The ID refcount decrement/final-ID removal gate and CSS reference release
branches match at bounded scope. IDR contents, CSS flags/mode and callback
outcome are not inferred. Static audit only; no config generation, build,
test, device operation, boot or flash.
