# Factory USB2/USB3 T-PHY static source-path closure

Date: 2026-12-12

## Boundary and inputs

This closes the required T-PHY source/control-flow path for the authenticated
factory USB node and its two PHY children at bounded Image/source-semantic
scope. It does not claim all T-PHY-supported SATA/PCIe behavior, compiled
object byte identity, or successful runtime probe/provider registration.

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory config SHA-256:
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`;
  selects `PHY_MTK_TPHY=y` and built-in synchronous USB driver registration.
- Authenticated merged factory FDT SHA-256:
  `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.
  MTU3 references USB2/type 3 and USB3/type 4 as direct children of the
  enabled generic T-PHY provider; both children have no `phy-supply`.
- Active source hashes at this review:
  `drivers/phy/mediatek/phy-mtk-tphy.c`
  `cff7159b8a22d3ec71f22131c2ecd71bbb794b1bd5890c6a7edb063cc6256a1d`,
  `drivers/phy/phy-core.c`
  `96f9843155d48f1a6d05855db2ab350586f61738d2bd084d51d1be04982ba649`, and
  `drivers/usb/mtu3/mtu3_plat.c`
  `956944f0b1b1b9f8b65ac09a9becb38cf69ceba2dbaa69498ccfd200dfce3953`.

## Evidence joined for this path

| Path part | Factory evidence / active-source review | Static result |
|---|---|---|
| T-PHY probe and provider publication | `mtk-tphy-probe-review-20261201.md`; `devm-of-phy-provider-register-image-source-review-20261212.md`; `of-phy-provider-registration-image-source-review-20261212.md` | Allocation/zeroing, child loop, resources, shared/per-instance clock errors, success tail and managed provider ownership/error handling match the active source at reviewed scope. |
| MTU3 PHY request and defer edge | `mtu3-phy-lookup-call-edge-review-20261212.md`; `devm-of-phy-get-by-index-image-source-review-20261212.md`; `of-phy-get-provider-lookup-image-source-review-20261212.md` | Factory MTU3 requests index 0 before index 1. Provider matching, child-node acceptance, translator call and `-EPROBE_DEFER` classifications match active source. |
| Child PHY creation | `tphy-phy-create-optional-supply-image-source-review-20261212.md` | Optional `phy` regulator lookup propagates defer and normalizes other errors to NULL. Neither factory child declares `phy-supply`, so this missing optional mapping does not itself block provider publication. |
| FDT translation and properties | `mtk-tphy-xlate-bank-mapping-image-source-review-20261211.md`; `mtk-tphy-usb2-property-parser-image-source-review-20261211.md`; `tphy-device-property-helper-image-source-review-20261211.md`; `of-fwnode-ops-callback-address-image-source-review-20261211.md`; `of-tree-property-helpers-image-source-review-20261211.md` | The provider accepts the factory USB child nodes; bank selection and the selected USB2 property names, offsets, order and decode/error behavior match at bounded scope. |
| PHY lifecycle callbacks | `generic-phy-core-callback-review-20261201.md`; `mtk-tphy-init-control-flow-analysis-20261201.md`; `mtk-tphy-power-on-off-analysis-20261201.md`; `mtu3-tphy-init-power-unwind-review-20261211.md` | Generic reference-count/PM/regulator gates and the MTU3 init/power loops and rollback order match the factory Image. T-PHY USB2/USB3 init, exit, power-on/off, mode set and mode getter branches are source-reviewed. |
| Trim and init-time dependencies | `mtk-tphy-nvmem-trim-analysis-20261201.md`; `factory-usb-fdt-resource-closure-20261211.md`; `usb-clock-phy-init-order-review-20261202.md` | The four reachable NVMEM trim slots and the factory shared reference-clock edge are mapped. Trim returns are ignored by the callback and cannot cause a PHY probe defer after provider acquisition. Registration/initcall order is synchronous with T-PHY before MTU3, establishing an opportunity only. |

No additional static source discrepancy was identified by composing these
scopes. This resolves the stale checklist phrase “other T-PHY helper/caller
parity” for the factory USB2/USB3 route. Remaining uncertainty is runtime
provider binding/slot success, which is not an audit gate; generic PHY/device
core callees and other T-PHY hardware types remain in their own rows.

No source patch, build, test, generated config, device operation, boot,
reboot, or flash was performed. Exact #103 provider-list/first-errno
attribution was not used.
