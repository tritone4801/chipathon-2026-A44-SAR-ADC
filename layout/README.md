# A44_A_DFT_BUFFER physical views

The [submission stream](../gds/A44_A.gds) and [versioned stream](../gds/A44_A_DFT_BUFFER.gds)
are identical. Internal cell names and the DEF design stay fixed. Public filenames
use `_DFT_BUFFER` after the function and dimensions. Decimal dimensions use `P`.

[Layout bindings](CURRENT_LAYOUT.json) · [Public naming map](MODULE_NAMING_MAP.csv) · [All 317 cells](a44_20261213_DFT_BUFFER/CELL_INVENTORY.csv) · [Verification](../verification/a44_20261213_DFT_BUFFER/README.md)

## Layout catalog

These views come directly from the hierarchical submission GDS. Every exported
cell was compared with the corresponding hierarchy at zero database-unit
tolerance. Dimensions are the cell's local bounding box. The images show the
five metal layers and FuseTop at the physical aspect ratio.

| GDS download | Internal top cell | Width × height (µm) | Image |
| --- | --- | ---: | --- |
| [User slot](../gds/A44_A_DFT_BUFFER.gds) | `A44_A` | 1110 × 1110 | [View](images/a44_20261213_DFT_BUFFER/A44_A_DFT_BUFFER.png) |
| [Core](../gds/A44_SAR_ADC_CORE_1000_DFT_BUFFER.gds) | `A44_SAR_ADC_CORE_1000_R3_DUMMY_FILL_REPAIR` | 1000 × 1000 | [View](images/a44_20261213_DFT_BUFFER/A44_SAR_ADC_CORE_1000_DFT_BUFFER.png) |
| [CDAC east](../gds/components/A44_SAR_ADC_CDAC_E_390X399P7_DFT_BUFFER.gds) | `A44_CDAC_UNIT_E_R8_M6` | 390 × 399.7 | [View](images/a44_20261213_DFT_BUFFER/A44_SAR_ADC_CDAC_E_390X399P7_DFT_BUFFER.png) |
| [CDAC west](../gds/components/A44_SAR_ADC_CDAC_W_390X399P7_DFT_BUFFER.gds) | `A44_CDAC_UNIT_W_R8_M6` | 390 × 399.7 | [View](images/a44_20261213_DFT_BUFFER/A44_SAR_ADC_CDAC_W_390X399P7_DFT_BUFFER.png) |
| [Comparator](../gds/components/A44_SAR_ADC_COMPARATOR_168X100_DFT_BUFFER.gds) | `A44_COMP_PEX_ECO1_SD_REQUIRED_G6_FULL_R9` | 168 × 100 | [View](images/a44_20261213_DFT_BUFFER/A44_SAR_ADC_COMPARATOR_168X100_DFT_BUFFER.png) |
| [Clock buffer](../gds/components/A44_SAR_ADC_CLKS_BUFFER_120X60_DFT_BUFFER.gds) | `A44_CLKS_BUFFER_R1` | 120 × 60 | [View](images/a44_20261213_DFT_BUFFER/A44_SAR_ADC_CLKS_BUFFER_120X60_DFT_BUFFER.png) |
| [SAR west](../gds/components/A44_SAR_ADC_SAR_WEST_260P16X220_DFT_BUFFER.gds) | `A44_R3_SAR_WEST` | 260.16 × 220 | [View](images/a44_20261213_DFT_BUFFER/A44_SAR_ADC_SAR_WEST_260P16X220_DFT_BUFFER.png) |
| [DFT east](../gds/components/A44_SAR_ADC_DFT_EAST_230P16X220_DFT_BUFFER.gds) | `A44_R3_DFT_EAST` | 230.16 × 220 | [View](images/a44_20261213_DFT_BUFFER/A44_SAR_ADC_DFT_EAST_230P16X220_DFT_BUFFER.png) |
| [DFT pad controls](../gds/components/A44_SAR_ADC_DFT_PAD_CONTROLS_616P605X30P5_DFT_BUFFER.gds) | `A44_R3_DFT_PAD_CONTROLS` | 616.605 × 30.5 | [View](images/a44_20261213_DFT_BUFFER/A44_SAR_ADC_DFT_PAD_CONTROLS_616P605X30P5_DFT_BUFFER.png) |
| [Input buffer](../gds/components/A44_SAR_ADC_INPUT_BUFFER_198P4X249P24_DFT_BUFFER.gds) | `A44_INPUT_BUFFER` | 198.4 × 249.24 | [View](images/a44_20261213_DFT_BUFFER/A44_SAR_ADC_INPUT_BUFFER_198P4X249P24_DFT_BUFFER.png) |
| [Track switch](../gds/components/A44_SAR_ADC_TRACK_TG16_130P48X62P03_DFT_BUFFER.gds) | `EQ_TRACK_TG16` | 130.48 × 62.03 | [View](images/a44_20261213_DFT_BUFFER/A44_SAR_ADC_TRACK_TG16_130P48X62P03_DFT_BUFFER.png) |
| [Reference control](../gds/components/A44_SAR_ADC_PROGRAM_57P12X47P04_DFT_BUFFER.gds) | `A44_PROGRAM` | 57.12 × 47.04 | [View](images/a44_20261213_DFT_BUFFER/A44_SAR_ADC_PROGRAM_57P12X47P04_DFT_BUFFER.png) |
| [Secondary ESD](../gds/components/A44_SECONDARY_ESD_M2_DFT_BUFFER.gds) | `io_secondary_5p0` | 79.495 × 75.65 | [View](images/a44_20261213_DFT_BUFFER/A44_SECONDARY_ESD_M2_DFT_BUFFER.png) |
| [VREF CDM](../gds/components/A44_SAR_ADC_VREF_CDM_79P495X75P65_DFT_BUFFER.gds) | `A44_VREF_CDM_SINGLE` | 79.495 × 75.65 | [View](images/a44_20261213_DFT_BUFFER/A44_SAR_ADC_VREF_CDM_79P495X75P65_DFT_BUFFER.png) |

[Image and GDS hashes](images/a44_20261213_DFT_BUFFER/IMAGE_BINDING.json)
bind each catalog entry to its source. Each component file contains the named
cell and its descendants. Parent-level routing is present in the complete slot.
The CORE remains at (55, 55) µm in the slot, with R0 orientation.

## Physical exchange

The [organizer DEF](../verification/a44_20261213_DFT_BUFFER/organizer/A44_A.def) defines the
interface at 200 database units per micrometre. The [routed DEF](def/A44_A_DFT_BUFFER.def)
and [abstract LEF](lef/A44_A_DFT_BUFFER.lef) retain the same 124 terminals and all 162
Metal2 shapes. The LEF is a pin abstract for fixed placement. It does not
define routing obstructions for routing over the slot.
The slot uses its own origin at (0, 0) µm. Its R0 placement
in the check assembly is (350, 1475) µm.

The [OpenDB database](a44_20261213_DFT_BUFFER/A44_A_DFT_BUFFER.odb) carries 158 placements and 3,778
editable routing boxes and via cuts. Its 177 physical DEF nets describe
interconnect between hard masters. The flat slot LVS compares 11,043 nets.
The [December 15 hierarchical check](../verification/a44_20261213_DFT_BUFFER/HIERARCHY.md)
compares the PROGRAM controller separately from WEST. PROGRAM contains 12 logic,
653 physical-only and 211 via instances. Its pins, routing and mask shapes are
unchanged. The [configuration](../lvs_config.json) keeps its logic cells hierarchical.
Reconstructing masks also uses the embedded GDS
masters and [fixed parent planes](a44_20261213_DFT_BUFFER/fixed_parent_planes.gds). The
[readback](../verification/a44_20261213_DFT_BUFFER/results/exchange_readback.json) records
zero polygon difference across 35 layers.

The nominal technology LEF is pinned to the organizer's GF180MCU-D Ciel
revision. The original slot DEF, circuit subcircuit, pin names and GDS cell
names retain their required identifiers. See the [naming policy](NAMING_POLICY.json)
for fixed filenames and exceptions.

## Earlier views

The older SAR_LOGIC_240X240 GDS, DEF, LEF and PNG belong to the September
design. The MAG hierarchy, native source cache and older dated image
directories remain historical. See the [change log](CHANGELOG.md).
