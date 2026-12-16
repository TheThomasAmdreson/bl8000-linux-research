# Factory FunctionFS request-matching callback — 2026-12-05

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
`ffs_func_req_match` occupies
`0xffffff8008cf153c..0xffffff8008cf15e8` (`0xac` bytes). Its CFI thunk at
`0xffffff80092538f8` contains `0x17ea7711`, a direct branch to the body.
Exact listing: `ffs-func-req-match-stock-disassembly-20261205.s`.

Source authority: active `f_fs.c::ffs_func_req_match(struct usb_function *f,
const struct usb_ctrlrequest *creq, bool config0)`.

- If `config0` is true (incoming `w2` bit 0), require
  `FUNCTIONFS_CONFIG0_SETUP` (user flag bit 7); otherwise return false.
- Mask `bRequestType` with `USB_RECIP_MASK`. Interface recipient reverse-maps
  the low-byte interface index through the signed interface table and matches
  only if found. Endpoint recipient masks the index to the endpoint-number
  nibble, reverse-maps it, and matches only for a nonzero result.
- Other recipients match only when `FUNCTIONFS_ALL_CTRL_RECIP` (flag bit 6) is
  set.

Image checks and return behavior agree with the source: `w0` is boolean, the
negative map result produces false, and a mapped interface/endpoint returns
true. The function only decides whether the FunctionFS setup callback should
claim the request; handling and event publication are covered separately in
`functionfs-control-request-setup-review-20261205.md`. No build, test, flash,
boot, reboot, or device operation was performed.
