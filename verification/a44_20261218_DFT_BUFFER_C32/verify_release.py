"""Check the current Git snapshot and archived comparisons without invoking EDA."""
from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from verify_hierarchy import CONFIG, ROOT, HERE, GDS, SOURCE, SC, check, check_config, compare, read, sha

E = HERE/"results"
L = ROOT/"layout"/HERE.name
M = HERE/"SHA256SUMS"


def data(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def unpack(path):
    return gzip.decompress(path.read_bytes())


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def check_files():
    index = {}
    for line in M.read_text().splitlines():
        h, name = line.split("  ", 1)
        p = (ROOT/name).resolve()
        check(p.is_relative_to(ROOT) and p not in index and p != M and sha(p) == h, name)
        index[p] = h
    meta = read(ROOT/"layout/CURRENT_LAYOUT.json")
    status = read(HERE/"STATUS.json")
    check(meta["version"] == status["version"] == "A44_A_DFT_BUFFER_C32", "release")
    check(status["slot_sha256"] == sha(GDS) and status["source_sha256"] == sha(SOURCE)
          and status["config_sha256"] == sha(CONFIG), "binding")
    check(status["signoff"] is False and status["organizer_acceptance"] == "PENDING", "scope")
    for path, h in meta["sha256"].items():
        check(index.get(ROOT/path) == h, path)
    for alias, versioned in meta["fixed_path_aliases"].items():
        check(index[ROOT/alias] == index[ROOT/versioned], alias)
    images = read(ROOT/meta["image_binding"])
    catalog = data(ROOT/meta["module_naming_map"])
    policy = read(ROOT/"layout/NAMING_POLICY.json")
    check(images["source_sha256"] == sha(GDS) and len(images["views"]) == len(catalog) == 14, "views")
    check(policy["version_suffix"] == images["version"] == meta["version_suffix"] == "DFT_BUFFER_C32", "suffix")
    for x, y in zip(images["views"], catalog):
        role = x["role"]
        size = "X".join(f"{x[s]:g}".replace(".", "P") for s in ("width_um","height_um"))
        name = policy["exceptions"].get(role.lower(), f"A44_SAR_ADC_{role}_{size}_DFT_BUFFER_C32")
        check(x["stem"] == name == y["canonical_public_stem"] and role == y["role"], role)
        check(y["def_or_frozen_hierarchy_contract_name"] == x["top"] and x["exact_hierarchy_match"], role)
        for key, column in [("gds","published_gds"), ("image","image")]:
            file = ROOT/x[key]
            check(file.stem == name and file == (ROOT/"layout"/y[column]).resolve(), str(file))
            check(index[file] == x[key+"_sha256"] == y[key+"_sha256"], key)
    for d in [L, HERE, (ROOT/meta["image_binding"]).parent]:
        for f in d.rglob("*"):
            if f.is_file() and f != M and "__pycache__" not in f.parts:
                check(f in index, str(f))
    check_config(read(CONFIG))
    check(read(CONFIG)["LVS_SPICE_FILES"] == ["$UPRJ_ROOT/"+SOURCE.relative_to(ROOT).as_posix()], "project reference")
    check(read(CONFIG)["LAYOUT_FILE"] == "$UPRJ_ROOT/gds/A44_A.gds", "layout")
    return len(index)


def check_lvs():
    expected = {"gds_sha256":sha(GDS), "source_sha256":sha(SOURCE), "config_sha256":sha(CONFIG)}
    for profile in ("wafer", "ciel"):
        d = E/"hierarchy"/profile
        s = read(d/"result.json")
        check(s["runner_exit"] == 0 and s["identical_without_blackbox"] and not s["wrapper_notices"], profile)
        check(all(s[k] == v for k,v in expected.items()), profile+" inputs")
        j = unpack(d/"comparison.json.gz")
        log = unpack(d/"comparison.log.gz")
        check(digest(j) == s["json_sha256"] and digest(log) == s["comparison_sha256"], profile+" report")
        check(compare(json.loads(j),log.decode()) == s["cells"], profile+" counts")
        check("Final result: Circuits match uniquely." in unpack(d/"direct.log.gz").decode(), profile+" no blackbox")
        for key, name in [("program", "A44_PROGRAM"), ("nand", SC+"__nand2_1"), ("resistor", "A44_INPUT_BUFFER")]:
            neg = json.loads(unpack(d/(key+".json.gz")))
            bad, = [x for x in neg if x.get("name") == [name,name]]
            check(s["controls"][key]["cell"] == name, key)
            check(bad.get("badnets" if key == "program" else "properties"), key)
    d = E/"lvs"
    flat = read(d/"result.json")
    check(flat["magic_drc"] == 0 and flat["unique"] and flat["top_pins"] == 124, "flat")
    check(all(flat[k] == v for k,v in expected.items()) and flat["info_sha256"] == sha(ROOT/"info.yaml"), "flat inputs")
    check(flat["nets"] == [11041]*2 and sum(n for _,n in flat["devices"]) == 18331, "flat counts")
    check(flat["comparison_sha256"] == digest(unpack(d/"comparison.log.gz")), "flat report")
    check(b"DRC_FULL_COUNT 0" in unpack(d/"magic.log.gz"), "Magic")
    for record in read(d/"comparison.json"):
        check(not any(record.get(k) for k in ("badnets","badelements","properties")), "flat differences")
        check(record["pins"][0] == record["pins"][1], "flat pins")
    raw = unpack(d/"layout.spice.gz")
    check(digest(raw) == flat["raw_sha256"], "extracted netlist")
    check(len(read(d/"negative_control.json")["properties"]) == 2, "XC8 control")
    check(b"ppolyf_s" not in raw and b"nfet_06v0_nvt" not in raw, "device models")
    wells = [line.split()[3] for line in raw.splitlines() if b" ppolyf_u " in line]
    check(wells == [b"VDD"]*15, "resistor wells")
    check(read(E/"native.json")["active_layouts"] == 82, "library")
    tokens = set(SOURCE.read_text().split())
    for row in data(HERE/"native_names.csv"):
        check(row["measured_master"] not in tokens, row["measured_master"])


def check_masks():
    norm = read(E/"normalization.json")
    check(norm["gds_sha256"] == sha(GDS) and norm["spice_sha256"] == sha(SOURCE), "normalization")
    check(norm["restored_aliases"] == 94 and norm["native_masters"] == 91 and norm["text_records"] == 40981, "restoration")
    check(len(norm["layers"]) == 34 and not any(v["xor_dbu2"] for v in norm["layers"].values()), "mask changes")
    inv = data(L/"CELL_INVENTORY.csv")
    check(len(inv) == 271 and sum(int(x["child_instances"]) for x in inv) == 16379, "cell inventory")
    db = read(E/"exchange_readback.json")
    check(db["instances"] == 158 and sum(db["editable_ECO_shapes"].values()) == 3778, "exchange")
    check(db["gds_sha256"] == sha(GDS) and db["odb_sha256"] == sha(L/"A44_A_DFT_BUFFER_C32.odb"), "ODB binding")
    check(db["all_layer_polygon_xor_um2"].keys() == norm["layers"].keys()
          and not any(db["all_layer_polygon_xor_um2"].values()), "ODB masks")
    reg = read(L/"registration.json")
    check(reg["source_gds_sha256"] == sha(GDS), "parent masks")
    for f,h in reg["source_file_sha256"].items():
        path = ROOT/"layout"/Path(f).suffix[1:]/f if f in ("A44_A.def","A44_A.lef") else L/f
        check(sha(path) == h, f)
    a,b = read(E/"ring/ring_readback.json"),read(E/"ring/ring_network.json")
    check(a["user_sha256"] == sha(GDS) and a["context_sha256"] == b["context_sha256"], "ring inputs")
    check(a["joined_fingers"] == len(data(E/"ring/seams.csv")) == 162 and a["slot_ports"] == 124, "port seams")
    check(b["ring_hard_macros"] == 552 and b["expected_net_count"] == 209 and not b["shorts"] and not b["splits"], "I/O ring")
    d = E/"drc"
    inputs = read(d/"inputs.json")
    check(inputs["xor_nm2"].keys() == norm["layers"].keys(), "DRC layer coverage")
    check(inputs["source"] == sha(GDS) and inputs["assembly"] == a["context_sha256"] and not any(inputs["xor_nm2"].values()), "DRC inputs")
    summary = read(d/"summary.json")
    check(summary["gds_sha256"] == sha(GDS), "DRC scope")
    runs = summary["checks"]
    for key in ("drc","full","flatdrc","density","source_density","ringcup","emptycup","ringfull","emptyfull"):
        info = runs[key]
        blob = unpack(d/(key+".lyrdb.gz"))
        tree = ET.fromstring(blob)
        check(digest(blob) == info["sha256"] and tree.findtext("top-cell") == info["top"], key)
        check(len(tree.findall("categories/category")) == info["categories"], key)
        marks = Counter(x.findtext("category").strip("'") for x in tree.findall("items/item"))
        check(marks == info["markers"] and sum(marks.values()) == info["items"], key)
    for key, n in (("drc",722),("full",763),("flatdrc",763)):
        check(runs[key]["categories"] == n and runs[key]["items"] == 0, key)
    check(runs["density"]["items"] == 56 and runs["density"]["sha256"] == runs["source_density"]["sha256"], "density")
    check(runs["ringcup"]["sha256"] == runs["emptycup"]["sha256"] and runs["ringcup"]["items"] == 7656, "CUP")
    check(all(set(runs[k]["markers"]) == {"CUP.3"} for k in ("ringfull","emptyfull")), "ring markers")


def check_electrical():
    d = E/"electrical"
    source = read(d/"source.json")
    check(source["input_gds_sha256"] == read(E/"normalization.json")["measured_gds_sha256"], "measurement link")
    rows = data(d/"paired_frames.csv")
    check(len(rows) == 236 and len({x["case"] for x in rows}) == 107, "static coverage")
    check(all(x["new_timing"] == "True" for x in rows), "timing")
    for corner,n,base,err,margin in [("TT",77,3,14,75.948),("SS",79,5,19,1.197)]:
        all_frames = [x for x in rows if x["corner"] == corner]
        targets = [x for x in all_frames if x["target"] == "True"]
        check(round(min(float(x["new_slack"]) for x in all_frames),3) == margin, corner)
        check(len(targets) == n and sum(x["old_word"] != x["ideal"] for x in targets) == base, corner)
        delta = [int(x["new_word"],16)-int(x["ideal"],16) for x in targets]
        check(sum(v!=0 for v in delta) == err and max(map(abs,delta)) == 1, corner)
    hold = data(d/"paired_hold.csv")
    check(len(hold) == 336 and sum(x["new_pass"] == "True" for x in hold) == 325, "hold")
    dynamic = data(d/"paired_dynamic.csv")
    check(len(dynamic) == 4 and all(int(x["new_protocol"]) == 20 for x in dynamic), "dynamic protocol")
    check([round(float(x["new_LS16"]),3) for x in dynamic] == [46.865,47.117,47.205,49.383], "LS16")
    timing = data(d/"W2_SS_T128.csv")
    check(Counter((x["view"],x["valid_500"]) for x in timing) == {("C32R","True"):3,("C32H","False"):3}, "stress test")


if __name__ == "__main__":
    count = check_files()
    check_lvs()
    check_masks()
    check_electrical()
    print(f"Verified {count} tracked release files and archived results. Density, CUP and electrical limits remain open.")
