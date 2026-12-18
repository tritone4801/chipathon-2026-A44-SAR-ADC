"""Export the public module views from the frozen A44_A GDS into a fresh directory."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil

import klayout.db as k
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Patch

RELEASE = "DFT_BUFFER_C32"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / "gds/A44_A.gds"
IMAGES = Path("layout/images") / HERE.name
SLOT_SHA = "1051adb7a197fd90ef643d7a04fd53361bf1b68ab5d9d07ebc11018f85bab06c"
# Public role, internal cell name and optional legacy public stem.
SPECS = [
    ("PROJECT_TOP", "A44_A", "A44_A"),
    ("CORE", "A44_SAR_ADC_CORE_1000_R3_DUMMY_FILL_REPAIR", "A44_SAR_ADC_CORE_1000"),
    ("CDAC_E", "A44_CDAC_UNIT_E_R8_M6", None),
    ("CDAC_W", "A44_CDAC_UNIT_W_R8_M6", None),
    ("COMPARATOR", "A44_COMP_PEX_ECO1_SD_REQUIRED_G6_FULL_R9", None),
    ("CLKS_BUFFER", "A44_CLKS_BUFFER_R1", None),
    ("SAR_WEST", "A44_R3_SAR_WEST", None),
    ("DFT_EAST", "A44_R3_DFT_EAST", None),
    ("DFT_PAD_CONTROLS", "A44_R3_DFT_PAD_CONTROLS", None),
    ("INPUT_BUFFER", "A44_INPUT_BUFFER", None),
    ("TRACK_TG16", "EQ_TRACK_TG16", None),
    ("PROGRAM", "A44_PROGRAM", None),
    ("SECONDARY_ESD", "io_secondary_5p0", "A44_SECONDARY_ESD_M2"),
    ("VREF_CDM", "A44_VREF_CDM_SINGLE", None),
]
LAYERS = [
    (34, "M1", "#aeb6bd"), (36, "M2", "#6290bd"), (42, "M3", "#ba6d98"),
    (46, "M4", "#54a8a0"), (75, "FuseTop", "#65ae70"), (81, "M5", "#d6a344"),
]


def sha(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def dims(cell):
    return [round(n * cell.layout().dbu, 3) for n in (cell.bbox().width(), cell.bbox().height())]


def read(file):
    layout = k.Layout()
    layout.read(str(file))
    require(layout.dbu == .001 and len(layout.top_cells()) == 1, str(file))
    return layout


def check_view(cell, file):
    # An isolated cell archive omits layer declarations that have no shapes.
    # Add those empty declarations in memory. Compare every instance, property,
    # shape and label with zero coordinate tolerance and no ignore flags.
    view = read(file)
    require(view.top_cell().name == cell.name, file.name)
    for layer in cell.layout().layer_infos():
        view.layer(layer)
    require(k.LayoutDiff().compare(cell, view.top_cell(), 0, 0), file.name + " differs from slot")
    return view.cells()


def render(cell, role, output):
    layout = cell.layout()
    box = cell.dbbox()
    w, h = dims(cell)
    ratio = w / h
    # Keep a wide control strip legible without stretching its coordinates.
    fig, ax = plt.subplots(figsize=(12, 3.1 if ratio > 6 else 10))
    fig.subplots_adjust(left=.095, right=.965, bottom=.33 if ratio > 6 else .14,
                        top=.70 if ratio > 6 else .9)
    counts = {}
    for number, label, color in LAYERS:
        layer = layout.find_layer(number, 0)
        count = 0
        if layer is None:
            continue
        polygons = k.Region(cell.begin_shapes_rec(layer))
        vertices = []
        for poly in polygons.each():
            count += 1
            for part in poly.decompose_trapezoids() if poly.holes() else [poly]:
                pts = part.each_point_hull() if isinstance(part, k.Polygon) else part.each_point()
                vertices.append([(p.x*layout.dbu, p.y*layout.dbu) for p in pts])
        counts[label] = count
        if vertices:
            ax.add_collection(PolyCollection(vertices, facecolors=color, edgecolors="none"))
    require(sum(counts.values()) > 0, cell.name + " has no visible metal")
    ax.set(xlim=(box.left-w*.016, box.right+w*.016), ylim=(box.bottom-h*.016, box.top+h*.016),
           xlabel="Local X (µm)", ylabel="Local Y (µm)")
    ax.set_aspect("equal")
    ax.tick_params(colors="#405269", labelsize=9)
    for spine in ax.spines.values():
        spine.set_edgecolor("#a3afbc")
    fig.suptitle(f"A44   /   {role.replace('_', ' ')}   ·   DFT_BUFFER_C32",
                 y=.976, fontsize=16, color="#132c42", fontweight="semibold")
    fig.text(.5, .83 if ratio > 6 else .922,
             f"{cell.name}     {w:g} × {h:g} µm", fontsize=11, color="#3a5062", ha="center")
    fig.legend(handles=[Patch(facecolor=color, label=label) for _, label, color in LAYERS],
               loc="lower center", bbox_to_anchor=(.5, .015), ncol=len(LAYERS), frameon=False)
    fig.savefig(output, dpi=160, facecolor="white", metadata={"Software": "A44 DFT_BUFFER_C32"})
    plt.close(fig)
    return counts


def main(out, verify_only):
    require(sha(SOURCE) == SLOT_SHA, "unexpected input GDS")
    layout = read(SOURCE)
    require(layout.top_cell().name == "A44_A", "top")
    if not verify_only:
        out.mkdir(parents=True, exist_ok=False)
        (out / IMAGES).mkdir(parents=True)
        (out / "gds/components").mkdir(parents=True)
    entries = []
    for role, name, fixed in SPECS:
        cell = layout.cell(name)
        require(cell is not None, name)
        wh = dims(cell)
        size = "X".join(f"{d:g}".replace(".", "P") for d in wh)
        stem = fixed or f"A44_SAR_ADC_{role}_{size}"
        public = f"{stem}_{RELEASE}"
        directory = "gds" if role in ("PROJECT_TOP", "CORE") else "gds/components"
        gds = Path(directory) / (public + ".gds")
        image = IMAGES / (public + ".png")
        if not verify_only:
            if role == "PROJECT_TOP":
                shutil.copyfile(SOURCE, out / gds)
            else:
                options = k.SaveLayoutOptions()
                options.gds2_write_timestamps = False
                options.select_cell(cell.cell_index())
                layout.write(str(out / gds), options)
        cells = check_view(cell, out / gds)
        print(role, wh, cells, "match", flush=True)
        if verify_only:
            continue
        counts = render(cell, role, out / image)
        entries.append(dict(role=role, top=name, width_um=wh[0], height_um=wh[1],
                            stem=public, gds=gds.as_posix(), image=image.as_posix(),
                            gds_sha256=sha(out / gds), image_sha256=sha(out / image),
                            hierarchy_cells=cells, exact_hierarchy_match=True, polygons=counts))
    if not verify_only:
        data = dict(version=RELEASE, source="gds/A44_A.gds", source_sha256=SLOT_SHA,
                    comparison="KLayout LayoutDiff with flags=0 and tolerance=0. Empty layer declarations aligned.",
                    layers={label: f"{n}/0" for n, label, _ in LAYERS}, views=entries)
        (out / IMAGES / "IMAGE_BINDING.json").write_text(json.dumps(data, indent=2) + "\n")
    require(sha(SOURCE) == SLOT_SHA, "input modified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", type=Path, help="new directory outside the repository")
    group.add_argument("--verify", action="store_true", help="compare published GDS files with the slot")
    args = parser.parse_args()
    main(ROOT if args.verify else args.out, args.verify)
