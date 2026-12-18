"""Audit the native masters and their direct SPICE calls using the checked-in slot."""
from collections import Counter
import csv
import json
import os
from pathlib import Path
from normalize import HERE, SOURCE, SC, check, circuits, read, sha


def audit():
    src = HERE/SOURCE
    stream = HERE.parents[1]/"gds/A44_A.gds"
    evidence = json.loads((HERE/"results/normalization.json").read_bytes())
    lib = Path(os.environ["PDK_ROOT"])/"gf180mcuD/libs.ref"/SC
    gds, spice = lib/"gds"/(SC+".gds"), lib/"spice"/(SC+".spice")
    for file, tag in [(stream,"gds"), (src,"spice"), (gds,"pdk_gds"), (spice,"pdk_spice")]:
        check(sha(file) == evidence[tag+"_sha256"], tag)
    layout = read(stream)
    pdk = read(gds)
    for info in layout.layer_infos():
        pdk.layer(info)
    old = {x["measured_master"] for x in csv.DictReader((HERE/"native_names.csv").open())}
    names = {c.name for c in layout.each_cell()}
    sc = {x for x in names if x.startswith(SC+"__")}
    check(len(sc) == 91 and not old & names, "master names")
    import klayout.db as k
    for name in sc:
        check(k.LayoutDiff().compare(layout.cell(name), pdk.cell(name), 0, 0), name)
    netlist = src.read_text()
    defs = circuits(netlist)
    foundry = circuits(spice.read_text())
    check(not (defs.keys() & foundry.keys()) and not (old & set(netlist.split())), "library redefinition")
    physical = {name for name in sc if not any(
        line[:1].lower() in ("x", "d", "m", "r", "c") for line in foundry[name].splitlines())}
    check(len(physical) == 9, "non-electrical masters")
    counts = {}
    # The slot SPICE wraps the original pad controls in BASE_REF. The new DFT pad row
    # is instantiated directly in the top circuit. PROGRAM omits its placement fillers.
    owners = {"A44_A": "A44_Q2_BASE_REF", "A44_R3_DFT_PAD_CONTROLS": "A44_A"}
    for cell in layout.each_cell():
        actual = Counter(i.cell.name for i in cell.each_inst() if i.cell.name in sc)
        if not actual:
            continue
        ref = owners.get(cell.name, cell.name)
        expected = Counter(line.split()[-1] for line in defs[ref].splitlines()
                           if line[:1].lower() == "x" and line.split()[-1].startswith(SC+"__"))
        check(not expected-actual and not ((actual-expected).keys()-physical), cell.name)
        check(actual == expected or cell.name in {"A44_PROGRAM", "A44_R3_DFT_PAD_CONTROLS"}, cell.name)
        counts[cell.name] = dict(circuit=ref, layout=sum(actual.values()), source=sum(expected.values()),
                                 omitted_physical_only=dict(sorted((actual-expected).items())))
    check(len(counts) == 7 and sum(x["source"] for x in counts.values()) ==
          sum(l[:1].lower() == "x" and l.split()[-1].startswith(SC+"__") for l in netlist.splitlines()), "calls")
    inv = list(csv.DictReader((HERE.parents[1]/"layout"/HERE.name/"CELL_INVENTORY.csv").open()))
    check(len(inv) == len(names) and {r["gds_cell"] for r in inv} == names, "inventory")
    for row in inv:
        c = layout.cell(row["gds_cell"])
        check(sum(1 for _ in c.each_inst()) == int(row["child_instances"]), c.name)
        check((c.bbox().width(), c.bbox().height()) ==
              tuple(round(float(row[x])*1000) for x in ("bbox_width_um","bbox_height_um")), c.name)
    return dict(native_layouts=len(sc), active_layouts=len(sc-physical), physical_only=sorted(physical),
                compared_calls=counts, gds_sha256=sha(stream), spice_sha256=sha(src))


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
