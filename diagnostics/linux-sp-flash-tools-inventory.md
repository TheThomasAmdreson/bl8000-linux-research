# Linux SP Flash Tool archives: inventory

Inspection date: 2026-11-22

Archives found in `/home/Twin/phone/blackview/`:

| Archive | Main executable | Platform | Readback evidence | DA/auth files |
|---|---|---|---|---|
| `SP_Flash_Tool_v5.2228_Linux.zip` | `flash_tool` | ELF64, x86-64 | Includes `readback_ui_bak.xsd` and `rb_without_scatter.xml` | Includes its own DA files (`MTK_AllInOne_DA.bin`, `DA_PL.bin`, `DA_SWSEC.bin` and CRYPTO20 variants). No separate auth/cert file found. |
| `SP_Flash_Tool_v6.2228_Linux.zip` | `SPFlashToolV6` | ELF64, x86-64 | Includes `readback_ui_bak.xsd`; its schema lists UFS regions (`UFS-LUA0/1/2`) | No separately named DA, auth, or cert file found in the archive. |

SHA-256:

- v5: `18b11eed341fd57feb7fbc58a7b8eb93429bacc7d25a993878af8a0b6e98df10`
- v6: `1f063c41bb199e39e0b22082a0a369f3078e2fcd048af7aba02f0d9b5d06ba64`

## Existing Windows-package DA candidates

The previously inspected Windows SP Flash Tool Selector v1.2136 archive contains and has already had these DA files extracted to `tools/sp-flash-tool-selector-1.2136/`:

- `MTK_AllInOne_DA.bin` — SHA-256 `1b730d7f8c120fe8b79e9603934a8caf1aaadbef232fea72b70afbe57175d417`; its strings identify DA build v3.3001 (2021-09-05) and include MT6877 markers.
- `DA_PL.bin` — SHA-256 `44d8a064d4ae2952f43875e11f68e81480ff483e7ef72785223c999a306ad8d7`.
- `DA_SWSEC.bin` — SHA-256 `eb183edb99370b96f8baa7c818bc40623dfc1d8a7e0f11571498b396b477e2f6`.
- The archive also has `DA_PL_CRYPTO20.bin` and `DA_SWSEC_CRYPTO20.bin`.

These DA binaries are payloads that can be supplied by a host tool, but this does not establish that either Linux SP Flash Tool accepts them or that the locked 2025 BL8000 will authenticate them. The Linux v5 archive's own DA binaries are different files (different sizes and SHA-256 hashes). The previous read-only mtkclient probe with the Windows-bundle `MTK_AllInOne_DA.bin` did not complete a handshake or read GPT; logs recorded a brief BROM-to-preloader enumeration and `Couldn't get device configuration`.

## Notes for BL8000

- Both archives contain Linux x86-64 executables, so their architecture matches this host.
- The v5 `rb_without_scatter.xml` is only an example: it hardcodes `MT6755`, `EMMC`, and old partition names. Do not use it as the BL8000 readback configuration; this phone has MT6877 and UFS.
- The v6 archive has a `write_efuse.xml` example. Do not use that action. The archive also contains `read_efuse.xml`; neither efuse operation has been attempted.
- A Readback schema/template is evidence that the tool has a readback configuration format, not evidence that it can authenticate to this locked BL8000 or read its protected storage. Neither the Linux v5 DA files nor the Windows-bundle DA candidates are confirmed compatible; the latter have an MT6877 marker, but the previous handshake probe failed.
- Neither application was launched and no archive contents were extracted in this inspection.
- USB access could not be checked from this execution environment: `adb` could not start because `/dev/bus/usb` is absent here (`Failed to open bus directory`). This does not establish the phone's current USB mode.

## Suggested next safe step

If proceeding, inspect whether the Linux v5 UI accepts the already extracted Windows-bundle DA as a custom DA. Then configure Readback only for explicitly selected partitions and verify every selection before starting a transfer. Do not select Download, Firmware Upgrade, Format, or Write EFUSE. BL8000-specific DA/auth compatibility still needs to be established before attempting a read.
