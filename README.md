# Chipathon 2026 Team A44 8-bit SAR ADC

**A44_A_DFT_BUFFER_C32** integrates the I24 input buffer with VDD resistor wells,
the K10 comparator and C32 CDAC routing. This fully differential 3.3 V GF180MCU-D
design targets 2 MS/s. The DFT R3 logic and the 1110 × 1110 µm Block A interface are unchanged.

## December 18, 2026 submission files

[Versioned GDS](gds/A44_A_DFT_BUFFER_C32.gds) · [Layout catalog](layout/README.md) · [Verification](verification/a44_20261218_DFT_BUFFER_C32/README.md) · [Change log](layout/CHANGELOG.md)

[![A44_A_DFT_BUFFER_C32 metal and MIM layout](layout/images/a44_20261218_DFT_BUFFER_C32/A44_A_DFT_BUFFER_C32.png)](layout/README.md)

The organizer's design name remains `A44_A`. The submission path
`gds/A44_A.gds` and the versioned download contain identical bytes.

| File | Role |
| --- | --- |
| [A44_A.gds](gds/A44_A.gds) | Hierarchical slot stream without the organizer I/O ring |
| [info.yaml](info.yaml) and [lvs_config.json](lvs_config.json) | Team declaration and layout/source selection |
| [A44_A_DFT_BUFFER_C32.spice](verification/a44_20261218_DFT_BUFFER_C32/A44_A_DFT_BUFFER_C32.spice) | Project circuit for LVS with the GF180 7t5v0 library |
| [Integrated DEF](layout/def/A44_A_DFT_BUFFER_C32.def), [LEF](layout/lef/A44_A_DFT_BUFFER_C32.lef) and [OpenDB](layout/a44_20261218_DFT_BUFFER_C32/A44_A_DFT_BUFFER_C32.odb) | Physical exchange views |
| [Organizer DEF](verification/a44_20261218_DFT_BUFFER_C32/organizer/A44_A.def) | Original Block A pin contract |
| [Verification and replay](verification/a44_20261218_DFT_BUFFER_C32/README.md) | DRC, LVS, database reconstruction and I/O connectivity |
| [Layout inventory](layout/README.md) | Source bindings, cell names and history |

## Integration results

The [Block A assignment](https://github.com/sscs-ose/sscs-chipathon-2026/issues/192#issuecomment-7633916900)
covers 22 team pads, 124 slot ports and 162 Metal2 landings.
Following the [standard-cell guidance](https://github.com/sscs-ose/sscs-chipathon-2026/issues/192#issuecomment-7776766165),
the slot and circuit both use native 7t5v0 cell names. The checker loads the library once.
Use the slot, project circuit and configuration from the same revision.

| Local check | Result |
| --- | --- |
| [Hierarchical LVS](verification/a44_20261218_DFT_BUFFER_C32/HIERARCHY.md) | Stock wafer checker and Ciel-paired replay both exit 0. PROGRAM compares independently with 9 ports and 18 nets. |
| [Flat LVS](verification/a44_20261218_DFT_BUFFER_C32/results/lvs/result.json) | Unique match on 124 pins, 11,041 nets and 18,331 devices after reduction. No property differences. |
| [Physical checks](verification/a44_20261218_DFT_BUFFER_C32/results/drc/summary.json) | Zero slot markers in the 722 and 763 category selections excluding density. Density reports 56 markers in seven categories. |
| [Pad-ring connectivity](verification/a44_20261218_DFT_BUFFER_C32/results/ring/ring_network.json) | All 209 nets connected as expected. The assembled and empty rings have identical flat CUP.3 reports. |
| [OpenDB reconstruction](verification/a44_20261218_DFT_BUFFER_C32/results/exchange_readback.json) | Zero polygon difference on 34 layer/datatype pairs using the registered GDS masters and fixed planes. |

The [archived electrical screen](verification/a44_20261218_DFT_BUFFER_C32/ELECTRICAL.md)
found 14/77 TT and 19/79 SS target errors, all one code from ideal.
A separate high-R/high-C SS test missed the 500 ns deadline. These measurements
precede the name restoration. Density fill, ring marker disposition, post-fill
verification, electrical qualification and organizer acceptance remain open.

## Earlier releases

The [December 15 DFT_BUFFER release](https://github.com/tritone4801/chipathon-2026-A44-SAR-ADC/tree/169436559fe7e755a64b5d5c14a7b16f364ad6fe)
contains the previous A6/W9 slot and matching checker settings. Use that revision
to replay its historical reports. The fixed submission paths in this checkout select C32.

[September DRIVER_R2](verification/a44_current_driven_pg_20260908/README.md)
records the preceding power-grid repair. Its 240 × 240 µm SAR logic view
belongs to the earlier design. This revision has separate western SAR and
eastern DFT blocks.

The sections below document older design and simulation packages. Their
component streams, metrics and scripts apply to their named revisions.

## Preserved earlier cap x1/3 baseline

The earlier cap x1/3 engineering baseline is preserved in the
[cap x1/3 CDAC package](verification/a44_cdac_cap_x1div3). It changes the C1
and dummy MIM multiplier from 18 to 6 while retaining the multiplier-18
reference switches, multiplier-8 sampling TG, comparator,
drivers, and SAR logic inherited from the W5P29 circuit.

The earlier package contains:

- [the cap x1/3 circuit delta](verification/a44_cdac_cap_x1div3/01_CURRENT_CIRCUIT_FILES);
- [R8/M6 east and west CDAC layouts](verification/a44_cdac_cap_x1div3/02_LAYOUT);
- [the earlier final-integration GDS and DRC/LVS records](verification/a44_cdac_cap_x1div3/02_LAYOUT/final_integration);
- [the official-DEF-aligned A44_A top and interface records](verification/a44_def_alignment);
- [structured acquisition, offset, and conversion results](verification/a44_cdac_cap_x1div3/03_RESULTS); and
- [the earlier package status](verification/a44_cdac_cap_x1div3/STATUS.json).

The CDAC component layout has zero native and GDS-readback DRC
errors on both sides and unique results for all 12 recorded LVS comparisons.
For the selected final-integration CORE cell, Magic full DRC reports zero
errors and all three hierarchical/flat full-transistor LVS views are unique.
The unified-TOP conversion records include `FAIL_FORMAL_MIN2`, where the second
MIN2 frame resolves to 0x00 in PEX while ideal and matching schematic resolve
to 0x01. The MIN-MAX-MIN and 0x7F-0x80-0x7F records contain the corresponding
three-frame codes and settling data.

## Preserved W5P29 schematic baseline

The previously published transistor-level schematic baseline is the
[W5P29 unit-transmission-gate-driver schematic package](verification/a44_w5p29_trans_driver/01_CURRENT_CIRCUIT_FILES).
It is additive; the
[original GitHub schematic](verification/a44_r2/01_CURRENT_CIRCUIT_FILES)
remains unchanged. Relative to that original schematic, the W5P29 baseline
changes only the following published components, bindings, and sizes:

- **StrongARM comparator:** the input pair changes from M3/M4 at
  W/L = 3.51/0.28 µm, `m=4`, to CMP55_A XCOMP_INPUT_P/N at
  W/L = 55.8/0.28 µm, `m=4`. The published M5/M6 width of 8.2524 µm and
  M7/M11 width of 16.8587 µm are retained.
- **CDAC:** the monolithic `CDAC`, whose
  capacitor multipliers are 1/2/4/8/16/32/64, changes to
  `A44_CDAC_UNIT_TRANS_DRIVER` with explicit
  `A44_C1_SWITCH`/C2/C4/C8/C16/C32/C64 unit hierarchy. Each C1 unit uses the
  6.855-by-6.855 µm MIM capacitor with multiplier 18 and N/P reference
  switches at W/L = 1.56/0.28 µm, `m=18`. Each side has 127 switched units
  plus one dummy unit, approximately 230.72 pF per side.
- **Sampling switch:** `SWITCH_BOOT_SP` changes to `A44_SWITCH_TRANS_TG8`;
  its N device is W/L = 3.11/0.28 µm, `m=8`, and its P device is
  W/L = 6.22/0.28 µm, `m=8`.
- **Digital-control drive:** the direct control connection changes to one
  `A44_CONVERSION_BUFFER` two-stage transistor driver per bit. INV1 N/P widths
  are 2.34/4.67 µm and INV2 N/P widths are 6.22/12.44 µm, all at L = 0.28 µm.
- **Sampling-clock drive:** direct `CLKS` distribution changes to the
  non-inverting C1 two-stage buffer and internal `CLKS_CORE`. Stage-one N/P
  widths are 0.78/1.56 µm and stage-two N/P widths are 3.11/6.22 µm, all at
  L = 0.28 µm.
- **SAR-logic binding:** the generic SS-corner PEX wrapper changes to the R1L
  true-transistor SS-corner PEX core and a header-aware 28-pin wrapper.
  The logic-to-converter/output interface changes from underscore aliases to
  `DCTRLP[7:1]`, `DCTRLN[7:1]`, and `DOUT[7:0]` bracket names.

## Preserved A44_W5P29_UNIT_TRANS_DRIVER electrical results

The following five entries and their order are preserved from the prior W5P29
publication. They describe the multiplier-18 capacitor baseline. The cap x1/3 package above contains the earlier multiplier-6 CDAC results.

| Simulation or execution | Completion | Result summary |
| --- | ---: | --- |
| 100-sample independent Monte Carlo mismatch dynamic simulation at the typical-typical process corner, 3.3 volts, 27 degrees Celsius, using the low differential-input band and steady-state frames 4 through 67 | **100/100** | Audit record: 100/100 hard-dynamic passes and 100/100 SNR-budget passes, with zero protocol, Parseval, or clipping failures; minimum/mean/maximum SNDR is 47.993/48.927/49.890 dB and ENOB is 7.680/7.835/7.995 bit |
| Full 255-transition static transfer-curve simulation | **255/255** | Representative preselected TT seed 98 passed all 255 transitions, with zero missing codes and zero nonmonotonic transitions; maximum absolute DNL is 0.109557 LSB and maximum absolute endpoint-fit INL is 0.133033 LSB |
| Three-corner process-voltage-temperature dynamic simulation using 20 selected Monte Carlo mismatch samples per corner | **60/60** | All 60 paired TT, SS, and FF records passed the system specification with zero protocol failures; mean SNDR is 48.928/46.270/48.760 dB, respectively, with SS as the limiting corner. The selected campaign uses fixed TT behavioral SAR timing |
| Circuit Automatic Characterization Engine package preflight | **Planned** | No CACE package preflight result is included in `PEX_GOLDEN_BASELINE`; the available preflight records describe individual simulation campaigns |
| Quick result-reproduction run | **Planned** | No quick result-reproduction run corresponding to this entry is included in `PEX_GOLDEN_BASELINE`; the folder instead contains audited 100-sample dynamic, full-static, selected three-corner 20-sample, and 100-sample offset packages |

Historical typical-corner results reproduce exactly when their historical
electrical inputs are restored. The revision 2 C18 unit converter, TG8 switch,
CMP55_A input pair, control drivers, and C1 clock buffer form a different
electrical baseline with its own result package.

## Preserved revision 2 package and electrical results

The preserved [revision 2 resized-circuit simulation package](verification/a44_r2)
contains:

- its revision 2 Xschem, SPICE, and RTL circuit files;
- completed dynamic, static, and PVT simulation
  results;
- CACE and simulation tooling;
- one-click launchers and method documentation.

All simulations planned for that preserved revision 2 package were executed;
the hard-dynamic results record failures at seeds 65, 68, and 141.

See [Team A44 revision 2 progress and performance](docs/A44_SAR_ADC_R2_PROGRESS_AND_PERFORMANCE.md)
for the complete methods, numerical results, and result locations.

The revision 2 project tracker is available at
[Team A44 project tracker, revision 2](docs/A44_SAR_ADC_Project_Tracker_20260728_R2.xlsx).

| Simulation or execution | Completion | Result summary |
| --- | ---: | --- |
| 200-sample Monte Carlo mismatch dynamic simulation at the typical-typical process corner, 3.3 volts, 27 degrees Celsius, using the low differential-input band and steady-state frames 4 through 67 | 200/200 | 197 hard-dynamic passes; failures at seeds 65, 68, and 141 |
| Full 255-transition static transfer-curve simulation | 6 unique curves | Pass based only on seed 44 at TT, 3.3 V, and 27 °C |
| Three-corner process-voltage-temperature dynamic simulation using 20 selected Monte Carlo mismatch samples per corner | 60/60 | Selected three-corner diagnostic campaign |
| Circuit Automatic Characterization Engine package preflight | 1/1 | Pass; final voltage is 1.250 V |
| Quick result-reproduction run | 130/130 | Pass |

For the full static transfer curve, seed 44 at TT, 3.3 V, and 27 °C is the
reported case. Its maximum
absolute DNL is 0.610351 LSB, its maximum absolute INL is 0.686645 LSB, and it
has no missing codes or reversals. Other TT seeds and the seed-44 SS and FF
corner curves are diagnostic only.

## Archived revision 2 simulation entry points

From `verification/a44_r2` on Windows, run the quick result-reproduction flow:

```powershell
.\RUN_QUICK_VERIFY.ps1
```

The full campaign launcher executes every planned dynamic and static
simulation and can be long-running:

```powershell
.\RUN_FULL_CAMPAIGN.ps1
```

To stage and validate the full campaign without dispatching the complete
matrix:

```powershell
docker exec iic-osic-tools_a44_xvnc bash --noprofile --norc -lc "cd /foss/designs/chipathon-2026-A44-SAR-ADC/verification/a44_r2 && make -C 03_CACE_AND_SIMULATION_TOOLS full-dry-run"
```

## Ideal reference model

The earlier ideal SAR ADC flow remains available under
[the ideal reference model](verification/ideal_sar). It provides the ideal
system-level reference implementation and associated simulation flow.
