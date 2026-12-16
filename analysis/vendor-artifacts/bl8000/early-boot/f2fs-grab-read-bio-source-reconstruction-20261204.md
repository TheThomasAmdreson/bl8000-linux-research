# Factory F2FS read-bio setup reconstruction — 2026-12-04

## Authority and exact Image ranges

Authority is `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

| Item | Image range/callsite | Listing SHA-256 |
|---|---:|---|
| `f2fs_grab_read_bio` | `0x5246ec..0x52488c` | `c617f58fb00d8ed3e69a6532ffd3733cc8afe7047d4fa6f39e4df2afd06ad6bc` |
| `f2fs_submit_page_read` caller | `0x51d120..0x51d228`, call at `0x51d15c` | `f641cc00696f8ef896b891774839adde74d0c38e742fe832bff10ec39ff09570` |
| `f2fs_mpage_readpages` caller | `0x51f344..0x51f948`, call at `0x51f8b8` | `6eef7429fa1a95dd2a8f709bec37231bbad6dd2ba81465fcb75674240b1808da` |

The exact KALLSYMS entry is VA `0xffffff80085a46ec` (Image offset `0x5246ec`);
next symbol is `f2fs_write_failed` at VA `0xffffff80085a488c`.

## Recovered ABI

Factory function arguments (`AAPCS64`):

```c
f2fs_grab_read_bio(
    struct inode *inode,       // x0
    block_t blkaddr,            // w1: physical F2FS block address
    unsigned nr_pages,          // w2
    unsigned op_flag,           // w3
    pgoff_t first_idx,           // x4: logical file page index for crypto DUN
    bool for_write);             // w5 bit 0: select no-I/O allocation mode
```

This is an Image-recovered signature, not the signature currently present in
the older primary reconstruction tree.

## Factory behavior (bounded pseudocode)

```c
bio = f2fs_bio_alloc(sbi, min(nr_pages, BIO_MAX_PAGES), for_write);
if (!bio)
        return ERR_PTR(-ENOMEM);

fscrypt_set_bio_crypt_ctx(bio, inode, first_idx, GFP_NOFS);
f2fs_target_device(sbi, blkaddr, bio);
bio->bi_end_io = f2fs_read_end_io;
bio_set_op_attrs(bio, REQ_OP_READ, op_flag);

steps = 0;
if (fscrypt_inode_uses_fs_layer_crypto(inode))
        steps |= STEP_DECRYPT;
if (f2fs_need_verity(inode, first_idx))
        steps |= STEP_VERITY;
if (steps) {
        ctx = mempool_alloc(bio_post_read_ctx_pool, GFP_NOFS);
        ctx->bio = bio;
        ctx->sbi = sbi;
        ctx->enabled_steps = steps;
        bio->bi_private = ctx;
}
return bio;
```

Image evidence for these operations:

* It clamps `nr_pages` to `0x100` before bio allocation. `w5 & 1` selects
  allocation mask `0x00600000`; the false branch uses `0x006000c0`. The
  candidate `f2fs_bio_alloc(..., noio)` maps the true branch to `GFP_NOIO`
  and the ordinary branch to `GFP_KERNEL`.
* The allocation failure returns `ERR_PTR(-ENOMEM)`.
* The direct call at `0x524760` passes `x0=bio`, `x1=inode`, `x2=first_idx`,
  `w3=0x00600040` (`GFP_NOFS`) to `fscrypt_set_bio_crypt_ctx`.
* It tests `fscrypt_inode_uses_fs_layer_crypto(inode)` at `0x5247fc`; this is
  separate from inline crypto. It adds the filesystem decrypt post-read step
  only when that helper reports software-layer encryption. A further
  `first_idx < DIV_ROUND_UP(i_size, PAGE_SIZE)` gate adds the fs-verity
  post-read step. A pooled context is attached only if at least one step is
  enabled. Candidate `data.c` expresses these decisions through
  `fscrypt_inode_uses_fs_layer_crypto()` and `f2fs_need_verity()`.

## Caller argument evidence

At `f2fs_submit_page_read` callsite `0x51d15c`, the Image passes:

* `x0=inode`, `w1=blkaddr`, `w2=1`, `w3=0` (read op flags);
* `x4=page->index` loaded from `[page + 0x20]`;
* `w5=caller_arg3 & 1` (for-write allocation mode).

This proves factory `f2fs_submit_page_read` has a fourth boolean argument
which the primary tree's three-argument version lacks. Factory
`f2fs_mpage_readpages` callsite `0x51f8b8` passes `x4=page->index` and
`w5=0`, with `w1=physical block`, `w2=nr_pages`, and `w3=op_flag`.

## Primary-tree adaptation boundary

The older primary `fs/f2fs/data.c` has:

* `f2fs_grab_read_bio(inode, blkaddr, nr_pages, op_flag)` — no logical index
  and no allocation-mode parameter;
* `f2fs_submit_page_read(inode, page, blkaddr)` — no `for_write` argument;
* `f2fs_mpage_readpages` calls the four-argument read-bio helper without an
  index; and no `f2fs_merge_page_bio` symbol/function (factory Image has that
  function and its independent crypto-context callsite).

Minimal reconstruction must thread `page->index` and the recovered
`for_write` boolean through the primary read helper/callers, attach fscrypt
context before lower block submission, preserve the distinct software
post-read decrypt and verity steps, and restore the factory bio merge
compatibility checks where the older base merges read/write bios. Exact
baseline callsites are at `fs/f2fs/data.c:586`, `:764`, and `:2427`; do not
paste the candidate's whole refactored F2FS file.

No source was changed in this checkpoint. No build, test, device access, or
flash was performed.
