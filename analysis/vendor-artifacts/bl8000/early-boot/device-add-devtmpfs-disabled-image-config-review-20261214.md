# Factory `device_add()` devtmpfs branch — Image/config/source review

## Factory Image evidence

Factory Image `analysis/vendor-artifacts/bl8000/vendor-4.19.Image` SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Reused the complete indexed `device_add()` export at
`0xffffff800887fad0`; its raw/pseudocode evidence is
`device-add-image-evidence-20261213.json`, SHA-256
`32e5f5f74686c830da2f2c0ec81be204866242a9b0eace90a1465d23b787ba25`. No new
Ghidra export was needed.

At `0xffffff80088800c8–0xffffff80088800d0`, Image tests `MAJOR(dev->devt)`.
For a nonzero major, it creates `dev_attr_dev`, then creates the selected
`/dev` sysfs link at `0xffffff8008880184`. Link failure removes the already
created `dev_attr_dev` at `0xffffff80088801a8` and joins the PM/device unwind.
On successful link creation, the zero-return branch at `0xffffff8008880188`
continues directly at `0xffffff80088801b4` into bus notifier handling. There
is no `devtmpfs_create_node()` call in this compiled Image path between link
creation and notification. The full factory KALLSYMS table (168,096 symbols)
also contains no `devtmpfs_create_node` or `devtmpfs_delete_node` symbol; the
focused query is retained in
`device-add-devtmpfs-kallsyms-lookup-20261214.txt` (SHA-256
`d95c98b100f51eb7702f84c7bb1b486178bb8eda0fbf06803bbc3914be5f8c9f`).

## Config provenance and active-source delta

The saved stock boot capture's `identity.txt` identifies the running kernel as
`4.19.191+ #1 SMP PREEMPT Mon Jan 8 11:37:06 CST 2024`; the factory Image's
embedded `linux_banner` has the same full version/build/compiler string. The
capture README identifies it as the running stock kernel. The adjacent captured
`kernel-config.txt` says `# CONFIG_DEVTMPFS is not set`. Identities and hashes:

- `diagnostics/android-stock-boot-20261130/identity.txt`:
  `67b6f218830d51ada5d3c4a1beb2a81c7383ccc592d27cb0db8ce0116781a861`;
- `diagnostics/android-stock-boot-20261130/kernel-config.txt`:
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.

This is the same stock build identity as the Image, rather than the unrelated
#103 attempt. Independently, compiled Image control flow already establishes
that the devtmpfs create call is absent. The active source's config header
provides a direct explanation: `include/linux/device.h:1410–1417` declares
the real create/delete functions only under `CONFIG_DEVTMPFS`; otherwise both
are inline no-op stubs returning zero. However, the active
`bl8000_initramfs_defconfig` had `CONFIG_DEVTMPFS=y`, which causes the
`drivers/base/core.c:2604` call to remain and diverges from this factory
branch. The active defconfig is the source selector being corrected here;
no generated config was produced.

Changed only `arch/arm64/configs/bl8000_initramfs_defconfig` from
`CONFIG_DEVTMPFS=y` to `# CONFIG_DEVTMPFS is not set`. This restores the
factory-Image-observed no-op branch and matches the captured stock config.
The correction is supported by both exact Image code and the stock-build
config capture. The resulting `arch/arm64/configs/bl8000_initramfs_defconfig`
SHA-256 is `303b7672dc2b60da68888eb0e5c029efa6cb88300dac4d1173cef1a19c322e28`.
`CONFIG_DEVTMPFS_MOUNT` is not separately selected in this defconfig, and no
generated config was produced. No build, test, config generation, device
action, boot, or flash was performed.

## Limits

The Image's missing call plus missing KALLSYMS names establish no linked
devtmpfs create/delete helpers and the observed `device_add()` branch. The
stock config capture's banner match supports build identity; it is not itself
a cryptographic relation between a config file and Image bytes. This review
does not claim runtime major-number values, `/dev` contents, or behavior for a
particular device. MTU3's source allocation path sets `devt` to zero, so its
ordinary `device_add()` path skips the entire major-number block regardless
of this option. The change instead restores the generic factory behavior for
devices with a nonzero major.
