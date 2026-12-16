# MT6877 clock shutdown parity audit — 2026-11-29

## Evidence

- Vendor kernel image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Stock Alpine runtime log: `diagnostics/acm-current-dmesg-20261129.txt`.
- Candidate #112 pstore: `diagnostics/pstore-console-after-clk-ignore-test-20261129.txt`; last 100 lines: `diagnostics/pstore-console-tail-usb112.txt`.
- LK/PL reset dump after #113: `diagnostics/fastboot-pllk-usb113-clock-bypass-20261129.txt`.
- Addressed disassembly is saved beside this report in `analysis/vendor-artifacts/bl8000/clock-evidence/`.

## What the binaries and logs show

The stock runtime completes `clk_disable_unused` at 2.004653 s. Candidate #112 enters the same initcall at 1.157612 s, prints 19 mux-disable callbacks, and never prints the initcall return before the console record stops. Its last nonignored mux callback is `dsp4_sel`; candidate #112 had only `ccu_sel` marked `CLK_IGNORE_UNUSED`, so it still attempted to gate `dsp4_sel`.

Comparing callback names from the two runtime logs gives 7 common disabled clocks and 13 clocks disabled only by #112:

`aud_1_sel`, `aud_engen1_sel`, `aud_engen2_sel`, `audio_h_sel`, `cam_sel`, `ccu_sel`, `disp_pwm_sel`, `dsp4_sel`, `img1_sel`, `mdp0_sel`, `msdc30_1_sel`, `msdc50_0_sel`, `venc_sel`.

The vendor Image clock-table decode records flags `0x4` (`CLK_SET_RATE_PARENT`) for these mux descriptors, without `CLK_IGNORE_UNUSED`. Thus the stock kernel leaves them on through registered consumers/reference counts; the reduced candidate profile omits consumers and treats the same hardware clocks as unused. This is an observed runtime difference, not proof that each clock alone caused the reset.

Disassembly of stock `clk_disable_unused` / `clk_disable_unused_subtree` and candidate equivalents shows the same essential walk: traverse root and orphan clock trees, inspect enabled/reference state, then dispatch the provider's `disable_unused`/`disable` callback. Both stock and candidate `mtk_clk_mux_disable` paths reach `regmap_update_bits_base` to gate a mux. Candidate #112's log stops after entering the callback for `dsp4_sel`; the logs do not reveal whether the last MMIO operation itself returned.

The #113 PL/LK dump reports `wdt_status=0x400`, `fiq_step=0x44`, `exp_type=0x6` and abnormal boot. That supports a watchdog-triggered reset after an abnormal/hung boot. It does not identify LK as the source of the hang. The readable pstore after restoring Alpine still identifies #112, so there is no fresh pstore evidence confirming how far #113 ran; its visible screen glitch alone is not treated as proof.

## Candidate #114

The builder now marks only the 13 stock-kept mux descriptors with `CLK_IGNORE_UNUSED`. It restores the normal default (`clk_ignore_unused` is false), so the rest of the shutdown pass remains active. This is a bring-up compatibility measure for consumers omitted from the current minimal profile, not a claim that the vendor descriptors themselves have that flag.

Image: `build/independent-kernel110-platform-base/boot/bl8000-independent-usb114-stock-clock-retention-heartbeat.img`

SHA-256: `ba0e357110c705d27459b49aa19f6697f90bfb24cfed64bddb6d5ed71f1a1dbc`

Build-time assertions confirm kernel version `4.19.191-bl8000-usb114-stock-clock-retention-heartbeat`, build `#114`, the 13 targeted flags, and the early `/init` heartbeat in the initramfs. Runtime confirmation is still required: the next pstore should show the clock pass returning and `BL8000_USB110 heartbeat` appearing before any statement that #114 boots further.
