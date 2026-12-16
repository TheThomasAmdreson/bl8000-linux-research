# BL8000 factory UFS inline-crypto Image/source checkpoint — 2026-12-04

## Authority and scope

This report follows UFS initialization, inline crypto, and raw UPIU command
paths in the factory BL8000 Image. The authority is the
factory Image, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The active candidate is `sources/linux-4.19.191-stock-reconstruction`; the
initial Dec 4 inventory below was written before UFS core and crypto sources
were restored into that tree, and is superseded by the dated corrections near
the end of this report. `sources/bl8000-linux-4.19` is donor comparison code,
not BL8000 source authority. This is static analysis only: no kernel build,
test, device operation, or flash.

The BL8000 candidate `drivers/scsi/ufs/ufshcd-crypto.c` SHA-256 is
`7ccffa0006afa480af8f622fd13429060051876a418bf2f76be5ac4666fbeaf0`.
Factory bounded listings:

| Function | VA / Image offset | Range | Listing SHA-256 |
|---|---|---:|---|
| `ufshcd_crypto_enable_spec` | `0xffffff8008c3d7e8` / `0xbbd7e8` | `0x30` | `90b55158a2e05539a8a6e744c154e379caf8a6b9e8546c41eded94d780d74fd0` |
| `ufshcd_hba_init_crypto_spec` | `0xffffff8008c3d840` / `0xbbd840` | `0x1e8` | `24a4d939eb3aaddbad42e5afd6a85c2450db22fcd194d65a250c5cccb39bf573` |
| `ufshcd_hba_init_crypto` | `0xffffff8008c3dc70` / `0xbbdc70` | `0x78` | `f9798dbf6cee7d9aadbcd8c7a41ce9124c3f12f223f6116c740a9e3d981277a5` |
| `ufshcd_crypto_setup_rq_keyslot_manager` | `0xffffff8008c3dce8` / `0xbbdce8` | `0x88` | `6c65878a94fd2cf3aa97323ebcdc97f15798dbb8a88bdb7d5a08dc068b8c4661` |
| `ufshcd_init` | `0xffffff8008c2b328` / `0xbab328` | `0x14f4` | `98eba8b066be29d1367486ee5671a1d58eeade99e5bd9dbefb071827f002a40c` |
| `ufshcd_crypto_keyslot_program` + `ufshcd_crypto_keyslot_evict` | `0xffffff8008c3e1bc` / `0xbbe1bc` | `0x328` combined | `c3040fade81baae0d7ae568ebdd8041ea99bd62f6ff37dc60e2f6ee3496f4517` |
| `ufshcd_program_key` | `0xffffff8008c3e0b0` / `0xbbe0b0` | `0x10c` | `d8212393da592d6d80d18841416b0e7dcadfd958878f0240f91366fe07b2c8dc` |
| `ufs_mtk_hce_enable_notify` | `0xffffff8008c52e30` / `0xbd2e30` | `0x14c` | `4d0766dd87242e6b4b3d17f815baa7d7f3749b2c992db444f6cf49df049edae1` |

## Reconstructed crypto behavior

### `ufshcd_init()` call ordering

At `0xbac414`, the factory `ufshcd_init()` calls
`ufshcd_hba_init_crypto(hba)`. A nonzero return follows its error path; on
success, it calls `ufshcd_hba_enable(hba)` at `0xbac438`. Thus factory crypto
capability setup is part of HBA bring-up and precedes controller enable. The
candidate `ufshcd.c` has the same ordered sequence after SCSI host registration
and device reset, matching this bounded Image callsite.

### `ufshcd_hba_init_crypto()` dispatch

The wrapper checks the HBA crypto-variant operations and uses its
`hba_init_crypto` callback when present. The CFI guard checks the callback
target before the indirect call. When the vops or callback is absent, it calls
`ufshcd_hba_init_crypto_spec(hba, ksm_ops)`. The candidate wrapper matches this
dispatch. `ufshcd_crypto_setup_rq_keyslot_manager()` has the analogous
variant-callback / generic-spec fallback; its exact bounded listing is saved
above.

### `ufshcd_hba_init_crypto_spec()` state and failure behavior

The HBA argument is in `x0`; keyslot low-level ops are in `x1`. The Image
clears the crypto capability bit in `hba->caps` at `+0xb28`. It returns success
with crypto marked unavailable if the UFS crypto-capability bit is absent or
the broken-crypto quirk is set. Otherwise it reads the crypto capability
register at MMIO base `+0x100`, saves the decoded register at HBA `+0x1458`,
derives/stores the crypto configuration-array offset at `+0x1468`, and
allocates a capability array pointer at `+0x1460`. It reads each capability
entry from the hardware array, retains supported AES-XTS 256-bit/data-unit
modes for block crypto, and clears hardware key slots.

It then calls `keyslot_manager_create()` with the HBA device, slot count,
keyslot ops, standard-key feature, supported-mode bitmap, and HBA private data.
The resulting manager is saved at `hba+0x1478`. Allocation failure returns
`-ENOMEM`; failed setup clears the capability state and frees the capability
array. Success sets the keyslot manager's max DUN length to eight bytes.
Candidate `ufshcd-crypto.c` implements the same sequence and data fields.

The Image CFG resolves the count and mode-mask details. Capability register
byte 0 is `num_crypto_cap`, byte 1 is `config_count`, and byte 3 is
`config_array_ptr`. The MMIO capability-array base is
`mmio_base + 0x104`; entries are read at four-byte stride and copied into the
HBA array. Each entry is `{algorithm_id, sdus_mask, key_size, reserved}`.
Only AES-XTS (`algorithm_id=0`) with key-size enum 3 (256-bit per UFSHCI) adds
its `sdus_mask << 9` into the AES-256-XTS block-crypto mode slot; other tuples
are ignored. The Image clears slots 0 through `config_count` inclusive, and
the keyslot manager is created with `config_count + 1` slots. This matches
candidate `ufshcd_num_keyslots()` and the mode-bitmap construction.

### `ufshcd_crypto_enable_spec()`

If HBA `crypto_capabilities` at `+0x1458` is zero, this helper returns without
enabling inline crypto. Otherwise it sets bit `0x80` in `hba->caps` at `+0xb28`
and calls `keyslot_manager_reprogram_all_keys()` on the manager at `+0x1478`.
This matches the candidate source.

### Keyslot programming/eviction callbacks

The bounded listing contains adjacent `ufshcd_crypto_keyslot_program()` and
`ufshcd_crypto_keyslot_evict()` bodies. Programming obtains HBA from the
keyslot-manager private pointer, reads the key's crypto mode/data-unit size,
checks crypto-enabled state, keyslot validity and capability index, then
checks the requested data-unit mask against the selected capability entry.
It builds a temporary crypto configuration, encodes the raw key against that
capability and calls the key-program path; the temporary configuration is
explicitly zeroed before return. Rejected combinations return `-EINVAL`.
Eviction validates crypto state and slot, clears the slot configuration and
returns success. The candidate source has this same sequence. Key encoding is
now detailed below; request-to-keyslot plumbing has its own callsite evidence
later in this report.

### Key encoding and capability-gated reachable format

Factory `ufshcd_crypto_keyslot_program` (Image `0xbbe1bc..0xbbe44c`, combined
listing SHA-256
`c3040fade81baae0d7ae568ebdd8041ea99bd62f6ff37dc60e2f6ee3496f4517`)
checks crypto-enabled state, keyslot bounds, capability-index validity, and
that the requested data-unit-size bit is advertised by that capability. It
zero-initializes the 128-byte crypto config, stores data-unit mask, capability
index and enable bit `0x80`, then encodes `key->raw` before programming. The
temporary config is explicitly zeroed after the program call; an encoding
error returns before programming.

The capability lookup restricts this block-crypto interface to AES-256-XTS
and an advertised data-unit size. For this reachable capability, UFS key-size
enum 3 maps to 32 bytes per XTS subkey, so the raw key is 64 bytes total. The
Image copies the first 32 bytes from `key->raw` (key object offset `+0x19`)
into crypto-key bytes `0..31`, then the next 32 bytes into bytes `32..63`.
Candidate `ufshcd_crypto_cfg_entry_write_key()` performs the same two
half-key copies. Other encoding branches present in that helper are not
reachable through this factory `ufshcd_crypto_cap_find()` path. This closes
the hardware key encoding for the supported UFS block-crypto mode; it does
not establish runtime `/data` use or resume behavior.

The hardware programming helper `ufshcd_program_key(hba, cfg, slot)` is now
bounded as well. It computes slot base as `crypto_cfg_register + slot * 0x80`,
holds the HBA, and first checks `hba->vops->program_key` (CFI guarded). If
present, it delegates to that callback. Otherwise it clears config dword 16,
issues a store barrier, writes dwords 0–15 sequentially with barriers, writes
dword 17, then writes dword 16 last and releases the HBA. The candidate source
has the same callback and fallback ordering. Thus the hardware register-write
sequence and AES-256-XTS key encoding are closed. Resume callback parity and
non-SCSI descriptor callsites remain open.

For the factory MTK vops object passed by `ufs_mtk_probe`, the vops base is
Image offset `0x1e121f8`; the slot checked by the factory helper
(`vops + 0xb0`) is zero in the saved Image object. Therefore the factory
program path selects the generic MMIO fallback, not a MediaTek `program_key`
override. The candidate MTK initializer also leaves `.program_key` unset.
This conclusion is about the exact registered object and exact checked slot;
the full source-versus-Image structure-field layout still needs a complete
member-offset pass.

## MTK HCE secure-monitor crypto enable

The exact factory `ufs_mtk_hce_enable_notify(hba, status)` callback checks
`status == PRE_CHANGE` (`PRE_CHANGE=0`). If host UniPro low-power mode is
already set, it sets HBA enable delay to zero. Otherwise it sets the delay to
600 microseconds, asserts HCI/crypto/UniPro resets, waits 100–110 microseconds,
and deasserts UniPro, crypto, then HCI reset. If the UFS crypto capability
register is nonzero, it calls SMC function ID `0xc2000276` with command `4`
(`BIT(2)`, UFS crypto control) and enable value `1`; a nonzero SMC status is
logged but does not fail this callback. Candidate
`ufs_mtk_hce_enable_notify()` / `ufs_mtk_crypto_enable()` has the same reset,
delay, crypto gate and SMC argument sequence. This is distinct from the generic
`ufshcd_crypto_enable_spec()` capability flag/key reprogram operation above.

### Crypto suspend/resume and HBA restart path

Factory `ufshcd_crypto_suspend(hba,pm_op)` at Image
`0xbbdfa8..0xbbe028` and `ufshcd_crypto_resume(hba,pm_op)` at
`0xbbe028..0xbbe0a8` are variant dispatch wrappers. ABI is `x0=hba`,
`w1=pm_op`. Both read `hba->crypto_vops` at `hba+0xe8`; suspend loads its
callback at vops `+0x28`, resume at `+0x30`. A null variant pointer or null
callback returns 0. A non-null callback is CFI-checked and called indirectly.
The exact wrapper listing SHA-256 is
`f00b017ef9d7fdcad5dbf5e2fcceeaf52f593a20df1133ce3f027ca5248d9773` in
`ufshcd-crypto-suspend-resume-stock-disassembly-20261204.s`. The host PM call
sites are suspend `0xba9b34`, resume `0xba9fd4`, and another resume path
`0xbaa764`; each passes the HBA and current `pm_op`. Their bounded listings
and hashes are saved adjacent to the wrapper.

The HBA start path is also crypto-sensitive. At `0xba7ee0` it tests the saved
crypto capability register (`hba+0x1458`); if nonzero it calls
`ufshcd_crypto_enable(hba)` at `0xba7eec`, sets controller-enable value to 3
(controller plus crypto general enable), then writes `REG_CONTROLLER_ENABLE`
at MMIO `+0x34`. The candidate generic `ufshcd_crypto_enable()` dispatches to
a variant `enable` callback if supplied, otherwise
`ufshcd_crypto_enable_spec()` sets the HBA crypto capability flag and calls
`keyslot_manager_reprogram_all_keys()` so controller keys are restored after
reset. This differs from MTK HCE's secure-monitor enable operation.

Factory `ufshcd_crypto_set_vops` at `0xbbe0a8` is an 8-byte setter:
`str x1,[x0,#0xe8]; ret`; its saved listing
`ufshcd-crypto-set-vops-stock-disassembly-20261204.s` has SHA-256
`0afd20ad6d371dd642f1cbf8a7a174671a24423c88d6b8a22142ee7f237e1336`.
Whole-Image direct AArch64 BL-target scan found no callsites, and a scan for
ADRP to the setter's page followed within four instructions by `ADD #0xa8`
also found no hits. The sole literal occurrence of the setter address is its KALLSYMS
address-table entry. A REA/Ghidra xrefs request for this setter address later
timed out at the client 450-second limit; it produced no new reference evidence
and is not counted as a negative result. A repository-wide search of the
candidate UFS driver finds only the setter declaration, definition and
disabled-config inline stub; there is no source callsite or `crypto_vops`
assignment. This still does not prove the live field is null:
we must establish the HBA object's initial contents and exclude non-BL address
materializations of the setter. The whole-Image scan scope, method, exact hit
offsets and limitations are in
`ufshcd-crypto-set-vops-reference-scan-20261204.txt`.

Factory `ufshcd_alloc_host` passes `0x14a8` private bytes to `scsi_host_alloc`;
the HBA private region begins at `shost+0x958`. The saved
`scsi-host-alloc-stock-disassembly-20261204.s` (SHA-256
`df70bb816b10719f9e447876248b53d003da5a5d89d941222a4047cdb9768c2d`) shows
that both allocator branches include `__GFP_ZERO`: the ordinary branch flags
are `0x006080c0` (`GFP_KERNEL|__GFP_ZERO`), while the unchecked-ISA-DMA branch
flags are `0x006080c1` (`GFP_KERNEL|__GFP_ZERO|__GFP_DMA`). At `0xb8ed84`,
`orr w8,w8,#0x8000` adds `__GFP_ZERO` to the ordinary flags before the
conditional select at `0xb8ed90`. The template's `unchecked_isa_dma` bit is
clear, selecting the ordinary branch for this HBA. Thus candidate
`scsi_host_alloc()`'s `kzalloc()` is consistent with the factory allocation
semantics for zeroing; the earlier apparent allocator discrepancy was caused
by overlooking the `orr` instruction. Global init-on-alloc settings are not
needed for this per-allocation guarantee.
The bounded Image `ufshcd_alloc_host`, `ufshcd_pltfrm_init`, and `ufshcd_init`
spans show field assignments but no full HBA memset or direct store to
`hba+0xe8`; platform init writes variant ops at `hba+0xd8`. The MTK probe
delegates through that platform init and the candidate has no separate crypto
vops assignment. Combined with the absent direct setter callsites, this means
the factory-allocated HBA field `+0xe8` starts zero. The `0x2900` allocation
exceeds the Image's `0x2000` slab threshold and takes `kmalloc_order` to
`alloc_pages`, but the `__GFP_ZERO` flag is preserved. In 4.19
`prep_new_page()` calls `want_init_on_alloc(gfp_flags)`, which returns true
when `flags & __GFP_ZERO`; it clears the allocated order before returning it.
The bounded UFS alloc/init path and bounded store scan contain no subsequent
write to `hba+0xe8`, and the factory setter has no direct BL callers. Therefore
the available evidence supports a null `crypto_vops` at generic UFS init
dispatch. A whole-Image audit of non-BL assignments remains open.

Evidence anchors for the allocation and field-initialization path:

- `scsi_host_alloc` Image listing:
  `scsi-host-alloc-stock-disassembly-20261204.s`, SHA-256
  `df70bb816b10719f9e447876248b53d003da5a5d89d941222a4047cdb9768c2d`.
  Entry `0xb8ed50`; template `unchecked_isa_dma` bit test at `0xb8ed64..0xb8ed8c`;
  `orr #0x8000` adds `__GFP_ZERO` at `0xb8ed84`; selected flags are at
  `0xb8ed90`; allocation size is `0x958 + privsize`.
- Factory `ufshcd_alloc_host` at `0xbab280..0xbab328` calls `scsi_host_alloc`
  with `privsize=0x14a8`; it then writes HBA host/dev pointers and a small set
  of fields, not a whole-object zero.
- Factory template `ufshcd_driver_template` is Image offset `0x1e0fe48`;
  halfword at `+0x100` is `0x0001`, so tested bit 3 is clear. Bytes are part of
  the exact Image hash recorded above.
- `ufshcd_pltfrm_init` listing
  `ufshcd-pltfrm-init-stock-disassembly-20261204.s`, SHA-256
  `456669d427a0bd027e4feb511fc124cc2bba5c7d2962eec506ab030b1a614549`, covers
  `0xbd0708..0xbd0c08`. At `0xbd07b8` it stores the
  platform variant-ops pointer at HBA `+0xd8`; the span has no store at `+0xe8`.
  Existing function identity, candidate comparison and image scope are in
  `ufs-mtk-probe-image-source-closure-20261204.md`.
- The complete `ufshcd_init` listing is
  `ufshcd-init-stock-disassembly-20261204.s`, SHA-256
  `98eba8b066be29d1367486ee5671a1d58eeade99e5bd9dbefb071827f002a40c`; no
  `hba+0xe8` store appears in that bounded function.
- Captured stock config SHA-256
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d` has
  `CONFIG_INIT_ON_ALLOC_DEFAULT_ON` unset; captured stock cmdline SHA-256
  `f23691d3982d449d01184ec8ae046d1547b3691ab89a84061c20d6d21bc63701` has no
  `init_on_alloc=1`. These facts confirm global auto-init is off but do not
  disable the explicit `__GFP_ZERO` passed by `scsi_host_alloc`.

`ufshcd_alloc_host` is now saved separately as
`ufshcd-alloc-host-stock-disassembly-20261204.s`, SHA-256
`16b8f8d53550e0570a8120f72d111753e956cfbb28de0382891cf6c67640dd58`.
ABI is `x0=device`, `x1=struct ufs_hba **out`; it passes the driver template
at Image `0x1e0fe48` and private size `0x14a8` to `scsi_host_alloc` at
`0xbab2a4`. On success HBA begins at returned `Scsi_Host * +0x958`
(`0xbab2c8`). This complete bounded body writes the HBA device/host links at
HBA `+0x40/+0x38`, one flag at `+0x100`, and list links at `+0x9b0/+0x9b8`;
it contains neither a whole-HBA clear nor a write to `+0xe8`.

Allocator-path closure (2026-12-04):

- `scsi_host_alloc` requests `sizeof(struct Scsi_Host) + privsize`; factory
  evidence gives `0x958 + 0x14a8 = 0x2900` for this HBA. The Image
  `__kmalloc` at `0x36e900` branches for sizes above `0x2000` to
  `kmalloc_order` (`BL 0x34352c`), rather than a zeroing slab cache. Saved
  bounded listing: `kmalloc-stock-disassembly-20261204.s`, SHA-256
  `9184d868160abb27f943a18bfd9150cb6664c0c35d00431437ab1a78ee50b6c4`.
- The corresponding 4.19 source `mm/slub.c::__kmalloc` delegates large
  requests to `kmalloc_large`; `include/linux/slab.h` routes that to
  `kmalloc_order`, and `mm/slab_common.c::kmalloc_order` calls
  `alloc_pages(flags | __GFP_COMP, order)`. This path preserves the caller's
  `__GFP_ZERO`. `mm/page_alloc.c::prep_new_page` invokes
  `kernel_init_free_pages` when `want_init_on_alloc(gfp_flags)` is true, and
  `include/linux/mm.h::want_init_on_alloc` returns true for `flags & __GFP_ZERO`
  even with the default static key disabled.
- Captured stock config has global init-on-alloc/init-on-free and page poisoning
  defaults disabled, but the explicit allocation flag makes this HBA zeroed.
  The HBA `crypto_vops` field therefore starts null by allocator semantics;
  the bounded init path does not subsequently assign it. Whole-Image indirect
  assignment analysis remains a separate completeness check.

## Config and source-closure consequence

Captured factory config selects `CONFIG_BLK_INLINE_ENCRYPTION=y` and
`CONFIG_SCSI_UFS_CRYPTO=y`. The primary reconstruction currently contains the
UFS crypto source/header, BLK inline-crypto implementation and Kconfig/Kbuild
entries; the resolved stock config audit also has both symbols enabled. Those
facts close the earlier source-presence/config-symbol gap, but do not by
themselves establish that every block-crypto API and every UFS HBA member/call
matches the Image. The current report's function-level evidence and remaining
field/init-order gaps still govern that assessment.

## Remaining work

### Additional request-path findings (2026-12-04)

Factory `ufshcd_comp_scsi_upiu` is at VA `0xffffff8008c24330` / Image offset
`0xba4330`, bounded through the next symbol at `0xba4574`; listing SHA-256
`bc11199d84d6d9d0ba1bd92884e299a7b269fcb31e1c065c9bc39499ca63b12b`. The
Image contains the request-descriptor header helper inline in this function.
For a non-null SCSI command it sets LRB command type from UFSHCI version, then
builds UTRD dwords. If `lrbp->crypto_enable` (`lrbp+0x78`) is set, dword 0
gets crypto-enable bit `0x00800000` and keyslot (`lrbp+0x79`), dword 1 gets
low 32 bits of DUN (`lrbp+0x80`), and dword 3 gets high 32 bits (`lrbp+0x84`).
When crypto is off, dwords 1 and 3 are zero. Dword 2 is initialized to OCS
invalid (`15`), while PRDT length is reset before SG mapping. This confirms
the candidate `ufshcd_prepare_req_desc_hdr()` stores at its SCSI callsite,
including the dword layout and no-crypto clearing; those stores are now
Image-verified, rather than inferred only from candidate code.

Factory `ufshcd_map_sg` is at VA `0xffffff8008c24278` / Image offset
`0xba4278`, ending at the next symbol `ufshcd_comp_scsi_upiu` at
`0xba4330`; the saved listing SHA-256 is
`b6f8405d1676b4b33b1382cf00d44fcf550a1f494ab2e18a2edf222a18abde46`.
It calls `scsi_dma_map(cmd)` using `lrbp->cmd` (`lrbp+0x40`), propagates
negative errors, and sets UTRD `prd_table_length` to zero for no segments.
For nonempty SG, HBA quirk bit 7 at `hba+0x104` selects byte-granular length
(`segments * hba->sg_entry_size`, field at `hba+0xf0`); otherwise it stores
the segment count. Each PRD gets `dma_len-1`, low/high DMA address words, and
zero reserved word, advancing by `sg_entry_size`. It then invokes
`ufshcd_map_sg_crypto(hba,lrbp)`. This exactly matches the BL8000 candidate
`ufshcd_map_sg()` structure and its crypto-dispatch tail. Given the null MTK
callback previously established, no additional SG crypto mutation occurs on
this factory path.

Candidate `ufshcd_prepare_req_desc_hdr()` writes the request descriptor crypto
enable bit and keyslot in header dword 0; low/high halves of DUN go to dwords
1 and 3, and those reserved words are cleared when crypto is disabled. The
candidate fields match `UTP_REQ_DESC_CRYPTO_ENABLE_CMD=0x00800000` and the
UFSHCI descriptor declarations in `ufshci.h`. The helper itself does not occur
as a standalone exported symbol in factory KALLSYMS, so these exact stores
remain candidate-source reconstruction until the factory inlined callsite(s)
were bounded and verified against Image. The SCSI UPIU inline callsite below
provides that verification for this SCSI request path; other descriptor
builders (query/task-management paths) are not included in that claim.

Factory `ufshcd_crypto_setup_rq_keyslot_manager_spec` is at VA
`0xffffff8008c3da28` / Image offset `0xbbda28` (size `0x18`). It returns if
the request queue is null or HBA crypto capabilities at `hba+0x1458` are zero;
otherwise it stores `hba->ksm` (`hba+0x1478`) into `q->ksm` (`q+0x308`).
The variant wrapper at `0xbbdce8` falls back to this generic function when
there is no crypto-vops callback. Candidate code matches.

Factory `ufshcd_prepare_lrbp_crypto_spec` is at VA
`0xffffff8008c3da58` / Image offset `0xbbda58` (size `0x110`). It asks
`bio_crypt_should_process(request)`. A plain request clears
`lrbp->crypto_enable` at `lrbp+0x78` and succeeds. For an encrypted request it
fetches `request->bio->bi_crypt_context`, checks the HBA crypto-enabled bit at
`hba+0xb28` and validates the context keyslot. It then sets the enable byte at
`lrbp+0x78`, keyslot byte at `+0x79`, and DUN at `+0x80`. If the context flag
`hie_ext4` is set, DUN is `blk_rq_pos(request) >> 3`; otherwise it uses
`bc_dun[0]`. Invalid HBA crypto state/keyslot returns `-EINVAL`; a separate
nonzero UFS transfer-length branch releases request crypto context and returns
`-EIO`. Candidate source matches the recovered CFG. Factory wrapper
`ufshcd_prepare_lrbp_crypto` at `0xbbddec` uses this spec path because its MTK
callback slot is null.

The bounded factory wrappers at offsets `0xbbde64` (`map_sg_crypto`) and
`0xbbdec8` (`complete_lrbp_crypto`) call variant callbacks only when present;
otherwise both return success without work. The inspected MTK vops callback
slots are null, so these generic no-op fallbacks are selected. The primary
reconstruction tree has no UFS crypto source or blk-crypto API files. The
candidate file is a useful comparison source; SG PRDT mapping and SCSI UTRD
crypto fields are now directly compared against Image. `crypto_vops` starts
zero from the allocator's explicit `__GFP_ZERO`; whole-Image indirect writes,
block crypto key setup/fallback plumbing, and other descriptor builders remain
open.

### Stock block-crypto subsystem presence and capability lookup

Decoded factory KALLSYMS contains the full block-crypto/keyslot family,
including `blk_crypto_init_key`, `blk_crypto_submit_bio`, fallback submit and
decrypt/encrypt callbacks, `bio_crypt_*`, `fscrypt_set_bio_crypt_ctx*`, and
`keyslot_manager_*`. The focused inventory is saved as
`ufs-blk-crypto-stock-symbol-inventory-20261204.txt` (188 lines, SHA-256
`f3a0321fe3c305cc92de634c6972d7b2ae268937f0a9478c91f190df8b192bf8`). This
proves these implementations are linked into the factory Image; it does not
by itself prove which encryption modes Android invokes at runtime. The
candidate contains `block/blk-crypto.c`, `blk-crypto-fallback.c`,
`bio-crypt-ctx.c`, `keyslot-manager.c`, and the corresponding headers. The
primary reconstruction tree has none of these files, so this is a concrete
source-closure gap for an Android-compatible kernel.

The factory `ufshcd_crypto_cap_find` at `0xffffff8008c3d718` / offset
`0xbbd718` accepts only blk mode `1` (AES-256-XTS); requires nonzero HBA
crypto-capability register and a populated array; validates a power-of-two
data-unit size from 512 through 65536; and requires a single-bit data-unit
mask. It scans capability entries for supported data-unit bit, AES-XTS
algorithm, and 256-bit key-size tuple; it returns the matching index or
`-EINVAL`. The adjacent
`ufshcd_blk_crypto_mode_num_for_alg_dusize` at `0xffffff8008c3d828` / offset
`0xbbd828` returns AES-256-XTS mode only for algorithm 0/key-size 3, else
`BLK_ENCRYPTION_MODE_INVALID`. Candidate has the corresponding helpers. The
bounded init and keyslot-program listings now verify capability field
decoding, slot count, mode-mask construction, and reachable raw-key layout.

1. Finish the whole-Image non-BL `crypto_vops` write census and inspect
   task-management UTMRD allocation. Query LRB crypto clear and SCSI UPIU
   crypto stores are now Image-confirmed.
2. Audit BL8000 `block/blk-crypto*.c` against Image and recover required
   request queue, keyslot manager and fallback plumbing in the primary tree.
3. Continue UFS HPB/TW/SKHPB paths, factory storage/device-mapper configuration,
   and remaining boot-audit gates. This crypto slice does not complete the
   boot audit.
### Device-management UTRD crypto fields (2026-12-04)

Factory `ufshcd_exec_dev_cmd` starts at Image offset `0xba4574` and ends at
`0xba5014` (`ufshcd_query_flag_retry`). Its saved bounded listing is
`ufshcd-exec-dev-cmd-nonscsi-stock-disassembly-20261204.s`, SHA-256
`5ad4982fe04e73688232d8e72c804f03db350845a9d93eef465875451e5adbe0`.
The request UTRD is reached through the LRB pointer at `hba->lrb + tag*0x90`;
the descriptor pointer is loaded from LRB `+0x40`. In the inlined header
builder at `0xba476c..0xba47b8`, factory code reads the crypto-enable state
and, if set, encodes UTRD dword-0 bit `0x00800000` plus keyslot, copies DUN
low/high words to dwords 1 and 3, and otherwise clears dwords 1/3. This is
shared descriptor logic; its presence inside `ufshcd_exec_dev_cmd` alone does
not prove query commands have crypto enabled.

At `0xba471c..0xba4720`, the factory writes a halfword `0x100` at LRB
`+0x60` and explicitly clears the byte at LRB `+0x78` (`crypto_enable`) before
the descriptor builder reads it. The keyslot byte at `+0x79` and DUN words at
`+0x80/+0x84` are consumed only on the enable branch; the disabled branch
zeros UTRD dword 1 and keeps the crypto-enable bit clear. This closes the
stale-crypto concern for device-management requests in this Image path.

The candidate BL8000 `ufshcd_compose_dev_cmd()` explicitly sets
`lrbp->crypto_enable = false` at
`sources/bl8000-linux-4.19/drivers/scsi/ufs/ufshcd.c:2829`; the primary generic
baseline's corresponding function omits that vendor crypto assignment. Thus
the Image evidence supports the BL8000-specific source behavior and indicates
that this line must survive reconstruction. Generic tag allocation may choose
any free tag, so relying only on a prior SCSI command's state would not be a
valid substitute for this clear.

Task-management uses a separate UTMRD/UPIU path. Candidate
`ufshcd_issue_tm_cmd()` initializes UTMRD dword 0 and dword 2, then fills the
task-request UPIU; it does not use the SCSI UTRD crypto header. Factory
`__ufshcd_issue_tm_cmd` is bounded at Image `0xba8958..0xba8e4c` (next
KALLSYMS symbol `ufshcd_parse_dev_ref_clk_freq`). Its raw listing is
`ufshcd-issue-tm-stock-disassembly-20261204.s`, SHA-256
`c6fa17d7686ea1989a45ee48466648a8ea535f7fd6deddee99282d253173e276`.
This function is not source-parity closed: it includes free-slot selection,
task descriptor/UPIU copying and doorbell operations, and its concrete helper
edges are now partly resolved below. Do not equate the generic candidate's
`ufshcd_issue_tm_cmd` with this vendor `__` helper by name alone.

Further field recovery within that helper: input x0 is HBA, x1 points to the
caller-owned 0x50-byte UTMRD, and w2 is the task function. The free-slot loop
uses `hba+0xd0` as the slot bound and bitmaps rooted at `hba+0x148` / `+0x128`
to select and claim a free task slot. It reads the UTMRD base pointer from
`hba+0x18`, uses a `0x50` byte slot stride, and copies the complete 0x50-byte
descriptor from caller memory into the selected slot. Before that copy it
updates the request UPIU header dword at caller UTMRD `+0x10` with the task tag
(`nutrs + free_slot`, byte-reversed then ORed with the prefilled header dword).
It then calls the task-management setup vop if present, marks outstanding bit,
issues `REG_UTP_TASK_REQ_DOOR_BELL` at HBA MMIO `base+0x78`, waits for
completion, and later clears the bit/releases the slot. This confirms a
distinct UTMRD route with no UTRD crypto fields. It does not establish the
caller-side initialization of UTMRD header reserved dwords; that requires the
factory callers which prepare the stack descriptor before passing x1.

Direct BL targets are `0xba83d4` (inside `ufshcd_exec_raw_upiu_cmd`),
`0xbb413c` and `0xbb43a8` (two task functions inside `ufshcd_abort`), and
`0xbb4584` (inside `ufshcd_eh_device_reset_handler`). A raw caller listing is
saved as `ufshcd-raw-upiu-tm-caller-stock-disassembly-20261204.s`, SHA-256
`ed64f53e95baac12171bbc887156e5d524521d3e8cf3cf583747e1d4fc432475`; abort
and device-reset caller listing is
`ufshcd-tm-callers-stock-disassembly-20261204.s`, SHA-256
`87eca3f3799597aba7da18bdb503dcb788088abafbbd97bead44b85662bde671`.
The abort and reset call paths explicitly zero the stack UTMRD span before
filling request fields. The raw-UPIU function also zeros the entire local
0x50-byte UTMRD at entry: five `stp xzr,xzr` instructions at
`0xba81b8..0xba81c8` cover `[x29-0x60, x29-0x10)` (80 bytes). Its branch at
`0xba83a4..0xba83d0` then overwrites header DW0/OCS and the 32-byte request
UPIU from the caller-provided request; response-half and reserved words remain
zero until the controller writes the response. The candidate's
`struct utp_task_req_desc treq = { { 0 }, };` is therefore semantically
consistent for this path; the apparent difference was caused by examining
only the task branch and missing the shared function prologue initialization.

### Task-management helper and wait-state closure

The same bounded Image body resolves these API targets and object anchors:

- `find_next_zero_bit` at Image offset `0x5d977c` searches the free-slot bitmap
  rooted at `hba+0x148`, with `hba+0xd0` as the task-slot bound. The returned
  slot is claimed with an atomic bit operation; the code retries if a concurrent
  claimant wins.
- The no-free-slot path initializes and prepares a wait entry on the waitqueue
  at `hba+0x128` using Image `init_wait_entry` (`0x20c250`) and
  `prepare_to_wait_event` (`0x20c274`), then schedules and calls `finish_wait`
  (`0x20c4fc`) before retrying the free-slot search. This is the tag-availability
  wait path.
- The command-completion path uses a separate waitqueue at `hba+0x110` and
  condition bitmap at `hba+0xb8`; the selected bit is derived from the claimed
  slot. It waits for that bit or the Image timeout path, then calls
  `finish_wait`. The timeout loop calls `schedule_timeout` at Image offset
  `0x11c0f14` with `x0=25`, and reuses the returned remaining time. This is 25
  jiffies; with `CONFIG_HZ=250` in the captured stock config, the budget is
  100 ms. The exact config used to build the Image has not been independently
  proven, so 25 jiffies is the Image fact and 100 ms is conditional on that
  captured HZ.
- `ufshcd_hold(hba, false)` is called after slot reservation and before the
  host-lock critical section. Image `__ufshcd_release` is called on exit. The
  completed/timeout flow clears the claimed slot bit at `hba+0x148`, clears the
  outstanding-task bit at `hba+0x140`, and wakes the free-slot waitqueue.
  The critical section uses `_raw_spin_lock_irqsave` at Image offset
  `0x11c2ba8` and `_raw_spin_unlock_irqrestore` at `0x11c2cec`; the no-free-slot
  wait calls `schedule` at `0x11bd354`.
- The Image copies the caller's 0x50-byte UTMRD to the selected DMA slot with
  stride `0x50`; it writes the `nutrs + slot` task tag into request UPIU dword 0,
  invokes optional `vops->setup_task_mgmt(hba, slot, tm_function)`, sets the
  outstanding bit, executes store barriers, and writes `BIT(slot)` to
  `mmio_base+0x78` (UTP task doorbell).
- Trace sites resolve to `ufshcd_add_tm_upiu_trace` at `0xbae610`; timeout
  cleanup calls `ufshcd_clear_tm_cmd` at `0xbae768`. The Image returns
  `-ETIMEDOUT` after cleanup when the completion condition is not met.

The tag and completion waitqueues are distinct, as are the free-slot,
outstanding-task, and completion-condition bitmaps. This is a vendor low-level
helper contract, not a direct source-level match to the primary generic
`ufshcd_issue_tm_cmd()`. The active BL8000 candidate has a matching
`__ufshcd_issue_tm_cmd()` wrapper layer; the initial source-level gap and its
later closure are reconciled in the comparisons below. The primary generic
tree is only a structural comparator here.

### Factory caller contract

The saved direct-call listings close the three stack-descriptor call patterns:

- `ufshcd_abort` first passes `(hba, stack_UTMRD, 0x80)` at Image
  `0xbb413c` (`UFS_QUERY_TASK`), then on the pending-command path passes
  `(hba, stack_UTMRD, 0x01)` at `0xbb43a8` (`UFS_ABORT_TASK`). Both use the
  descriptor beginning at `sp+0x38`, zero it before populating the request,
  and branch on the helper's `-ETIMEDOUT` result.
- `ufshcd_eh_device_reset_handler` passes `(hba, stack_UTMRD, 0x08)` at
  `0xbb4584` (`UFS_LOGICAL_RESET`); its local descriptor starts at `sp+0x08`
  and is cleared before fields are written.
- `ufshcd_exec_raw_upiu_cmd` derives the task function from the supplied raw
  request header (`w2 = *(u32 *)(request+4) >> 8`) and passes its zeroed local
  descriptor at `x29-0x60` from callsite `0xba83d4`.

These values agree with the task-function enum in the reconstructed UFS
header. The caller evidence establishes descriptor initialization and helper
arguments. The initial source-level gap was resolved against the active
candidate's vendor helper and TM wrapper. Caller result semantics are compared
below for abort, reset, and raw-UPIU paths; this is static parity evidence,
not proof that each branch was exercised in attempt #103.

### Response extraction and caller semantics cross-check

The generic Linux 4.19 source's `ufshcd_task_req_compl(hba, index, resp)`
provides a useful structural comparator, not proof of source parity. Under
`host_lock` it clears `outstanding_tasks[index]`, reads OCS from the UTMRD
header, and only when OCS is `OCS_SUCCESS` reads
`task_rsp_upiu.output_param1` (UTMRD byte offset `0x3c`), converts big-endian
to CPU order, masks with `MASK_TM_SERVICE_RESP` (`0xff`), and stores that byte
through `resp`. Its function return value is OCS; the UPIU service response is
an independent output. If OCS fails, this function leaves `resp` untouched.
The descriptor layout and offsets are defined by `struct utp_task_req_desc`
and `struct utp_upiu_task_rsp` in the active 4.19 UFS headers.

The factory abort caller listing is consistent with this contract: with the
stack UTMRD at `sp+0x38`, the OCS nibble is read at `sp+0x40`
(`UTMRD+0x08`), while the response word is read at `sp+0x74`
(`UTMRD+0x3c`) and its top byte is tested. `ufshcd_abort` treats a successful
`UFS_QUERY_TASK` service response `0x08` as “command pending”; `0x00` means
“not pending” and triggers doorbell-state checks/retry/cleanup. For
`UFS_ABORT_TASK`, successful service response is `0x00`; nonzero response
becomes the returned error. In both calls, a nonzero helper/OCS error takes
precedence and the service response is not used as a substitute. Generic 4.19
source has the same response constants and high-level decisions. This closes
response-field interpretation for abort callers. Device-reset and raw-UPIU
result branches are analyzed below; the remaining helper-wide work is to
compare every low-level field write and callback edge against the active
candidate, rather than assuming identity from the function name.

The saved reset-handler listing gives an additional concrete caller rule:
after the helper returns without `-ETIMEDOUT`, the handler checks the OCS low
nibble at its local UTMRD `+0x08`; if OCS succeeds, it extracts the top byte
of `output_param1` at `+0x3c`, ORs that response with the helper return, and
fails on any nonzero result. Thus LOGICAL_RESET (`0x08` function code) expects
service response `0x00` and a zero helper/OCS result. If OCS is nonzero it
logs the OCS failure and uses the helper error when nonzero, otherwise
normalizes the failure to `0x0f`.

For `ufshcd_exec_raw_upiu_cmd`, the seven-argument Image ABI is x0=hba,
x1=request UPIU, x2=response destination, w3=msgcode, x4=descriptor buffer,
x5=descriptor-length pointer, and w6=descriptor operation. The prologue
preserves x2 in x22, x4 in the stack frame, x5 in x21, and w6 in the stack
frame. This matches the declaration and callsites of the active BL8000 4.19
candidate. The task-management branch (`w3==4`) builds its local zeroed UTMRD
and calls the helper at `0xba83d4`. After return it special-cases
`-ETIMEDOUT`; otherwise, if OCS low nibble is zero, it copies the response
UPIU's 32 bytes from local UTMRD `+0x30` to the caller response destination.
If OCS is nonzero, Image logs it and returns the helper's `w0` unchanged
through common cleanup. Since the completed helper path returns zero, this
means the raw API reports success despite a non-success OCS in this branch.
The active candidate does the same: `__ufshcd_issue_tm_cmd()` returns zero
after a completed request, and `ufshcd_exec_raw_upiu_cmd()` logs bad OCS then
breaks without changing `err`; the API therefore returns zero. This behavior
is confirmed source parity, albeit an error-reporting quirk preserved from
the factory Image. Timeout returns `-ETIMEDOUT`; an unsupported `msgcode`
returns `-EINVAL`. The relevant implementation is
`sources/bl8000-linux-4.19/drivers/scsi/ufs/ufshcd.c` at
`__ufshcd_issue_tm_cmd()` and `ufshcd_exec_raw_upiu_cmd()`.

### Completion vop and cleanup ordering cross-check

The complete helper listing also shows the optional task-management completion
callback. The Image loads the callback through the UFS vops pointer rooted at
`hba+0xd8`, member `+0x68`, and calls it as `(hba, slot, result)` while holding
the host lock after clearing the outstanding-task bit. Normal completion
passes result `0`; timeout passes `-ETIMEDOUT`. It then unlocks, clears the
completion-condition bit, releases the slot in the claimed/free-slot bitmap,
wakes the tag waitqueue, and releases the runtime-PM hold. On normal completion
the Image first copies the full 0x50-byte DMA UTMRD back to caller storage;
the timeout route does not copy a response descriptor.

Before issuing the doorbell, the Image also loads the setup callback from vops
member `+0x60` and invokes it as `(hba, slot, tm_function)` after copying the
caller UTMRD and before setting the outstanding bit. Exact Image KALLSYMS
contains `ufs_mtk_setup_task_mgmt` at `0x00bd3534`; active MTK ops registers
that callback. Its candidate source returns unless the broken-auto-hibern8
quirk is enabled, then calls
`ufs_mtk_handle_broken_auto_hibern8(hba, hba->outstanding_reqs, false)`, in
line with the pre-issue role of the Image hook. This closes the static
setup-hook wiring; #103's runtime quirk gate remains unknown.

This ordering and callback contract match the active candidate's
`__ufshcd_issue_tm_cmd()` around lines 6188–6195: clear outstanding bit and
call `ufshcd_vops_compl_task_mgmt(hba, free_slot, err)` under the host lock,
then clear `tm_condition`, release slot, wake waiters and release HBA. Candidate
copies the descriptor only in the completed/non-timeout branch, as in the
Image. Candidate headers define callback arguments `(hba, int tag, int err)`;
MTK ops registers `ufs_mtk_compl_task_mgmt`, and the exact Image KALLSYMS
contains that function at offset `0x00bd35e0`. Its source checks the broken
auto-hibern8 quirk and, when applicable, runs
`ufs_mtk_handle_broken_auto_hibern8(hba, hba->outstanding_reqs, true)`.
Thus the caller to variant-completion-hook edge is closed across Image and
candidate. This says nothing about the Image's runtime callback pointer for a
particular attempt until the selected variant/quirk state is established.

Timeout expression also aligns at the source/config level: the candidate sets
`TM_CMD_TIMEOUT` to 100 ms and wraps it with `msecs_to_jiffies()`; its resolved
BL8000 config has `CONFIG_HZ=250`, yielding 25 jiffies. The factory Image
passes literal 25 to `schedule_timeout`. The Image's own compile-time HZ is not
proven independently, so exact 100 ms parity remains conditional on that
Image using HZ=250; the active candidate's 100 ms / 25-jiffy value is proven.

### OCS-failure propagation through factory callers

The factory and candidate paths preserve distinct OCS handling by API layer:

- `ufshcd_abort` initializes its response byte to `0x0f`. For QUERY_TASK,
  factory code checks OCS before reading output_param1; when OCS is bad and
  the low-level helper itself returned zero, the sentinel response remains
  `0x0f` and drives the abort failure path. Candidate
  `ufshcd_issue_tm_cmd()` likewise logs bad OCS and leaves `tm_response`
  untouched, so abort sees its same initial `0x0f`.
- After successful QUERY_TASK reports pending (`resp=0x08`), ABORT_TASK OCS
  failure in the Image logs OCS and maps the zero helper result to error `8`.
  Candidate wrapper leaves `resp` unchanged on bad OCS, so the caller's
  existing `0x08` fails the expected-completion check and becomes the same
  error. A nonzero helper result takes precedence in both.
- Device reset initializes `resp=0x0f`; Image converts bad OCS plus zero
  helper result to `0x0f`. Candidate wrapper leaves the sentinel unchanged,
  and the reset handler converts it to the same error.
- The raw task-UPIU API is intentionally different: on bad OCS it logs but
  does not convert OCS to errno, so completed helper result `0` is returned.
  Candidate preserves that behavior, as detailed above.

This reconciles the apparent difference between the low-level helper (which
returns wait/timeout status and copies a completed descriptor) and its
wrappers. The candidate's generic task wrapper and caller sentinels reproduce
the Image's OCS behavior for abort/reset. This is static control-flow parity;
it does not establish that these error cases occurred at runtime in attempt
#103.

The free-slot edge is source-closed as well. Image searches bitmap
`hba+0x148` from bit zero up to `nutmrs` and claims the candidate bit with an
atomic test-and-set, retrying on a lost race; release uses the corresponding
unlocking clear. Candidate `ufshcd_get_tm_free_slot()` uses
`find_first_zero_bit(&hba->tm_slots_in_use, hba->nutmrs)` followed by
`test_and_set_bit_lock()`, retrying on contention, and `ufshcd_put_tm_slot()`
uses `clear_bit_unlock()`. With the Image's zero search start, these have the
same first-free-slot and claim/release semantics. Candidate's additional NULL
output-pointer guard is not exercised by its only helper caller, which passes
`&free_slot`.

### HBA crypto gate restored in primary reconstruction

Stock `ufshcd_hba_enable` at Image VA `0xffffff8008c27e6c` (Image offset
`0xba7e6c`) checks crypto support before controller start. If supported, it
calls `ufshcd_crypto_enable(hba)` and sets `CRYPTO_GENERAL_ENABLE` (`0x2`) in
the value written to `REG_CONTROLLER_ENABLE`; the controller enable bit is
`0x1`, so the crypto path writes `0x3`. The HBA stop path calls
`ufshcd_crypto_disable(hba)` before clearing HCE. The same ordering is present
in the same-device BL8000 donor.

The primary reconstruction had the crypto source/header but its HBA start and
stop paths did not invoke them, and `struct ufs_hba` lacked the crypto callback
table and capability/configuration members. Restored the Image-confirmed
start/stop calls, `UFSHCD_CAP_CRYPTO`, UFS crypto capability/configuration
unions, the crypto variant callback ABI, and HBA state members. Existing
`ufshcd-crypto.h` no-crypto stubs make the HBA calls inert when
`CONFIG_SCSI_UFS_CRYPTO` is disabled.

The saved `ufshcd_alloc_host` listing provides a direct HBA field anchor:
Image instruction `0xbab2e4` stores `16` at `Scsi_Host + 0xa48`; the HBA starts
at `Scsi_Host + 0x958`, so this is `hba->sg_entry_size` at `+0xf0`. The
adjacent Image field `crypto_vops` is independently read at `hba+0xe8` in
crypto suspend/resume and the MTK variant ops pointer is stored at `hba+0xd8`.
The primary HBA declaration follows that pointer sequence when the captured
crypto config is enabled. Added `size_t sg_entry_size` immediately after
`crypto_vops`, initialized it to `sizeof(struct ufshcd_sg_entry)` (16), and
changed PRDT byte length, logging size, and per-entry pointer advancement to
use the field, matching the factory mapper's `hba+0xf0` access.

The same allocator body initializes `hba+0x100` to `-1` (instruction
`0xbab2d4`, stored at `Scsi_Host+0xa58`), matching the donor's
`dev_ref_clk_freq = REF_CLK_FREQ_INVAL`. Factory `ufshcd_map_sg` reads quirk
bit 7 at HBA `+0x104`; inserting this four-byte enum after `irq` and
`is_irq_enabled` puts `quirks` at that observed offset. Restored the enum,
member and `-1` initialization in primary source. These anchors now establish
the primary declaration sequence through `quirks`: variant ops `+0xd8`, crypto
ops `+0xe8`, SG entry size `+0xf0`, reference-clock value `+0x100`, quirks
`+0x104` (for the factory-enabled crypto configuration).

This closes the HBA controller start/stop edge and the Image-verified init
sequence. It does not prove that
the entire primary `struct ufs_hba` matches factory offsets; only the
`vops`/`crypto_vops`/`sg_entry_size`/`dev_ref_clk_freq`/`quirks` anchors above
are currently cross-checked.
Still open: later HBA member offsets, complete crypto API parity, and HPB
integration. Event-history layout and the init update path were subsequently
recovered and added to the primary source; exact primary `ufs_stats` offset
parity remains under review. No build or device test was run.

### Normal HCE-start source/Image control-flow reconciliation — 2026-12-05

Re-read the current primary source around `ufshcd_hba_execute_hce()`,
`ufshcd_hba_start()`, `ufshcd_hba_stop()`, and the saved exact Image
`ufshcd_hba_enable` pseudocode (`ufshcd-hba-enable-stock-pseudocode-20261204.c`).
The normal start path agrees at the semantic control/data-flow level:

1. If the controller-enable register already has HCE set, the Image stops it;
   active `ufshcd_is_hba_active()` returns **true when HCE is clear**, so the
   source's `if (!ufshcd_is_hba_active(hba)) ufshcd_hba_stop()` has the same
   polarity. The helper's name is easy to misread; its comment states the
   inverted return meaning.
2. Both clear the software link state, invoke the variant PRE_CHANGE callback,
   and start HCE. The Image checks the crypto capability and writes HCE value
   `1` without crypto or `3` with crypto; active `ufshcd_hba_start()` starts
   crypto and ORs `CRYPTO_GENERAL_ENABLE` into the same HCE value.
3. Both use `hba+0x18e` as the configurable pre-poll delay, select `udelay`
   below 10us or `usleep_range(delay, delay+100)` otherwise, then poll HCE
   readiness up to 50 intervals of 1000–1100us. The Image timeout is `-EIO`;
   active source returns `-EIO` after the same count.
4. Both enable the UIC interrupt mask only after HCE is ready and then invoke
   the variant POST_CHANGE callback. On shutdown, both disable crypto before
   clearing HCE.

The exact Image basis is the complete saved body at `0xffffff8008c27e6c`,
including the HCE-ready test, 50-interval loop, UIC enable and post callback;
the caller/init evidence and crypto bit behavior are detailed above. The
fresh REA assembly request timed out, so this pass uses the already saved
Ghidra pseudocode and bounded function listing rather than treating the
timeout as evidence.

Residual at the time of this comparison: primary generic source also retains
a `UFSHCI_QUIRK_BROKEN_HCE` alternate reset/DME path. The exact-Image body did
not include that branch. The follow-up below closes the target-specific HCE
path disposition without claiming instruction-for-instruction parity or total
UFS source parity.

#### `BROKEN_HCE` source reachability check — 2026-12-05

The active target source does not establish a producer for
`UFSHCI_QUIRK_BROKEN_HCE` before first HCE enable:

* `ufshcd_alloc_host()` calls `scsi_host_alloc(..., sizeof(struct ufs_hba))`;
  `scsi_host_alloc()` allocates the host/private tail with `kzalloc`, so the
  initial `hba->quirks` field is zero.
* `ufshcd_hba_init()` invokes variant init after power/clock setup and before
  `ufshcd_init()` later reaches HCE enable. In the reconstructed MTK variant,
  `ufs_mtk_init()` loads `ufs_mtk_mt8183_cfg` into `host->cfg`; that config's
  `UFS_MTK_HOST_QUIRK_BROKEN_AUTO_HIBERN8` lives in a separate
  `struct ufs_mtk_host_cfg`, and this init does not copy it to `hba->quirks`.
  The MTK enum bits in `ufs-mediatek.h` are independent of generic
  `UFSHCI_QUIRK_BROKEN_HCE` (`0x400`).
* A source-wide search finds the generic flag's read in
  `ufshcd_hba_enable()` and its definition, but no assignment/OR in the active
  MTK/Generic UFS target files. Qcom writes other generic quirk bits; that is
  not evidence for this MTK device.

This establishes that the current reconstructed MTK source takes the normal
HCE path with a zero-initialized HBA quirk word unless an unexamined external
writer exists. It does **not** prove the factory Image's runtime HBA value or
exclude a vendor-specific writer absent from this tree. The saved exact Image
normal HCE body is consistent with the normal path; close factory
reachability only after checking Image xrefs/writers (or an exact Image
initialization path) for the `hba->quirks` bit.

#### Exact Image HCE-path disposition — 2026-12-05

Rechecked the saved complete Ghidra pseudocode for factory
`ufshcd_hba_enable`, entry VA `0xffffff8008c27e6c`, body
`0xffffff8008c27e6c..0xffffff8008c28077` (Image offsets
`0xba7e6c..0xba8077`). Its HCE control flow is the normal enable sequence;
the body contains no read of `hba->quirks`, no `UFSHCI_QUIRK_BROKEN_HCE`
conditional, and no alternate DME reset/enable route. Thus the factory HCE
function itself unconditionally follows the normal path represented by the
active source's `ufshcd_hba_execute_hce()` branch.

Factory allocation evidence independently supports that target state: the
private HBA is `shost+0x958`, `scsi_host_alloc` explicitly adds `__GFP_ZERO`
before its conditional GFP selection, and factory `ufshcd_alloc_host`,
platform init, UFS generic init, and the reconstructed MTK variant init show
no pre-HCE store to HBA `quirks` (`+0x104` in the current field map). Note that
the allocator's `and #0xfffffbff` at `0xbab2c0` is applied to
`Scsi_Host+0x180`, before the private HBA begins; it is not a write to
`hba->quirks` and is not used as evidence for this conclusion.

Disposition: the active source's `BROKEN_HCE` conditional is not observed in
the factory function, but its condition is zero on the reconstructed BL8000
init path; retaining it therefore does not alter this device's normal HCE
behavior. Do not copy the alternate path as a required factory behavior. A
complete Image-wide census of all indirect/non-local writers to
`hba->quirks` is still open; the Ghidra procedure-pseudocode query for
`scsi_host_alloc` hit the 450-second client deadline, so this pass relies on
the already saved exact Image listings/pseudocode and bounded init/MTK spans.
This closes only the HCE quirk-path question for the reviewed init sequence.

Additional direct-store scan (same date): scanned all 32,860,160 bytes of the
exact Image on 4-byte boundaries for the AArch64 `STR Wt,[Xn,#0x104]` encoding
(fixed mask `0xfffffc00`, value `0xb9010400`); 69 words matched across the
whole image. The four matches in the UFS-linked text range are at Image
offsets `0xbd51e4`, `0xbd63b4`, `0xbd649c`, `0xbd6568`. KALLSYMS resolves them
to the `probe_ufshcd_command`, `probe_ufshcd_uic_command`,
`probe_ufshcd_clk_gating`, and `probe_ufshcd_device_reset` trace wrappers.
Their preceding instructions load/increment/store a shared trace counter via
`ADRP x8, 0x258b000; LDR/STR [x8,#0x104]`; the base is not the HBA argument.
Other nearby matches resolve to `perf_trace_turbo_set`, `ff_ctl_init_driver`
and `ff_ctl_ioctl`, also not UFS HBA writers. This rules out a direct
`STR W,[hba,#0x104]` in the scanned Image, but not stores through a computed
alias, a different access width, or a bit operation followed by a relocated
store. It strengthens the target-specific normal-HCE conclusion without
turning the scan into a complete xref proof.

### Device-reset, event and crypto init order

The saved factory `ufshcd_init` pseudocode directly shows a callback at
`vops+0xa8` after `scsi_add_host`; its CFI signature is one HBA argument and
the Image KALLSYMS CFI target is `ufs_mtk_device_reset`. On return, Image sets
`curr_dev_pwr_mode` to active, records a zero-valued `UFS_EVT_DEV_RESET`, and
calls `event_notify` at `vops+0xc8` with `(hba, 10, &zero)`. It then calls
`ufshcd_hba_init_crypto` at Image `0xbbdc70`; on success it calls
`ufshcd_hba_enable` at `0xba7e6c`. This closes the sequence as
`scsi_add_host` → variant device reset → active-state/event notification →
crypto init → HBA enable.

Restored the `device_reset` and `event_notify` callbacks in the primary
variant-op table and wired the same order into `ufshcd_init`. One pointer slot
at `vops+0xa0` remains unnamed; a reserved slot preserves the directly
observed `device_reset` (+0xa8), `program_key` (+0xb0), and `event_notify`
(+0xc8) offsets. The primary now records this event through the reconstructed
history helper before the MTK notification; its storage and helper evidence
are detailed in the later event-history section. Exact HBA member offset parity
remains open. The separate function at `0xbd1a10` is
`ufs_mtk_pltfrm_host_sw_rst`, not the device-reset callback; it is a distinct
path. HBA offsets beyond the anchors above, complete crypto API parity and
HPB integration remain open. No build/test/device interaction was run.

### Post-enable feature/HPB init source restoration

Captured stock config enables `SCSI_UFS_FEATURE`, `SCSI_UFS_HPB`,
`SCSI_UFS_TW`, and `SCSI_SKHPB`. The factory init listing sets the device state
active, clears feature-state words, calls a helper at Image `0xbccc84`, then
queues the async scan. The same-device BL8000 source maps this position to the
UFS feature init-state calls and `ufshcd_init_hpb()`; the exact stripped helper
name at `0xbccc84` is not present in the bounded KALLSYMS extract. Restored
`ufsf_hpb_set_init_state()`, `ufsf_tw_set_init_state()`, and
`ufshcd_init_hpb()` before `ufshcd_async_scan()` in primary source, plus the
missing conditional feature/SKHPB HBA members and BSG fields those units use.
Added the donor's `eh_sem` and initialization because the active TW worker
uses it. These changes establish code/config presence and intended order, not
full HBA byte-layout parity past the observed offsets. Remaining HBA members
and feature callsite-level comparison remain open. No build/test/device action
was run.

### HBA `+0x8e0` source-field candidate — 2026-12-05

The factory completion and invalid-response worker write/clear the byte at HBA
`+0x8e0`. Its source member name is not present in the Image. A comparison of
the same-device donor's saved DWARF layout with the primary declaration gives
a useful candidate: donor `struct ufs_hba::silence_err_logs` is at `0x8b0`;
the primary adds the factory-confirmed `inv_resp_work` (`sizeof(work_struct) =
0x30`) after `eh_work`, shifting later members by `0x30`. This predicts
`silence_err_logs` at `0x8e0`, matching the Image byte address. The field also
has matching one-byte type and is used to suppress error logging in the source.

This is a structural inference from donor DWARF plus the primary source delta,
not an Image-derived member name or a compiled primary-layout measurement.
Treat `silence_err_logs` as the leading candidate, pending a later exact layout
check under the intended config and cross-check against factory access sites.
The separate recovery latch remains at HBA `+0x1030`; this finding does not
identify that latch's C member or close the fatal-response control-flow gap.

### Superseding correction: HBA `+0x8e0` is compiler-measured `silence_err_logs` — 2026-12-05

The candidate status above is superseded. The exact-factory-config Clang 11
record layout `ufs-hba-layout-clang11-after-skhpb-gap-restore-20261205.txt`
(SHA-256
`804268bcaa73a35844f6421e476e59637f57fdb505496e38169889c09f648449`)
places `struct ufs_hba::silence_err_logs` at decimal 2272 (`0x8e0`). The
factory `__ufshcd_transfer_req_compl` pseudocode independently reads
`param_1[0x11c]` (byte offset `0x8e0`) before conditionally printing a failed
transfer request, sets that byte on the fatal invalid-response path, and the
factory invalid-response recovery clears it. This matches the primary source's
`silence_err_logs` read/suppression, set, and reset behavior. The field name is
therefore supported by exact-config compiler layout plus Image access/use,
not just donor-offset arithmetic. The raw Image itself remains untyped; this
does not identify the separate latch at `+0x1030`, prove its field name, or
close whole-HBA semantic/layout parity. No source edit/build/test/device/flash
was needed for this correction.

### Factory doorbell-wait helper recovered — 2026-12-05

Exported the saved Image's `ufshcd_wait_for_doorbell_clr` at VA
`0xffffff8008c23870` and `ufshcd_send_uic_cmd` at `0xffffff8008c24024` into
`ufs-wait-uic-stock-pseudocode-20261205.c` (SHA-256
`aae04897e671c4d1da88fccac4bf605b3db698d3bffd751074e71999943ca4c7`). The
wait helper's actual ABI is four arguments `(hba, timeout_us,
allow_non_operational, max_task_doorbell_bits)`, whereas both reconstruction
and same-device donor had the generic two-argument Linux helper. The Image
uses `hweight32(task_doorbell)` and waits for the transfer doorbell to clear,
while allowing a caller-selected number of task-management doorbells. When
`allow_non_operational` is false it returns `-EBUSY` unless HBA state is
operational; factory invalid-response recovery calls it with `true, 2` for
1 second and then `true, 1` for 10 ms. The existing clock-scaling caller uses
`false, 0`, retaining the all-doorbells-clear and operational-state condition.

The helper pseudocode and exact AArch64 listing are saved in
`ufs-wait-uic-stock-pseudocode-20261205.c` and
`ufs-wait-uic-stock-instructions-20261205.txt`. The unidentified callee at
`0xffffff8008661f44` is independently recovered in
`ufs-unknown-wait-callee-stock-pseudocode-20261205.c` (SHA-256
`7dce148dad5596d62ba8aa843cfbdb9aeafabe651d4a2aeaad470c7cdce68220`) and is
the standard SWAR population count (`hweight`).

Updated the primary helper signature/loop and clock-scaling call in
`drivers/scsi/ufs/ufshcd.c` to reflect this recovered contract. This is an
Image-derived source change, not yet layout- or build-verified. The invalid-
response handler and its two target helper calls remain to be implemented; no
build, test, device interaction, or flash was run.

### Factory UFS event-history layout and update path — 2026-12-04

The saved persistent Ghidra project was queried without rerunning auto-analysis.
The extracted KALLSYMS map identifies `ufshcd_update_evt_hist` at VA
`0xffffff8008c28078` (Image offset `0xba8078`) and the print helpers at
`0xffffff8008c22ff0` / `0xffffff8008c22dc4` (offsets `0xba2ff0` / `0xba2dc4`).
The exact Image used here is SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

The direct decompilation at `0xba8078` establishes the structure and behavior:

- Event IDs are accepted only below `0x10`, so the Image has 16 event slots.
- `event[id]` begins at HBA `+0x260`; each event record has stride `0x68`.
  Within a record, `pos` is at `+0x00`, the eight `u32` values start at
  `+0x04`, and eight `ktime_t` timestamps start at `+0x28`. The event array
  therefore occupies `0x680` bytes; with the preceding 16-byte HBA stats
  header, `ufs_stats` begins at HBA `+0x250`.
- Update writes `val[pos]`, stores `ktime_get()` in `tstamp[pos]`, advances
  `pos` modulo eight, then invokes the variant callback at vops slot `+0xc8`
  with `(hba, id, &val)`. This confirms the init event order: history update
  occurs before MTK `event_notify`.
- The print helpers iterate all eight entries from the current position and
  skip zero timestamps. `ufshcd_print_all_evt_hist` covers IDs 0–15 with the
  names seen in the decompilation.

Reproducible artifacts:
`ufs-event-history-stock-pseudocode-20261204.c` (SHA-256
`f0debea6df1e3ecdf5a09e4154ea30de40bdde6b2b5d4f81407a416df0477487`),
`ufs-event-history-kallsyms-20261204.txt` (SHA-256
`e8e8baa3d5b82a8b132135805de28ef0e4675cb76fe550baf9855a4e12a581c5`), and
`ufs-event-history-xrefs-20261204.txt` (SHA-256
`86beb7d163c32d245681e6379dec30b3279938bb8250b173c48301d90b9115d3`). The
Ghidra project maps its raw Image at the linked virtual addresses, not at
Image-file offsets; a first lookup using file offsets returned no functions,
then the VA-based lookup recovered the functions above.

Primary source now has the 8-entry event record and 16-entry event array,
`ufshcd_update_evt_hist`, the Image-compatible print-history API used by the
imported MTK debug source, and the init-time reset event update. The old five
separate UIC history records were replaced by event IDs in UIC error handling;
this callsite mapping is donor-guided and still needs function-level Image
cross-check. The Image proves `ufs_stats` must start at HBA `+0x250`, but the
current primary HBA declaration has additional prefetch fields absent from the
same-device donor. Primary `offsetof(ufs_stats.event)` has not been measured;
do not treat the current header as layout-closed. No build, test, device
interaction, or flash was done.

### Factory UFS error and workqueue handlers — 2026-12-04

Recovered three previously unnamed functions from the saved factory Image by
creating function entries at their verified KALLSYMS addresses in the
persistent Ghidra project, then decompiling at those virtual addresses. Image
SHA-256 is `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

| Function | Image VA / file offset | Container offset from callback argument | Directly observed role |
|---|---:|---:|---|
| `ufshcd_err_handler` | `0xffffff8008c2c81c` / `0x00bac81c` | HBA = `work - 0x1b0` | Main error worker; handles accumulated UIC/host errors and reset/restore recovery. |
| `ufshcd_inv_resp_handler` | `0xffffff8008c2d068` / `0x00bad068` | HBA = `work - 0x1e0` | Additional invalid-response recovery worker absent from the current source and same-device donor. |
| `ufshcd_exception_event_handler` | `0xffffff8008c2ce64` / `0x00bace64` | HBA = `work - 0x210` | Reads exception status (`UIC DME attr 0x0e`), applies `ee_ctrl_mask`, and handles urgent BKOPS (`attr 0x05`). |

The callback-argument deltas establish factory work items at HBA `+0x1b0`,
`+0x1e0`, and `+0x210`. Factory host-state/error paths independently read
`ufshcd_state +0x180`, `eh_flags +0x184`, `errors +0x240`, `uic_error +0x244`,
`saved_err +0x248`, and `saved_uic_err +0x24c`. `ufshcd_check_errors` also
accesses event history beginning at `+0x260`. These are consistent with
three `work_struct` objects of size `0x30` in the factory configuration, then
the four error words and the already recovered stats header at `+0x250`.

The saved `ufshcd_init` pseudocode directly initializes the three callbacks
in that order: `ufshcd_err_handler`, `ufshcd_inv_resp_handler`, then
`ufshcd_exception_event_handler`. Their initializations correspond to HBA
`+0x1b0`, `+0x1e0`, and `+0x210`; the primary `struct ufs_hba` now includes
`inv_resp_work` in the matching position. Recovered its trigger in
`ufshcd_check_errors` at `0xffffff8008c35ad0` (`0x00bb5ad0`): while handling
the operational state, the Image selects `hba + 0x1e0` and calls
`queue_work_on(8, system_wq, work)` when the saved-error mask has bits in
`0x70800` and a byte at HBA `+0x1030` is nonzero. The path calls
`ufshcd_print_info(hba, 0x0e)` and then
`ufshcd_print_trs(hba, hba->outstanding_reqs, pr_prdt)` before queuing the
worker. The `0x0e` argument is a diagnostic print-selection mask, not a UFS
event ID: saved helper pseudocode shows it selects mask bits 1, 2, and 3
(register information, power information, and task-management request output).
The writer is now identified in `__ufshcd_transfer_req_compl` below; its exact
source member name and full structure layout remain unresolved.

The complete C implementation of `ufshcd_inv_resp_handler` remains open. Its
pseudocode and instruction listing now resolve the principal call sequence:
`down(eh_sem)` → PM-runtime resume → `ufshcd_hold` → guard at HBA `+0x1030` →
wait for transfer doorbells (1 s) and task doorbells (10 ms) → 5–10 ms delay →
UIC DME_SET `0xd0a8=1` → `ufshcd_hba_stop(hba, 1)` →
`ufs_mtk_pltfrm_host_sw_rst(hba, 1)` → `ufshcd_hba_enable` →
UIC DME_SET `0xd0a8=0` → `ufshcd_make_hba_operational`. The recovery clears
bytes at HBA `+0x1030` and `+0x8e0`, returns the HBA to operational state,
clears the EH-in-progress bit, reports outstanding-request/RCM words, invokes
the variant callback at `vops+0xc0` with `(-1, __FILE__, 0x17c4)`, and
unblocks SCSI requests when the block counter drains. It then releases the
UFS hold, PM-runtime reference, and `eh_sem`. The platform host software reset
is distinct from the `vops+0xa8` device-reset callback.

Corrected callback-offset arithmetic (2026-12-04): the worker argument is the
embedded `work_struct *`, as confirmed by `ufshcd_init` storing the invalid
response callback at `hba+0x1e0` and the handler subtracting `0x1e0` to recover
the HBA. Therefore its reads/writes at `param_1+0xe50` are HBA `+0x1030`, and
the clear at `param_1+0x700` is HBA `+0x8e0`. The error worker similarly
recovers HBA as `param_1-0x1b0` and reads `param_1+0xe80`, again HBA
`+0x1030`. This agrees with `ufshcd_check_errors` and
`__ufshcd_transfer_req_compl`: all four paths refer to the same unnamed byte.
It gates error decoding/recovery; the Image does not reveal its C member name.
The nonzero writer is directly identified in `__ufshcd_transfer_req_compl`
below. This supersedes the earlier `+0xc70` / `+0x520` interpretation.

Factory `ufsf_device_check` at `0xffffff8008c3e7b4` writes the HBA pointer at
HBA `+0x10c0`, with feature counters/data at `+0x10c8/+0x10cc`. Thus the
Image's `ufshcd_check_errors` guard byte at `+0x1030` is 0x90 bytes before
that feature area; `ufshcd_init` separately zeros `+0x1031`. The exact source
members containing these bytes are still unknown.
The current primary header has no proven layout for this intervening factory
area, so do not treat later HBA offsets as closed. The C worker, raw flag
names, RCM field names, and runtime caller behavior remain to be restored.

Follow-up offset audit (2026-12-04): the saved pseudocode for
`ufshcd_check_errors` confirms the guard is a byte read as
`(char)param_1[0x206]`, exactly HBA `+0x1030`; the branch gates the
`0x70800` saved-error recovery path and it is not initialized by the observed
`ufshcd_init` zero at `+0x1031`. The latter byte is read/written in the
factory function at `0xffffff8008c29a78`, whose string references identify it
as `ufshcd_suspend`; it is set from `hba+0x988` or the result of
`0xffffff8008c46994`, used to conditionally skip a link-state transition, and
cleared on exit. This adjacency is evidence of distinct bytes, not proof of
their field names or a shared semantic role. A broad instruction-text scan
also matched unrelated constants and `tiny_lcm_probe` accesses; those hits do
not establish UFS structure offsets. The complete
scan is retained in `ufs-1030-offset-xrefs-20261204.txt`; the confirmed
completion-path setter is described below. Additional writers, the exact
source member name and full semantics of HBA `+0x1030`, and exact source member
names for both guard bytes remain open.

The same HBA `+0x1030` byte is read and written in
`__ufshcd_transfer_req_compl` at `0xffffff8008c30310` (`0x00bb0310`). When
nonzero on entry, the path skips per-request OCS error decoding. On its fatal
completion path, it stores `1` to byte `param_1[0x206]` (HBA `+0x1030`), sets
the adjacent completion/error byte at HBA `+0x8e0`, logs `tag %d: fatal,
handled reqs: 0x...`, sets the request result to `0xff0000`, and returns through
the error-completion path. The exact store is at VA `0xffffff8008c30a98`
(Image offset `0x00bb0a98`): `strb w8, [x9]`, after `w8=1`; the pseudocode
derives the stored address as `param_1+0x1030`. The branch reaches this fatal
label for a nonzero high two-bit status test (`uVar1 >> 30`), an invalid LUN
in the checked response path, and fallback malformed/unsupported response
cases (including Reject UPIU and unexpected response code). Other validation
failures in that block also converge on the same fatal label; see the full CFG
in `ufs-completion-stock-pseudocode-20261204.c`, rather than treating this
list as exhaustive. This proves at least one nonzero setter and ties the byte
to fatal request completion/recovery. It does not establish a C member name,
whether all writes originate here, or the complete error-state semantics.

KALLSYMS-backed consumer interpretation: the `+0x1030` branch is in the
factory `ufshcd_check_errors` (`0xffffff8008c35ad0`). With saved-error bits
intersecting `0x70800`, a zero byte takes the regular error-worker path at
HBA `+0x1b0`; a nonzero byte takes the invalid-response worker at HBA `+0x1e0`.
The nonzero byte therefore selects the specialized recovery handler after the
completion path marks the fatal condition. For `+0x1031`, KALLSYMS identifies
separate PM functions: `ufshcd_system_suspend` (`0xffffff8008c295f8`),
`ufshcd_suspend` (`0xffffff8008c29a78`), and `ufshcd_resume`
(`0xffffff8008c2a504`). Suspend derives/stores this adjacent byte from
`hba+0x988` or a helper result, waits on completion `hba+0x1038` when set, and
resume clears it and completes that wait. This establishes that `+0x1031` is
a distinct PM coordination state; do not merge it with the fatal-recovery byte
at `+0x1030` or assign either a source member name yet. Additional structural
anchor: `ufshcd_suspend` passes HBA `+0x10c0` to KALLSYMS-resolved
`ufshpb_suspend` and `ufstw_suspend`; `ufsf_device_check` stores the HBA
self-pointer at `+0x10c0` and feature counters at `+0x10c8/+0x10cc`. Together
these support the factory embedded UFS-feature base at HBA `+0x10c0`, placing
the `+0x1030/+0x1031/+0x1038` state block 0x90 bytes before it. This base
offset is stronger than the donor's `ufsf` offset; donor field positions still
cannot name factory members. The bounded KALLSYMS indexes are saved as
`ufs-completion-kallsyms-20261204.txt` and
`ufs-feature-offset-kallsyms-20261204.txt`.

Mask-to-source mapping and correction: `0x70800` decomposes to
`DEVICE_FATAL_ERROR (0x800) | CONTROLLER_FATAL_ERROR (0x10000) |
SYSTEM_BUS_FATAL_ERROR (0x20000) | CRYPTO_ENGINE_FATAL_ERROR (0x40000)`;
`0x70804` adds `UIC_ERROR (0x4)`. The primary reconstruction's
`drivers/scsi/ufs/ufshci.h` omitted the crypto-engine fatal bit from both
`UFSHCD_ERROR_MASK` and `INT_FATAL_ERRORS`, although the factory branch
includes it and the same-device donor defines it at `0x40000`. Added that
constant to both masks in the primary header so IRQ error dispatch and fatal
classification cover the Image-observed bit. Separately, the factory
`__ufshcd_transfer_req_compl` reads MTK register `0x2244`; when bits `31:30`
are set it logs `inv. ocs`, records `UFS_EVT_OCS_ERR`, and notifies the variant
through the existing event-history helper. Restored that bounded behavior in
primary `ufshci.h` and `ufshcd.c`. The per-request latch/recovery logic remains
open. No build/test was run.

Instruction-level clarification: in `ufshcd_check_errors`, the compiler forms
`x20 = hba + 0xc6c` and reads `[x20 + 0x3c4]`, which proves the effective
address is `hba+0x1030`. The exact nonzero store is also directly confirmed in
`__ufshcd_transfer_req_compl` as described above; the invalid-response worker's
clear to zero is directly confirmed. Other writers remain possible. The
relevant saved function pseudocode and exact worker disassembly are
`ufs-flag-offset-function-review-20261204.c` and
`ufshcd-check-errors-disassembly-20261204.txt`; transfer completion
disassembly is `ufshcd-transfer-req-compl-disassembly-20261204.txt`; broad scan output is
`ufs-guard-global-xrefs-20261204.txt`. The latter contains unrelated hits and
must be filtered by pointer provenance before using any candidate as an HBA
field reference.

Source comparison for restoration: primary
`sources/linux-4.19.191-stock-reconstruction/drivers/scsi/ufs/ufshcd.c`
currently completes each command by calling `ufshcd_transfer_rsp_status()`;
its `__ufshcd_transfer_req_compl()` now also reads MTK OCS status register
`0x2244`, logs invalid status bits, and records the OCS event history as
confirmed in the Image. It still lacks the per-request fatal-response latch
gate/store and fatal return `0xff0000`.
Its `ufshcd_check_errors()` only schedules `eh_work`; it does not select or
queue the `inv_resp_work` handler. The factory diagnostic calls in this branch
are `ufshcd_print_info(hba, 0x0e)` and `ufshcd_print_trs(...)`, not event-history
recording. Although the primary
header now declares `inv_resp_work`, primary `ufshcd_init()` does not initialize
it, and no `ufshcd_inv_resp_handler()` implementation is present in the core
source. These are separate missing edges in the factory recovery path.
The same-device donor `sources/bl8000-linux-4.19/drivers/scsi/ufs/ufshcd.c`
does read `REG_UFS_MTK_OCS_ERR_STATUS` and record top-bit errors, but then still
uses the generic response-status helper; that donor is supporting evidence for
the register name/address only, not for the missing factory completion logic.
The factory pseudocode therefore establishes a concrete reconstruction gap.
Do not transplant the HBA flag into the donor `ufsf` layout: current donor
DWARF places that unrelated pointer array at the same `+0x1030` byte, while
factory behavior assigns the byte a fatal-completion/recovery role. Factory
feature callbacks and the self-pointer/counters place the embedded feature
base at HBA `+0x10c0`; the flag and PM bytes lie in the preceding HBA block.
Restoring the completion branch in primary source still depends on mapping the
factory HBA member/padding layout through `+0x10c0` and preserving the adjacent
suspend state at `+0x1031`.

Same-device donor comparison only: DWARF from the existing
`build/vendor-4.19-dev-out/vmlinux` (its `.ufshcd.o.cmd` identifies source
`sources/bl8000-linux-4.19`, not the factory Image) places `struct ufsf_feature`
at HBA `+0x1000`; in that donor layout HBA `+0x1030` is byte 0 of
`ufsf.sdev_ufs_lu[4]`, a pointer-array slot. Factory code instead uses
`+0x1030` as a recovery gate and clears `+0x1031` independently. This is a
layout mismatch, not a basis for naming or overlaying the factory field. It is
also inconsistent with the factory `ufsf_device_check` anchor: donor HBA
`+0x10c0` would fall inside `ufshpb_init_work` (`ufsf+0xc0`), whereas the Image
writes the HBA self-pointer at `+0x10c0` and counters at `+0x10c8/+0x10cc`.
Do not copy the donor UFSF layout into the factory reconstruction without
resolving the full factory HBA layout.

### Correction: `ufshcd_check_errors` diagnostic argument — 2026-12-04

An earlier description treated the literal `0x0e` passed by factory
`ufshcd_check_errors` as a UFS event ID. This was incorrect. KALLSYMS resolves
the callee at `0xffffff8008c23218` (Image offset `0x00ba3218`) as
`ufshcd_print_info`; the next call at `0xffffff8008c30ad8` (`0x00bb0ad8`) is
`ufshcd_print_trs`. The saved pseudocode for `ufshcd_print_info` confirms its
second argument is a bitmask: `0x0e` selects bits 1, 2, and 3, which print
register information, power information, and task-management request
information. No event-history write is implied by that literal. The branch
still prints outstanding transfer-request state and then queues the regular
or invalid-response worker based on the saved fatal-error bits and HBA `+0x1030`
guard. The primary-source gap is the missing specialized worker
selection/recovery path, not a missing event-history entry.

Evidence: `ufshcd-print-info-stock-pseudocode-20261204.c` (SHA-256
`8430c464019a5dbe9c21beb45a36c0e85a9019e9b60805fcf28a46769d2bd4b4`),
`ufs-error-stats-stock-pseudocode-20261204.c`,
`ufshcd-check-errors-disassembly-20261204.txt`, and
`ufs-completion-kallsyms-20261204.txt`. The function was extracted from the
persistent Ghidra project in read-only/no-analysis mode; the saved project was
not modified and no auto-analysis was rerun.

### Filtering an apparent `+0x3c4` flag writer — 2026-12-04

The broad offset scan includes factory function entry `0xffffff8008c18bf4`
(body through `0xffffff8008c198ab`) at instruction `0xffffff8008c195b8`:
`strb w9, [x8, #0x3c4]`, after setting bit 1. Its pseudocode expresses the
destination as `*(byte *)(plVar14[0x32] + 0x3c4)`. Here `plVar14` comes from
`0xffffff8008c0e23c` or fallback allocator `0xffffff8008c1a7ac`; the latter
initializes `plVar4[0x32]` from a helper result. The observed expression does
not establish that this pointer is the HBA base or HBA+`0xc6c`, so this write
cannot be counted as a writer of HBA+`0x1030`. Its exact object/member
semantics remain unresolved. It is retained as a filtered candidate rather
than silently treated as an HBA field reference.

Evidence: `ufs-1030-candidate-function-review-20261204.c` (SHA-256
`881022c501010e451d972df191e297dfbe19941971ef47b7697735e7f4da8bbd`) and
`ufs-1030-candidate-helper-review-20261204.c` (SHA-256
`8ce1dd4bd32754581701d095e0eb10f0bb2e91c7582a2df63c86a844b865f109`). These
functions were extracted from the persistent Ghidra project read-only with no
auto-analysis. The scan does not establish that no other HBA+`0x1030` writers
exist; its previously recorded unrelated matches remain bounded/unresolved.

### `ufshcd_probe_hba` ICC argument and HBA prefetch fields — 2026-12-04

The saved factory Image identifies `ufshcd_probe_hba` at VA
`0xffffff8008c2ebec` / Image offset `0x00baebec`; its function signature has
two arguments. Its ICC-level calculation and write to `bActiveICCLevel` are
inside the `param_2 & 1` branch. KALLSYMS and saved direct callers establish
the call values: `ufshcd_host_reset_and_restore` at `0xffffff8008c26eac`
passes `0`, while `ufshcd_async_scan` at `0xffffff8008c2d8b4` passes `1`.
Thus the parameter controls this initialization-only ICC path. The calculated
ICC value is held in the local stack variable `local_a0` and passed by address
to the query helper; this function does not access
`hba->init_prefetch_data.icc_level` or `hba->is_init_prefetch`.

The primary reconstruction had added `bool is_init_prefetch` and a four-byte
`struct ufs_init_prefetch` after `eh_sem`, and used those fields to gate and
store the ICC operation. No factory evidence for those members was found in
the audited function. Because they occupy eight bytes before the factory
`eh_work` anchor at HBA `+0x1b0`, they were removed. The reconstruction now
passes a boolean to `ufshcd_probe_hba`, uses `false` from
`ufshcd_host_reset_and_restore` and `true` from `ufshcd_async_scan`, and keeps
the ICC value local in `ufshcd_set_active_icc_lvl`. This removes the known
eight-byte source-layout drift before the error work items. It does not by
itself prove full `struct ufs_hba` layout parity; later fields through the
factory feature base at `+0x10c0` remain under audit. No build or test was run.

Evidence: `ufshcd-probe-hba-stock-pseudocode-20261204.c` (SHA-256
`bcac5396fbb1e458ca7456d92e6a2f53e539c55551a518bcfbc33a67d66310b7`),
`ufshcd-probe-hba-callers-stock-pseudocode-20261204.c` (SHA-256
`ad737f5709e61529c1fa1bd09553e01929bd82812aebb2c95001a006fa6c5e23`), and
`ufshcd-probe-hba-callers-kallsyms-20261204.txt` (SHA-256
`c7816082671e24a599b102bf29dfdfdf79454f57e8d739dd0bd332cbc8b5d72f`).
Current source references in `drivers/scsi/ufs/ufshcd.c` and `ufshcd.h` were
reviewed after the edit; no compile or runtime verification was performed.

Also exported `ufshcd_intr` (`0xffffff8008c2d4e4`, Image offset `0x00bad4e4`)
and `__ufshcd_transfer_req_compl` (`0xffffff8008c30310`, offset `0x00bb0310`).
The completion path logs invalid OCS (`ocs` low nibble `0xf`), records its
event history, and maps the condition to a host error result. This focused
decompilation alone did not expose the worker queueing call; an instruction
scan of the UFS core subsequently found the direct `+0x1e0` use in
`ufshcd_check_errors` and its `queue_work_on` call. The scan output is retained
in `ufs-work-offset-xrefs-20261204.txt`, SHA-256
`221fc8a6a10ba0c2adb31362328a774b1ad621ee573613c29d1f75a78cc943df`.

Artifacts (all grounded in the same factory Image):

- `ufshcd-probe-hba-stock-pseudocode-20261204.c`,
  `ufshcd-probe-hba-callers-stock-pseudocode-20261204.c`, and
  `ufshcd-probe-hba-callers-kallsyms-20261204.txt`: direct evidence for the
  async argument and local ICC-level path.
- `ufs-1030-candidate-function-review-20261204.c` and
  `ufs-1030-candidate-helper-review-20261204.c`: pointer-provenance review of
  an apparent `+0x3c4` write; not classified as an HBA+`0x1030` writer.
- `ufshcd-print-info-stock-pseudocode-20261204.c`, SHA-256
  `8430c464019a5dbe9c21beb45a36c0e85a9019e9b60805fcf28a46769d2bd4b4`;
  factory `ufshcd_print_info` at VA `0xffffff8008c23218` / Image offset
  `0x00ba3218`.
- `ufs-error-work-stock-pseudocode-20261204.c`, SHA-256
  `5bf59bd292434472f816e35c3bc3cad5cac347a55d740491aa856b270940b508`.
- `ufs-error-work-kallsyms-20261204.txt`, SHA-256
  `99f258f1e7e466d18534eefc8464f777448f9ba236a3637737fb0c8fde3614ae`.
- `ufs-error-work-cfi-map-20261204.txt`, SHA-256
  `4f3473bf6452eb2c8727df387f017b8fee421ea3041d65185e7dac094ebd073e`.
- `ufs-init-work-stock-pseudocode-20261204.c`, SHA-256
  `e273a0f1a7f4d8a5fca9c6ef5a15274b77ff910e6304e7a9cb7ebe67aa8608ad`;
  `ufshcd_init` at VA `0xffffff8008c2b328` / Image offset `0x00bab328`.
- `ufs-completion-stock-pseudocode-20261204.c`, SHA-256
  `325f64868e57a2434e14eca59e7462b91c540cbebedb090345270fe97ebbcf23`.
- `ufs-feature-layout-stock-pseudocode-20261204.c`, SHA-256
  `4b25aaad76a03ef2e454a82ed0dfd574e14dc6b69b5538abd732dabb2b06050d`.
- `ufs-1030-offset-xrefs-20261204.txt`, SHA-256
  `bee33d792cd0c88068a619bdabfc31e8b2084f15c52fcf41896d79fd6406ec8f`.
- `ufs-error-work-disassembly-20261204.txt`, SHA-256
  `04b9c47da3d33df22e41249a882c245a6427f6e25345ec87453104740ea1d46e`.

No build, test, device interaction, or flash was run.

### Factory UFS feature-base confirmation (2026-12-04)

Re-exported the four relevant functions from the saved, analyzed Ghidra 12.2
project in read-only/no-analysis mode. `ufshcd_suspend`
(`0xffffff8008c29a78`) sets `lVar11 = hba + 0x10c0` and passes it unchanged to
`ufshpb_suspend` (`0xffffff8008c430cc`) and `ufstw_suspend`
(`0xffffff8008c4790c`). The HPB suspend routine treats its argument as a
container with an eight-pointer array starting at offset `+0x68`; the TW
suspend routine reads an eight-pointer array starting at `+0x168`. Most
decisively, `ufsf_device_check` (`0xffffff8008c3e7b4`) writes the HBA pointer
to `hba+0x10c0` and later uses that pointer to issue device and unit descriptor
reads. This is consistent with the first member of the embedded UFS-feature
object being its back-pointer to `struct ufs_hba`, and its base being exactly
`HBA+0x10c0`. The base offset is therefore supported by independent init/use
and suspend/use paths, rather than only by the suspend callsite.

The feature object's internal layout now has multiple independent anchors.
Factory `ufsf_hpb_init` accesses its state at feature `+0x150`; `ufsf_tw_init`
accesses its state at `+0x220`. The device-check routine accesses those same
states at HBA `+0x1210` and `+0x12e0`, respectively. HPB/TW suspend functions
also use arrays at feature `+0x68` and `+0x168`. These offsets match the donor
DWARF member offsets for `ufshpb_lup`, `ufshpb_state`, `tw_lup`, and `tw_state`.
Thus the donor's feature-member map is corroborated by the factory for these
members, while the feature object's HBA base differs: factory `+0x10c0`, donor
`+0x1000`.

Source-layout reconciliation: the primary and donor `struct ufs_hba`
declarations are the same in size-bearing fields before `ufsf`, except that
the primary includes the factory-confirmed `inv_resp_work`. Target DWARF shows
`sizeof(struct work_struct) == 0x30`, so donor `ufsf` at `+0x1000` predicts
primary `ufsf` at `+0x1030` with the current declarations and factory crypto
configuration. The factory base at `+0x10c0` leaves a `0x90` block to recover.
Added this explicit block in primary `ufshcd.h`: byte slots at block `+0/+1`,
six opaque bytes, `struct completion` at block `+8`, and `0x68` opaque bytes
after it. This matches the factory state bytes at HBA `+0x1030/+0x1031` and
completion use at `+0x1038`; the completion's target-DWARF size is `0x20`.
The padding bytes do not claim recovered semantics. No build was run, so the
resulting `ufsf` offset remains source-derived and awaits later compile-layout
verification under the intended config.

Annotated the primary `ufsfeature.h` with the factory-confirmed offsets for
the HBA back-pointer, LU counters, HPB LU array/state, and TW LU array/state.
These are source comments only; field ordering and types were not changed.

Saved evidence:

- `ufs-feature-suspend-stock-pseudocode-20261204.c`, SHA-256
  `ad9e92ac4c096dd52bedca194934245b87000f44189eafa9f2ec9100928a60ed`.
- `ufs-feature-wrapper-stock-pseudocode-20261204.c`, SHA-256
  `2ef5f4d833952d4404ba937e374e4149f271c4b4ab9b0bf7c80c016096f6803f`.
- Donor DWARF layouts: `ufs-donor-ufsf-feature-layout-pahole-20261204.txt`
  and `ufs-donor-hba-layout-pahole-20261204.txt` (comparative evidence only).

Pseudocode was exported with `analyzeHeadless` from the saved program using
`-readOnly -noanalysis`; the project itself was not modified. Primary header
after the layout edit: SHA-256
`7a4ea776de5c8e098e9e6484e48e11c06485b2a18f900d54931b2c41d7f36fbb`.
Annotated `ufsfeature.h` SHA-256:
`ce3706dabe9be5f56f771609a743bba8a62aab9d9aefb868aaedb6ad6603766d`.

### Remaining factory invalid-response recovery gap

Exported `ufshcd_check_errors` from the saved Image at VA
`0xffffff8008c35ad0` (Image offset `0x00bb5ad0`) and `ufshcd_init` at
`0xffffff8008c2b328` (`0x00bab328`) into
`ufshcd-check-errors-stock-pseudocode-20261204.c`, SHA-256
`848abefd47bcce140db1138ef11005360bac029139d09b9e7654b2b72f073594`.
Together with `ufs-completion-stock-pseudocode-20261204.c` and
`ufs-error-work-stock-pseudocode-20261204.c`, factory evidence establishes:

- `__ufshcd_transfer_req_compl` (`0xffffff8008c30310`) reads MTK OCS status at
  MMIO `+0x2244`; its invalid/fatal response branch sets the byte at HBA
  `+0x1030`, sets a separate HBA state at `+0x8e0`, and completes the request
  with result `0xff0000`.
- `ufshcd_check_errors` classifies saved bits with mask `0x70800`. With the
  HBA `+0x1030` byte clear it queues the regular `eh_work` at `+0x1b0`; with
  the byte set it queues `inv_resp_work` at `+0x1e0` on CPU 8 / `system_wq`.
  The factory diagnostic call `ufshcd_print_info(hba, 0x0e)` is a print-field
  mask (host registers, power information, TMR), not an error event ID.
- `ufshcd_init` initializes callbacks for `+0x1b0`, `+0x1e0`, and `+0x210`.
  The invalid-response callback is `ufshcd_inv_resp_handler` at
  `0xffffff8008c2d068`; its recovery sequence is already documented above.

The primary reconstruction currently has the `inv_resp_work` storage member
but no `ufshcd_inv_resp_handler`, does not initialize that work item, and
`ufshcd_check_errors` does not choose between the two handlers. A source scan
found no handler or work-item references outside the header. The fatal latch
write and request result are also absent from its completion path. This remains
an actionable source gap; implement it from these saved functions before
claiming the UFS error/recovery path reconstructed. No build/test/device/flash
was run.

### Superseding source checkpoint — first-pass worker is present, not closed (2026-12-05)

The preceding paragraph records the earlier state and is superseded by this
checkpoint. The primary reconstruction now defines `ufshcd_inv_resp_handler`,
initializes `inv_resp_work`, dispatches it from `ufshcd_check_errors`, and
implements a first-pass invalid-response latch/result and UPIU validation path
in `drivers/scsi/ufs/ufshcd.c` (SHA-256
`f85268d8337cc96b9f8d0c20a6981e8d99543a805d1ed176e2a253235d3a1466`). This is
not yet a claim of factory-equivalent source or completed UFS recovery audit.

Saved factory evidence for the complete worker is
`ufs-error-work-stock-pseudocode-20261204.c` (SHA-256
`5bf59bd292434472f816e35c3bc3cad5cac347a55d740491aa856b270940b508`) and
`ufs-error-work-disassembly-20261204.txt` (SHA-256
`04b9c47da3d33df22e41249a882c245a6427f6e25345ec87453104740ea1d46e`). The
worker entry is `0xffffff8008c2d068`; stock calls HBA stop at
`0xffffff8008c27d30`, reset helper at `0xffffff8008c51a10` with mask 1, HBA
enable at `0xffffff8008c27e6c`, and make-operational at
`0xffffff8008c27bb8`. It takes runtime-PM reference value 4, holds the host,
checks HBA `+0x1030`, sets reset/EH state, waits for doorbells with
`(1000000,true,2)` and `(10000,true,1)`, sleeps 5–5.1 ms, writes DME attribute
`0xd0a8=1`, stops the controller, runs an additional conditional low-level
sequence, resets MTK HCI using mask 1, enables HBA, writes `0xd0a8=0`, makes
the link/host operational, clears latch/silencing/EH state, checks remaining
request bits and traps if any low 31 bits remain, invokes the variant abort
callback with `(-1,__FILE__,0x17c4)`, and decrements the SCSI block reference.

The factory listing includes a conditionally executed controller write
`0x80010000` at MMIO `+0x4c`, followed by ordered reads from controller offsets
`+0x58` and `+0x78`. Corrected container arithmetic: the first predicate is
`(hba->caps & BIT(4)) && !(hba->quirks & BIT(0))` (the byte load is from
work-item argument `+0x948`, which is HBA `+0xb28`; the quirk byte is argument
`-0xdc`, HBA `+0x104`). Those bits map to
`UFSHCD_CAP_INTR_AGGR` and `UFSHCD_QUIRK_BROKEN_INTR_AGGR` in the target 4.19
header. Primary C now writes the same register when
`ufshcd_is_intr_aggr_allowed(hba)`; after the ordered reads it calls
`wake_up(&hba->tm_wq)` when `hba->outstanding_tasks` differs from the hardware
task doorbell. This corresponds to stock's helper call with HBA `+0x110`
(`tm_wq` in the donor layout). These source edits reduce the previously open
worker gap; they do not establish exact compiled parity or close the remaining
conditional/context and response-validation audit. The standard
`ufshcd_scsi_unblock_requests()` helper matches the observed atomic decrement
and unblock-at-zero behavior.

The current UPIU validator checks response tag, opcodes READ(10)=0x28,
WRITE(10)=0x2a, SYNCHRONIZE CACHE(10)=0x35, response flags, LUN, residual
count and first reserved word. The disassembly mask at
`0xffffff8008c305e4..0xffffff8008c305f0` selects exactly these three opcode
values; validation is gated on UFSHCD state OPERATIONAL and UPIU transaction
type `0x21`. The surrounding OCS/status decision tree also matches the current
source: UTRD OCS `0x0f` returns `DID_REQUEUE`, OCS `0x06` returns `DID_ABORT`,
success decodes SCSI response status, other descriptor OCS values return
`DID_ERROR`, and reject transaction `0x3f` or an unexpected transaction code
sets the fatal latch and returns `0xff0000`. A pre-existing latch exits the
transfer completion routine at the next SCSI command before aggregate cleanup
only when `ufshcd_state != RESET`; RESET instead requeues the command and
performs common cleanup (see the correction below). The remaining concerns are diagnostic
message/event-history parity and exact compiled field layout. The
`feature_layout_gap` member is included in `struct ufs_hba` only under
`CONFIG_SCSI_UFS_FEATURE`, along with the embedded `ufsf` object. All new
direct accesses in `ufshcd.c` are unguarded. This is valid in the factory
configuration, which enables `SCSI_UFS_FEATURE`; a build with that option
disabled will fail unless the recovery path is guarded or the field is moved
into an always-present layout. Record this as a source-configuration
portability gap; the exact factory target is unaffected.

No build/test/device/flash was run. The remaining UFS tasks are exact predicate
reconciliation, low-level controller-sequence identification, source/config
guard review, and then continuation of the broader Linux entry/DT/LK/config
audit. The global boot audit remains open.

### Worker wait-queue helper and corrected predicate checkpoint — 2026-12-05

Read-only focused decompilation of `0xffffff800828bc68` and its inner helper
`0xffffff800828bdfc` is saved in `ufs-waitqueue-helper-stock-20261205.c`
(SHA-256 `b52e87b5f62f510387eda30217028a544276978363e29dc07c5f926ab76b800f`)
and `ufs-waitqueue-helper-inner-stock-20261205.c` (SHA-256
`7d76056b0bb7d3d89ad8bc4235283c236a53374215012c129675ece0105ee5ff`). It is
a wait-queue wake path. The worker call uses HBA `+0x110` (`tm_wq`), mode 3,
one exclusive waiter, null key/flags; this is reconstructed as `wake_up()` when
`outstanding_tasks` differs from the hardware task doorbell.

The exact UPIU opcode bitmask is confirmed by AArch64: bits set at 0x28, 0x2a,
and 0x35; response transaction type is `0x21`, and the checks are gated on
HBA state `UFSHCD_STATE_OPERATIONAL`. Primary source includes these checks,
plus response tag/LUN/flags/residual/reserved checks. A second comparison of
the transfer loop initially concluded that stock exits
`__ufshcd_transfer_req_compl()` at the next SCSI command whenever the fatal
latch is set. That conclusion was too broad: the complete branch also checks
`ufshcd_state`; see “Correction: fatal-latch branch is state-conditional”
below. The command that first raises the latch still completes with
`0xff0000`. Remaining comparison is the full set of neighboring
status/reject branches and diagnostics, not opcode selection. The source hash
recorded at that earlier checkpoint is historical and superseded.

The worker's conditional write `0x80010000` to UFSHCI `REG_UTP_TRANSFER_REQ_INT_AGG_CONTROL`
is now represented with `ufshcd_is_intr_aggr_allowed(hba)`, equivalent in the
factory MTK configuration to `caps & BIT(4)` and `!(quirks & BIT(0))`. This
and the post-write doorbell reads/wake are source reconstruction, not compiled
binary parity. No build/test/device/flash was run; UFS and global boot audits
remain open.

One helper called by that recovery is now independently exported:
`ufs_mtk_pltfrm_host_sw_rst` at `0xffffff8008c51a10` / Image offset
`0x00bd1a10`, pseudocode in `ufs-mtk-host-sw-reset-stock-pseudocode-20261204.c`
(SHA-256 `b198d6da0bdfee62f114f917fcd404df46efa3b096f886031dab1ff88ab598b5`).
It obtains a platform-private pointer from HBA `+0xe0`; flag bits 0/1/2 select
handles at private offsets `+0x20/+0x28/+0x30` passed to two helper addresses
(`0xffffff80086fae18` and `0xffffff80086faf98`), with 100-us delays between
phases. The asymmetric bit-to-handle order is preserved in the pseudocode.
The helper identities and private-field names are not yet proven, so this is
not yet a C source implementation.

### Reset-helper identity confirmed against target Linux 4.19 source

Compared the two saved helper pseudocodes with the active reconstruction's
`drivers/reset/core.c`. `0xffffff80086fae18` is `reset_control_assert`: it
dispatches through `reset_controller_dev::ops->assert`, returns `-ENOTSUPP`
when an exclusive controller lacks that callback, and for reset arrays rolls
back prior elements with `reset_control_deassert`. `0xffffff80086faf98` is
`reset_control_deassert`: it dispatches through `ops->deassert`, whose missing
callback is treated as success, and array failure rolls back prior elements
with `reset_control_assert`. This callback direction and rollback behavior
match the target source exactly; address-to-function mapping is therefore
confirmed. Pseudocode artifact SHA-256:
`f01786be22bde1c5c9fb111d634462b2a0115c53f9bc41f06df90182f02bbb66`.

The host-reset helper call order is now named: the first phase asserts the
selected controls, waits 100 us, the second phase deasserts the selected
controls, then waits another 100 us. The UFS MTK private structure's exact
member names and acquisition sequence remain to be recovered before writing
the corresponding C function.

### MTK reset handle mapping and masked reset source recovery (2026-12-05)

Saved-project xrefs for `ufs_mtk_pltfrm_host_sw_rst` found exactly two direct
callers: `ufshcd_inv_resp_handler` at `0xffffff8008c2d068` (callsite
`0xffffff8008c2d260`) and `ufshcd_err_handler` at `0xffffff8008c2c81c`
(callsite `0xffffff8008c2cb4c`); both pass mask `1`. Durable listing:
`ufs-reset-helper-callers-20261205.txt`.

Compared the reset object offsets with the active `ufs_mtk_host` declaration
and same-device donor layout: private `+0x20/+0x28/+0x30` correspond in that
layout to `hci_reset`, `unipro_reset`, `crypto_reset`. This field-name mapping
is donor corroboration; the factory Image does not carry C type metadata.
Added `ufs_mtk_pltfrm_host_sw_rst(hba, mask)` to the primary MediaTek UFS
source with the exact observed bit-to-callback order and two 100–110 us waits,
and declared it in `ufs-mediatek.h`. For mask 1, the factory sequence asserts
HCI reset, waits, deasserts UniPro reset, then waits. It intentionally remains
separate from the existing all-lines `ufs_mtk_host_reset` sequence. No build,
test, device interaction, or flash was run; source type/layout still requires
later verification.

### Completion status/reject branch comparison — 2026-12-05

Compared the response-status state machine embedded in factory
`__ufshcd_transfer_req_compl` pseudocode
(`ufs-completion-stock-pseudocode-20261204.c`, Image VA
`0xffffff8008c30310`) with active `ufshcd_transfer_rsp_status()` in
`drivers/scsi/ufs/ufshcd.c`. This is an inline/caller-body comparison, not a
separate factory function export named `ufshcd_transfer_rsp_status`. The ordinary
response transaction path handles UPIU response type `0x21`; the response
validator is gated on OPERATIONAL state and checks the exact factory opcode set
READ(10) `0x28`, WRITE(10) `0x2a`, SYNCHRONIZE CACHE(10) `0x35`, tag, flags,
LUN, residual and first reserved word. Factory Reject UPIU (`0x3f`) and an
unexpected transaction type both set the fatal-response latch and return
`0xff0000`; the current source has those branches. Factory OCS `0x0f` returns
`DID_REQUEUE<<16`, OCS `0x06` returns `DID_ABORT<<16`, OCS success decodes the
UPIU/SCSI status, and other OCS codes take the host-register/state diagnostic
path and `DID_ERROR<<16`; current switch cases encode the same result classes.

The invalid-response fatal path also sets the adjacent byte at HBA `+0x11c`
before emitting its fatal-tag diagnostic; current `ufshcd_set_invalid_response_latch()`
sets the corresponding `fatal_err` state along with the `+0x1030` latch
candidate. This establishes behavior, but not final C member names or compiled
offsets. Exact diagnostic argument parity and the full ordering around the
non-success OCS/register-print helpers remain to be checked against the
instruction listing; do not infer these details from decompiler variable names.
No edits to the completion implementation, build, test, device operation or
flash were made in this comparison. The global boot audit remains open.

### Correction: fatal-latch branch is state-conditional — 2026-12-05

Re-reading the complete saved completion pseudocode and instruction listing
corrects the preceding checkpoint that described a pre-existing fatal latch as
an unconditional early return. The state word is factory HBA `+0x180`, already
mapped to `ufshcd_state` by independent Image xrefs and recorded in the
structure-offset section above. In `__ufshcd_transfer_req_compl`, a set
invalid-response latch branches as follows: when `ufshcd_state !=
UFSHCD_STATE_RESET`, it returns immediately before common outstanding-request
cleanup; when the state is RESET, it assigns `DID_REQUEUE << 16`, adds the
current tag to the `requeued_reqs` bitmap, and continues through DMA unmap,
SCSI completion, request release, timestamps, aggregate outstanding-request
cleanup and the final `requeued: 0x%x` diagnostic. The completion trace is
emitted before this decision. The exact assembly final diagnostic uses the
request bitmap in argument register x2 and the format string `%x` (the
decompiler omitted that variadic argument).

Corrected the active primary `__ufshcd_transfer_req_compl()` to preserve the
RESET/requeue path, non-RESET early return, pre-branch completion trace,
requeued-tag bitmap and final diagnostic. This source correction follows the
shipped Image CFG; it has not been compiled or runtime-validated, and the
compiler-produced HBA layout remains open. This supersedes the unconditional-
return description in the earlier “Worker wait-queue helper and corrected
predicate checkpoint” paragraph and prior status/context wording. No
build/test/device/flash.

### Fatal-response detection exits the caller before command cleanup — 2026-12-05

The saved caller CFG and assembly further show that the first fatal response
does not complete the current SCSI command. All branches into the fatal label
`0xffffff8008c30a88` store the latch byte at HBA `+0x1030`, set the adjacent
error/log-control byte at `+0x8e0`, emit `tag %d: fatal, handled reqs: 0x%x`
with `(tag, 0)`, return `0xff0000`, and branch to the function epilogue at
`0xffffff8008c309b8`. They bypass DMA unmap, command callback, request release,
timestamp update, and aggregate outstanding-request cleanup. This differs
from the separately recovered case where a latch was already set on entry:
that case may requeue during RESET, as described above.

The active source previously returned the sentinel from
`ufshcd_transfer_rsp_status()` but continued through ordinary command cleanup.
Changed that helper to return the fatal sentinel after its branch-specific
diagnostic, and changed `__ufshcd_transfer_req_compl()` to set the latch,
emit the generic fatal-tag diagnostic, then return before touching the command
or request bitmaps. The unexpected-response diagnostic now preserves and logs
the original transaction code before replacing the result with the sentinel.
This is a static CFG-based correction; no compiler/runtime check was run.

The validator now emits the factory's distinct messages for invalid tag,
flag, LUN, residual-transfer-count and `reserved[0]`; the tag message carries
UPIU tag, expected LRB tag, current completed-tag index (the format labels it
`outstanding`), and command opcode. The
unexpected-response message now carries the original transaction code. These
format strings are read directly from the shipped Image; the CFG supplies
the corresponding values. The HBA compiled layout and full UFS/config parity
remain open. At the time of this checkpoint Reject/OCS severity and the final
register-print ordering were still being resolved; the following section
closes those specific items.

Current source snapshot after these corrections:
`sources/linux-4.19.191-stock-reconstruction/drivers/scsi/ufs/ufshcd.c`,
SHA-256 `ecee5f8a094f75d253906ccc237762c772ada03956c369de849152a031a4a726`.
Factory basis remains Image SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`, caller
assembly `ufshcd-transfer-req-compl-disassembly-20261204.txt`, SHA-256
`a583b1acf230a0b1b984233038100f32610955224ec745ac6a9da256d4a2a395`.

### Logger identity and diagnostic-level closure — 2026-12-05

Decoded the exact factory Image KALLSYMS table using
`analysis/scripts/extract_bl8000_kallsyms.py`; durable nearest-symbol results
are in `ufs-log-level-kallsyms-20261205.txt`. Exact address identity is
`0xffffff800887e1d8 = _dev_info`,
`0xffffff8008882708 = _dev_err`, and
`0xffffff80088827e8 = _dev_warn`. Applying those identities to the completion
call sites: invalid tag/flag/LUN/residual/reserved, initial invalid-OCS,
fatal-tag and requeue-bitmap messages use `_dev_info`; Reject/unexpected UPIU
and non-success OCS messages use `_dev_err`. Active C log levels now follow
that split. The OCS error branch's order is also confirmed as error message →
`ufshcd_print_host_regs` → `ufshcd_print_host_state`, matching active source.
This closes logger-symbol and ordering parity for the reviewed branches, not
all diagnostics or the full completion function. HBA layout, compile parity,
remaining UFS sources/config and runtime parity remain open. No build/test.

### Correction: HBA delayed-work layout at +0x1038 — 2026-12-05

This section supersedes the earlier paragraph above that classified HBA
`+0x1038` as a `struct completion`. That interpretation was incorrect.

Exact factory `ufshcd_init` disassembly in
`ufshcd-init-stock-disassembly-20261204.s` establishes:

- `0xbabf04`: store a pointer at `hba+0x1038`.
- `0xbabf08/0xbabf0c`: initialize list pointers at `hba+0x1040/+0x1048`.
- `0xbabf18`: store the CFI entry for
  `ufshcd_rpm_dev_flush_recheck_work` at `hba+0x1050`.
- `0xbabf24`: pass `hba+0x1068` to `init_timer_key` (`0x24b6b0`).

Independent PM paths in `ufs-flag-offset-function-review-20261204.c` call
`__cancel_work_timer(hba+0x1038, 1)`, `queue_delayed_work_on(...,
hba+0x1038, 0x4e2)`, and `cancel_delayed_work(hba+0x1038)`. This establishes
that `hba+0x1038` is a `struct delayed_work`: its `work_struct` begins there,
the callback pointer is at `+0x1050`, and its embedded timer begins at
`+0x1068`, 0x30 bytes after the work item. The byte at `hba+0x1031` is cleared
in PM code and gates this scheduling path; “pending” is a semantic field-name
inference, not a recovered DWARF member name.

The primary `ufshcd.h` gap has been corrected to represent a delayed-work
object and opaque bytes through the observed `ufsf` base at `+0x10c0`.
Current source SHA-256 values: `ufshcd.h`
`7547af2f1a99b07aa186f68d63d60a951950a014dd1a7f26917e31784ba9ea7c`,
`ufshcd.c`
`049a18da245e30cc7dd64fbe79ba693dd81fae018736d437e1a33ff09938e4cb`.
The worker's body and its scheduling callsites in the active source remain
unrestored. An export attempt against the saved read-only Ghidra project did
not find the function at the KALLSYMS VA, despite the KALLSYMS entry at
`0xffffff8008c2d4b0`; the generated file records that miss and is not
pseudocode evidence. The saved project itself remains at
`analysis/vendor-artifacts/bl8000/ghidra-project/bl8000-vendor-4.19-corrected`
and has a 376-MiB `.rep` database. No project edits, build, test, device
operation or flash were performed.

The saved disassembly SHA-256 is
`0416e84fd0146db627aad32bd59d862ad0ffaaed7d478002284e421c24c46faa`, and
the PM pseudocode slice SHA-256 is
`fe8ff3651302fcc840baf325fcb4a189c107a4f9a0e650932fcf3ec9ae61199c`. The
worker lookup-miss marker SHA-256 is
`4c15fa6d151348942dfacb8e62b59dcf5a74a417f48ba35c840f8980bc48312e`.

### Factory runtime-PM flush-recheck worker restored — 2026-12-05

The saved Ghidra Listing did contain decoded instructions at the worker
address even though its FunctionManager had no Function object there. A
read-only range exporter recovered the existing 13-instruction body from
`0xffffff8008c2d4b0..0xffffff8008c2d4e3` (Image length `0x34`); the next
KALLSYMS function begins at `0xffffff8008c2d4e4`. The raw range is
`ufshcd-rpm-dev-flush-recheck-worker-stock-disassembly-20261205.s`, SHA-256
`ad4a71c2e390cada3e54e332f306de0c568542e28dcb2ff87fed1ab5db295c8e`.
It was read from the existing project using `-readOnly -noanalysis`; no
function was created and no project reanalysis/edit occurred.

Decoded worker contract:

- `x0` enters as the delayed-work's `work_struct *`, at HBA `+0x1038`.
- `sub x19,x0,#0xff8` forms HBA `+0x40`; the subsequent load obtains
  `hba->dev`.
- Calls `__pm_runtime_resume(dev, 4)` and
  `__pm_runtime_idle(dev, 4)`, ignoring both returns. Linux 4.19 defines
  flag `4` as `RPM_GET_PUT`, so this is a balanced get/resume then put/idle
  recheck. KALLSYMS and the exact call instructions identify both callees.

The exact surrounding factory control flow is also recovered. In
`ufshcd_suspend` (`0xffffff8008c29a78`), runtime suspend sets HBA `+0x1031`
from `auto_bkops_enabled`. If that is false, and requested link state is
HIBERN8 or is ACTIVE with `(ahit & 0x3ff) != 0`, it calls
`ufstw_need_flush(&hba->ufsf)` (`0xffffff8008c46994`) and stores that result.
When set, the state prevents the runtime device-power-mode transition; at the
common suspend exit the Image queues this delayed work on CPU 8, `system_wq`,
with delay `0x4e2` jiffies. The captured factory config says HZ=250, which
would make that 5 seconds if it matches the Image build; the literal Image
fact is 1250 jiffies. `ufshcd_system_suspend`
(`0xffffff8008c295f8`) synchronously cancels the delayed work before its PM
state checks. Successful `ufshcd_resume` (`0xffffff8008c2a504`) clears
`+0x1031` and uses non-synchronous `cancel_delayed_work`.

For source-field mapping, the target addresses `+0x988` and `+0xa4` align
with `auto_bkops_enabled` and `ahit` in the same-device HBA declaration: its
DWARF has `auto_bkops_enabled` at `+0x958`, and the factory's additional
`inv_resp_work` is exactly one 0x30-byte work_struct before it in the active
declaration, predicting `+0x988`; the target's `+0xa4` matches the HBA's
`ahit`. This is a source-layout inference pending compiled layout
verification, not a recovered factory DWARF record.

Restored the worker, delayed-work initialization/zero state, runtime-PM
predicate, suspend queue, system-suspend synchronous cancel, and resume
clear/asynchronous cancel in the primary `ufshcd.c`. The implementation uses
the Image's exact CPU and jiffy count. The candidate `ufshcd.c` SHA-256 is
`e04a40d06c34add7707c2923b5aff644a716c3502b7fea56c408527c3faf732a`;
`ufshcd.h` SHA-256 remains
`7547af2f1a99b07aa186f68d63d60a951950a014dd1a7f26917e31784ba9ea7c`.
The earlier worker-export lookup miss is superseded: its address was mapped
and the pre-existing Listing instructions were exported, rather than asking
Ghidra to synthesize a missing Function. No build/test/device/flash.

## Runtime-PM recheck suspend/resume caller CFG cross-check (2026-12-05)

Exported the pre-existing Listing instructions from the saved Ghidra project
read-only (`-readOnly -noanalysis`), without creating functions or changing
the project database. Exact stock ranges:

* `ufshcd_suspend`: VA `0xffffff8008c29a78..0xffffff8008c2a2f3`, Image
  offsets `0xba9a78..0xbaa2f3`, 543 instructions. Export:
  `ufshcd-suspend-stock-disassembly-20261205.s`, SHA-256
  `f7eb02d68cd264d374d18492fdcd1c71f240f333931f9d6bec0171a5853d1987`.
* PM wrappers, including `ufshcd_system_suspend` (`0xffffff8008c295f8`),
  `ufshcd_system_resume`, `ufshcd_resume` (`0xffffff8008c2a504`) and runtime
  PM entry points: `ufshcd-pm-wrappers-stock-disassembly-20261205.s`, SHA-256
  `373125d7494c2aa3ffe81b719cc96c259783615f64f1f2542dd0c342e82cf846`.

The caller CFG confirms these details against the reconstructed C:

* Suspend's runtime-PM path reads HBA `+0x988` (auto-BKOPS state), stores it
  to `+0x1031`, and consults `ufstw_need_flush(&hba->ufsf)` at
  `0xffffff8008c29ecc` only for requested link HIBERN8, or ACTIVE with
  `ahit & 0x3ff`. It skips the device-power transition while this latch is
  set, while still following the link transition/suspend path.
* The common suspend exit reads `+0x1031`; if set, it calls
  `queue_delayed_work_on(8, system_wq, hba+0x1038, 0x4e2)` at
  `0xffffff8008c29ff4`. This placement covers success and common error exits
  that reach the shared return, matching the source's common `out:` label.
* `ufshcd_system_suspend` calls `cancel_delayed_work_sync(hba+0x1038)` at
  `0xffffff8008c2963c` before PM-state checks, after null/powered guards.
* Resume checks `+0x1031` at `0xffffff8008c2aa4c`; only when set does it
  clear the byte and call `cancel_delayed_work(hba+0x1038)` at
  `0xffffff8008c2aa60`. The source was tightened to preserve this conditional
  call, rather than canceling unconditionally.

The worker and PM wiring are now source-restored and CFG-cross-checked. HBA
field offsets/names (`+0x988` and `+0xa4`) still depend on same-device donor
layout inference; final reconstructed struct/compiler layout and runtime
behavior are not proved. This closes only this delayed UFS runtime-PM path,
not full UFS parity or the boot audit. Current primary `ufshcd.c` SHA-256:
`02ad69df6f02ec173da02b7e957d5ee73b4f5b81e134970046d9bfc80b15c8dd`.
No build/test/device/flash.

## Compiler-measured HBA layout correction — 2026-12-05

The earlier inference above that the primary `ufshcd.h` gap restored the
factory `ufsf` base at `+0x10c0` was not correct. A syntax-only Clang 11
AArch64 record-layout probe under the resolved factory UFS feature gates
measures the current primary source as: `feature_layout_gap +0xfb8`, `ufsf
+0x1058`, `crypto_capabilities +0x13d0`, capability array `+0x13d8`, crypto
config register `+0x13e0`, crypto config pointer `+0x13e8`, and KSM `+0x13f0`.
Factory Image access offsets remain `+0x1030`, `+0x10c0`, and
`+0x1458/+0x1460/+0x1468/+0x1470/+0x1478`, respectively. The same probe
confirms three earlier anchors exactly: delay `+0x18e`, `inv_resp_work
+0x1e0`, and `ufs_stats.event +0x260`.

The full extracted record layout is
`ufs-hba-layout-clang11-20261205.txt`; probe source is
`ufs-hba-layout-probe-20261205.c`. The corrected UFS report has the exact
compiler invocation context, hashes and arithmetic deltas. This overrides the
prior source-only assertion that the padding already carried `ufsf` to the
factory offset. Do not treat crypto or delayed-work member access as ABI-safe
until the tail layout has been reconstructed; current `ufshcd.h` SHA-256 is
`7547af2f1a99b07aa186f68d63d60a951950a014dd1a7f26917e31784ba9ea7c`.

### Subsequent correction after restoring `ufs_dev_info` — 2026-12-05

The above compiler values describe the pre-correction primary tree. The
truncated `struct ufs_dev_info` has since been restored with its five missing
descriptor/model/clock-delay members, justified by existing primary call sites,
the same-device donor declaration, and the factory `auto_bkops_enabled` read
at `hba+0x988`. The updated compiler layout places that boolean exactly at
`+0x988`, while the remaining anchors are `feature_layout_gap +0xfd0`,
`ufsf +0x1070`, crypto capabilities/array/config/register/ksm at
`+0x13e8/+0x13f0/+0x13f8/+0x1400/+0x1408`. Raw output:
`ufs-hba-layout-clang11-after-dev-info-20261205.txt`, SHA-256
`0974453487a233970818cd93cb61af94eb4edb1ac011b97bb56908b201c276b8`.
Factory values remain `+0x1030`, `+0x10c0`, and `+0x1458..+0x1478`.

The feature-gap record itself compiles to `0xa0`, while the factory gap from
`+0x1030` to UFSF `+0x10c0` is `0x90`; its opaque `unknown_1090[0x30]`
currently accounts for 16 excess bytes. Before the gap, a separate `0x60`
remains unaccounted; after UFSF, another `0x20` remains before the factory
crypto fields. These are unresolved size deltas, not evidence identifying
specific fields. Do not treat any crypto member access as ABI-safe yet.

### Layout correction after opaque-span reconstruction — 2026-12-05

The preceding deltas are superseded for the two opaque spans before UFSF.
After measuring delayed work (`+0x1038`, timer `+0x1068`, object size `0x68`)
and the factory UFSF base (`+0x10c0`), the primary gap's opaque tail is now
`0x20` bytes, giving a compiler-measured `0x90` record. A separate
`unknown_fd0[0x60]` preserves the exact bytes from the end of current
`bsg_queue` at `+0xfd0` to the factory latch at `+0x1030`. Clang 11 confirms
the latch, delayed-work, timer, and UFSF offsets all match the Image.

Crypto remains misaligned after UFSF: current offsets are
`+0x1438/+0x1440/+0x1448/+0x1450/+0x1458` for capabilities, capability
array, config register, config pointer, and KSM, respectively; the factory
uses `+0x1458/+0x1460/+0x1468/+0x1470/+0x1478`. The remaining `0x20` must be
located among the UFSF/SKHPB tail fields using Image references. The explicit
opaque pre-latch region restores size only; it does not identify semantics.
Raw layout:
`ufs-hba-layout-clang11-after-fd0-gap-restore-20261205.txt`, SHA-256
`1f27398a646b3be0248788bf7659e1c1c5a3d04d4d002fa353fcc915c60c317f`.

### Superseding correction: SKHPB tail aligned — 2026-12-05

The preceding statement that the post-UFSF `0x20` still needed to be located
is superseded by direct Image access evidence. Factory SKHPB references prove
`skhpb_lup +0x1398` (eight pointers), `skhpb_eh_work +0x13d8`,
`skhpb_quirk +0x1408`, and the eight-entry SCSI-device array at `+0x1418`;
the factory crypto block begins at `+0x1458`. The reconstruction now inserts
an explicitly opaque `0x20` region immediately before the SKHPB pointer table
and compiler-measures all these anchors at exact factory offsets. No semantic
identity is claimed for the opaque bytes. Function addresses, instruction
evidence, source/layout hashes and the exact warning are in
`ufs-mtk-probe-image-source-closure-20261204.md`, section “SKHPB HBA tail
aligned to factory Image”. This closes only the measured tail-size delta;
full UFS/config/source and boot parity remain open.

### Additional superseding SKHPB detail — 2026-12-05

The issue flag is at HBA `+0x1390`, not `+0x1370`. That earlier report's
identification of `+0x1370..+0x138f` as an unknown source span has since been
superseded: these bytes are the tail of `skhpb_init_work` (`delayed_work`,
size `0x88`) beginning at `+0x1308`. Factory `skhpb_issue_req_dev_ctx`
stores to `+0x1390`, reads the LU's `hba` pointer at `+0xa48`, and uses its
`lun +0xa40` to index the HBA SCSI LU table at `+0x1418`. Factory suspend
directly anchors per-LU work at `+0x80` (delayed), `+0x108` (delayed), and
`+0x190` (regular), with opaque size spans between the latter members. The
current primary headers and exact-config syntax-only layout agree at these
offsets. Detailed evidence, source hashes and disassembly artifact are in the
main UFS closure report's “Superseding correction: issue flag and per-LU work
offsets” section. Opaque bytes remain unnamed; the broader boot audit remains
open.

### UTMRD issue helper restored in primary core (2026-12-05)

Factory `__ufshcd_issue_tm_cmd` at `0xffffff8008c28958` (Image+`0xba8958`)
was exported read-only from the persistent Ghidra project to
`ufshcd-tm-helper-stock-pseudocode-20261205.c`. Its exact parameters are
`x0=hba`, `x1=caller UTMRD *`, `w2=tm_function`. It searches/claims a free
slot (`hba+0x148`, bound `hba+0xd0`), assigns task tag `nutrs+slot` into the
request header, copies all 0x50 bytes into the DMA UTMRD, invokes setup vop
(`vops+0x60`), sets outstanding state and rings MMIO `+0x78`. On timeout it
clears the task request and returns `-ETIMEDOUT`; on completion it copies the
full 0x50-byte response back and returns zero independently of OCS. In both
cases it clears outstanding state, calls completion vop (`vops+0x68`) with
error status while holding host lock, clears condition/slot, wakes waiters,
and releases the HBA. This matches the bounded factory disassembly and the
same-device BL8000 candidate helper.

Restored that helper and the candidate's descriptor-building
`ufshcd_issue_tm_cmd()` wrapper in primary `ufshcd.c`, added the inline
`ufshcd_vops_compl_task_mgmt()` dispatch in `ufshcd.h`, and removed the now
unused generic `ufshcd_task_req_compl()` / `ufshcd_get_tmr_ocs()` route. This
also restores the vendor completion callback used to toggle the MTK broken
Auto-Hibern8 workaround around task management.

The raw-UPIU symbol `ufshcd_exec_raw_upiu_cmd` is present in factory kallsyms at
`0xffffff8008c28174` and its saved caller disassembly is
`ufshcd-raw-upiu-tm-caller-stock-disassembly-20261204.s`. The current primary
tree still lacks that API and its UTRD-backed raw-command path. A read-only
Ghidra export by address/name did not resolve a function object for this symbol
in the saved program, so its body is not considered source-closed. Continue
with the bounded disassembly/candidate comparison and restore that API and its
header declaration before claiming the full factory UFS command surface.

Static reconstruction only; no build/test/device operation.

### Primary-tree re-inventory and storage Kconfig closure — 2026-12-05

The earlier inventory statements that the primary reconstruction lacks the
block inline-crypto source set and MTK UFS sources are stale. A fresh check
found the full block-crypto files already present in primary and byte-identical
to the same-device candidate: `block/blk-crypto.c`,
`block/blk-crypto-fallback.c`, `block/bio-crypt-ctx.c`,
`block/keyslot-manager.c`, `block/blk-crypto-internal.h`, and public headers
`blk-crypto.h`, `bio-crypt-ctx.h`, `keyslot-manager.h`. The primary tree also
contains the UFS core, MediaTek variant, PHY, HPB, TW and SKHPB source paths.
This corrects the older inventory; full function-by-function parity remains
unreviewed.

Updated primary `arch/arm64/configs/bl8000_initramfs_defconfig` with the
factory-configured Android storage stack: inline block crypto and fallback,
SCSI/UFS MediaTek + FEATURE/HPB/TW/SKHPB/crypto, MTK UFS PHY, Device Mapper,
crypt/verity/FEC, ext4 and f2fs, fscrypt and inline fscrypt. Kconfig dependency
resolution exposed and fixed two non-obvious parents: `MD` and
`BLK_DEV_DM` (required by crypt/verity); ext4 encryption is enabled by
`EXT4_ENCRYPTION`, while `EXT4_FS_ENCRYPTION` is derived. Final resolved
`/tmp/bl8000-ufs-storage-config-review-20261205/.config` SHA-256 is
`3b977a4ade8ee8ff085008b9625479fa685fe17d776fd9df810fee5ba19f47a6`.
All listed storage selectors resolve to `y`, including `DM_CRYPT`,
`DM_VERITY`, `DM_VERITY_FEC`, `EXT4_FS_ENCRYPTION`, `F2FS_FS_ENCRYPTION` and
`FS_ENCRYPTION_INLINE_CRYPT`, matching the captured stock `.config` for these
selectors. This was Kconfig resolution only (`bl8000_initramfs_defconfig`,
`olddefconfig`); no kernel objects or Image were built and no tests/device/
flash/reboot actions were performed. This closes a config hole, not the boot
audit or storage source parity.

### Superseding correction: raw-UPIU API and UTRD task wrapper restored — 2026-12-05

The prior statement that primary still lacked `ufshcd_exec_raw_upiu_cmd` is
superseded. Restored the same-device candidate API and its internal
`ufshcd_issue_devman_upiu_cmd()` path in primary `ufshcd.c`, and added the
public declaration to primary `ufshcd.h`. The UTRD branch reserves the device
command tag, writes the raw request, dispatches transfer vops, waits for the
response, copies response/optional descriptor payload, and releases the tag;
NOP and QUERY requests hold the HBA and `dev_cmd.lock`. The task branch zeroes
a local UTMRD, copies the request, calls the newly restored factory-matched
`__ufshcd_issue_tm_cmd`, preserves its timeout/OCS return behavior, and copies
the task response on successful OCS.

Direct Image evidence remains the bounded raw-UPIU/caller listing
`ufshcd-raw-upiu-tm-caller-stock-disassembly-20261204.s` plus the seven-argument
symbol record (`ufshcd_exec_raw_upiu_cmd` VA `0xffffff8008c28174`); Ghidra's
saved program has no function object for the raw symbol, so the body comparison
uses that disassembly and same-device implementation rather than decompiler
pseudocode. The bounded instruction path confirms local UTMRD zeroing, call to
helper at `0xba8958`, timeout special case, OCS check and 32-byte response
copy. No claim is made here that every instruction in the UTRD path or all
external module callsites has been exhaustively matched. No build/test/device
operation.

Primary-tree impact: `drivers/scsi/ufs/ufs_bsg.c` already calls
`ufshcd_exec_raw_upiu_cmd()` for QUERY, NOP_OUT and TASK_REQ messages. Restoring
the missing declaration/definition therefore closes a concrete source-level
linkage hole in the active UFS BSG path; the call signature matches the
factory seven-argument ABI. This does not close BSG input-validation or full
factory parity beyond the audited UPIU paths.

### Raw-UPIU caller disassembly reconciliation (2026-12-05)

Re-read the retained Image disassembly at `0xba8174` in
`ufshcd-raw-upiu-tm-caller-stock-disassembly-20261204.s` against primary
`ufshcd.c:6177`. This gives direct ABI evidence: `x0=hba`, `x1=req_upiu`,
`x2=rsp_upiu`, `w3=msgcode`, `x4=desc_buff`, `x5=buff_len`, and `w6=desc_op`.
The function dispatches `msgcode=0x16` to NOP_OUT, `0x4` to TASK_REQ, zero to
QUERY_REQ, and rejects other values with `-EINVAL`. For task requests it
extracts `MASK_TM_FUNC` from request header dword 1, initializes the local
0x50-byte UTMRD (INT_CMD and invalid OCS), copies the 32-byte request, calls
`__ufshcd_issue_tm_cmd` at `0xba8958`, returns immediately on `-ETIMEDOUT`,
checks the response OCS low nibble, and copies 32 response bytes only on
success. Primary source matches those directly observed branches.

The UTRD branch is substantially larger than the restored source helper alone:
Image allocates a free device-command tag from the request bitmap, checks the
slot/command state, prepares its LRB and UTRD, sets command type according to
UFS version, encodes the tag in request dword 0, builds PRDT/descriptor state,
copies the UPIU, optionally copies a WRITE_DESC payload, issues barriers and
the vendor transfer setup/send callbacks, waits, then handles completion and
response/READ_DESC data. The active source's corresponding
`ufshcd_issue_devman_upiu_cmd()` path appears structurally consistent, but its
whole CFG, callback/error cleanup, and post-wait branches have not yet been
exhaustively reconciled against the remaining Image range through function
exit (`0xba8958`). Therefore record UTRD as partial semantic closure, not
instruction-complete parity. Exact UFS HBA offsets used by this routine remain
subject to the separately documented exact-config layout and Image anchors.

Additional branch details from the saved range through `0xba88e8`: source
request `desc_op==WRITE_DESC` copies `*buff_len` bytes after the 32-byte UPIU
and clears the input length; completion is waited for with the `0x5dc` (1500
ms) timeout, after which the response UPIU is copied regardless of wait result.
For `READ_DESC`, Image extracts the response segment length from response
dword 2; if caller capacity is smaller it returns `-EINVAL`, otherwise copies
the descriptor and writes back its length. Tag is released, waiters are woken,
device-command mutex and UIC mutex are unlocked, and HBA hold is released.
The primary helper has corresponding operations. The unusual timeout behavior
(response consumed after wait regardless) and opaque vendor callbacks deserve
their own exact source-vs-instruction pass before declaring this routine
closed. The Image also contains the device-specific post-doorbell
`has_ufshci_perf_heuristic` callback and conditional timing/MMIO path described
below; this lies outside the short reconstructed helper and must be attributed
before claiming full semantic closure.

Function extent for future address-based review: entry
`0xffffff8008c28174` (Image+`0xba8174`), main return at Image+`0xba88e8`,
with out-of-line warning/CFI fragments through `0xba8954`; the next KALLSYMS
function, `__ufshcd_issue_tm_cmd`, begins at `0xffffff8008c28958`
(Image+`0xba8958`). The transfer path directly observes these HBA members:
`lrb +0xa8`, `lrb_in_use +0xb0`, `outstanding_tasks +0xb8`,
`outstanding_reqs +0xc0`, `nutrs +0xcc`, `vops +0xd8`,
`uic_cmd_mutex +0x8f0`, device-command completion `+0x910`,
tag waitqueue `+0x918`, and `dev_cmd.lock +0xc18`; UFS HBA offsets are taken
from the current exact-config layout file and the matching Image accesses.
Per-LRB stride observed in code generation is `0x90`; the source layout pass
must continue to validate each member offset independently. These facts are
address/field evidence, not proof of every callback's identity or signature.

### Factory perf-heuristic guard, callback, and target branch

The raw-UPIU range includes a conditional path after the transfer doorbell and
before `ufshcd_wait_for_dev_cmd()`. At Image+`0xba8760` it loads
`hba->vops->has_ufshci_perf_heuristic` (vops slot `+0xd8`), validates the CFI
target, and calls it with `hba`. The callback itself is bounded at
`0xffffff8008c51cbc` / Image+`0xbd1cbc`; saved listing
`ufs-mtk-has-perf-heuristic-stock-disassembly-20261205.s` (SHA-256
`04c5bf994e14e586b61433a1cd5b3147f7a2caf747aeb638ca298e4f6f527f0f`) shows it reads
`hba->priv` at `+0xe0`, then the host config pointer, then returns config
`quirks` bit 1. This agrees with active `ufs_mtk_has_ufshci_perf_heuristic()`.

If the callback returns true and `hba+0x1480` (exact-config field
`ufs_mtk_qcmd_r_cmd_cnt`) is nonzero, Image writes `0xa2` to MMIO `+0x22c0`,
polls MMIO `+0x22c8` for `(value & 0xfc00)==0x8800`, applies a bounded timing
loop, and may log a timeout. The callback's target data object
`ufs_mtk_mt8183_cfg` at Image+`0x1a8de30` has first u32 `0x5`; the audited
callback returns only bit 1, so it returns false for this factory match and
the entire timing/MMIO branch is skipped on BL8000. This agrees with the
MT6877 quirk selection recorded in the MTK probe report. The alternative
true-branch behavior is present in the Image but has not been fully mapped to
an active source helper; keep that source-closure item open even though the
factory config makes it unreachable.

The REA CLI import with the explicit raw/AArch64 target and compatible Ghidra
12.1.4 was still running in command session 28330 at the last poll; no
decompiler result has been received yet. Continue polling that existing
session, do not launch a duplicate import. Static analysis only; no build,
test, device, flash, boot, or reboot operation.

Superseding import status: command session 28330 has now exited with
`execution_failure`. Its Ghidra log shows import of the exact 32,860,160-byte
factory Image at base `0xffffff8008000000`, but the REA bridge failed before
analysis results were returned while binding its Unix-domain socket. The
precise bind cause is not available in the retained log. No pseudocode was
produced.
The direct REA request for this procedure then timed out at the Codex client
450-second deadline without a provider result; it is not evidence that the
function was absent. REA `doctor` subsequently reported Ghidra 12.1.4/JDK
healthy. A fresh standalone CLI request is now running as command session
72927 reached the 900000-ms startup limit and exited with `provider_timeout`;
its diagnostic JSON is retained as
`ufshcd-raw-upiu-stock-ghidra-attempt1-timeout-20261205.json`. After
`binary_session` showed no pending cleanup, the REA runtime startup limit was
raised to 1800000 ms per its remediation. A new standalone CLI import is
running as session 36797 with log `/tmp/rea-ghidra-L3gysS/ghidra.log`. At the
latest check whole-image analysis was in progress and output remained empty;
poll this session and do not start a duplicate. The saved bounded disassembly
remains usable independent evidence.

### Ghidra raw-UPIU pseudocode request disposition (2026-12-05)

CLI session 36797 completed, but its saved JSON
`ufshcd-raw-upiu-stock-ghidra-pseudocode-20261205.json` is **not evidence for
`ufshcd_exec_raw_upiu_cmd`**. Although the request parameter names VA
`0xffffff8008c28174`, returned pseudocode begins at
`FUN_ffffff8008c2790c`, with MTU3 USB EP0 state/register logic and body labels
ending near `0xffffff8008c281d4`. This is a wrong containing-function/body
resolution (the requested VA lies inside that reported body); do not use that
pseudocode to infer UFS semantics or retain it as target-function source.
An address-by-symbol REA retry against the Image timed out at the Codex client
450-second deadline without a provider result. No unchanged retry was started.
The saved pseudocode artifact is retained as diagnostic evidence of the
misresolution; direct bounded Image disassembly plus exact source comparison
remain the valid basis. The UTRD path and alternative perf true-branch remain
open static source-closure items.

### Clock-scaling inline path and factory field reconciliation

The saved UTRD range has a post-doorbell block at Image+`0xba8584` that first
looked like unrepresented instrumentation. Exact HBA layout plus active
`ufshcd_clk_scaling_start_busy()` resolves it: `+0xb28=caps`, `+0xb38=
clk_scaling.active_reqs`, `+0xb40=tot_busy_t`, `+0xb48=window_start_t`,
`+0xb50=busy_start_t`, `+0xb98=clk_scaling.workq`, `+0xbd0=
clk_scaling.resume_work`, `+0xc00=is_allowed`, `+0xc01=is_busy_started`, and
`+0xc02=is_suspended`. The adjacent check at `+0xa0` is
`pm_op_in_progress`. Bit 2 of `caps` is `UFSHCD_CAP_CLK_SCALING`.

Observed branch behavior agrees with the active helper: increment
`active_reqs`, queue `resume_work` when the count transitions from zero and
clock scaling is allowed/not in a PM operation, initialize the window and
busy counters if `window_start_t` is zero, acquire `ktime_get()` for
`busy_start_t`, and set `is_busy_started`. The timestamp at LRB `+0x68` and
`compl_time_stamp` reset are likewise covered by inline
`ufshcd_send_command()`. Therefore this block is not a source parity gap; the
earlier claim that it was unrepresented is superseded by this field-layout
reconciliation. It is separate from the still-open
`has_ufshci_perf_heuristic` true branch at `0xba8610`/`0xba8760`.

The direct source correspondence for the ordinary command body is now bounded
as follows: factory allocates from `lrb_in_use` using `nutrs` and waits on
`dev_cmd.tag_wq`; chooses `lrb[tag]` at stride `0x90`; checks the existing
command pointer; initializes command fields and selects command type from
UFSHCI version; stamps tag into request dword 0; runs request-header prep and
copies the UPIU; appends WRITE_DESC bytes; clears the response; stores the
completion pointer; issues barriers, vendor `setup_xfer_req(hba, tag, false)`
and the transfer doorbell under host lock. It then waits for 1500 ms but
ignores the wait return, copies the response unconditionally, optionally
validates/copies READ_DESC bytes, releases the tag, wakes tag waiters, and
unwinds clock-scaling/UFS holds and locks. Active C matches these major
operations, including the unusual ignored-wait-result behavior. Timestamp and
clock-scaling inline blocks match `ufshcd_send_command()` and
`ufshcd_clk_scaling_start_busy()` after exact field-layout reconciliation.
The perf-heuristic true branch still has no source counterpart; although
unreachable with target quirks `0x5`, it is a source-parity gap. Do not mark
the raw-UPIU function instruction-complete until that branch and all
remaining exit/error branches are mapped to source and exact evidence.

### Factory UFSHCI DATAIN heuristic source reconstruction (2026-12-05)

Completed the alternative true-branch reconstruction in primary
`drivers/scsi/ufs/ufshcd.c`, immediately after the transfer doorbell and before
the 1500-ms devman completion wait. Factory sequence at Image+`0xba8644`:
call `ktime_get()`; write `0xa2` to `hba->mmio_base + 0x22c0`; read
`+0x22c8`; while `(status & 0xfc00)==0x8800`, repeatedly read time/status up
to 10,000 us; if the status remains `0x8800` after the timeout, emit
`dev_err(hba->dev, "%s: wait DATAIN timeout", "ufshcd_send_command")`.
The guard is the already mapped vops slot `hba+0xd8` callback
`has_ufshci_perf_heuristic(hba)` plus nonzero qcmd-read count `hba+0x1480`.
Call ABI is `x0=hba`; the callback returns bool. MMIO and timing operations
are present only under that guard.

The source implementation expresses the Image's `0x989a67`/`0x989a68`
nanosecond thresholds as `ktime_to_us(delta) <= 10000` / `> 10000`, and uses
the existing `ufshcd_readl`/`ufshcd_writel` accessors. Exact Image string
addresses resolve to `%s: wait DATAIN timeout` at Image+`0x175d06c` and
`ufshcd_send_command` at Image+`0x18094fc`. Factory config object's quirks
word is `0x5`; the callback tests bit 1 and therefore returns false for this
device. This reconstructed branch is source-covered for parity, but its
runtime path is not observed on BL8000 and no build/compile/runtime validation
was run. Kernel source hash after the edit:
`849704b94d0df214eef3b782c4a4eaac7e8a50f04a5ec1b89b44d9b95859bcbd`.

## Superseding correction: HBA fatal-recovery latch field map — 2026-12-05

Older paragraphs above that leave the `+0x1030` latch and adjacent PM bytes
unnamed are superseded for the currently measured primary layout. Exact-config
Clang 11 record layout places `feature_layout_gap` at HBA `+0x1030`; the record
is `0x90` bytes and ends at the Image-anchored `ufsf` base `+0x10c0`. Its
compiler-measured members are:

| HBA offset | Primary member | Factory Image behavior |
|---:|---|---|
| `+0x1030` | `invalid_response_latch` | Fatal completion sets it; `ufshcd_check_errors` uses it to select `inv_resp_work`; successful recovery clears it. |
| `+0x1031` | `rpm_dev_flush_recheck_pending` | Suspend/resume uses it to defer/recheck device flush state and conditionally queue/cancel the delayed work. |
| `+0x1032..+0x1037` | `unknown_1032[6]` | No field semantics assigned. |
| `+0x1038..+0x10bf` | `rpm_dev_flush_recheck_work` | Factory PM paths queue/cancel the work at `+0x1038`; its timer is at `+0x1068`, matching the exact-config `delayed_work` layout. |

Compiler record output:
`ufs-hba-layout-clang11-after-skhpb-gap-restore-20261205.txt`, SHA-256
`804268bcaa73a35844f6421e476e59637f57fdb505496e38169889c09f648449`.
Factory access evidence is in the saved `ufshcd_init`,
`__ufshcd_transfer_req_compl`, `ufshcd_check_errors`, suspend/resume and
invalid-response-handler listings/pseudocode referenced above. This closes
the measured member identity/offset slice for this span, not every possible
writer, full HBA layout parity, source/compiler identity, runtime execution or
the global boot audit. No source edit/build/test/device/boot/flash was needed.

### Raw-UPIU caller semantic-closure status (2026-12-05)

Reconciled the complete bounded function range `0xba8174..0xba8954` (main
return `0xba88e8`) against active `ufshcd.c:6095..6249` and exact HBA layout.
The seven-argument ABI, NOP/QUERY/TASK dispatch, default errno, task OCS and
timeout exits, tag allocation and LRB setup, version-based command type,
request UPIU/optional descriptor serialization, completion-pointer setup,
host-lock/vops/doorbell section, clock-scaling start-busy inline, optional
MTK DATAIN heuristic (now reconstructed above), fixed 1500-ms wait with its
return deliberately ignored, response copy, READ_DESC capacity/success/error
branches, tag release/wakeup, lock/clock/HBA unwind, and stack-canary return
are represented by the active C source. The direct Image listing and exact
layout resolve the previously open inline blocks and exit/error paths.

Disposition: **semantic source closure for this caller is complete from the
available static evidence**. This does not claim matching machine code,
instruction-for-instruction compiler output, or runtime execution; those are
deferred until the user's boot-audit hold permits building/testing. The
unresolved identity of unrelated callee internals does not change this
function's observed call order/arguments. Factory Image pseudocode JSON noted
above remains excluded as a wrong-function result. Source hash after the
closure edit is
`849704b94d0df214eef3b782c4a4eaac7e8a50f04a5ec1b89b44d9b95859bcbd`.
