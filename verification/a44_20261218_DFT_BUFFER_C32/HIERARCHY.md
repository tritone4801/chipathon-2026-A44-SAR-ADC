# Hierarchical LVS for A44_A_DFT_BUFFER_C32

The [organizer's guidance](https://github.com/sscs-ose/sscs-chipathon-2026/issues/192#issuecomment-7776766165)
calls for preserving standard-cell names when several projects share one die. The
[project configuration](../../lvs_config.json) includes the GF180MCU-D base configuration
once. It uses the 19 layout import patterns proposed in the issue and requests Netgen
expansion of the A44 core wrapper only. No project rule forces a shared standard
cell to flatten, become abstract or be ignored. The base checker retains its own
physical filler and endcap handling. PROGRAM remains a separate comparison.

## How the source and layout correspond

1. [normalize.py](normalize.py) reads the measured GDS, its LVS reference and the
   Ciel 7t5v0 GDS and SPICE library. It checks all four SHA-256 hashes before export.
2. It compares 137 measured standard-cell layouts with the native masters at zero
   tolerance, including labels. [94 names](native_names.csv) revert to library spelling.
   Deduplication removes 46 redundant definitions, leaving 91 native and 180 project
   or layout helper cells. The [slot comparison](results/normalization.json) checks all
   16,379 hierarchy instance records, 40,981 expanded texts and polygon XOR on 34 layer/datatype pairs.
3. All 94 copied subcircuits match the library after name substitution. The exporter
   removes those definitions and redirects 2,057 references. The [project circuit](A44_A_DFT_BUFFER_C32.spice)
   has 27 subcircuits. The external library supplies every native master.
4. [verify_native.py](verify_native.py) independently checks the published GDS
   against the PDK, then counts calls per master in each [owner circuit](results/native.json).
   WEST has 1,731 direct library instances plus two custom rail receivers.
   EAST has 1,756 direct library instances. PROGRAM retains 12 logic instances,
   653 physical-only instances and 211 vias. The remaining `R3P_A44_R3_RAIL_RX`,
   `R3P_A44_R3_RX_LIMIT` and `EQT__EQ_CLOCK_DRIVER` names denote project circuits.
   The `R3P_VIA_*` and `EQT__VIA_*` helpers describe interconnect.

## Local results

Both runs use [extra_be_checks at 22e8ccf](https://github.com/d-m-bailey/extra_be_checks/tree/22e8ccf9368b89c30d5f017784e3ce9b478bf884).
The [stock wafer.space-run1 result](results/hierarchy/wafer/result.json)
and [isolated Ciel-paired result](results/hierarchy/ciel/result.json) both exit 0.
The latter copies the Ciel tech and Netgen setup into a private checker directory.
It leaves the stock checkout and shared PDK intact.

| Named comparison | Ports | Nets | Result in both runs |
| --- | ---: | ---: | --- |
| A44_PROGRAM | 9 | 18 | Unique |
| A44_R3_SAR_WEST | 58 | 871 | Unique |
| A44_R3_DFT_EAST | 33 | 459 | Unique |
| A44_INPUT_BUFFER | 6 | 30 | Unique |
| A44_A | 124 | 532 | Unique |

Each run compared 91 named circuits including 82 active library types. Nine
other library types contain no electrical devices. Pins matched across every
comparison section, with no bad nets, bad elements or property differences.
The two setups apply different reductions in WEST and EAST. The matched device
totals are recorded separately in each result. At the top both compare 1,099
hierarchical devices. The independent [flat extraction](results/lvs/result.json)
compares after expanding all cells.

### Controls

The replay without `-blackbox` returns identical JSON records within each setup.
With the extracted layout held fixed, three separate copies of the reference inputs
test sensitivity. Each setup rejected the PROGRAM `XstateA` data change from
`da` to `db`, the doubled width of one NMOS in a private copy of the native NAND2
definition and the input-buffer `XRref` length change from 17.65 to 25 µm.
The flat comparison also rejected the [former XC8 plate dimensions](results/lvs/negative_control.json)
on both CDAC halves. No modified library is shipped.

Netgen logs forward references while reading the circuit and primitive models.
The checker flags no unresolved cells at the end of the stock run.
The original logs include Magic boundary redefinition messages on existing
ESD/CDM geometry and Netgen's ten unused input returns on each side. Those
returns are DOUT_IN[7:0], DFT_SDO_IN and DFT_MON_IN. The controller uses
the output paths. All 124 physical slot ports are retained. See the
[stock log](results/hierarchy/wafer/run.log.gz) and [replay instructions](README.md).
