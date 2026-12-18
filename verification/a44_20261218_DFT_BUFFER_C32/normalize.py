"""Reproduce the two submission files from the measured I24/K10/C32 pair in a fresh directory."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re

import klayout.db as k

SC = "gf180mcu_fd_sc_mcu7t5v0"
HERE = Path(__file__).resolve().parent
TOP = "A44_A"
SOURCE = "A44_A_DFT_BUFFER_C32.spice"


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read(file):
    ly = k.Layout()
    ly.read(str(file))
    return ly


def instances(ly, renames):
    return Counter((c.name, renames.get(i.cell.name, i.cell.name), str(i.cplx_trans),
                    str(i.a), str(i.b), i.na, i.nb) for c in ly.each_cell() for i in c.each_inst())


def labels(cell, idx):
    it = cell.begin_shapes_rec(idx)
    it.shape_flags = k.Shapes.STexts
    counts = Counter()
    while not it.at_end():
        counts[str(it.shape().text.transformed(it.trans()))] += 1
        it.next()
    return counts


def circuits(text):
    return {m[1]: m[0] for m in re.finditer(r"^\.subckt\s+(\S+).*?^\.ends[^\n]*", text, re.M | re.I | re.S)}


def build(src, lib, out):
    files = [src/"A44_A.gds", src/"A44_A.spice", lib/"gds"/(SC+".gds"), lib/"spice"/(SC+".spice")]
    hashes = [sha(f) for f in files]
    check(hashes == [
        "a59c43131a2f0a22797cba8d6ce22287c98c4fb3b3e5b738e8ba0c6a85680859",
        "13e9a832129c16e158b3c14eeb045c269d340bfbaab1704c99b4ab58611f06bd",
        "bdc68c1e6c985ff75b57c6748199192f156465ebb1f2fe4e362480478d8abc6a",
        "0e126c5e10e45e705a83acfa47f6fd2c4ef0357e99c339dec43cdc16bfb13664"], "wrong design or PDK")
    out.mkdir(parents=True, exist_ok=False)
    with (HERE/"native_names.csv").open() as f:
        names = {a: b for a, b in list(csv.reader(f))[1:]}
    design, pdk = read(files[0]), read(files[2])
    check(len(names) == 94 and design.top_cell().name == TOP and design.dbu == pdk.dbu == .001, "input")
    for info in design.layer_infos():
        pdk.layer(info)
    native = {c.name for c in pdk.each_cell()}
    before = instances(design, names)
    tested = 0
    for c in design.each_cell():
        key = names.get(c.name, c.name)
        if key in native:
            check(c.child_instances() == 0, c.name)
            original = c.name
            if original != key:
                c.name = "A44_CHECK_LEAF"
                key_cell = pdk.cell(key)
                key_cell.name = "A44_CHECK_LEAF"
                same = k.LayoutDiff().compare(c, key_cell, 0, 0)
                key_cell.name, c.name = key, original
            else:
                same = k.LayoutDiff().compare(c, pdk.cell(key), 0, 0)
            check(same, original)
            tested += 1
    check(tested == 137, "native master coverage")
    redirect = {}
    for old, key in sorted(names.items()):
        leaf = design.cell(old)
        check(leaf is not None and key in native, old)
        if design.cell(key) is None:
            leaf.name = key
        else:
            redirect[leaf.cell_index()] = design.cell(key).cell_index()
    for c in list(design.each_cell()):
        for i in list(c.each_inst()):
            if i.cell_index in redirect:
                i.cell_index = redirect[i.cell_index]
    design.delete_cells(list(redirect))
    opts = k.SaveLayoutOptions()
    opts.gds2_write_timestamps = False
    gds = out/"A44_A.gds"
    design.write(str(gds), opts)
    ref, new = read(files[0]), read(gds)
    check(new.top_cell().name == TOP and before == instances(new, {}), "hierarchy changed")
    check(set(ref.layer_infos()) == set(new.layer_infos()), "layers")
    layers = {}
    for idx in ref.layer_indices():
        info = ref.get_info(idx)
        dest = new.layer(info)
        x = k.Region(ref.top_cell().begin_shapes_rec(idx)) ^ k.Region(new.top_cell().begin_shapes_rec(dest))
        a, b = labels(ref.top_cell(), idx), labels(new.top_cell(), dest)
        check(x.is_empty() and a == b, str(info))
        layers[str(info)] = dict(xor_dbu2=x.area(), texts=sum(a.values()))
    for c in new.each_cell():
        check(c.name not in names, c.name)
        if c.name in native:
            check(k.LayoutDiff().compare(c, pdk.cell(c.name), 0, 0), c.name)
    original = files[1].read_text()
    copied, foundry = circuits(original), circuits(files[3].read_text())
    for key, name in names.items():
        check(copied[key].replace(key, name) == foundry[name], key)
    body = original.split("* A44 project circuit\n", 1)[1].strip()
    check(set(circuits(body)) == copied.keys() - names.keys(), "project circuits")
    body = body.replace("A6/W9 slot", "I24/K10/C32 slot")
    pattern = re.compile(r"(?<!\S)(?:" + "|".join(map(re.escape, names)) + r")(?!\S)")
    text, n = pattern.subn(lambda m: names[m[0]], body)
    check(n == 2057 and not (set(circuits(text)) & native), "unexpected library reference")
    spice = out/SOURCE
    spice.write_text("* A44_A DFT_BUFFER_C32. PDK library supplied once by the organizer base config.\n"
                     "* I24 resistor wells use VDD. Comparator K10. CDAC routing C32.\n\n"+text+"\n")
    record = dict(measured_gds_sha256=hashes[0], measured_spice_sha256=hashes[1],
                  pdk_gds_sha256=hashes[2], pdk_spice_sha256=hashes[3], gds_sha256=sha(gds),
                  spice_sha256=sha(spice), input_cells=ref.cells(), output_cells=new.cells(),
                  checked_pdk_layouts=tested, native_masters=tested-len(redirect),
                  restored_aliases=len(names), redundant_definitions_merged=len(redirect),
                  removed_pdk_subcircuits=len(names), remapped_spice_references=n,
                  hierarchy_instance_records=sum(before.values()), project_subcircuits=len(circuits(text)),
                  text_records=sum(r["texts"] for r in layers.values()), layers=layers)
    (out/"normalization.json").write_text(json.dumps(record, indent=2)+"\n")
    print({k: v for k, v in record.items() if k != "layers"})


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for arg in ("input_pair", "sc_library_root", "fresh_output"):
        ap.add_argument(arg, type=Path)
    args = ap.parse_args()
    build(args.input_pair, args.sc_library_root, args.fresh_output)
