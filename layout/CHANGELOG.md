# Layout updates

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
