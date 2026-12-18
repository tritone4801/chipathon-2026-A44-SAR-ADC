# Layout updates

## 2026-12-18 — A44_A_DFT_BUFFER_C32

- Integrated the I24 input buffer with VDD resistor wells, the K10 comparator and the C32 CDAC routes. The DFT R3 interface, 22 assigned pads and Block A slot footprint remain fixed.
- Restored the original GF180 7t5v0 GDS and SPICE names requested in [issue #192](https://github.com/sscs-ose/sscs-chipathon-2026/issues/192#issuecomment-7776766165). The [comparison](../verification/a44_20261218_DFT_BUFFER_C32/results/normalization.json) uses the measured C32 stream as its reference. All 34 layer/datatype pairs have zero polygon difference. All 40,981 expanded text records match.
- Regenerated the [exchange views](CURRENT_LAYOUT.json) and the [14 module views](MODULE_NAMING_MAP.csv). The previous fixed core routing did not reconstruct C32. The regenerated fixed planes and reopened OpenDB now reconstruct every mask layer.
- [Both hierarchical checks](../verification/a44_20261218_DFT_BUFFER_C32/HIERARCHY.md) exit 0. The independent flat check matches 11,041 nets. [Density, ring markers and conversion limits](../verification/a44_20261218_DFT_BUFFER_C32/README.md) remain open.
- For the previous version, use the [complete December 15 checkout](https://github.com/tritone4801/chipathon-2026-A44-SAR-ADC/tree/169436559fe7e755a64b5d5c14a7b16f364ad6fe). Entries below refer to the fixed paths at their respective revisions.

## 2026-12-15 — A44_A_DFT_BUFFER PROGRAM hierarchy

- Restored the routed `A44_PROGRAM` hierarchy following [issue #192](https://github.com/sscs-ose/sscs-chipathon-2026/issues/192#issuecomment-7757743370). Both slot streams and the PROGRAM component now contain the original standard cells and vias. The 35-layer [mask comparison](../verification/a44_20261213_DFT_BUFFER/program/rebuild.json) against `32d31de` is empty.
- Removed the PROGRAM import override and seven forced standard-cell expansions from [lvs_config.json](../lvs_config.json). The source SPICE, top, pads, DEF, LEF, OpenDB and images are unchanged.
- [Two local replays](../verification/a44_20261213_DFT_BUFFER/HIERARCHY.md) match PROGRAM at 9 ports, 18 nets and 12 logic instances. The stock wafer checker still returns warning 5. The organizer has yet to confirm this revision.

## 2026-12-14 — A44_A_DFT_BUFFER hierarchical LVS

- Aligned the [project SPICE](../verification/a44_20261213_DFT_BUFFER/A44_A_DFT_BUFFER.spice) with the physical `R3P_` masters identified in [issue #192](https://github.com/sscs-ose/sscs-chipathon-2026/issues/192#issuecomment-7690426709). The top, GDS, DEF, LEF, OpenDB, pin map and images are unchanged.
- Updated [LVS configuration](../lvs_config.json) and [tests](../verification/a44_20261213_DFT_BUFFER/HIERARCHY.md). Both Netgen replays match WEST and the slot. The Ciel-paired run exits 0. The stock wafer branch returns a primitive warning (5).
- Rechecked the flat slot, interface, 14 component views and source perturbations. Electrical results and ring limitations are unchanged.

## 2026-12-13 — A44_A_DFT_BUFFER

- Published 14 [GDS views and images](README.md) with the `_DFT_BUFFER` suffix, including the input buffer, west SAR, east DFT and DFT pad controls.
- Kept `A44_A` as the organizer top. The fixed GDS, DEF and LEF entry files match their versioned downloads byte for byte.
- Rebuilt OpenDB with the GF180D nominal technology LEF pinned by the organizer. All 35 reconstructed layers have zero mask XOR.
- Integrated the DFT R3 slot with the December organizer DEF. All 22 team pads, 124 terminals and 162 Metal2 landings match.
- Increased two N-well gaps to 1.60 µm and resized the two grounded XC8 plates. Updated their reference parameters.
- Replaced the selected DEF, LEF, GDS and project LVS source. Added the OpenDB view and replay scripts.
- Documented the retained ring CUP.3 markers, unused receiver pins and limits on performance claims in the [verification record](../verification/a44_20261213_DFT_BUFFER/README.md).

## 2026-09-08 — current-driven PG repair

- Replaced the selected `A44_A` GDS with the retained local `DRIVER_R2` candidate based on GitHub commit `5a30eed`.
- Updated the public CORE and comparator GDS views because the repair adds owner-level overlay cells there; the CDAC, SAR logic, clock buffer and secondary-ESD component GDS files remain unchanged.
- Added 209 metal rectangles and 1,924 ordinary via cuts while retaining the 1110 × 1110 µm TOP, 1000 × 1000 µm CORE, 89 logical pins and 127 external Metal2 pin rectangles.
- Regenerated the canonical metal/MIM images and added the dated `current_driven_pg_20260908` view set.
- Added a versioned publication package and a repository-contained verifier that follows `info.yaml` to `lvs_config.json` and its declared GDS/SPICE/Verilog inputs.
- Post-push GitHub-derived DRC/LVS is recorded separately from PEX, performance, density, ESD stress, promotion and signoff.

## 2026-09-05 — MIM coverFT and PG layout snapshot

- Updated the existing TOP, CORE and five component GDS paths from the saved VMP3 files.
- Updated their existing image entries and added the corresponding dated image set.
- Updated layout bindings and included the existing GDS DRC/LVS, public KLayout and geometry records.
- Retained the Q2 DEF/LEF interface files, circuit reference and historical layout sources.

## 2026-09-03 — Q2 implementation with analog secondary ESD

Replaces the GitHub layout selection at commit `52275be` with
`Q2_LINK18_HIER_R1_ANALOG_ESD_R1`.

- Updated `A44_A`, the CORE and the five component GDS files to the current Q2 implementation. The CDAC uses the R13 MIM/VBOT breakout and Q2 parent VTOP M5 links; SAR logic uses the TG3G_R7A2 physical implementation with its existing cell name.
- Added four official `io_secondary_5p0` cells on VREFN, VINN, VINP and VREFP, with the corresponding parent routing. The cells add four series poly resistors and 32 diodes.
- Updated routed DEF, LEF, the full TOP LVS circuit reference and the 140-cell Magic hierarchy. The DEF uses 1000 database units per um and includes the ESD instances.
- Retained the 1110 x 1110 um TOP outline, 1000 x 1000 um CORE at (55,55) um, 89 logical ports and 127 external Metal2 rectangles.
- Updated `info.yaml`, `lvs_config.json`, `CURRENT_LAYOUT.json`, `MODULE_NAMING_MAP.csv`, `NAMING_POLICY.json`, and image/implementation bindings.
- Replaced the six canonical component images and added the current TOP, analog routing and ESD views. The layout catalog records cell envelopes and visible dimensions separately.
- Preserved the earlier GitHub layout selection in `verification/a44_layout_history/pre_q2_20260903`.

The current entry point is [CURRENT_LAYOUT.json](CURRENT_LAYOUT.json).
