# BL8000 RT Regmap internal field-offset map — 2026-12-10

## Scope and authority

Factory authority is `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The observations below come from bounded function exports in the saved Ghidra
12.2 project opened with `-readOnly -noanalysis`, cross-checked against the
active reconstructed header/core. They establish selected field offsets and
uses; they are not a complete `struct rt_regmap_device` layout or object parity
proof.

## Cross-checked anchors

| Factory `rd` offset | Recovered field | Evidence and cross-check |
| ---: | --- | --- |
| `+0x00..+0x2f` | embedded `rt_regmap_properties` | The active LP64 declaration is 48 bytes: `name`, `aliases`, `rm`, `register_num`, `group`, `rt_format`, `rt_regmap_mode`, `io_log_en`. Image reads `register_num` at `+0x18`, `rm` at `+0x10`, and mode at `+0x2c`. |
| `+0x30` | `rops` pointer | `rt_regmap_device_unregister` clears this word before unregistering the embedded device; active member is `struct rt_regmap_fops *rops`. See `rt-regmap-device-unregister-image-function-20261210.txt`. |
| `+0x38` | `regmap_ops.regmap_block_write` | `rt_regmap_block_write` loads this callback. Active `struct rt_regmap_ops` follows `rops`; its first member is block-write. See `rt-regmap-block-write-image-function-20261210.txt`. |
| `+0x40` | `regmap_ops.regmap_block_read` | `rt_regmap_block_read` loads this callback. It is the second member of active `struct rt_regmap_ops`. See `rt-regmap-block-read-image-function-20261210.txt`. |
| `+0x48` | embedded `struct device dev` | Unregister passes this address to device unregister; cache APIs also pass this address to device logging. Active member follows the 0x10-byte `regmap_ops`. |
| `+0x400` | `client` pointer | The cache-sync path passes the pointer stored here as the first argument to the selected chip write callback. Active callback interface and `rt_chip_block_write()` use `rd->client`. |
| `+0x408` | `semaphore` | Lock/unlock calls across cache, register, block, and unregister APIs use this address. Active member follows `client`. |
| `+0x420` | `write_mode_lock` | Factory `rt_block_write` body at `0xffffff8008b9dbe4` passes `rd+0x420` to the semaphore lock helper before cache updates and to the unlock helper on all exits. The active `rt_block_write()` locks/unlocks `rd->write_mode_lock`; active structure order places it at `+0x420`. This is direct Image confirmation, not merely a source-order/size derivation. Evidence: `rt-regmap-internal-block-write-image-function-20261210.txt` and `rt-regmap-core-exports-disassembly-20261209.s`. |
| `+0x438` | `rt_work` delayed-work object | Async block write passes this exact address as the delayed-work argument on successful cache write. Active member follows both semaphores. See `rt-asyn-regmap-block-write-image-function-20261210.txt`. |
| `+0x4d0` | `cache_data` pointer array | Cache sync uses the per-register pointer here as the byte source passed to the chip write callback. Active member is `unsigned char **cache_data`. |
| `+0x4d8` | `cached` pointer array (source-order cross-check) | Cache reload clears this and the dirty array at `+0x4e0`; source declares `cached` immediately before `cache_dirty`, after `cache_data`. This assignment follows both Image behavior and active field order. |
| `+0x4e0` | `cache_dirty` pointer array | Cache sync treats this as the per-register dirty-bit bitmap and clears a register's bits only after successful writeback. Cache reload clears it. Active member is `unsigned long *cache_dirty`. |

The central evidence files are `rt-regmap-block-read-image-function-20261210.txt`,
`rt-regmap-block-write-image-function-20261210.txt`,
`rt-regmap-cache-sync-image-function-20261210.txt`,
`rt-regmap-cache-reload-image-function-20261210.txt`,
`rt-regmap-device-unregister-image-function-20261210.txt`, and
`rt-asyn-regmap-block-write-image-function-20261210.txt`. The recovered public
members and private source declaration are in
`../../../../sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/include/mt-plat/rt-regmap.h`
and `../../../../sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/rt-regmap/rt-regmap.c`.

## Limits

The mappings above supersede earlier notes that the block callback offsets,
cache-reload array offsets, and write-mode semaphore offset were only inferred.
Remaining internal fields, including allocation/cache initialization, error
state, byte staging, block-dispatch entries, debug-only fields, and total object
size, are not fully mapped here. No source change, build, test, or device
operation was made in this offset-mapping slice.
