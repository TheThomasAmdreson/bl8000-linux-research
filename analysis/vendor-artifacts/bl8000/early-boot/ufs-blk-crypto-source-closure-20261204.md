# BL8000 inline block-crypto source closure — 2026-12-04

## Authority and finding

Authority is the factory `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
This is a static source-closure inventory, not an import/build/test/flash.
Factory config selects `CONFIG_BLK_INLINE_ENCRYPTION=y` and
`CONFIG_SCSI_UFS_CRYPTO=y`; KALLSYMS has 188 matching inline-crypto-related
entries. This proves the block-crypto subsystem is linked in the factory
kernel, including software fallback; it does not establish which filesystems
or data paths exercise each symbol at runtime.

The active `sources/linux-4.19.191-stock-reconstruction` tree is missing all
the standalone core files and headers in the table below. `sources/bl8000-linux-4.19`
contains candidates. They are device-relevant reference material, but each
must still be checked against factory Image behavior and the base tree before
integration; do not import the broad modified files wholesale.

## Standalone candidate sources absent from primary tree

| Candidate | SHA-256 | Image evidence / role |
|---|---|---|
| `block/blk-crypto.c` | `acd098fe54b2ad7e46cddf9a394623fe67b905beac653a9612022e15176ca250` | `blk_crypto_init_key`, submit, mode setup and key eviction symbols |
| `block/blk-crypto-fallback.c` | `7310b76c8a1761fd11872f85d9ea111ed2ed9775c2fd9bb065da4b6a25ddfdf4` | fallback mode, submit/decrypt, keyslot callbacks and workqueue symbols |
| `block/blk-crypto-internal.h` | `81db06918414ae9dc0dddf1cfa3c55ade32044b19878143997ef7a976d764eeb` | internal API used by block crypto core/fallback |
| `block/bio-crypt-ctx.c` | `6d5dc1bfc6ad107358e810cfc7c7a42c84c64de91e0689d1c368dee823478f61` | bio context allocation, clone, merge, keyslot get/put |
| `block/keyslot-manager.c` | `33f9a93e5ff6bfeedb5b4ae88dc5f07c0f162398755b92ecb3114bacb8bc7302` | keyslot creation, allocation, eviction, reprogram |
| `include/linux/blk-crypto.h` | `50e4bc4b10baef161cddd9f7f4dc3257da901d65f494aa70c506e31ee82b064e` | key/mode/capability API |
| `include/linux/bio-crypt-ctx.h` | `a96cacc0393970ca7563c400fc32d607edf34c6df042900550ab9cc73556abed` | per-bio crypto context API |
| `include/linux/keyslot-manager.h` | `3a6df0174f5421a069f18cb9f0e765cf7c2e96b31ebddd4857ab088eb3e45f89` | low-level keyslot manager ABI |
| `fs/crypto/inline_crypt.c` | `55ca2bb5425a9d66abf8c78c82fa3b23c4acffc354a984fb9c686ddf9c80956b` | fscrypt bio-context attachment and inline crypto policy hooks |

Factory KALLSYMS inventory, including Image addresses, is
`ufs-blk-crypto-stock-symbol-inventory-20261204.txt`, SHA-256
`f3a0321fe3c305cc92de634c6972d7b2ae268937f0a9478c91f190df8b192bf8`.
Representative exported functions include:

* `blk_crypto_init_key` — VA `0xffffff800864cc24`, Image offset `0x5ccc24`.
* `blk_crypto_submit_bio` — VA `0xffffff800864ca1c`, Image offset `0x5cca1c`.
* `blk_crypto_fallback_submit_bio` — VA `0xffffff800864d46c`, Image offset `0x5cd46c`.
* `bio_crypt_should_process` — VA `0xffffff800864c898`, Image offset `0x5cc898`.
* `keyslot_manager_create` — VA `0xffffff800864b844`, Image offset `0x5cb844`.
* `keyslot_manager_reprogram_all_keys` — VA `0xffffff800864c4a0`, Image offset `0x5cc4a0`.
* `fscrypt_set_bio_crypt_ctx` — VA `0xffffff80084787c0`, Image offset `0x3f87c0`.

Two relevant Image CFG listings are now saved:

* `blk_crypto_init_key`, Image range `0x5ccc24..0x5ccde0`, listing SHA-256
  `328914d5678a2e836624f3c0ef88a3a7bd37e9a5ecdf6376757445eee9db63c1`.
  AAPCS64 inputs: `x0=blk_key`, `x1=raw_key`, `w2=raw_key_size`,
  `w3=is_hw_wrapped`, `w4=crypto_mode`, `w5=dun_bytes`, `w6=data_unit_size`.
  It clears the key object first; validates mode index, wrapped/unwrapped key
  size constraints, DUN length 1..32, and power-of-two data-unit size; records
  mode/data-unit/key metadata; copies key bytes; and computes a SipHash-based
  lookup hash. The candidate source follows these constraints and flow.
* `ufshcd_crypto_cap_find` and adjacent mode mapper, Image range
  `0xbbd718..0xbbd840`, listing SHA-256
  `941e8b7edf05fbeb042bffb8a8546b5355cbdae370b5a47f4a5acdb8e902f1d6`.
  The candidate mode lookup and capability scan match the bounded CFG. The
  central `ufshcd_hba_init_crypto_spec` loop, slot count, supported-mode mask,
  and reachable AES-256-XTS key encoding have now been mapped instruction by
  instruction in `ufs-crypto-image-source-closure-20261204.md`. Resume callback
  parity and non-SCSI descriptor callsites remain open.

## Bio context, keyslot lifetime, and fscrypt attachment

Three contiguous/bounded factory listing files record this path:

| Listing | Image range | SHA-256 |
|---|---:|---|
| `bio-crypt-context-stock-disassembly-20261204.s` | `0x5cc7ac..0x5cca1c` | `71dd552b8b17a7711ccc3c6b6d62cbc51ca5e7d0703eaee9ae95e36be244e9ed` |
| `keyslot-manager-get-put-stock-disassembly-20261204.s` | `0x5cbfec..0x5cc164` | `2e53c861284195e53f635934697a02193ccc33f3761316bebb0ae202127a069f` |
| `fscrypt-bio-crypt-context-stock-disassembly-20261204.s` | `0x3f87c0..0x3f8a60` | `d14d55c25b38c51cb37efa9e2af963a518594043e858a4bcc34a4afad7fa5b3c` |

Confirmed Image behavior:

* `bio_crypt_alloc_ctx` (`0x5cc7ac`) allocates from the bio-crypto mempool
  and initializes the ext4 HIE flag false. `bio_crypt_free_ctx` (`0x5cc7d8`)
  frees the pointer at `bio+0x78` and clears it.
* `bio_crypt_clone` (`0x5cc808`) copies the source context and ext4 flag,
  skips copying a fallback-already-crypted bio, and increments an existing
  keyslot reference when the source slot is nonnegative.
* `bio_crypt_should_process` (`0x5cc898`) requires request bio and crypto
  context, then compares request-queue KSM at `q+0x308` to context KSM at
  `bc+0x30`. This is the same gate consumed by UFS prepare-LRB crypto.
* `bio_crypt_ctx_compatible` (`0x5cc8c8`) accepts two no-context bios or
  matching key pointers. `bio_crypt_ctx_mergeable` (`0x5cc900`) additionally
  requires DUN continuity for the first bio length.
* `bio_crypt_ctx_release_keyslot` (`0x5cc9a8`) returns the slot ref and resets
  KSM/slot fields. `bio_crypt_ctx_acquire_keyslot` (`0x5cc9dc`) asks
  `keyslot_manager_get_slot_for_key`, then stores slot and KSM on success.
  `keyslot_manager_get_slot` (`0x5cbfec`) increments references except for
  passthrough managers; `put_slot` (`0x5cc05c`) returns the final reference
  to the idle list and wakes waiters.
* `fscrypt_set_bio_crypt_ctx` (`0x3f87c0`) handles fscrypt-marked inode bios,
  generates DUN, creates a bio crypto context, and associates the inode
  encryption key. It sets the ext4 HIE flag on the policy-v1/ext4 path, which
  explains the `blk_rq_pos >> 3` branch in UFS prepare. The candidate
  `inline_crypt.c` expresses the same path and candidate `bio-crypt-ctx.c`
  matches the bounded allocation/clone/merge/keyslot semantics.

This establishes a real end-to-end static chain for encrypted file I/O from
fscrypt bio metadata through KSM selection to the already documented UFS
request preparation. It still does not prove that all boot-critical `/data`
traffic uses inline crypto, or close the fallback submission and all bio
lifetime callsites. Those require further Image callsite analysis.

## Hardware-versus-fallback dispatch

Factory `blk_crypto_submit_bio` (VA `0xffffff800864ca1c`, Image offset
`0x5cca1c`) listing SHA-256
`dc118e3b913be741a40dc777d639f77b085c527169d38844bd6ba62e07d43789` and
`blk_crypto_fallback_submit_bio` (VA `0xffffff800864d46c`, offset `0x5cd46c`)
listing SHA-256
`9be4fd78d3990cee9187e65daaf3e263f29009b5231fc3c76c6b76c33be25064` are
saved. The dispatcher bypasses empty/plain or already fallback-crypted bios,
checks bio alignment, reuses a keyslot only when its KSM matches the target
queue, otherwise releases the stale slot. It checks the queue KSM's supported
mode/DUN/data-unit/wrapped-key tuple, acquires a device keyslot when supported,
and otherwise submits through `blk_crypto_fallback_submit_bio`. The fallback
rejects hardware-wrapped keys, requires initialized transforms, encrypts writes
through a bounce bio, and for reads records the original crypto context/DUN and
iterator in fallback state before deferring decryption to the crypto workqueue.
Candidate `blk-crypto.c` and `blk-crypto-fallback.c` follow the same dispatch
and direction split.

The captured stock-vs-active config delta explicitly has factory
`CONFIG_BLK_INLINE_ENCRYPTION=y` and
`CONFIG_BLK_INLINE_ENCRYPTION_FALLBACK=y`; the active primary defconfig has
neither. This is a boot-path source/config requirement, not an optional feature
suggested solely by candidate code. Remaining closure includes complete
fallback completion/lifetime callsites and verifying the factory submit-bio
hook order relative to device mapper and filesystem submission.

The hook order is now Image-verified at both block submission entries:

* `generic_make_request` (VA `0xffffff800862489c`, Image offset `0x5a489c`)
  calls `blk_crypto_submit_bio` at `0x5a4a1c` and, only when it returns zero,
  invokes the queue's `make_request_fn` with the possibly replaced bio.
  Listing SHA-256:
  `80350ade6d67087bb8a1f439859564adfe2452b51d72e2a00170eab856a14a0f`.
* `direct_make_request` (VA `0xffffff800862534c`, Image offset `0x5a534c`)
  calls it at `0x5a53a0` before `make_request_fn`, with the same abort-on-
  nonzero convention. Listing SHA-256:
  `6dee938fdc6f37e93fc9f7fbdf29d061e3ebc71e31d2a692aa31fceb5c5b1289`.

This verifies the factory block-layer crypto hook precedes request dispatch
to the queue. It does not mean encryption is performed before DM mapping in
every stacked-device topology: DM may resubmit to another queue and each
submission must be considered separately. Candidate `blk-core.c` contains
the same two callsite patterns. Exact DM default-key interactions and
filesystem-specific bios remain part of the pending path audit.

## Completion and bio lifetime

Factory `bio_endio` (VA `0xffffff800861c11c`, offset `0x59c11c`) calls
`blk_crypto_endio` at `0x59c18c` once `bio_remaining_done()` succeeds, before
integrity completion, QoS accounting, and the ordinary end-I/O chain. If
`blk_crypto_endio` returns false, `bio_endio` stops there; the deferred fallback
read worker will re-enter completion after decryption. Factory
`blk_crypto_endio` (VA `0xffffff800864cbcc`, offset `0x5ccbcc`) returns true
when the bio has no crypto context; for fallback-marked reads it queues
decryption and returns the inverse of queue success; for hardware-keyslot bios
it releases the keyslot reference and continues completion. Listings:

* `bio-endio-inline-crypto-stock-disassembly-20261204.s`, SHA-256
  `bed114b517d1416f8c13b50060f272ee29fb2ad30eadc5af2e63bda0a23e75e9`.
* `blk-crypto-endio-stock-disassembly-20261204.s`, SHA-256
  `b422929352e9e0d1026ff2cfbd0954817be88b4cb2b74dbd03ef78f6dd137530`.

`bio_uninit`/bio release paths call `bio_crypt_free_ctx`, which returns the
context to the mempool and nulls the bio pointer. This bounds normal context
cleanup. Clones explicitly take/release KSM references as recorded above. The
candidate `bio.c` contains both crypto completion and uninit hooks matching
these Image paths. DM remap and bounce-bio ownership still require their own
callsite pass.

## Device-mapper default-key path and resubmit

Factory config delta confirms `CONFIG_DM_DEFAULT_KEY=y` (active primary
defconfig absent); factory KALLSYMS contains `default_key_ctr` at VA
`0xffffff800814531c`, `default_key_map` at
`0xffffff80081458c4`, `default_key_status` at `0xffffff8008145a50`, and
`dm_default_key_init` with initcall. The primary reconstruction tree has no
`drivers/md/dm-default-key.c` and its DM Kconfig/Makefile do not wire the
target.

The Image `default_key_map` listing (`0xc58c4..0xc5a50`, SHA-256
`143f32713d63d2d6dd5c581ba1b0746dceec58e483190d5e089d619880a52566`)
confirms the candidate target semantics: map the bio to the underlying block
device and translate its sector; if the bio is marked to skip DM default-key
or has no data, return remapped without installing the target key. Otherwise
require an empty crypto context, calculate/alignment-check the DUN from target
sector plus IV offset, check max DUN, allocate and attach a crypto context for
the target key. `fscrypt_set_bio_crypt_ctx()` sets the skip flag for encrypted
file content when DM default-key must not override fscrypt's per-file key.
KALLSYMS/config evidence establishes this target is in the factory image; the
bounded map body agrees with candidate `dm-default-key.c`.

Factory `dm_make_request` (VA `0xffffff8008e02584`, Image offset `0xd82584`,
listing SHA-256 `d0a5394f7d3479d6870e8e13acd1bee38af364a16848688dee02d6c22a83ffcf`)
selects the split/process-bio implementation for ordinary DM queues. Its
`__split_and_process_bio` helper (VA `0xffffff8008e02848`, offset `0xd82848`,
listing SHA-256 `08eef685a1f888c48474ed79232eef5aabb31bf84a9d0d9eb447dcb7fb3dee25`)
contains a resubmit to `generic_make_request` at Image offset `0xd82a10` after
clone/split handling. That re-enters the verified generic block submission
hook and `blk_crypto_submit_bio` on the underlying queue. Thus DM mapping can
install its default key unless skip is set, then the remapped bio gets
hardware-keyslot/fallback dispatch at the child queue. This is consistent
with filesystem bio metadata → DM target decision → UFS KSM routing; the
device's exact runtime mapping topology still needs confirmation from fstab,
DM tables, and logs.

Existing stock runtime capture provides the filesystem boundary: its
`diagnostics/android-stock-boot-20261130/mounts.txt` line 37 shows
`/dev/block/dm-37` mounted at `/data` as F2FS with `inlinecrypt`; matching
`getprop.txt` lines identify `dm-37` as the data block device. This establishes
that the required Android data path is a stacked DM device above F2FS with
inline encryption enabled. The capture does not include the `dmsetup table`
or target type for `dm-37`, so it does not prove that this particular mapping
uses the `default-key` target. Factory Image/Kconfig prove that target is
available and built in; its active mapping remains unverified.

The candidate DM core also creates a passthrough KSM and intersects inline
crypto modes across targets/devices; each table target must opt in. Factory
Image exports `keyslot_manager_create_passthrough` and DM keyslot eviction
symbols, but the passthrough/table-calculation CFG and active mapping table
still need bounded Image analysis. Do not assume arbitrary DM targets pass
inline crypto through.

### DM passthrough and target-intersection CFG (factory Image)

The remaining static DM KSM setup/intersection CFG is now bounded against the
factory Image. Listings and hashes:

| Function/range | Image range | Listing SHA-256 |
|---|---:|---|
| `dm_setup_md_queue` crypto tail | `0xd81038..0xd81224` | `c69f12ba26e59e7568095895dd12d7a3328afc91af246f9a2e29211f303b46a0` |
| `keyslot_manager_create_passthrough` and adjacent intersect helper | `0x5cc5a8..0x5cc7ac` | `53371e24b9c8a539eeb63dbc40663081bfeeabd00ae98b72ad343b280c39d703` |
| `dm_table_set_restrictions` | `0xd867e0..0xd87118` | `c1016c02c3f4c96af6075297dd858c55355401fbe3733bba852b3480250f4a99` |

Factory `dm_setup_md_queue(md, table)` first computes queue limits and then
calls the inlined `dm_init_inline_encryption(md)`. It constructs the passthrough
KSM with AAPCS64 arguments `x0=NULL` (no PM device), `x1=&dm_ksm_ll_ops`,
`w2=3` (standard and wrapped keys), `x3=stack mode masks` (all bytes `0xff`),
`x4=md` private data. Return value is stored as `md->queue->ksm` at queue
offset `+0x308`; null logs initialization failure and returns `-ENOMEM`.
Successful creation immediately enters `dm_table_set_restrictions(table,
queue, limits)`. If that calculation fails, setup propagates the error; queue
cleanup is handled by its caller/error path. The candidate `dm.c` has this same
setup and ownership model.

Factory `keyslot_manager_create_passthrough(dev, ops, features, modes, priv)`
uses `x0..x4` in that order. Image allocates a zeroed KSM, returns NULL on
allocation failure, copies the low-level ops, feature bitmask and per-mode
mask array, sets max DUN bytes to 32, stores private data, initializes the
device/PM association and rwsem, then returns it. It does not register a
fixed keyslot count: this is the passthrough manager used by layered DM.
`keyslot_manager_intersect_modes(parent, child)` takes `x0=parent`, `x1=child`;
when child is non-NULL it ANDs feature/mode masks and takes the smaller max-DUN
limit, while NULL clears all supported feature/mode bits. The bounded CFG
matches the candidate KSM implementation.

The inlined `dm_calculate_supported_crypto_modes` appears in Image inside
`dm_table_set_restrictions`. For each target, Image checks target flags at
target-info offset `+0x50`; if the inline-crypto passthrough bit is absent it
calls `keyslot_manager_intersect_modes(q->ksm, NULL)` and terminates this
intersection pass. Otherwise, when the target exposes `iterate_devices`, Image
walks its devices and invokes the iterator callback. The callback obtains the
underlying queue KSM from the `dm_dev` block device and intersects it into the
parent KSM. The Image also intersects queue limits/features and propagates
restriction/error paths; the relevant inline-crypto call is a direct BL at
`0xd86f70` to `keyslot_manager_intersect_modes` (`0x5cc650`). This confirms
the candidate's essential rule: every target must explicitly opt in and
every iterated child device must preserve the advertised mode. No assumption
about a particular dm-37 table follows from this code.

This closes the factory DM passthrough initialization and table capability
intersection static source path. The runtime target type/table for `/data`
device `dm-37` remains unknown because the preserved stock capture has no
`dmsetup table`; static target availability is not proof of active use.

### Factory filesystem-to-fscrypt callsite census

The factory Image was scanned for aligned AArch64 `BL` instructions targeting
the exact KALLSYMS entries `fscrypt_set_bio_crypt_ctx` (`0x3f87c0`) and
`fscrypt_set_bio_crypt_ctx_bh` (`0x3f8a60`). This yields 25 direct call
instructions: 14 inside `__blockdev_direct_IO`, four in F2FS, two in ext4,
two in iomap, one in `submit_bh_wbc`, one in `fscrypt_zeroout_range`, and the
one wrapper-to-helper call in `fscrypt_set_bio_crypt_ctx_bh`. The direct-I/O
call duplication reflects multiple generated paths in the one Image function;
it is not 14 distinct source call expressions.

| Factory caller / callsite(s) | Image callee | Source correspondence | Listing SHA-256 |
|---|---|---|---|
| `f2fs_submit_page_bio`, `0x519d3c` | `fscrypt_set_bio_crypt_ctx` | `fs/f2fs/data.c`, encrypted-page attach on newly allocated read bio | `c20eb9bd773391a2e2804316ff13f1db26792286698bb0a11d3ded44ecf1470b` |
| `f2fs_grab_read_bio`, `0x524760` | same | `fs/f2fs/data.c`, file-offset-derived first page index on read bio | `c617f58fb00d8ed3e69a6532ffd3733cc8afe7047d4fa6f39e4df2afd06ad6bc` |
| `f2fs_merge_page_bio`, `0x51b5f4` | same | `fs/f2fs/data.c`, attach context to new merged bio | `e7965beb6d1dc297cab5b463e865ffd9c0efedf3358924c69d61e28536265c22` |
| `f2fs_submit_page_write`, `0x51bcc4` | same | `fs/f2fs/data.c`, attach context to newly allocated write bio | `258fa1e1a70e3cfdddecd1ab8d804d9846cf051b6b27cafabf3754e3bf8fee87` |
| `ext4_bio_write_page`, `0x47ac88` | `fscrypt_set_bio_crypt_ctx_bh` | `fs/ext4/page-io.c::io_submit_init_bio`, GFP_NOIO and buffer-head-derived logical block | `ed87cc9cf044368b753f07f58a5aedb7a5895ee15e721e797fe002c252678555` |
| `ext4_mpage_readpages`, `0x47b818` | `fscrypt_set_bio_crypt_ctx` | `fs/ext4/readpage.c`, newly allocated read bio, page's next logical block | `b966014557d2c552ef27621d2df8d14c7ee39a9c4831c972650affb16c387c81` |
| `iomap_dio_bio_actor`, `0x410418` | `fscrypt_set_bio_crypt_ctx` | `fs/iomap.c`, DIO bio and file offset converted by `i_blkbits` | `2684755daa013b4e382e49a68c31181760696002315b367349486255381440e7` |
| `iomap_dio_zero`, `0x410620` | same | `fs/iomap.c`, zeroing write bio and offset-derived DUN | `65225b2e3e8717401294574dcbd3f757ff561d410588618527be85ebbfd830dd` |
| `__blockdev_direct_IO`, 14 sites from `0x3dbccc` to `0x3de774` | same | `fs/direct-io.c::dio_bio_alloc`, context from `cur_page_fs_offset >> inode->i_blkbits` | `5bd929fa6e6976eba140ec22355889bf8def6416abb055be64faea18a74ba263` |
| `submit_bh_wbc`, `0x3d475c` | `fscrypt_set_bio_crypt_ctx_bh` | generic buffer-head bio path (`fs/buffer.c`) | `a0fdc51399efa1228665a0cd14f28bf881c6e102e18a1a781b55cbc2abc73526` |

The corresponding F2FS Image calls are guarded by the encrypted-file inode
condition; on the raw encrypted-page GC path the candidate wrapper instead
sets `BIO_CRYPT_SKIP_DM_DEFAULT_KEY` when required. Candidate code passes
`GFP_NOIO` for F2FS page I/O and `GFP_NOFS` for its read-bio constructor. The
factory call instructions and surrounding register setup agree with these
sites; exact helper argument roles remain `x0=bio`, `x1=inode`, `x2=first
logical block`, `w3=gfp`. The two iomap callsites pass an inode-relative file
block and GFP_KERNEL. Ext4 read attaches the context before post-read context
setup; ext4 write derives it from the buffer head before setting sector/device.

The 14 generic direct-I/O calls all lie within KALLSYMS
`__blockdev_direct_IO` (`0x3db2d0..0x3dec40`) and match the single candidate
`dio_bio_alloc()` source expression, emitted into multiple Image paths. The
Image also has a call from `fscrypt_zeroout_range`, covered by the previously
saved `fscrypt-bio-crypt-context-stock-disassembly-20261204.s` range. Thus
factory static evidence confirms F2FS, ext4, iomap, generic direct I/O and
buffer-head routes can attach fscrypt metadata before block submission. This
does not by itself prove these encrypted-file paths execute during boot or
that all `/data` traffic uses inline hardware rather than fallback.

### Generic buffer-head bio reconstruction gap

The factory `submit_bh_wbc` call at Image `0x3d475c` passes
`x0=bio`, `x1=buffer_head`, and `x2=0x00600000` (`GFP_NOIO` in the
matching candidate/base GFP definitions) to
`fscrypt_set_bio_crypt_ctx_bh` after bio allocation and before writeback
metadata, sector/device setup, `bio_add_page`, end-I/O setup, and submit. The
candidate `fs/buffer.c` has the matching call at its `submit_bh_wbc`; this
generic callsite had been missing from the primary base. This helper is
important because it translates the buffer's page mapping and file logical
block index into bio crypto metadata, while safely leaving bios without a
usable inode/logical-block mapping unencrypted. The Image call is a generic
buffer-head path, not ext4-only. The call has now been restored in the primary
tree; exact callsite listing and SHA-256 are in
`submit-bh-fscrypt-stock-disassembly-20261204.s` and the caller census table
above.

The factory `fscrypt_mergeable_bio_bh` body is separately bounded at Image
`0x3f8c68..0x3f8cf4`, listing SHA-256
`60df1f88c831f7b7c669f6b3da36eadd620ca46cf4765084478fed6eb1295054` in
`fscrypt-mergeable-bio-bh-stock-disassembly-20261204.s`. ABI is
`(bio,next_bh)` in `x0/x1`, bool in `w0`. It calls the buffer-head mapping
helper; when mapping exists, it computes `next_lblk =
(page->index << (PAGE_SHIFT - inode->i_blkbits)) +
(bh_offset(bh) >> inode->i_blkbits)` and delegates to
`fscrypt_mergeable_bio`. When mapping cannot be recovered (the jbd2/non-page
cache case), it accepts only a bio with no inline crypto context and no
DM-default-key skip flag. Candidate code matches this bounded behavior. This
closes the ext4 write-merge gate semantics; the helper is present in the
primary tree's gated inline-crypto implementation.

### Generic buffer-head crypto context restored — 2026-12-04

The primary `fs/buffer.c` now includes `<linux/fscrypt.h>` and calls
`fscrypt_set_bio_crypt_ctx_bh(bio, bh, GFP_NOIO)` immediately after allocating
the one-vector bio in `submit_bh_wbc()`. This matches the factory Image call at
offset `0x3d475c` (target `fscrypt_set_bio_crypt_ctx_bh` at `0x3f8a60`) and the
same-device donor implementation. The call precedes writeback accounting,
sector/device setup, page attachment and submission, matching factory order.
The helper resolves inode and logical block from the buffer's page mapping;
unmapped pages remain without fscrypt metadata. This closes the generic
buffer-head submission boundary, including the fallback route reached by
ext4 `block_read_full_page()`, at source level.

The change only attaches bio context; it does not activate inline crypto while
key selection remains disconnected. No build/test was run.

### Generic direct-I/O and iomap bio paths restored — 2026-12-04

The primary `fs/direct-io.c` now attaches fscrypt context in
`dio_bio_alloc()` using `sdio->cur_page_fs_offset >> inode->i_blkbits`, and
checks `fscrypt_mergeable_bio()` before extending a bio. The factory Image
callsite census places the context attachment at 14 emitted calls inside
`__blockdev_direct_IO`; the companion merge helper is called from the same
Image function in the saved
`blockdev-direct-io-fscrypt-stock-disassembly-20261204.s`. The one source
expression and donor logic account for the repeated Image sites. Merge
checking is required because IV_INO_LBLK_32 DUN continuity is not implied by
file-block continuity.

The primary `fs/iomap.c` now attaches context in both `iomap_dio_zero()` and
`iomap_dio_bio_actor()`, deriving the first DUN from `pos >> i_blkbits`.
Factory callsites are Image offsets `0x410620` and `0x410418`, respectively,
and the same-device donor has matching expressions. These changes restore the
confirmed context-attachment boundaries; they do not prove the target mounts
or invokes iomap for `/data`, and inline selection is still disconnected.
No build/test was run.

### ext4 multipage read crypto/post-read split

The factory `ext4_mpage_readpages` listing
`ext4-mpage-readpages-fscrypt-stock-disassembly-20261204.s` (Image
`0x47b228..0x47ba00`, SHA-256
`b966014557d2c552ef27621d2df8d14c7ee39a9c4831c972650affb16c387c81`)
shows a different read contract from the primary 4.19.191 base. When it
allocates a new multipage bio, it first calls
`fscrypt_set_bio_crypt_ctx(bio,inode,next_lblk,GFP_KERNEL)` at `0x47b818`,
then calls `fscrypt_inode_uses_fs_layer_crypto(inode)` at `0x47b824`. Inline
block crypto and filesystem-layer decryption therefore remain separate: the
first sets the bio's block-crypto context; the second determines whether
software decrypt is a post-read step. The function independently enables
verity only when the inode has verity state and the page index is below
`DIV_ROUND_UP(i_size,PAGE_SIZE)`. It allocates/attaches a pooled post-read
context only if decrypt or verity is required; allocation failure releases
the just-created bio and takes the page error path. `bio->bi_private` is thus
post-read state, not the old fscrypt context pointer used by the primary
implementation.

The primary `fs/ext4/readpage.c` instead tests
`ext4_encrypted_inode(inode) && S_ISREG`, calls `fscrypt_get_ctx`, stores that
legacy context in `bio->bi_private`, and schedules legacy decrypt from
`mpage_end_io`; it has no factory inline-bio context attachment, no separate
fs-layer-crypto predicate, and no verity post-read stage in this path. The
candidate `readpage.c` has the newer pooled post-read model and aligns with
the bounded Image flow. This is a semantic/source-ABI change, not a safe
single-line addition: restore the bio completion ownership, post-read step
mask/order, and `bi_private` meaning together with the inline-crypt APIs.
The factory listing includes the allocation/setup/error branches needed to
continue this exact comparison. Static analysis only; no primary source has
been changed here.

### ext4 writeback bounce-page ownership

The factory ext4 write listing (`ext4-bio-write-page-fscrypt-stock-disassembly-20261204.s`,
SHA-256 `ed87cc9cf044368b753f07f58a5aedb7a5895ee15e721e797fe002c252678555`)
confirms the writer calls `fscrypt_inode_uses_fs_layer_crypto(inode)` at
`0x47aac0` and enters software page encryption only when that predicate is
true and the page has buffers to submit. This keeps software-layer bounce
encryption separate from the inline crypto metadata attached at bio creation
by `fscrypt_set_bio_crypt_ctx_bh` (`0x47ac88`). The factory's software path
calls `fscrypt_encrypt_pagecache_blocks`, submits the returned bounce page,
and frees the bounce page directly on a pre-submit error. Once submitted,
factory `ext4_finish_bio` recognizes the fscrypt bounce page, obtains its
page-cache control page with `fscrypt_pagecache_page()`, updates the original
buffers/page writeback state, and returns the bounce page to the pool when
that page's I/O completes.

The primary base instead gates on `ext4_encrypted_inode() && S_ISREG`, calls
legacy `fscrypt_encrypt_page()`, passes the result as `data_page`, and uses
`fscrypt_restore_control_page()` during error or completion handling. Its
`ext4_finish_bio` detects an unmapped page and calls `fscrypt_pullback_bio_page`.
Candidate `page-io.c` has the factory-style predicate and explicit bounce-page
API. Reconstruction must port the matching fscrypt bounce helpers, completion
ownership, and inline-crypto attachment as a coherent change; replacing only
the predicate or encrypt call would leave page ownership inconsistent. This
is a static Image/source comparison; no primary source was modified.

### DM clone, split, resubmit, and completion ownership

The DM data-bio lifecycle is now traced through exact factory Image CFGs. All
listings are bounded from the same SHA-pinned Image described above:

| Function | Image range | Listing SHA-256 |
|---|---:|---|
| `__split_and_process_bio` | `0xd82848..0xd82a40` | `08eef685a1f888c48474ed79232eef5aabb31bf84a9d0d9eb447dcb7fb3dee25` (`dm-split-process-bio-stock-disassembly-20261204.s`) |
| clone-info initialization and `__split_and_process_non_flush` | `0xd82a40..0xd82d38` | `2983dd813f96e69d56b7488f3454e7240586383124a6f201a6e19eb31fcfee87` |
| `dec_pending` | `0xd82d38..0xd82f5c` | `6d31915b7bc6f6cad040a028aac22d9766994b319010005b9940cac2675de558` |
| duplicate-bio handling | `0xd82f5c..0xd83200` | `e6ecdb24fd1609ed46ef945be520de33317034b6a90dd1cc638b5a3d88b86288` |
| `__map_bio` | `0xd83200..0xd8344c` | `578d17ab19e9e6a79f56ceb0e68a94b370ebeeb53e9eac7d028f4c4daa4b3012` |
| `clone_endio` | `0xd8344c..0xd83608` | `8d8f225a4e2538e83e6621cd4a2b5de76349828eb27e81219aa1d045375df3c0` |
| `bio_split` | `0x59c34c..0x59c3d4` | `6b5bb0b6dcfe9b53853b8f2371544bcc924ca94694bacb5bf0ab82bbb3909d15` |
| `bio_clone_fast` | `0x59a2f4..0x59a3dc` | `20f47840d199036d6d5c077c2e5e40876213f19800510fc19272c842e6493b47` |

For ordinary data clones, Image's inlined `clone_bio()` calls
`__bio_clone_fast(clone, original)`, then `bio_crypt_clone(clone, original,
GFP_NOIO)` at `0xd82c98`; it adjusts clone sector/length and maps it.
`bio_crypt_clone` copies the crypto context and increments an existing
keyslot reference, as documented in the preceding bio-context section.
`bio_split()` allocates the split prefix through `bio_clone_fast()`, whose Image
body calls `bio_crypt_clone`; the prefix gets its own crypto-context reference
while the original bio retains the context for its advanced tail. Callers use
`bio_chain(split_prefix, original_tail)` to tie their final completion. In the
special DM `current->bio_list` case, `bio_split(bio, processed_sectors, ...)` returns the
processed prefix and advances `bio` to the unprocessed tail. DM stores the
prefix as `io->orig_bio`, chains that prefix to the tail bio, and sends the
tail through `generic_make_request` so it runs after already queued bios. The
prefix is completed by the DM clone-count path; the tail is handled by the
ordinary block path; the caller's parent bio completes only after both pieces.

`__map_bio(tio)` installs `clone_endio`, increments `io_count`, and invokes
the target's `map`. `DM_MAPIO_REMAPPED` dispatches the mapped clone through
`generic_make_request` (or `direct_make_request` for NVMe bio mode), so the
child queue runs the already verified block-crypto hook. `DM_MAPIO_SUBMITTED`
leaves ownership to the target. `KILL` and `REQUEUE` release `tio` and feed an
error/requeue status into `dec_pending`. On clone completion, target `end_io`
may return `DM_ENDIO_INCOMPLETE`; DM then returns without freeing/decrementing,
leaving ownership with the target. Otherwise DM frees non-embedded `tio` and
calls `dec_pending`.

`dec_pending(io,status)` records errors under the end-I/O lock and drops the
atomic clone count. Only the final reference processes the original bio: a
`BLK_STS_DM_REQUEUE` bio is queued for retry and not completed; ordinary final
completion runs accounting, drops the embedded DM clone via `bio_put`, then
requeues a preflush-with-data bio or sets status and calls `bio_endio` on
`io->orig_bio`. This reaches the previously verified `bio_endio` →
`blk_crypto_endio` path, releasing a crypto keyslot reference or deferring
fallback read decryption. Candidate `dm.c` implements the same ownership
transitions and explicit `bio_crypt_clone` call in `clone_bio`.

The DM crypto-context lifetime through split/remap/completion is statically
closed for this data-bio path. Target-specific asynchronous ownership remains
governed by each target's `DM_ENDIO_INCOMPLETE` contract; the factory runtime
dm-37 target table remains unavailable in the saved capture.

### Crypto API fallback bounce and deferred-read ownership

The fallback completion helpers have now been mapped directly against Image:

| Function | Image range | Listing SHA-256 |
|---|---:|---|
| `blk_crypto_queue_decrypt_bio` | `0x5ccee0..0x5ccf7c` | `47ced4d5300cc269e577b6abf1f5fa37f0cd53c30b91c0e37b88677b131363ec` |
| `blk_crypto_decrypt_bio` | `0x5ccf7c..0x5cd2bc` | `2555c36b95f4bcd6d5687d9366ff00d9eab296d88ffc062303323dcae378525c` |
| `blk_crypto_encrypt_endio` | `0x5cdc10..0x5cdc90` | `d78b0be0d45a067583a28d8b4e5297351cae6931580c973c2e7ebd7c0561e0cb` |
| fallback submit including inlined write-encrypt flow | `0x5cd46c..0x5cdb74` | `9be4fd78d3990cee9187e65daaf3e263f29009b5231fc3c76c6b76c33be25064` (existing listing) |

For fallback reads, `blk_crypto_fallback_submit_bio()` copies the original
crypto context into a pooled `bio_fallback_crypt_ctx`, saves the DUN and
`bi_iter`, marks the context with the fallback KSM, then replaces the bio's
context pointer with the pooled wrapper. On read completion,
`blk_crypto_endio()` recognizes this KSM and calls `blk_crypto_queue_decrypt_bio`.
Factory Image returns false immediately for an already errored bio after
freeing/clearing the fallback context; the end-I/O chain then continues with
the original I/O error. Otherwise it allocates a work item with GFP_ATOMIC,
stores the bio and queues the worker; success returns true to
`blk_crypto_endio`, which makes the first `bio_endio` stop until work finishes.
Allocation failure sets resource status, frees/clears the wrapper and returns
false so normal error completion continues.

The decrypt worker reacquires the software fallback keyslot, creates the
skcipher request, decrypts only the saved iterator range using the saved DUN,
and on every exit frees the request, releases the fallback keyslot, frees the
work item and wrapper context, then calls `bio_endio` again. The second
completion has no fallback context and proceeds through ordinary completion.
Candidate worker and queue helper match these Image branches.

For fallback writes, Image's inlined encryption flow creates a bounce bio
whose vectors initially reference source pages, replaces each destination
vector page with a mempool bounce page, encrypts each data unit, then stores
the source bio in `enc_bio->bi_private` and installs `blk_crypto_encrypt_endio`.
If encryption succeeds, `*bio_ptr` becomes the bounce bio and it is submitted;
allocation/encryption failures free only the allocated bounce pages, release
the software keyslot/request and put the unused bounce bio. On bounce-bio
completion, `blk_crypto_encrypt_endio` returns every bounce page to the pool,
propagates status to the source bio, puts the bounce bio, and completes the
source bio. Before submitting the bounce bio, the encrypt routine releases
the software fallback keyslot from the source context; this clears the
fallback KSM marker so later source-bio completion is not mistaken for a
fallback read requiring decryption. Candidate code follows this ownership
order.

The fallback may split an oversized bio first: Image `bio_split()` uses
`bio_clone_fast()` and thus `bio_crypt_clone`; it chains the returned chunk to
the original and submits the remainder through `generic_make_request` before
encrypting the returned chunk. This preserves context refs across the two
pieces. Together with the DM lifecycle above, the static bio crypto
clone/split/remap/completion ownership path is now closed for hardware dispatch
and crypto-API fallback. Runtime selection (hardware versus fallback) for the
boot-time data traffic is not established by static code alone.

## Required integration hunks beyond standalone files

The candidate block `Makefile` compiles the three core files under
`CONFIG_BLK_INLINE_ENCRYPTION` and fallback under
`CONFIG_BLK_INLINE_ENCRYPTION_FALLBACK`. Candidate Kconfig defines both
options. Primary-tree `block/Makefile` and `block/Kconfig` do not define them.
Candidate `include/linux/blkdev.h` adds `request_queue::ksm`; candidate
`include/linux/blk_types.h` adds `bio::bi_crypt_context`; neither field exists
in the primary headers. Candidate additionally modifies `block/bio.c`,
`block/blk-core.c`, `block/blk-merge.c`, and `block/bounce.c` for context
lifetime, merge compatibility, submission and bounce handling.

Filesystem plumbing is required too: candidate fscrypt inline hooks attach
contexts to bios, and ext4/f2fs call those helpers on encrypted file data.
Candidate change locations include `fs/crypto/{inline_crypt.c,bio.c,keysetup.c}`,
`fs/ext4/{readpage.c,page-io.c}`, `fs/f2fs/data.c`, `fs/iomap.c`, and generic
buffer/direct-I/O code. Exact closure must be derived by factory symbol/call
and branch evidence, not by assuming all candidate hunks are active on BL8000.

### Reconstruction-base compatibility checkpoint

The direct callsites above do not make the candidate filesystem files safe to
copy wholesale into `linux-4.19.191-stock-reconstruction`. That tree's
`fs/crypto/Makefile` builds only `crypto.c`, `fname.c`, `hooks.c`, `keyinfo.c`,
`policy.c`, and `bio.c`; it has no `inline_crypt.c`, `hkdf.c`, `keyring.c`, or
`keysetup*.c`. Its `FS_ENCRYPTION` is tristate and selects legacy algorithms
directly, while the candidate changes it to bool, splits `FS_ENCRYPTION_ALGS`,
and adds `FS_ENCRYPTION_INLINE_CRYPT`. Factory config requires encryption and
inline block crypto enabled, but exact source/Kconfig glue must be reconstructed
for the selected primary base.

F2FS shows material source-shape drift: primary `data.c` has the older
`__bio_alloc(sbi, blk_addr, wbc, npages, is_read, type, temp)` path and no
`f2fs_merge_page_bio` definition, while candidate has a newer
`__bio_alloc(fio, npages)`, `f2fs_set_bio_crypt_ctx`,
`f2fs_crypt_mergeable_bio`, and a distinct `f2fs_merge_page_bio` symbol. The
factory Image does contain `f2fs_merge_page_bio` and four F2FS fscrypt call
sites documented above. Therefore the active base is not source-identical to
the factory's emitted F2FS shape; restoring just four call instructions
requires recovering/adapting the surrounding F2FS logic and its DM-default-key
skip/merge behavior. Ext4 candidate diffs also include fscrypt bounce-page
post-read changes beyond the single context-attachment call. These are
reconstruction tasks, not grounds for copying the broad candidate files.
The factory `f2fs_grab_read_bio` ABI and both callers are now recovered in
`f2fs-grab-read-bio-source-reconstruction-20261204.md`: the factory adds
`first_idx` and `for_write`; the first caller propagates `page->index` and an
existing caller flag, while `f2fs_mpage_readpages` passes `page->index` and
false. Its fscrypt post-read decrypt and verity steps are separate from the
inline crypto context and must both survive primary-tree adaptation.

The F2FS merge gates are now mapped against the factory callsites. The
`fscrypt_mergeable_bio` ABI is `(bio, inode, next_lblk)` in `x0/x1/x2`, returning
bool in `w0`. Factory calls are present in `f2fs_merge_page_bio` at
`0x51b1b8` (x0=current bio; x1=inode; x2=next logical block from the F2FS
write descriptor), `f2fs_submit_page_write` at `0x51bc10` (same ABI), and
`f2fs_mpage_readpages` at `0x51f728` (x0=current bio, x1=inode, x2=next page's
logical index). A false result flushes the current bio instead of merging.
`f2fs_merge_page_bio` also has a distinct encrypted-page/GC path: when the
write descriptor has an encrypted page it requires no inline crypto context
on the bio and equal `bio_should_skip_dm_default_key()` and
`fscrypt_inode_should_skip_dm_default_key()` values; it does not use the
ordinary logical-block merge helper for that branch. The separate ext4
buffer-head gate calls `fscrypt_mergeable_bio_bh(bio,next_bh)` at `0x47ac10`.
Candidate `inline_crypt.c` expresses the matching normal checks: inline-context
presence, DM-default-key skip equality, key pointer equality, and contiguous
DUN based on bio size. The primary tree now has corresponding source-level
gates: F2FS `f2fs_crypt_mergeable_bio()` separates raw `encrypted_page` GC
bios from normal fscrypt bios, and ext4 `page-io.c` uses
`fscrypt_mergeable_bio_bh()`. The factory's distinct `f2fs_merge_page_bio`
source boundary and complete F2FS call-path equivalence are still not proven;
candidate logic remains evidence for semantics, not a wholesale source
transplant. Disassembly excerpts are preserved in
`f2fs-merge-page-bio-fscrypt-stock-disassembly-20261204.s`,
`f2fs-submit-page-write-fscrypt-stock-disassembly-20261204.s`, and
`f2fs-mpage-readpages-grab-bio-caller-stock-disassembly-20261204.s`.

The merge helper body itself has now been extracted from the Image at
`0x3f8ad0..0x3f8c68` (KALLSYMS VA `0xffffff8008478ad0`), listing SHA-256
`6a7ebdbf433e38f6ddbb45aa2f7bdbc727a2ec70da8584d44e3c6fd631f54fa3` in
`fscrypt-mergeable-bio-stock-disassembly-20261204.s`. Its AAPCS64 inputs are
`x0=bio`, `x1=inode`, `x2=next_lblk`, and its boolean result is `w0`.
Instruction flow verifies the candidate's main contract: the inode inline
crypto bit and bio context presence must agree; the DM default-key skip state
must agree; for inline crypto, the bio key pointer must match the inode key;
the generated next DUN must be contiguous with the bio length. After key match,
the Image calls the DUN generator at `0x3f88d0`; the following inline block
checks the fscrypt policy version and ext4 superblock magic, then sets the
bio crypto-context HIE flag before the DUN-contiguity loop. Candidate source
names the equivalent helper `fscrypt_check_hie_ext4()`. This corrects the
helper attribution: `0x3f88d0` is the DUN generator, while the HIE test/store
are inlined in `fscrypt_mergeable_bio`. Preserve both behaviors in the
reconstruction. The raw Image evidence now closes the helper's control flow
rather than relying only on candidate-source analogy.

No crypto/filesystem candidate source has yet been imported into the primary
reconstruction tree. Source restoration waits on exact mapping of these ABI
and surrounding-function differences against factory CFGs; no build or device
test is part of this checkpoint.

UFS integration is separate but coupled: `ufshcd-crypto.c/.h`, UFS HBA/LRB
fields, core callsites, and MTK HCE SMC/reset callback. Those Image callsites
and SCSI SG/UTRD data path are being documented in
`ufs-crypto-image-source-closure-20261204.md`.

## ABI caveat

The candidate also contains Android KABI reserve fields in `bio.h` and other
common headers. These are not crypto semantics and must not be copied solely
because the candidate has them. Compare each changed structure against the
factory Image and selected primary-tree configuration, keeping unrelated
vendor ABI reserves out of reconstructed source. Internal layouts must be
consistent among the reconstructed kernel objects; runtime-facing Android
interfaces and any modules require separate ABI evidence.

## Next checks

1. Port the factory F2FS structure/callsite shape into the older primary
   reconstruction base from bounded Image CFGs; map its filesystem bio fields
   and required DM-default-key skip/merge semantics.
2. Reconcile ext4 post-read/bounce behavior and fscrypt Kconfig/source-unit
   differences against factory Image and the selected 4.19.191 base.
3. Recover all ABI-sensitive `bio`, `request_queue`, KSM, and UFS LRB fields
   against the primary tree before staging the minimal reconstructed source.
4. Recover runtime `dm-37` target/table from preserved evidence if present;
   existing capture lacks `dmsetup table`, so static target availability is
   the current limit.
5. Continue independent UFS storage, USB/ACM and LK watchdog load gates; this
   block-crypto closure alone is not the full boot audit.

No sources have been imported into the primary reconstruction tree by this
inventory step.


## Primary-tree reconstruction checkpoint — 2026-12-04

The block inline-crypto core files listed above have now been copied from the
same-device BL8000 4.19.191 candidate into the active
`sources/linux-4.19.191-stock-reconstruction` tree. Their SHA-256 values match
the candidate inventory above. `block/Kconfig` and `block/Makefile` now wire
`BLK_INLINE_ENCRYPTION`, its fallback, and the five core objects.

The shared primary block APIs were integrated with narrow edits: `struct bio`
gets `bi_crypt_context` under `CONFIG_BLK_INLINE_ENCRYPTION`; `request_queue`
gets the KSM pointer; `bio.h` exposes the context API; `bio_uninit` frees the
context, `bio_clone_fast` clones it, and `bio_advance` advances its DUN.
`generic_make_request` and `direct_make_request` call
`blk_crypto_submit_bio` before queue dispatch, `bio_endio` calls
`blk_crypto_endio` before integrity completion, and `blk_dev_init` initializes
the context pool and optional fallback. These integration points match the
Image CFG already recorded above and the same-device candidate callsites.

This is source reconstruction, not a completed closure: the imported bodies
remain candidate-derived except for the bounded Image-confirmed behavior
recorded in this report. No build/config resolution was run. Factory-enabled
fscrypt/F2FS/ext4 attachment, DM default-key, UFS host crypto callbacks, and
the generic `ufshcd_init`/struct delta still need to be restored and checked.
No test, device access, or flash was performed.


## ABI alignment and filesystem hold point — 2026-12-04

Rechecked the newly integrated `struct bio` field against Image evidence. The
factory context pointer is at `bio+0x78`; in the active 4.19 struct, with the
factory `CONFIG_BLK_CGROUP` layout, `bi_iter` (including its full iterator
size), `__bi_remaining`, endio/private pointers, and cgroup fields place the
new pointer at the same offset. No padding field was added. The DM default-key
skip flag is still absent and must be integrated with its own Kconfig/source
path before filesystem use.

No fscrypt or F2FS source was changed in this pass. The active fscrypt source
unit layout and F2FS bio allocator/merge path differ materially from candidate
and factory shapes. The factory F2FS `f2fs_grab_read_bio` ABI is
`(inode, blkaddr, nr_pages, op_flag, first_idx, for_write)`; primary has the
older four-argument form. Factory also contains `f2fs_merge_page_bio` and
`fscrypt_mergeable_bio` merge gates absent from primary. A source-level port
needs those surrounding semantics, including post-read decrypt/verity and
DM-default-key skip handling, rather than just placing context calls into the
old functions.

The next UFS init field is independently Image-anchored at `hba+0x18e`
(`hba_enable_delay_us=1000`). The active and candidate `struct ufs_hba` layouts
differ before this field (crypto variant pointers, SG size, reference-clock
state, and removed prefetch state among the differences), so the active
member's compiled offset is not established. A focused source edit has since
added the semantic member/initialization and Image-matched delay/poll logic;
do not treat that as whole-structure offset closure. See
`ufs-mtk-probe-image-source-closure-20261204.md` for the function evidence and
remaining crypto/reset/HPB gaps.


## Block merge and bounce integration — 2026-12-04

Added the remaining narrow block-layer context-preservation gates to the active
primary source. `ll_back_merge_fn`, `ll_front_merge_fn`, and request-to-request
merge now use `bio_crypt_ctx_mergeable()`; the elevator's generic merge test
uses `bio_crypt_ctx_compatible()`. This prevents joining bios whose keys or DUN
continuity differ. The low-memory bounce clone path now calls
`bio_crypt_clone()` so its replacement bio retains the crypto context and
keyslot reference. Each hunk matches the same-device candidate's local control
flow and the already recorded factory merge/clone semantics.

The active block crypto lifecycle now includes context allocation/init, BIO
clone/free/advance, submit and completion hooks, merge gates, and bounce clone.
Still open: DM-default-key state/target integration, fscrypt and F2FS/ext4 BIO
attachment, and UFS crypto fields/callbacks. No build or test was run.


## DM default-key source staging — 2026-12-04

The candidate-only `drivers/md/dm-default-key.c` is now staged in the active
primary tree (SHA-256 `3bc566eb298d4da98f1765097081d591d3ff9e82600b437324f83a57e06f02e3`).
Its DM target Kconfig/Kbuild entry is added with the factory candidate's
dependencies on `BLK_INLINE_ENCRYPTION` and `FS_ENCRYPTION_INLINE_CRYPT`. The
active `struct bio` has the skip-default-key bit under
`CONFIG_DM_DEFAULT_KEY`, and `struct dm_target` gains a distinct
`may_passthrough_inline_crypto` bit. The existing `limit_swap_bios` behavior
was preserved; candidate had reused that bitfield, which is unrelated to
crypto in this older base.

This is staged, not closed. The primary tree does not yet define
`FS_ENCRYPTION_INLINE_CRYPT`, compile the fscrypt attachment code, or provide
DM's passthrough KSM creation/table-intersection lifecycle. Consequently this
entry alone does not reproduce the factory `/data` DM/F2FS inlinecrypt path.
The exact `default_key_map` behavior is already bounded against the Image in
the earlier sections; the remaining DM queue and filesystem integration must
be reconstructed before config resolution.


## DM queue keyslot-manager source staging — 2026-12-04

The active DM core now has the candidate's inline-crypto queue lifecycle:
`dm_init_inline_encryption()` creates a passthrough KSM declaring standard and
wrapped keys and initially all mode masks; `dm_setup_md_queue()` invokes it
before `dm_table_set_restrictions()`, and cleanup destroys the KSM before the
request queue. Evict and wrapped-key secret callbacks iterate the live DM
table and delegate to underlying devices.

`dm_table_set_restrictions()` now intersects supported modes across every
target and every underlying queue; a target that does not explicitly opt in
clears all modes. The active linear target and staged default-key target opt
in. These hunks are imported from the same-device candidate and align with the
previously saved factory Image DM passthrough/intersection CFG analysis. The
older base's `limit_swap_bios` bit remains intact; crypto passthrough uses a
new distinct bit.

Still unresolved: other DM targets' opt-in flags must be reconciled against
the exact factory Image and the target used by dm-37 is not established by the
available runtime capture. `FS_ENCRYPTION_INLINE_CRYPT`, fscrypt/F2FS/ext4
callers, and config resolution remain open. No build or test was run.

## Legacy fscrypt key-setup boundary in the active tree — 2026-12-04

The active `fs/crypto` implementation is the older v1-only layout. Its
`struct fscrypt_info` in `fs/crypto/fscrypt_private.h` stores
`ci_data_mode`, `ci_filename_mode`, `ci_flags`, software transforms
`ci_ctfm`/`ci_essiv_tfm`, and `ci_master_key[FS_KEY_DESCRIPTOR_SIZE]`; it has no
prepared blk-crypto key, policy union, inline-crypto selection bit, or inode
back-pointer. In `fs/crypto/keyinfo.c::fscrypt_get_encryption_info()`, the
derived `raw_key` is consumed by `crypto_skcipher_setkey()` and then securely
freed with `kzfree(raw_key)` on exit. `put_crypt_info()` only frees the software
transforms and `fscrypt_info` allocation.

The same-device candidate's `inline_crypt.c` expects a different contract:
`ci->ci_mode->blk_crypto_mode`, `ci->ci_policy`, `ci->ci_inode`,
`ci->ci_inlinecrypt`, and a prepared `ci_key.blk_key`; its key-setup layer calls
`blk_crypto_init_key()` and retains/evicts per-device queue references. Thus
copying `inline_crypt.c` alone, or adding only `FS_ENCRYPTION_INLINE_CRYPT`,
cannot work in the active base. The required adapter must derive the factory's
AES-XTS key once, create and own a blk-crypto key with the Image-confirmed
mode/DUN/data-unit tuple, preserve the software transform fallback, and
release hardware key state from `put_crypt_info()`. Factory key setup,
selection, cleanup, and DUN behavior are now recovered in the subsections below;
the remaining task is adapting those contracts to the active legacy ABI and
gating filesystem software-crypto callers so inline bios are not double-
encrypted or decrypted.

No fscrypt source was changed in this pass. F2FS still requires adapting its
older four-argument read-bio allocator to the Image-observed six-argument
`f2fs_grab_read_bio(inode, blkaddr, nr_pages, op_flag, first_idx, for_write)`
behavior and restoring the Image-observed merge/post-read paths. This remains
a blocker to claiming the `/data` encrypted-I/O path closed.

### Factory key lifecycle xref recovery — 2026-12-04

The previous statement that key-object initialization/destruction had not yet
been located is superseded by the saved Ghidra xref and pseudocode exports:
the compact raw reference inventory is
`fscrypt-key-lifecycle-xrefs-20261204.txt`. The factory helpers remain
unnamed in KALLSYMS; names below are candidate-correlated semantic labels.

* Factory helper at VA `0xffffff8008478324` (Image offset `0x3f8324`) directly
  calls `blk_crypto_init_key` at `0x3f84f8` and
  `blk_crypto_start_using_mode` at `0x3f854c`. Ghidra pseudocode is saved in
  `fscrypt-key-init-callers-stock-pseudocode-20261204.c`, SHA-256
  `4feb50a2c22c569825912fdb6c6c70f3e8ba54856d476419de49e87f9b9c4c6d`.
  AAPCS64 parameters at the `blk_crypto_init_key` call resolve to
  `blk_key`, raw key pointer, raw key length, wrapped-key boolean, crypto mode,
  DUN bytes, and filesystem block size. The helper allocates a variable-size
  object with a queue-pointer array, calls `blk_crypto_init_key()`, then loops
  over all filesystem queues: obtains a queue reference and calls
  `blk_crypto_start_using_mode()`. On failure it releases acquired queue
  references and frees the object; on success it stores the key object in the
  prepared-key slot. The observed bytes match the candidate's
  `fscrypt_prepare_inline_crypt_key()` contract.
* The helper's dispatch caller at `0xffffff800847494c` calls it only on the
  inline-encryption branch; otherwise it creates/configures the software
  skcipher. A second caller at `0xffffff8008475508` is in the per-file/key
  preparation path. Both callers and the cleanup body are saved in
  `fscrypt-key-lifecycle-stock-pseudocode-20261204.c`, SHA-256
  `0bcb63b40437d3b834fb68265a2eda4ae475601019b9405c8ed50749d72b9986`.
* The cleanup helper at `0xffffff80084786b4` reads the prepared key object,
  walks its queue array, clears its key length, calls `blk_crypto_evict_key()`
  for each queue, releases each queue reference, then frees the object. This
  matches `fscrypt_destroy_inline_crypt_key()` in the candidate. The outer
  prepared-key cleanup also releases the software transform when present.

These exact Image bodies establish the factory resource lifetime and the
candidate's helper attribution. They do not make the candidate structures
drop-in compatible with active legacy `fscrypt_info`; an adapter must still
preserve the legacy v1 derivation and software-fallback ownership while
creating the prepared blk key from the same derived raw key.

### Factory inline-versus-software selection — 2026-12-04

The Image pseudocode identifies the selection helper at VA
`0xffffff8008478024` (Image offset `0x3f8024`), reached before the key-setup
branch. Inputs are `x0=fscrypt_info`, `x1=is_hw_wrapped`. It requires a
non-invalid block-crypto mode and a regular inode, then consults the
filesystem's inline-crypt mount callback. It rejects inline crypto for the
policy IV_INO_LBLK_32 flag when the filesystem block size is not 4096. If
software fallback is enabled and the key is not hardware wrapped, it selects
inline crypto directly; otherwise it gets every backing request queue and
requires `keyslot_manager_crypto_mode_supported(queue->ksm, mode, dun_bytes,
block_size, is_hw_wrapped)` to pass on all queues. On success it stores the
inline-selection bit in `fscrypt_info+0x11`. The Image field map is
`ci_mode+0x18` (its block-crypto mode is at `+0x1c`), `ci_inode+0x20`,
policy version byte `+0x59`, and policy flags byte `+0x5c`. From the
superblock-operations vector at `s_cop+0xc0`, the helper uses callbacks
`+0x40` (inode/logical-block bit widths), `+0x48` (inlinecrypt mount option),
`+0x50` (device count), and `+0x58` (fill backing-queue array). The selection
helper's ABI is `x0=fscrypt_info`, `x1=is_hw_wrapped`; its device mode check
passes `(ksm, blk_crypto_mode, dun_bytes, s_blocksize, is_hw_wrapped)`. Listing SHA-256 is
`d5fc73dda451bafa280988c614f64191464396d3783ebcb72eca779a71dbfbe4` in
`fscrypt-select-impl-stock-pseudocode-20261204.c`.

This closes the factory selection policy and confirms that the active legacy
tree also needs filesystem mount-option plumbing plus all-device capability
checks. Candidate function naming/logic matches the bounded Image body, but
the active 4.19 base has no `s_cop->inline_crypt_enabled` callback or prepared
key fields. The source adapter must add those contracts without dropping the
legacy software path. The runtime `/data` mount capture shows `inlinecrypt`,
but the exact `dm-37` target type remains unknown. No source change, build, or
test was made in this pass.

### Factory DUN generation ABI — 2026-12-04

Exported the factory helper at VA `0xffffff80084788d0` (Image offset
`0x3f88d0`), called by `fscrypt_set_bio_crypt_ctx` at `0x3f8844`. Its
parameters are `x0=fscrypt_info`, `x1=first logical index`, `x2=4-u64 DUN
output`; pseudocode is in `fscrypt-generate-dun-stock-pseudocode-20261204.c`,
SHA-256 `8bae321d46369c1444cc0dbb82be0a192cf1ae0f03c51e4288179fec66596eee`.

For policy version byte `ci+0x59 == 0` (FSCRYPT_POLICY_V1), the helper zeros
the IV storage to `ci_mode->ivsize` and applies filesystem-specific layout:

* ext4 magic `0xef53`: DUN word 0 is `(first_lblk & 0xffffffff) | (i_ino << 32)`.
* F2FS magic `0xf2f52010`: converts the incoming page/logical index between
  page size and the filesystem's reported physical-block size; default layout
  is `(i_ino << 32) | (converted_index & 0xffffffff)`. With policy flag bit 4
  (`IV_INO_LBLK_32`), it instead uses the low 32 bits of
  `ci_hashed_info + converted_index`. A zero result is replaced by all ones.
* Policy flag bits 3 and 2 reach `brk #0x800` on this version-1 branch.

For nonzero policy versions it delegates to the separate generator at VA
`0xffffff800847108c`, then clears the four-word DUN destination and copies
only the words selected by the mode's IV size. This is a material mismatch
with active legacy fscrypt's `fscrypt_do_page_crypto()`, whose software IV is
only the logical block number. The inline-crypto adapter must preserve the
factory inode-number and F2FS physical-block transformations exactly; using
the old software IV or page index directly would encrypt the same file with a
different DUN. Old on-disk context format (`format == 1`) must also not be
confused with the factory policy-version byte (`0` for v1).

The nonzero-policy helper is now exported separately as
`fscrypt-policy-dun-v2-stock-pseudocode-20261204.c`, SHA-256
`4ffe4c173f8da8f1d9f43027b3d4b799dadf8b0e21681b924d7994155c609be1`.
Its factory behavior is:

* `IV_INO_LBLK_64` (`flags & 0x08`): requires both `first_lblk` and inode
  number to fit 32 bits; DUN is low32(`first_lblk`) | (`i_ino` << 32).
* `IV_INO_LBLK_32` (`flags & 0x10`): requires `first_lblk` to fit 32 bits;
  DUN is low32(`ci_hashed_info + first_lblk`).
* `DIRECT_KEY` (`flags & 0x04`): DUN word 0 is `first_lblk`; words 1–2 copy the
  16-byte per-file nonce from `fscrypt_info`.
* With none of those flags, DUN word 0 is `first_lblk`.

The helper initializes the rest of the DUN to zero. The `IV_INO_LBLK_32`
branch confirms that reconstructing a v2 policy requires the matching per-key
inode-hash state (`ci_hashed_info`), not simply copying the visible policy
flags. The derivation and cache lifetime are now Image-anchored in the
following subsection.

### Factory v2 inode-hash initialization — 2026-12-04

The saved Image program was decompiled read-only across VA range
`0xffffff8008470000..0xffffff8008479000`; full output is
`fscrypt-range-stock-pseudocode-20261204.c` (SHA-256
`3bc2068424446844afd8f3ca342175132dee684be32c976393dd637a7d67fb9d`). The
central encryption-info loader is `FUN_ffffff8008474bd8`. Its exact Image
control flow confirms that for policy version byte `ci+0x59 == 2`, the
IV_INO_LBLK_32 path prepares/caches 16 bytes at master-key object offset
`+0x2f8` (cache-valid byte at `+0x308`), then calls
`FUN_ffffff800923450c(i_ino, key16)` and stores the low 32-bit result at
`fscrypt_info+0x84`. The same helper's Ghidra pseudocode
(`fscrypt-hash-helpers-stock-pseudocode-20261204.c`, SHA-256
`f9205807957935e555352681d2b071ea107fac98e1b745827005d7a8d2a34a89`)
contains the SipHash initialization constants and round schedule, confirming
that the operation is SipHash-2-4 over one 64-bit inode number with the
16-byte key. Factory DUN helper `0xffffff800847108c` then adds the logical
block number to this cached 32-bit hash for IV_INO_LBLK_32.

The 16-byte key is generated once per master-key object by
`FUN_ffffff8008472648(master_key, 7, NULL, 0, master_key+0x2f8, 16)` and
protected by a mutex/cache flag. Image helper pseudocode constructs the exact
9-byte prefix `fscrypt\0` plus the one-byte selector, then performs the
counter-based chained PRF expansion in 64-byte blocks. This matches the
candidate's `fscrypt_hkdf_expand()` structure and 64-byte HMAC-SHA512 digest
size. The candidate's same-device enum maps selector 7 to
`HKDF_CONTEXT_INODE_HASH_KEY`; its `setup_v2_file_key()` derives this field
through `fscrypt_hkdf_expand()` at that context. This is strong cross-source
agreement, while the Image control flow and 16-byte output are the primary
evidence. Do not confuse it with the separate candidate helper
`init_crypt_info_for_hie()`, which uses `SHA256(raw_key)` for a different
HIE/compatibility path and is not the v2 selector-7 derivation. The 32-bit
inode hash and its HKDF key lifetime are now accounted for; complete v2
policy/keyring and prepared-key behavior still remain to reconstruct.

Additional exact Image exports: per-file/master-key path callers
`0xffffff8008475508` and `0xffffff800847494c` are in
`fscrypt-perfile-callers-stock-pseudocode-20261204.c` (SHA-256
`f809f3eb7ebab96dfb2db402a865376a4a027833f4d2933611c64b43856e5300`);
hash/crypto helper bodies and cleanup are in the helper artifact above. The
new range-export script is `analysis/scripts/ExportRangeDecompilation.java`;
it reads the saved Ghidra project without reanalysis. These findings close
the question of where and how the 32-bit inode hash is consumed, but not the
full FSCRYPT v2 policy/keyring ABI.

### Factory policy decode and master-key lookup — 2026-12-04

Exported additional exact Image functions to
`fscrypt-policy-key-lookup-stock-pseudocode-20261204.c` (SHA-256
`9916dd8d09a797496518665cdc58ce397e9e96e1978b5c3659aace00b9d8ec2b`):

* `FUN_ffffff8008476428(out, context, context_len)` is the on-disk context
  decoder. Context format 1 must be 0x1c bytes and is normalized to in-memory
  policy version 0; format 2 must be 0x28 bytes and remains policy version 2.
  It copies modes, flags, descriptor/identifier and nonce fields into a
  zero-initialized policy object. This is direct Image evidence that context
  format and policy version are distinct bytes.
* `FUN_ffffff80084761e4(policy, inode)` validates versions 0/2, supported mode
  pairs, allowed flag masks and zero reserved policy words. For v2 it rejects
  mutually combined DIRECT_KEY / IV_INO_LBLK_64 / IV_INO_LBLK_32 flags, checks
  mode constraints for DIRECT_KEY, and delegates the IV_INO_LBLK policy
  compatibility checks to `FUN_ffffff8008477968`. For v1, `(flags & 0xe8) == 0`
  permits padding bits plus DIRECT_KEY (`0x04`) and IV_INO_LBLK_32 (`0x10`),
  while rejecting IV_INO_LBLK_64 and reserved bits; DIRECT_KEY requires equal
  contents/filename modes and a mode key-size of at least 24 bytes. v1 also
  rejects the casefold condition. Exact supported mode pairs in the function
  are (1,4), (5,6), and (9,9).
* `FUN_ffffff8008472f8c(sb, policy_key)` builds the key description from the
  policy version and key bytes, then searches the fscrypt keyring path. The
  separate v1 logon-key lookup `FUN_ffffff8008475eb0(prefix, descriptor,
  minimum_payload_len, payload_out)` verifies logon key type and payload
  length before returning the key payload. Exact helper pseudocode is kept in
  the artifact; semantic mapping to Linux fscrypt keyring names is candidate
  cross-correlation, not a factory KALLSYMS name.

This recovers the factory policy decode/validation boundary and confirms the
v2 policy inputs used by the already recovered key preparation. At that audit
checkpoint, the v2 master-key payload/add/remove lifecycle was still open; it
is closed at the factory Image ABI level in the following ioctl section.
Candidate-to-primary API adaptation and F2FS/ext4 callback/bio paths remain
open; the wider boot audit remains open.

#### v1 flag validation gap in the active base

The older active UAPI still defines `FS_POLICY_FLAGS_VALID` as `0x03`, and
`fscrypt_get_encryption_info()` rejects any context flag outside that mask.
Consequently, it rejects factory-valid v1 DIRECT_KEY and IV_INO_LBLK_32
contexts. The primary key loader also lacks the factory's flag-specific v1 key
setup branches; the Image's inline DUN helper traps on v1 DIRECT_KEY and
IV_INO_LBLK_64 even though the policy validator admits DIRECT_KEY for the
software-crypto policy ABI. Do not broaden the mask alone: first restore the
factory v1 software-key derivation and determine how selection excludes any
policy whose inline DUN branch is unsupported. In particular, the v1 F2FS
IV_INO_LBLK_32 path consumes `ci_hashed_info`; the active loader had not yet
initialized it at the time of this note (the later HIE section below records
the correction). The selector/DUN interaction itself required a focused
follow-up and is documented below; v1 flags are not v2-only.

### Factory prepared per-file-key cache — 2026-12-04

Exported `FUN_ffffff8008474b64`, `FUN_ffffff8008475fcc`,
`FUN_ffffff80084759bc`, and `FUN_ffffff8008475880` to
`fscrypt-masterkey-cache-stock-pseudocode-20261204.c` (SHA-256
`ab9892d6fe7b04b12f2778b970962b525c843034933660d0d5b0c5fa8e76cb19`).
`0x8474b64` sets the fscrypt-info owned-key state at `+0x10` and dispatches
prepared-key creation through `0x847494c`. `0x8475fcc` is a mutex-protected
hash-bucket cache using the first 8 bytes of the policy key-spec area at
`ci+0x5d` as its bucket input (the v1 descriptor, or the v2 reserved/identifier
prefix). Entries also match the mode pointer at `ci+0x18`, the active
software/inline prepared-key slot selected by `ci+0x11`, and the raw key bytes
(constant-time compare helper). A match increments the entry refcount and destroys the duplicate
new entry; `0x84759bc` unlinks and releases a cache entry when its reference
count reaches zero. This is the Image-backed lifetime behind shared prepared
per-file keys, separate from the master-key object's selector-7 inode-hash
cache. `0x8475880` is a cached SHA-256 digest helper; its exact callsite role
is not assumed to be the v2 inode-hash derivation.

This closes prepared per-file-key sharing/refcount behavior at the factory
ABI level. Master-key ioctl/keyring behavior is closed at the factory ABI
level in the following section; source API adaptation remains open.

### Factory master-key ioctl and HKDF lifecycle — 2026-12-04

The master-key stateful paths are now exported separately from the broad
fscrypt range to `fscrypt-masterkey-ioctl-stock-pseudocode-20261204.c` (SHA-256
`75483b6f7a0f77d3a61a4fc02e7729f07a647583c0531d9cfd9d2a9c9b0a6ad5`) and
`fscrypt-masterkey-derivation-stock-pseudocode-20261204.c` (SHA-256
`a556a39b2fe63be84c69d112c55b81ddf54fdad5f9cdf7620a225eb0c82bdfc7`).

* `FUN_ffffff8008473040(file, user_arg)` is the add-key path. It copies the
  0x50-byte `fscrypt_add_key_arg` header; accepts descriptor or identifier
  specs; requires admin capability for arbitrary v1 descriptors; validates
  reserved/flag fields and raw-key bounds; and accepts either inline raw key
  bytes or a typed `fscrypt-provisioning` keyring payload. Its caller adds the
  variable raw-key tail after the 0x50-byte header. Both factory filesystem
  ioctl dispatchers (candidate-correlated to F2FS and ext4),
  `FUN_ffffff8008572104` and `FUN_ffffff80084e1ac0`, route
  FS_IOC_ADD_ENCRYPTION_KEY (`_IOWR('f',23,0x50)`) to this function.
* `FUN_ffffff80084733e8(sb, secret, key_spec)` installs or shares a master
  key. For v2 identifier specs it initializes HKDF, derives the 16-byte key
  identifier with selector 1, manages the filesystem master-key ring and the
  per-user `fscrypt-<identifier>-users` ring, and links/refcounts the key.
  `FUN_ffffff8008474740(master_key)` creates the per-user key entry. The
  factory master-key allocation is 0x310 bytes; the exact per-mode prepared
  key arrays are cleaned up at offsets `+0x118`, `+0x1b8`, and `+0x258`, with
  0x10-byte entries, by `FUN_ffffff8008474614`.
* HKDF-Extract is directly confirmed: `FUN_ffffff8008472444` allocates
  `hmac(sha512)`, checks a 64-byte digest, extracts a 64-byte PRK, then keys
  the transform with it. `FUN_ffffff8008472568` sets the HMAC key to
  `DAT_ffffff8009a1f09c` before hashing the raw secret; a read-only Ghidra
  memory export proves all 64 salt bytes are zero in
  `fscrypt-hkdf-extract-salt-bytes-20261204.txt`. The subsequent Expand helper
  `0x8472648` uses `fscrypt\0 || context || info || counter`; contexts 1 and 7
  are now Image-anchored as master-key identifier and inode-hash derivation.
* At the add-key callsite, wrapped-key input is passed to the wrapper at
  `FUN_ffffff8008478728` as `(sb, wrapped_key, size, raw_secret, 32)`. Its indirect
  call target is the KALLSYMS symbol `keyslot_manager_derive_raw_secret` at
  `0xffffff800864c6bc`; the wrapper returns unsupported when the device has
  no derivation capability. This joins the key provisioning path to the
  already audited block-crypto KSM API.
* `FUN_ffffff8008473bd8(file, user_arg)` removes the current user's claim;
  `FUN_ffffff800847422c(file, user_arg)` checks admin capability and performs
  remove-for-all-users. Both filesystem dispatchers route the matching
  FS_IOC_REMOVE_ENCRYPTION_KEY and `_ALL_USERS` commands to these bodies.
  `FUN_ffffff8008473bf0` handles the 0x40-byte removal argument, user claims,
  secret wipe/refcount, encrypted-inode eviction and FILES_BUSY/OTHER_USERS
  status flags. `FUN_ffffff8008474270` handles the 0x80-byte key-status ioctl
  and reports ABSENT/PRESENT/INCOMPLETELY_REMOVED plus per-user state.

The dispatcher cross references are recorded in
`fscrypt-masterkey-ioctl-xrefs-20261204.txt`; HKDF zero-salt bytes are
independently recorded above. This closes factory master-key add/remove/status
semantics at the Image ABI level. It does not complete source restoration:
the active primary tree still has legacy v1-only fscrypt headers/keyinfo and
`FS_ENCRYPTION` resolves off. The complete factory F2FS/ext4 API/callback and
inline-bio paths, source integration, compiler/config closure, and boot/USB
runtime verification remain open.

### Runtime storage-generation constraint — 2026-12-04

The retained same-capture stock runtime artifacts identify Android 13 / API 33
(`diagnostics/android-stock-boot-20261130/getprop.txt`), file-based encryption,
and `/data` mounted as F2FS on `/dev/block/dm-37` with the `inlinecrypt` option
(`mounts.txt`). The matching factory kernel config enables
`FS_ENCRYPTION=y`, `FS_ENCRYPTION_ALGS=y`, `FS_ENCRYPTION_INLINE_CRYPT=y`,
F2FS encryption, ext4 encryption, DM crypt/verity, and block inline encryption.
The active reconstruction defconfig currently resolves `FS_ENCRYPTION` off;
its old fscrypt API also lacks policy-v2/keyring setup and inline-crypto hooks.

This runtime evidence makes the missing filesystem path boot-critical for a
stock Android target. It does **not** expose the policy version used by files
inside `/data`, nor the device-mapper table for `dm-37`. Keep the factory's
nonzero-policy DUN generator and fscrypt v2/keyring branch in reconstruction
scope; do not conclude that a v1-only adapter is sufficient from Android
version or the mount table alone.

### Active fscrypt baseline revalidation — 2026-12-04

Rechecked the active reconstruction against the neighboring pristine
`sources/linux-4.19.191` tree. SHA-256 matches exactly for the active and
pristine copies of `fs/crypto/keyinfo.c`
(`b35bad2583dc7fa4d91ab6047cbacbf3045879c6fff1ac099ef73faf239d6cd5`),
`fscrypt_private.h`
(`d3c79b8e13bfc057b14b96a892493a1ef14201a3f264ce4d1875e05887ccd4af`),
`policy.c`
(`4e340e6dd86bcc359bcdb5c16ff1b6f82d44ea0b60122c6555f569411ea284af`),
`bio.c`
(`fcba6a20f567edac43a38ae773beaff8061814a848c11daf464e28fc5f09a0d4`),
and `include/linux/fscrypt.h`
(`0c315bca3e29413eabb9447c9ed5c7ca6a8e0a8c81e6ff39733112252acfcf75`).
This verifies the reconstruction still has the original legacy fscrypt
implementation in these units; no unrecorded v2 port is present.

Concrete source/API boundary: active
`include/linux/fscrypt_supp.h::struct fscrypt_operations` only carries the
legacy `flags`, `key_prefix`, context callbacks, directory callbacks, and
`max_namelen`; active `fscrypt_private.h::struct fscrypt_info` holds only the
two software transform pointers plus a v1-sized master-key descriptor. The
active `fs/crypto/bio.c` implements page-level asynchronous decrypt and bounce
page ownership; it has no `fscrypt_set_bio_crypt_ctx`, DUN generation, or
inline-crypto selection path. Factory Image evidence already recorded above
requires these missing contracts for its v2 master-key lifecycle and the
mounted inlinecrypt data path. These exact source boundaries are now the
starting point for the fscrypt reconstruction; at this checkpoint, this
baseline inventory itself made no source changes and does not claim that a
candidate tree supplies the factory ABI.

### HKDF primitive restored in active 4.19 fscrypt — 2026-12-04

The bounded HKDF helper has now been added to the active tree as
`fs/crypto/hkdf.c`, wired into `fscrypto-y`, with its context enum and API
declarations in `fscrypt_private.h`. Kconfig now selects `CRYPTO_HMAC` and
`CRYPTO_SHA512`, which implement the factory Image's observed `hmac(sha512)`.
The imported helper's SHA-256 is
`51739c8f638dc1d31df264be460b64041b11bd63765af2d9bb44eadc762d6ca0`; it
matches byte-for-byte the BL8000 donor copy. Its source contract matches the
Image evidence already recorded above: HKDF-Extract uses a zeroed 64-byte
salt, Expand uses the `fscrypt\0 || context || info || counter` construction,
and the context values include 1 (key identifier) and 7 (inode hash).

This is a source restoration of the primitive only. No v2 policy/keyring or
master-key caller is connected yet, no active fscrypt data structure has been
changed, and no config resolution, compile, test, device access, or flash was
performed. Donor source agreement alone is not being treated as factory proof;
the behavior claims above remain anchored to the Image pseudocode and salt
memory export.

The next ABI integration boundary is now explicit: the active 4.19 tree has no
`include/uapi/linux/fscrypt.h`; legacy policy structures and ioctls still live
in `include/uapi/linux/fs.h`. The factory Image dispatches key ioctls 23–26,
while the active source tree has no corresponding add/remove/status definitions
or keyring dispatchers. Importing the donor UAPI header verbatim would collide
with the active `struct fscrypt_policy` tag and legacy definitions, so that
header move/compatibility layer must be reconstructed before keyring handlers
are wired into F2FS/ext4.

That compatibility boundary has been implemented additively. A new
`include/uapi/linux/fscrypt.h` defines the v2 policy and key-management
structures under fscrypt-specific names, leaving legacy v1 policy definitions
in `include/uapi/linux/fs.h`; `include/linux/fscrypt.h` includes the extension.
The add/remove/status ioctl structures calculate to 0x50/0x40/0x80 bytes from
their fixed-width fields, matching the sizes observed at the factory ioctl
dispatchers. This avoids redefining the old `struct fscrypt_policy` while
making the factory commands 23–26 available to kernel and userspace headers.

The saved dispatcher pseudocode also directly contains `_IOWR('f',22,__u8[9])`
and `_IOR('f',27,__u8[16])`: the former calls Image helper
`0xffffff8008476d70`, the latter `0xffffff800847702c`, in both filesystem
dispatchers. The first accepts on-disk context formats 1/2 at lengths 0x1c/0x28,
normalizes them to returned policy sizes 12/24, reads the caller's 64-bit
`policy_size`, returns `-EOVERFLOW` if too short, and copies size plus policy.
The second validates the same context formats and copies the 16-byte nonce.
The UAPI extension now declares both commands and the matching extended-policy
buffer structure; these command values and lengths are Image-confirmed.

Read-only handlers for policy-ex and nonce are now implemented in active
`fs/crypto/policy.c` and wired into ext4 and F2FS native/compat ioctl dispatch.
They request up to 0x28 bytes from the existing filesystem `get_context`
callbacks, validate format/length pairs (1/0x1c, 2/0x28), normalize v1 policy
version to 0, return 12/24-byte policy payloads with the 64-bit size protocol,
and select the nonce at context offsets 0x0c/0x18. This matches the bounded
Image behavior of `0x8476d70` and `0x847702c` for the context path. The loaded-
key branch now returns v1 policy from active legacy `fscrypt_info` fields,
matching the corresponding Image branch. Its v2 cached-policy branch remains
unavailable until `fscrypt_info` is reconstructed. No v2 set-policy,
add/remove/status handlers, keyring state, or UAPI header-install check is
present; no config resolution, compile, test, device access, or flash was
performed.

The new public helpers also have `-EOPNOTSUPP` stubs in
`include/linux/fscrypt_notsupp.h`, preserving the existing no-fscrypt build
contract for ext4/F2FS ioctl dispatch. This was caught by checking the
`CONFIG_FS_ENCRYPTION=n` include path; no build was run.

### Factory policy-set/key-presence gate — 2026-12-04

The saved dispatcher routes the legacy-numbered set-policy ioctl to Image
helper `0xffffff80084764e4`. The helper first copies the policy version byte,
then the corresponding 12-byte v1 or 24-byte v2 policy; it calls the Image
policy validator `0x84761e4`, checks inode ownership, takes a mount write
reference and inode lock, and compares an existing policy before writing.
For a new policy it requires a directory, rejects dead/nonempty directories,
and calls the filesystem `set_context` callback with format-1/0x1c or
format-2/0x28 context, including a fresh 16-byte nonce. An identical existing
policy succeeds; a different one returns `-EEXIST`.

Crucially, the v2 branch calls `0xffffff8008473a1c(sb, identifier)` before
writing. Image pseudocode constructs the identifier-based master-key name,
looks it up in the superblock master-key ring, then checks the current user's
claim in that master's users ring; a missing key/claim becomes `-ENOKEY`, with
an admin capability override. This maps directly to donor
`fscrypt_verify_key_added()` semantics, but the active source still has no
master-key ring or users ring. Therefore v2 set-policy must remain unconnected
until those Image-backed keyring paths exist; merely extending the context
length or writing a v2 xattr would violate the factory authorization behavior.

### Superblock master-key ring lifetime staged — 2026-12-04

The first source prerequisite for that Image path is now present in the active
tree: `struct super_block` owns `s_master_keys` next to `s_cop`, and
`fscrypt_sb_free()` drops the ring reference during `__put_super()`. The
no-fscrypt header supplies a no-op stub. `FS_ENCRYPTION` is now `bool`, matching
the factory config's built-in `FS_ENCRYPTION=y` and the BL8000 donor; this
allows VFS `fs/super.c` to call the cleanup routine without a built-in-to-module
reference. This follows the donor lifecycle and the Image helper's
superblock-owned master-key lookup. The ring is not created or populated yet,
so `s_master_keys` remains null until the keyring implementation is restored.
No config resolution, compile, test, device access, or flash was performed.

### Master-key object contracts staged — 2026-12-04

The active private header now declares the Image-relevant master-key model:
`fscrypt_master_key_secret` holds HKDF state, raw size, wrapped-key state and a
128-byte raw/wrapped-key buffer; `fscrypt_master_key` holds that secret, the
secret rwsem, descriptor/identifier specifier, per-user keyring, refcount,
decrypted-inode list+lock, three per-mode prepared-key arrays, and the lazy
SipHash inode key. `fscrypt_prepared_key` records both software transform and
blk-crypto key pointers; the factory Image's per-mode slots are 0x10 bytes and
the Image master object is 0x310 bytes. `master_key_spec_len()`, key lookup and
key-added verification declarations are staged with these structures.

These are declarations based on the BL8000 donor contracts, with the relevant
array and lifetime roles checked against Image pseudocode. They are not yet
used to allocate the active master object; actual structure-layout matching
under the final compiler/config, key types, ring creation, add/remove/status
implementations, and inode attachments remain open. No build/test was run.

### Keyring implementation dependency audit — 2026-12-04

The active tree already contains the low-level wrapped-key API required by the
factory key-add path: `include/linux/keyslot-manager.h` declares
`keyslot_manager_derive_raw_secret()`, and `block/keyslot-manager.c` implements
it by entering the hardware operation lock and calling the driver's optional
`derive_raw_secret` callback (otherwise `-EOPNOTSUPP`). The active
`drivers/md/dm.c` also has a corresponding DM callback path. Thus wrapped-key
derivation itself is not a missing block-layer prerequisite; the missing
fscrypt bridge is the donor's `fscrypt_derive_raw_secret()` in
`fs/crypto/inline_crypt.c`, which selects `sb->s_bdev->bd_queue->ksm` and calls
the KSM API.

That small bridge is now reconstructed in active `fs/crypto/crypto.c` and
declared in `fscrypt_private.h`: it returns `-EOPNOTSUPP` when the superblock
has no block device, no KSM, or inline encryption is not configured; otherwise
it delegates the wrapped key and requested secret length to
`keyslot_manager_derive_raw_secret()`. This matches the BL8000 donor bridge's
device selection and error behavior, with an explicit null `s_bdev` guard.
It is not yet called by active key-add code because that keyring implementation
and its prepared-key lifetime dependencies remain absent. No compile was run.

The keyring file cannot yet be wired as a stand-alone port. Active
`fs/crypto/Makefile` currently links `crypto.o fname.o hkdf.o hooks.o
keyinfo.o policy.o` (plus `bio.o`), but not `keyring.o`. Donor
`keyring.c` cleanup calls `fscrypt_destroy_prepared_key()` for the three
per-mode key arrays; that symbol is only declared in the active private header,
not implemented in the active source tree. Its donor implementation depends on
the absent key-setup and inline-crypto paths. The current active
`fscrypt_info` is also still the legacy layout, without donor fields such as
`ci_mode`, inode ownership and inline-crypto selection, so porting donor
`keysetup.c` unchanged would be inconsistent with active callers and Image
layout work.

Factory Image establishes the master-key ioctls and the v2 key-added gate, but
the source closure therefore has a concrete dependency chain still to restore:
prepared-key lifecycle and fscrypt/KSM bridge → master-key keyring/key types →
add/remove/status ioctl handlers → per-inode master-key attachment and v2
policy enforcement. The KSM API check removes one suspected blocker; it does
not establish hardware wrapped-key operation on this device until UFS callback
and runtime mapping behavior are closed. No files were imported in this audit
step, and no build/test/device access/flash was performed.

### F2FS inline-crypto mount and capability callbacks staged — 2026-12-04

The active filesystem API now has the BL8000-donor callbacks needed by the
factory inline/software selection helper: stable-inode support, inode/logical
block bit widths, inlinecrypt mount state, and backing request queues. F2FS
now recognizes and reports the `inlinecrypt` mount option, initializes it
disabled by default, reports `nid_t`/`block_t` widths, and enumerates its
backing queues for multi-device filesystems. This supplies the selection inputs
used by the factory Image and corresponds to the captured stock `/data`
F2FS mount with `inlinecrypt`.

This is mount/capability plumbing only. It does not activate inline encryption:
active key selection/preparation, bio DUN attachment, and F2FS read/write bio
integration remain open. No build/test was run.

The legacy keyinfo mode table has also been promoted to the shared
`fscrypt_modes[]` table declared in `fscrypt_private.h`. Existing software
cipher names/key sizes are retained. The entries now carry IV sizes and the
block-crypto mode: AES-256-XTS maps to `BLK_ENCRYPTION_MODE_AES_256_XTS`, while
the CBC/CTS modes map to `INVALID`, since the active KSM mode enum does not
implement them. This is the mode metadata needed by Image-matched inline
selection/key setup, and it preserves the old software mode selection. No
caller selects inline crypto yet; no build/test was run.

Active v1 `fscrypt_info` now also retains the source context needed by that
future selection path: inode pointer, selected shared mode, policy fields,
nonce, hashed-info slot, and an inline-selection bit initialized false. The
disk context's format byte (`1`) is translated to policy version `0` in the
in-memory v1 policy, matching the factory Image's separate context-format and
policy-version fields. Existing `ci_ctfm`, ESSIV, modes, and descriptor remain
in place and continue to drive legacy software crypto. This is metadata staging
only; no new inline selection or bio behavior is active and final kernel
structure offsets are not established by this source edit. No build/test.

### Inline key selection and prepared-key lifetime restored — 2026-12-04

Added `FS_ENCRYPTION_INLINE_CRYPT` gated by `FS_ENCRYPTION` and
`BLK_INLINE_ENCRYPTION`, and linked the new active `fs/crypto/inline_crypt.c`
only under that option. Its selection helper consumes the staged F2FS
callbacks and shared mode table: it requires a regular file, a valid blk mode,
the `inlinecrypt` mount option, the factory IV_INO_LBLK_32/page-size rule, and
support from every backing KSM unless standard-key software fallback is built.
It leaves `ci_inlinecrypt` false when the path is ineligible.

The prepared-key allocator follows the Image/donor lifetime: initialize the
blk-crypto key with mode, DUN width and filesystem block size; hold each
backing queue; call `blk_crypto_start_using_mode()` for each queue; publish the
key only on full success; unwind all queue refs on error. The destructor evicts
the key from each queue and drops each ref. Direct-key DUN width is
`offsetofend(union fscrypt_iv, nonce)` (24 bytes), matching the donor contract;
IV_INO_LBLK_64/32 use 8/4 bytes, and the default width comes from F2FS's
reported logical-block bits. The `fscrypt_derive_raw_secret()` bridge is also
available for wrapped keys.

`fscrypt_destroy_prepared_key()` now owns software transform and optional blk
key cleanup; legacy `ci_ctfm` is aliased through the prepared-key tfm slot so
the existing inode cleanup path uses this lifecycle. The new selector and
allocator are not yet called from `fscrypt_get_encryption_info()`: do not
enable them until DUN bio attachment and F2FS bio/read/write handling are
restored, or the selected inline key would not reach I/O. Wrapped-key
derivation likewise awaits the UFS callback path. No build/test was run.

### DUN generation and F2FS bio plumbing staged — 2026-12-04

The gated inline-crypto source now implements factory-derived DUN behavior:
v1 ext4 combines inode number and low32 logical block; v1 F2FS converts the
page index using the queue physical-block size, combines inode/index, applies
the hashed-info IV_INO_LBLK_32 rule, and maps zero to all-ones. The Image's v1
DIRECT_KEY/IV_INO_LBLK_64 trap conditions are represented as `BUG_ON`.
For policy v2, the source handles IV_INO_LBLK_64, IV_INO_LBLK_32, DIRECT_KEY
nonce, and default logical-block DUN, with 32-bit bound checks where the Image
helper requires them. The 4/8/24-byte DUN sizing and 16-byte AES-XTS IV output
are kept separate, as in the donor/Image contracts.

Added the fscrypt bio context setter, buffer-head adapter, key/DUN merge checks,
ext4 HIE marker, inline-vs-filesystem crypto predicates, and DM-default-key
skip propagation. F2FS now installs/merges contexts on direct page I/O, merged
writes and read bios; read post-processing invokes software decryption only
when fscrypt selected the filesystem layer. The read-bio allocator receives
the first page index, and the multi-page read merge checks DUN continuity.
`fscrypt_zeroout_range()` now builds inline-crypt bios when the inode is already
selected for inline crypto.

This remains staged: `ci_inlinecrypt` is initialized false and the v1 key
loader has not yet been connected to the selector/preparer; therefore F2FS
still takes software crypto and no inline data path is enabled by these calls.
Remaining work includes wiring Image-derived hashed-info into active
key-info creation, ext4 verity and residual I/O paths, F2FS compressed/GC/
writeback paths, keyring/v2 setup, and config matching. The generic buffer-head,
direct-I/O, and iomap attachment boundaries are now restored below. No
build/test was run.

Ext4's primary mpage and buffer-head bio paths are now wired as well:
`readpage.c` sets crypto context at the page's starting logical block and
checks DUN continuity before merging; software decrypt context is allocated
only when fscrypt selects filesystem-layer crypto. `page-io.c` attaches from
the first buffer head and checks key/DUN compatibility before appending each
buffer. The two ext4 partial-block read paths in `inode.c` now avoid a second
software decrypt for an inline-selected inode. The generic
`block_read_full_page()` fallback now receives context via `submit_bh_wbc()`,
and generic direct-I/O/iomap attachment is restored below. Ext4 verity and
end-to-end direct-I/O completion still need review. No selector call has been
added, so these changes do not activate inline crypto in the present v1 loader.
No build/test.

### F2FS write-side inline/software encryption split restored — 2026-12-04

Reused the saved Ghidra project in read-only/no-analysis mode to export factory
`f2fs_encrypt_one_page` at VA `0xffffff800859f948` (Image offset `0x51f948`,
body ends at `0xffffff800859fadf`). Pseudocode is retained in
`f2fs-encrypt-one-page-stock-pseudocode-20261204.c`, SHA-256
`f4e1b66c1be09ad94eab16358e2419c05e22573b1518a482b826eb71ca3d7b09`.
The first parameter is source-correlated to `struct f2fs_io_info *fio` from
the factory symbol and same-device source. The function checks encrypted
regular-file state, waits for GC writeback, then calls the KALLSYMS helper
`fscrypt_inode_uses_inline_crypto` at VA `0xffffff8008478758`. If true, it
returns success without allocating a software-encrypted page; otherwise it
follows the software encryption allocation/retry/copy path. This is the
factory guard preventing inline-crypt bios from also carrying software-
encrypted page data.

Function/argument ledger for this path:

| Factory symbol / Image VA | Reconstructed source role | Inputs / result |
|---|---|---|
| `f2fs_encrypt_one_page`, `0xffffff800859f948` (offset `0x51f948`) | F2FS write-side page encryption; source-correlated to `f2fs_encrypt_one_page(struct f2fs_io_info *fio)` | `x0=fio`; returns 0 when inline path is selected, or a negative error from software-page allocation/encryption |
| `f2fs_wait_on_block_writeback`, `0xffffff80085b5884` | waits for GC/writeback of the old block | `x0=inode`, `w1=fio->old_blkaddr` |
| `fscrypt_inode_uses_inline_crypto`, `0xffffff8008478758` | decides whether software page encryption must be skipped | `x0=inode`; boolean result in `w0` |

Ghidra's `fio` page choice also tests an optional pointer at offset `+0x38`;
the same-device `struct f2fs_io_info` identifies this as `compressed_page`,
with the ordinary page at `+0x28`. The captured running-kernel config has
`CONFIG_F2FS_FS_COMPRESSION=n`, but that config capture is not treated as proof
of the exact Image build setting. Primary F2FS currently has no
`compressed_page` member, so exact source-structure parity for that optional
branch remains open.

The primary `fs/f2fs/data.c::encrypt_one_page()` now applies the same guard
after the GC writeback wait and before `fscrypt_encrypt_page()`. This closes
that write-side double-encryption gate at source level. F2FS compressed-page
and raw encrypted-page GC behavior still need separate per-callsite review;
inline selection remains disconnected from key loading, so this path is not
active yet. Pseudocode was exported without reanalyzing or modifying the saved
Ghidra project. No build/test was run.

### v1/v2 inode-hash state split and factory v1 F2FS HIE — 2026-12-04

Followed the outstanding hash-state discrepancy through factory key loading at
`FUN_ffffff8008474bd8` (Image `0x474bd8`), SHA-256 wrapper
`FUN_ffffff8008475880` (`0x475880`), and v1 DUN helper
`FUN_ffffff80084788d0` (`0x4788d0`). For regular v1 AES-256-XTS files with
`IV_INO_LBLK_32`, factory hashes the raw master key with SHA-256, uses the
first 16 digest bytes as a SipHash key, hashes `i_ino`, and stores the 32-bit
result at `fscrypt_info+0x88` (`ci_hashed_info`). The v1 F2FS DUN is then
`(u32)(ci_hashed_info + converted_page_index)`, with zero remapped to all ones.
It does not add the inode number again in this DUN branch. The v2 DUN helper
uses the distinct slot `fscrypt_info+0x84` (`ci_hashed_ino`) for the HKDF-based
inode hash.

The active reconstruction now has separate `ci_hashed_ino` and
`ci_hashed_info` members. Its v1 loader computes the HIE hash from the raw
master key for the exact mode/flag/file-type condition, and the F2FS v1 DUN
branch now uses that hash plus converted page index. The v2 DUN branches use
`ci_hashed_ino`. This corrects the former shared-zero-field mismatch, but the
actual v2 keyring/HKDF loader is still absent, so v2 remains incomplete and
must not be treated as operational. This field addition changes reconstructed
structure layout; final offsets require matching compiler/config and Image
structure validation. No build/test/device/flash was run.

### v1 DIRECT_KEY key-preparation path traced — 2026-12-04

The exact factory `fscrypt_get_encryption_info` implementation
(`FUN_ffffff8008474bd8`, Image `0x474bd8`) branches on policy version and
flags after master-key lookup. For v1 regular files, `flags & 0x04` selects
the per-master-key prepared-key slot at master object `+0x118` and calls
`FUN_ffffff8008475508(fscrypt_info, master_key, slot, 3, 0)`. The helper checks
the mode-indexed cached entry under the global prepared-key lock; on a miss it
uses the common key setup path `FUN_ffffff8008472648` followed by
`FUN_ffffff800847494c`, then stores the prepared result in that slot. This
factory path is not yet source-correlated down to the exact crypto key bytes
and lifetime callbacks, so the selector `3` is recorded as an observed
argument, not assigned a guessed enum name.

The same function's v1 non-DIRECT_KEY path uses the raw master key plus
context nonce through `FUN_ffffff8008472648` (selector `2`) and the common
prepared-key helper. Factory v1 IV32 HIE initialization follows key setup.
The same-device donor's `keysetup_v1.c` instead uses a separate global
descriptor/mode/raw-key direct-key table; that is useful for understanding
Linux's older software ABI, but it does not establish parity with the
factory's per-master-key prepared-key slots. Active reconstruction still uses
the old v1 software transform flow and has no prepared-key attach/refcount
path for DIRECT_KEY. Therefore factory-valid v1 DIRECT_KEY remains unsupported
by the active source, and the UAPI validation mask is intentionally unchanged.
Next evidence needed: decompile and correlate `FUN_8472648`, `FUN_847494c`,
and the prepared-key destroy/refcount path to determine key bytes, transform
ownership, and slot layout before implementation. No build/test/device/flash.

Follow-up pseudocode inspection narrows the common helper ABI and teardown:

| Factory symbol / Image VA | Observed role | Observed parameters / behavior |
|---|---|---|
| `FUN_ffffff8008472648`, `0x472648` | derives requested key material | `x0=key/master context`, `w1=one-byte selector`, `x2=derivation context bytes`, `w3=context length`, `x4=output`, `w5=output length`; builds a `fscrypt`-prefixed crypto derivation stream and clears output on failure |
| `FUN_ffffff800847494c`, `0x47494c` | installs derived/raw key into a prepared-key object | `x0=prepared-key destination`, `x1=key bytes`, `x2=key length`, `w3=flags`, `x4=filesystem/mode context`; software branch allocates the selected crypto transform, while the inline-selected branch calls `FUN_ffffff8008478324` |
| `FUN_ffffff8008474b34`, `0x474b34` | prepared-key teardown wrapper | frees software crypto state then calls `FUN_ffffff80084786b4` for inline-key cleanup |
| `FUN_ffffff8008475508`, `0x475508` | mode-indexed prepared-key cache lookup/fill | `x0=per-inode fscrypt state`, `x1=master-key state`, `x2=mode cache slot array`, `w3=selector`, `x4=flags`; cache miss derives then installs key and publishes the cache entry |

These are register-level source correlations from Ghidra pseudocode and call
sites. Exact C types, structure member names, lock ordering, and the semantic
names of selector values remain unresolved. The active reconstruction's
`fscrypt_prepared_key` currently only wraps the legacy `ci_ctfm` and optional
blk key; it has no factory-equivalent master-key mode cache or ownership
references, so the common helper must be reconstructed before enabling the
factory v1 DIRECT_KEY policy.

### v1 DIRECT_KEY selector/DUN interaction — 2026-12-04

Rechecked selector `FUN_ffffff8008478024` against the DUN helper and key-loader
call sites. The selector checks regular-file type, valid blk mode, the
filesystem's `inlinecrypt` callback and the IV32/page-size constraint. It does
not reject v1 `DIRECT_KEY`. For hardware-key capability checks it computes a
24-byte DUN for DIRECT_KEY (`flags & 0x04`); the software-fallback branch sets
the inline-selected bit directly for a non-wrapped key. The key loader calls
this selector with the master key's wrapped-key state before preparing the
cached key.

But when `FUN_ffffff80084788d0` generates a DUN for policy version 0 (v1), its
helper explicitly traps if either DIRECT_KEY or IV64 is set. Therefore the
factory validator's v1 DIRECT_KEY acceptance and selector's lack of exclusion
conflict with the v1 inline-DUN helper on a selected inline path. The available
static evidence does not establish whether product configuration/runtime
keeps such a policy on software crypto, whether those contexts are absent, or
whether the Image contains a latent crash bug. Do not silently add an
exclusion to the reconstruction: it would differ from the selector evidence.
Also do not enable this v1 policy path until key preparation is restored and
the observed conflict is handled deliberately. Active selection/DUN code
currently mirrors these separate helper behaviors; no source behavior changed
in this audit step. No build/test/device/flash.

### v1 prepared-key cache: complete helper control flow recovered — 2026-12-05

The earlier `fscrypt-masterkey-cache-stock-pseudocode-20261204.c` export
contains only the beginning of `FUN_ffffff8008475508` and must not be used as
the complete helper listing. The complete listing is present in
`fscrypt-perfile-callers-stock-pseudocode-20261204.c` (Image VA
`0xffffff8008475508`, body through `0xffffff800847587f`). The oversized
`fscrypt-range-stock-pseudocode-20261204.c` contains the same function and
caller context.

The complete function establishes this observed flow:

1. Arguments are `x0=per-inode state`, `x1=master-key state`, `x2=base of
   per-master-key mode slots`, `w3=one-byte derivation selector`, and
   `x4=flags`. The selector is forwarded unchanged to
   `FUN_ffffff8008472648`; its enum/name remains unknown.
2. The mode index is derived from `ci->ci_mode` relative to a constant mode
   table. A bounds assertion precedes addressing a 16-byte slot pair. The
   active slot pointer is selected using the per-inode byte at `ci+0x11`
   (zero selects slot pair member 0, nonzero member 1). On a cache hit the
   pair is copied to the per-inode state and returned. On a miss, the global
   mutex at `0xffffff8009de1308` is acquired and the selected slot is checked
   again before preparation.
3. Ordinary, non-hardware-wrapped keys derive into a temporary buffer using
   `FUN_ffffff8008472648(master, selector, context, context_len, out,
   mode->keysize)`. For the ordinary software-key case the context is the
   one-byte mode index and length 1. When the flag bit in `x4` is set, the
   helper instead supplies a 17-byte context assembled from master state
   offsets `+0x468/+0x470`. After successful preparation through
   `FUN_ffffff800847494c`, the temporary derived bytes are explicitly wiped.
4. The prepared object is published into the mode slot while holding the
   mutex. Hardware-wrapped-key handling has a separate path and explicit
   unsupported-mode errors; it is not equivalent to the ordinary software
   derivation path.

At the v1 DIRECT_KEY caller (`FUN_ffffff8008474bd8`), the selected slot base is
master state `+0x118`, selector is observed as `3`, and `x4` flags are zero.
The caller then performs the v1 IV32/HIE setup. Separately, another callsite
passes master state `+0x258` (`+600`) with selector `6`, flags `1`, and a later
16-byte HIE derivation; these are distinct paths and should not be conflated.
`FUN_ffffff8008475fcc` supplies an additional global hash-list cache: it hashes
the 8-byte value read at `ci+0x5d`, matches that key-spec value and the mode
pointer, selects one of the prepared software/inline objects according to
`ci+0x11`, and uses a mode-keysize byte comparison against the saved raw-key
bytes. Its cache entry layout inferred directly from accesses is hlist links
`+0x00/+0x08`, reference state `+0x10`, mode pointer `+0x18`, two prepared
object pointers `+0x20/+0x28`, key-spec value `+0x30`, and saved raw bytes
starting `+0x38`. Cache removal releases the prepared objects via
`FUN_ffffff8008474b34` and frees the entry. Names/types for these fields and
exact locking/refcount semantics still need source-level correlation.

This closes the earlier claim that the complete `0x475508` control flow was
not exported; it does not close the active-source mismatch. Primary
`keyinfo.c` still always builds a per-inode software transform after
`find_and_derive_key()`, and does not attach these per-master-key slot pairs
or the global prepared-key cache. Do not copy donor `keysetup_v1.c` as a
substitute: its descriptor/mode/raw-key table has a different ownership and
layout. Remaining before adapting this path: correlate `FUN_0x8472648` output
bytes for selectors 2/3/7, prepared-object reference operations and cleanup,
wrapped-key status source, and the per-master-key allocation/teardown site.
No source change, build, test, device operation, or flash occurred.

### Factory key-derivation helper stream confirmed — 2026-12-05

The saved complete decompilation of `FUN_ffffff8008472648` in
`fscrypt-hash-helpers-stock-pseudocode-20261204.c` narrows the cache gap.
Register/argument contract is `x0=master-key state`, `w1=one-byte purpose`,
`x2=context`, `w3=context length`, `x4=output`, `w5=output length`. The helper
checks output length <= `0x3fc0`, initializes a one-byte block counter to 1,
and builds the 9-byte domain separator `"fscrypt" || purpose`. For each
up-to-64-byte output block it initializes the master-key's keyed hash
operation, conditionally feeds the previous 64-byte output block, feeds the
9-byte domain separator, feeds the caller context, finalizes with the current
counter byte, copies the digest (truncating the final block), increments the
counter, and wipes internal digest/descriptor state. Errors wipe the caller's
output. The observed callback and key fields are indirect and their concrete
crypto API/type still need correlation; do not call this HKDF or AES-ECB based
only on this pseudocode.

This gives a concrete formula shape for the v1 DIRECT_KEY path: selector 3,
one-byte mode-index context (unless the separate wrapped-key branch is taken),
output length `mode->keysize`, followed by software or inline prepared-key
installation. The `FUN_8475508` input `x4` bit selects a 17-byte context from
master offsets `+0x468/+0x470`; the DIRECT_KEY caller passes zero, so that
variant does not apply to the observed v1 call. The exact underlying keyed
hash transform and derivation relationship to each policy flag remain open.
No active source change, build, test, device operation, or flash.

### Correction: HKDF-Extract is present in the factory path — 2026-12-05

This supersedes the immediately preceding addendum's statement that no
separate Extract stage was observed. That statement was incorrect because it
considered `FUN_0x8472648` in isolation and missed its master-key initializer.
The earlier `Factory master-key ioctl and HKDF lifecycle` section already
records the full Extract evidence and the exact 64-byte zero salt in
`fscrypt-hkdf-extract-salt-bytes-20261204.txt`.

The corrected Image-derived chain is:

1. `FUN_0xffffff8008472444(master_state, raw_secret, raw_secret_len)` allocates
   `hmac(sha512)`, requires a 64-byte digest, calls
   `FUN_0xffffff8008472568()` to compute the extract PRK, sets the HMAC
   transform key to that 64-byte PRK, and stores the keyed transform in
   `master_state`.
2. `FUN_0xffffff8008472568(tfm, IKM, IKM_len, PRK_out)` sets the HMAC key to
   the 64-byte constant at Image VA `0xffffff8009a1f09c`; all 64 bytes are
   zero. It then computes HMAC-SHA512 over the input key material. Thus
   `PRK = HMAC-SHA512(0^512, IKM)` is directly observed.
3. `FUN_0xffffff8008472648(master_state, purpose, context, context_len,
   output, output_len)` performs the Expand blocks using the stored PRK:
   `T(i) = HMAC-SHA512(PRK, T(i-1) || "fscrypt\\0" || purpose || context || i)`,
   where `T(0)` is empty and `i` is a one-byte counter starting at 1. The
   decompiler's 64-bit constant `0x74707972637366` is little-endian bytes
   `66 73 63 72 79 70 74 00` (`"fscrypt\\0"`); the ninth byte is the one-byte
   `purpose`. The final block is truncated to the requested output length.

This is the factory's HMAC-SHA512 HKDF-Extract/Expand construction with a
64-byte all-zero salt, not merely an Expand-shaped custom KDF. The selector /
purpose and caller context still have to be interpreted per callsite; the
stored report above gives the Image-anchored identifier, inode-hash and v1
DIRECT_KEY call arguments. No source change, build, test, device operation or
flash occurred.

Follow-up cross-correlation with the preceding `FUN_0xffffff8008472444` and
`FUN_0xffffff8008472568` pseudocode identifies the master state's transform:
`0x8472444` allocates `hmac(sha512)`, checks a 64-byte digest size, calls
`0x8472568` to compute the extract PRK, and stores the keyed transform in the
master state. `0x8472568` sets the HMAC key to the memory-verified 64-byte
all-zero salt and computes HMAC-SHA512 over the raw secret. Therefore
`PRK=HMAC-SHA512(0^512, IKM)` and `0x8472648` expands with
`T(i)=HMAC-SHA512(PRK, T(i-1) || "fscrypt\\0" || purpose || context || i)`,
counter `i` starting at 1. This is the factory HKDF-Extract/Expand chain; it
supersedes the incorrect “no separate Extract” statement in the preceding
historical cross-correlation paragraph. The exact byte encoding and salt are
recorded in the correction section above and
`fscrypt-hkdf-extract-salt-bytes-20261204.txt`. The output role per selector
is still caller-dependent and must not be assigned a policy name solely from
selector number. No source change/build/test/device/flash.

### Factory master-key cache-bank allocation and teardown — 2026-12-05

The saved master-key ioctl pseudocode adds allocation-side proof for the cache
layout. The master-key object is allocated as `0x310` bytes. Its three
observed prepared-key banks begin at object offsets `+0x118`, `+0x1b8`, and
`+0x258`; each bank has ten 16-byte entries (the destructor enumerates each
base plus `0x00, 0x10, ... 0x90`). Each entry is selected by the mode-derived
index in `FUN_0x8475508`, and contains the two prepared-object pointer slots
selected by `ci+0x11`. The exact semantic names of the banks remain
unresolved; callers observed so far use bank `+0x118` for v1 DIRECT_KEY with
purpose 3/flags 0, `+0x1b8` for a separate flag branch with purpose 4/flags 1,
and `+0x258` for another branch with purpose 6/flags 1.

`FUN_0xffffff8008474614` is the master-key object destructor. It first calls
the derivation-state cleanup helper, securely zeros the initial `0x90`-byte
secret region, invokes `FUN_0x8474b34` on all thirty slots in the three banks,
puts the key reference at object `+0xf0`, and frees the master-key object.
The creation path at `FUN_0xffffff80084733e8` allocates the same `0x310` bytes,
initializes the secret semaphore at `+0x90`, reference state at `+0xf8`, list
head at `+0x100`, and list lock at `+0x110`, and populates descriptor/key
metadata around `+0xd0`. This confirms that prepared-key slots are owned by
the master-key object and torn down as a group; an inode-local/direct-key
cache alone cannot reproduce that lifetime.

On the per-inode side, `FUN_0x8475390` branches to the cached-key release path
when its cache-entry field is populated, removes its master-key inode-list
node under the lock at master `+0x110`, drops the associated key reference,
and frees the `0x90`-byte inode state. `FUN_0x84759bc` performs the global
cache-entry put under the cache mutex and, when the reference helper reports
the last holder, unlinks the hash-list node and destroys both prepared-key
variants before freeing the entry. `FUN_0x8475fcc` finds/inserts under that
mutex and acquires a reference on a matching entry. Underlying refcount helper
names and the exact argument dataflow at one decompiler-ambiguous callsite
remain unproven; the observed high-level ownership boundaries above are
consistent across the callers and destructors. No active source change,
build, test, device operation, or flash.
