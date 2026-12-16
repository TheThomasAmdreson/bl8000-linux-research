# MT6360 RT Regmap cache path and object offsets — 2026-12-10

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory caller instructions and the RT Regmap registration decompilation show
that MT6360 initializes a `0x538`-byte RT Regmap object, properties mode
`0x21`, and 91 registers. With recovered constants this means:

- cache-mode bits `mode & 0x6` are `0` (`RT_CACHE_WR_THROUGH`);
- block-I/O bits `mode & 0x18` are `0` (`RT_IO_PASS_THROUGH`);
- the single-byte/multi-byte selector is `RT_MULTI_BYTE` (`1`);
- `RT_DBG_SPECIAL` (`0x20`) is set. The target defconfig has
  `CONFIG_DEBUG_FS` unset; this is consistent with the Image's `0x538` object
  allocation and the lack of a debugfs object tail in the recovered layout.

## Selected callbacks and behavior

The registration function selects cache write/read dispatch for cache mode 0:
`regmap_block_write` is `rt_cache_block_write` and `regmap_block_read` is
`rt_cache_block_read`. The saved Image registration pseudocode stores CFI
thunks corresponding to those targets. For MT6360's block-I/O mode 0,
`_rt_cache_block_write(..., asyn=false)` selects `rt_block_write[0]`, which is
`rt_block_write` from the Image's four-entry `rt_block_map`.

- Factory cache read at `0xffffff8008b9df24` matches active
  `rt_cache_block_read()`: find the mapped register/range; reject out-of-map or
  overlong requests; skip a register when all requested bytes are cached;
  otherwise call the fops read callback with `rd->client`, the whole register
  address/size, and `rd->regval`; copy only uncached bytes into `cache_data`;
  mark nonvolatile bytes cached; then copy requested bytes to the caller.
  Volatile entries are therefore fetched on every read. Negative callback
  errors propagate.
- Factory cache write helper at `0xffffff8008b9d6ac` matches active
  `_rt_cache_block_write()`: map a write across register boundaries; volatile
  entries go straight to the chip callback; ordinary entries use the selected
  `rt_block_write` strategy. The public `rt_cache_block_write` entry at
  `0xffffff8008b9df0c` calls this helper with `asyn=false`.
- Factory `rt_block_write` at `0xffffff8008b9dbe4` matches active source:
  acquire `write_mode_lock`, update per-byte cached values using
  `wbit_mask`, use cached bits and `RT_WR_ONCE` to decide whether to skip an
  unchanged write, call chip write when data changed, preserve negative errors,
  and unlock. MT6360's 91 map entries are only NORMAL and VOLATILE; none set
  `RT_WR_ONCE`.
- Factory chip write at `0xffffff8008b9be98` matches active
  `rt_chip_block_write()`: reject the incompatible block-I/O modes; otherwise
  invoke the selected `write_device` callback with `rd->client`, register,
  length and payload. In MT6360 mode 0, the I/O-mode rejection does not apply.
  Cache read similarly calls the `read_device` fops entry directly.
- Registration/cache-init code sets each NORMAL/RESERVE write mask byte to
  `0xff`; the active `rt_regmap_cache_init()` does the same. In the exact
  MT6360 table, NORMAL entries receive `0xff`, while VOLATILE entries keep
  their zero-initialized masks and bypass cached writes. The static mask
  storage itself is outside the file-backed Image range, so no raw initial
  mask bytes are claimed from the Image file.

## Image-derived object offsets

These offsets are directly used by the saved Image registration/API/cache
pseudocode and follow the active `struct rt_regmap_device` member sequence.
They are the audited offsets needed by the selected MT6360 paths; the embedded
Linux `struct device` sublayout is not independently reconstructed here.

| Offset | Image use / active member |
|---:|---|
| `+0x000` | copied `rt_regmap_properties` (48 bytes) |
| `+0x030` | `rops` pointer; unregister clears it |
| `+0x038` | `regmap_ops.regmap_block_write` |
| `+0x040` | `regmap_ops.regmap_block_read` |
| `+0x048` | embedded `struct device`; unregister calls `device_unregister` here |
| `+0x100` | embedded device's driver-data storage receives `drvdata` |
| `+0x400` | `client` pointer passed to I2C callbacks |
| `+0x408` | main semaphore used by block APIs/cache reload |
| `+0x420` | `write_mode_lock` used by `rt_block_write` |
| `+0x438` | start of delayed `rt_work` (work data/list/function initialized in Image) |
| `+0x4c0` | `dev_addr` from registration argument 5 |
| `+0x4c8` | `alloc_data` |
| `+0x4d0` | `cache_data` pointer array |
| `+0x4d8` | `cached` bitmap array |
| `+0x4e0` | `cache_dirty` bitmap array |
| `+0x4e8` | `err_msg` allocation |
| `+0x4f0` | `error_occurred` bitfield byte; zeroed with object |
| `+0x4f1` | `regval[0]`, cache-read scratch buffer |
| `+0x518` | four `rt_block_write` function pointers, ending at object size `0x538` |

## Saved exports

- `rt-regmap-cache-block-read-image-function-20261210.txt` — SHA-256
  `335725e43dd4c31bca01532a173d5723ea46a02eaf8631cc5614b4a737366eb3`
- `rt-regmap-cache-block-write-image-function-20261210.txt` — SHA-256
  `280350bf262514aafd73158c50352e70fbb8c5d93190c3cb89617c4d755d0d7b`
- `rt-regmap-cache-block-write-helper-image-function-20261210.txt` — SHA-256
  `00a46a83bb418577733cc500c09c882f1f74b53bb43b9626c9a947cc1627afb7`
- `rt-regmap-internal-block-write-image-function-20261210.txt` — SHA-256
  `c14dd8f8f53fac7252693a9ee0737d2c32d55417e7b67c54b4af9965180a32d3`
- `rt-regmap-chip-block-write-image-function-20261210.txt` — SHA-256
  `06f8eb4fd027c180160872a47a93d2485d90eafe889273ed28b75313c666c3e2`

This closes the MT6360-selected RT Regmap cache dispatch and its key object
fields at source/control-flow level. It does not prove compiler/object parity,
all internal `struct device` offsets, every debug-only path, or full-kernel
source parity. All exports came from the existing Ghidra 12.2 project in
`-readOnly -noanalysis` mode; no full-image analysis, kernel build, test, or
phone operation was run.

## Registration/cache initialization parity

The factory registration pseudocode performs the same active initialization
sequence (`rt_regmap_device_register_ex()` and `rt_regmap_cache_init()`, source
lines 1485–1583 and 787–847): it allocates the `0x80`-byte error buffer;
allocates three 91-element pointer/bitmap arrays (`91 * 8 = 728` bytes each);
creates the default two-entry access group (`0x18` bytes) when `props.group`
is null; sums the 91 register sizes to 156 bytes and allocates `alloc_data` of
that size; assigns per-register cache pointers; and sets write-mask bytes to
`0xff` for NORMAL/RESERVE types. In the compared MT6360 table, 61 NORMAL
entries occupy 97 bytes and 30 VOLATILE entries occupy 59 bytes. Initial raw
mask contents for the VOLATILE entries still depend on static BSS zeroing and
were not read from the file-backed Image.

The Image and active `rt_regmap_check()` both reject map element sizes outside
1–32 bytes. Both report non-increasing register addresses but continue rather
than rejecting the map; the MT6360 map itself is strictly increasing. The
registration success/error structure also matches at the bounded control-flow
level: after device registration, later allocation/cache failures go through
device unregister and free the outer object; success selects the function
pointers and returns the object. Full helper, allocator and compiler parity
is not established.
