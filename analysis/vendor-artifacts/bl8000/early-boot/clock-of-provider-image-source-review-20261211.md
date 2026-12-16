# Clock OF-provider registration: Image/source review

Date: 2026-12-11  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Evidence and identities

- Exact saved Ghidra project: `../ghidra-project/bl8000-vendor-4.19-corrected.gpr`, program `vendor-4.19.Image`; queried with `-readOnly -noanalysis`, without image import or reanalysis.
- KALLSYMS: `of_clk_add_provider` at VA `0xffffff80086b5cfc` (Image offset `0x635cfc`); `of_clk_src_onecell_get` at `0xffffff80086b5c6c` (offset `0x635c6c`); `of_clk_set_defaults` at `0xffffff80086bdda8` (offset `0x63dda8`).
- Exact bounded pseudocode and instruction export: `clock-of-provider-image-functions-20261211.txt`, SHA-256 `9c65d42859bb95cd183e51df88fd233a8d9a2ff821bfa5f779bb6ae622112a77`.
- Address-selected pseudocode export: `clock-of-provider-addressed-pseudocode-20261211.c`, SHA-256 `6d8364247e3eeda310897f2fa0735f70b5af85ab1ebf811144601d3b19cbee88`.
- Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/clk/clk.c`, SHA-256 `984476566ec133fb7aac3ace37609a4a9bcb1530d1763fd9fc687d0703c1d5bb`.

## `of_clk_add_provider` layout and behavior

The exact Image function body is `0xffffff80086b5cfc..0xffffff80086b5e53`.
Its observed arguments are `(node, get_callback, data)` in `x0..x2`. It:

1. Allocates a `0x30`-byte provider record with `kmem_cache_alloc_trace`; NULL returns `-ENOMEM` (`-12`).
2. Stores `node` at record `+0x10`, callback at `+0x18`, and `data` at `+0x28`. These offsets and total size match the active `struct of_clk_provider` layout: `list_head` at `+0`, `node`, `get`, `get_hw`, then `data`.
3. Locks `of_clk_mutex` (`0xffffff8009e056a0`), inserts the record into `of_clk_providers` (`0xffffff8009e056c0`), and unlocks. KALLSYMS resolves the lock/list validation calls as `mutex_lock`, `__list_add_valid`, `mutex_unlock`.
4. Calls `of_clk_set_defaults(node, true)` and returns its status. The debug-format branch is gated by the Image dynamic-debug descriptor.
5. On a negative defaults result, reacquires the mutex, finds the first provider record whose node pointer equals the original node, unlinks and frees that record, unlocks, and returns the original error. The Image calls `__list_del_entry_valid` and `kfree` on this branch.

This control flow agrees with active `drivers/clk/clk.c::of_clk_add_provider()` and `of_clk_del_provider()`: allocation failure returns `-ENOMEM`; successful setup publishes the record before applying supplier defaults; a negative defaults result removes the provider. The exact Image's `of_node_get`/`of_node_put` reference behavior depends on the factory `CONFIG_OF_DYNAMIC` path; no claim about that option is made here. Because provider insertion precedes `of_clk_set_defaults`, a provider-add return of zero establishes that defaults returned nonnegative, but does not establish that the provider's table entries are populated or that a consumer later resolves successfully.

## `of_clk_src_onecell_get`

The exact Image body `0xffffff80086b5c6c..0xffffff80086b5cb3` reads the first clock argument from `clkspec+0x0c`, compares it against `clk_data->clk_num` at `data+0x08`, returns `clk_data->clks[idx]` for an in-range index, and logs/returns `-EINVAL` for an out-of-range index. This matches the active source callback and LP64 `struct clk_onecell_data` layout. The in-range path does not check whether the selected slot is NULL; therefore an in-range empty clock slot remains a possible provider result. This corroborates the earlier finding that provider-add success is weaker than per-clock registration success.

## Scope and remaining work

This closes bounded source-semantic parity for the provider-registration body, its rollback path, and the onecell getter. It does not close `of_clk_set_defaults()` and its assigned-clock callees, lower allocator/list/mutex/OF helpers, `clk_register()`, `of_iomap()`, regmap lookup, the full peripheral clock-block graph, runtime provider/gate success, or generated object order. It also does not resolve the exact #103 final-FDT/provider-list state. Continue those rows in the boot-closure checklist; do not infer runtime success from this static registration path.

No kernel source/config changes, build, test, config generation, phone operation, or flash was performed.

## Subsequent consumer-lookup closure (2026-12-11)

The earlier scope statement is superseded for the consumer lookup branch by
`clock-consumer-provider-lookup-image-source-review-20261211.md`. Exact Image
`clk_get`, `__of_clk_get_by_name`, `clk_get_sys`, and
`__of_clk_get_from_provider` flow now has bounded active-source correspondence,
including provider match, callback dispatch, `__clk_create_clk`, core kref,
clkdev fallback and `-EPROBE_DEFER` handling. The onecell in-range NULL slot
remains a possible result: the Image/source handle helpers preserve NULL and
`__clk_get(NULL)` succeeds. Therefore provider registration and even a
non-error resource lookup do not by themselves prove that a USB clock slot
contains a valid clock handle or that its gate was enabled. Exact #103 FDT,
provider-list/slot state and runtime clock state remain open.
