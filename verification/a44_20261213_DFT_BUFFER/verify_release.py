"""Check saved release files and reports without invoking any EDA tools."""
import collections
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from verify_hierarchy import verify_saved
from verify_wafer import check_saved as check_wafer_filter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RESULTS = HERE / "results"


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def data(path):
    return json.loads((RESULTS / path).read_bytes())


def report(key):
    raw = gzip.decompress((RESULTS / "drc" / (key + ".lyrdb.gz")).read_bytes())
    xml = ET.fromstring(raw)
    cats = [r.findtext("name") for r in xml.findall("categories/category")]
    markers = collections.Counter(
        (r.findtext("category").strip("'"), r.findtext("cell"),
         tuple(v.text for v in r.findall("values/value")))
        for r in xml.findall("items/item")
    )
    meta = drc["runs"][key]
    check(hashlib.sha256(raw).hexdigest() == meta["sha_report"], key + " report hash")
    check(xml.findtext("top-cell") == meta["top"], key + " top")
    check(len(cats) == meta["categories_evaluated"], key + " categories")
    check(sum(markers.values()) == meta["items"], key + " marker count")
    return sorted(cats), markers


def verify_views(files):
    layout = ROOT / "layout"
    meta = json.loads((layout / "CURRENT_LAYOUT.json").read_bytes())
    check(meta["version"] == "A44_A_DFT_BUFFER", "release")
    for rel, expected in meta["sha256"].items():
        path = ROOT / rel
        check(path in files and sha(path) == expected, rel)
    for fixed, named in meta["fixed_path_aliases"].items():
        check(sha(ROOT / fixed) == sha(ROOT / named), fixed + " != " + named)
    with (ROOT / meta["module_naming_map"]).open(newline="") as f:
        catalog = list(csv.DictReader(f))
    with (ROOT / meta["embedded_cells"]).open(newline="") as f:
        inventory = {row["gds_cell"]: row for row in csv.DictReader(f)}
    binding = json.loads((ROOT / meta["image_binding"]).read_bytes())
    check(binding["source_sha256"] == sha(ROOT / "gds/A44_A.gds"), "source stream")
    check(len(inventory) == 317 and len(catalog) == len(binding["views"]) == 14, "inventory size")
    check(len({row["role"] for row in catalog}) == len(catalog), "duplicate role")
    for row, view in zip(catalog, binding["views"]):
        stem = row["canonical_public_stem"]
        check(stem.endswith("_DFT_BUFFER") and stem == view["stem"], stem)
        check(view["role"] == row["role"] and view["exact_hierarchy_match"], stem)
        check(view["top"] == row["def_or_frozen_hierarchy_contract_name"], stem)
        cell = inventory[view["top"]]
        check(float(cell["bbox_width_um"]) == float(row["bbox_w_um"]) == view["width_um"], stem)
        check(float(cell["bbox_height_um"]) == float(row["bbox_h_um"]) == view["height_um"], stem)
        for key, column in [("gds", "published_gds"), ("image", "image")]:
            path = (layout / row[column]).resolve()
            check(path in files and path == ROOT / view[key] and path.stem == stem, stem)
            check(sha(path) == view[key + "_sha256"] == row[key + "_sha256"], stem)
    config = json.loads((ROOT / "lvs_config.json").read_bytes())
    top = meta["repository_top"]
    check(config["TOP_SOURCE"] == top["design"] == "A44_A", "top name")
    check(config["LAYOUT_FILE"] == "$UPRJ_ROOT/" + top["gds"], "layout selection")
    check(config["LVS_SPICE_FILES"] == ["$UPRJ_ROOT/" + top["lvs_reference"]], "source selection")
    check(data("exchange_readback.json")["techlef_sha256"] == data("provenance.json")["techlef_sha256"],
          "technology LEF")


def verify():
    files = set()
    for line in (HERE / "SHA256SUMS").read_text().splitlines():
        expected, rel = line.split("  ", 1)
        path = (ROOT / rel).resolve()
        check(path.is_relative_to(ROOT) and path not in files, rel)
        check(sha(path) == expected, "changed file " + rel)
        files.add(path)
    verify_views(files)
    gds = ROOT / "gds/A44_A.gds"
    check(gds in files and HERE / "A44_A_DFT_BUFFER.spice" in files, "missing primary input")
    program = HERE / "program"
    rebuild = json.loads((program / "rebuild.json").read_bytes())
    routed = gzip.decompress((program / "A44_PROGRAM.routed.gds.gz").read_bytes())
    check(hashlib.sha256(routed).hexdigest() == rebuild["routed_sha256"] and
          rebuild["slot_sha256"] == sha(gds), "PROGRAM stream binding")
    check(rebuild["expanded_label_multiset_equal"] and rebuild["expanded_labels"] == 5290 and
          rebuild["direct_labels_before"] == 5290 and rebuild["direct_labels_after"] == 9 and
          sum(rebuild["program_instances"].values()) == 876, "PROGRAM hierarchy")
    for field in ("program_xor_nm2", "slot_xor_nm2"):
        check(len(rebuild[field]) == 35 and not any(rebuild[field].values()), field)
    controls = json.loads((program / "controls.json").read_bytes())
    cases = controls["cases"]
    before, after = cases["same_settings_before"], cases["same_settings_after"]
    check(before["slot_sha256"] == rebuild["previous_sha256"] and
          after["slot_sha256"] == sha(gds) and
          before["config_sha256"] == after["config_sha256"] == sha(ROOT / "lvs_config.json"),
          "PROGRAM same-settings comparison")
    for key, item in cases.items():
        path = (program / item["report"]).resolve()
        check(path in files, "missing PROGRAM control")
        report_data = gzip.decompress(path.read_bytes())
        check(hashlib.sha256(report_data).hexdigest() == item["report_sha256"] and
              ("Final result: " + item["comparison"]).encode() in report_data, key)
    check(len(before["extracted_program_pins"]) == 40 and len(before["program_zero_ohm_cards"]) == 22
          and before["runner_exit"] == 4 and len(after["extracted_program_pins"]) == 9
          and not after["program_zero_ohm_cards"] and after["runner_exit"] == 5, "PROGRAM ports")
    for item, expected in ((before, 1356), (after, 0)):
        extract = (program / item["extraction_log"]).resolve()
        check(extract in files, "missing extraction log")
        raw_log = gzip.decompress(extract.read_bytes())
        check(hashlib.sha256(raw_log).hexdigest() == item["extraction_log_sha256"] and
              raw_log.count(b"electrically shorted") == item["port_warning_lines"] == expected,
              "PROGRAM extraction log")
    slot = data("lvs/result.json")
    for field, path in [
        ("gds", gds), ("source", HERE / "A44_A_DFT_BUFFER.spice"), ("config", ROOT / "lvs_config.json"),
        ("info", ROOT / "info.yaml"), ("ports", HERE / "ports.tcl"),
        ("comparison", RESULTS / "lvs/comparison.log")
    ]:
        check(slot[field + "_sha256"] == sha(path), field)
    check(slot["magic_drc"] == 0 and slot["unique"] and slot["extracted_netlist_changes"] == 0, "LVS")
    log = (RESULTS / "lvs/comparison.log").read_text()
    check("Final result: Circuits match uniquely." in log, "top comparison")
    for name in ["SLOT_FLAT", "A44_A"]:
        pins = set(re.findall(r"Cell " + name + r" \(\d+\) disconnected node: (\S+)", log))
        check(pins == {"DFT_SDO_IN", "DFT_MON_IN", *(f"DOUT_IN[{j}]" for j in range(8))}, name)
    records = data("lvs/comparison.json")
    for rec in records:
        for key in ["badnets", "badelements", "properties"]:
            check(not rec.get(key), key)
    last = records[-1]
    a, b = last["pins"]
    check(a == b and len(set(a)) == 124 and last["nets"] == [11043, 11043], "top nets and pins")
    check(last["devices"][0] == last["devices"][1] == slot["devices"], "devices")
    negative = data("lvs/negative_control.json")
    check(len(negative["properties"]) == 2 and negative["raw_layout_sha256"] == slot["raw_sha256"]
          and negative["outcome"] == "REJECT_PROPERTY_MISMATCH", "XC8 negative control")
    profiles = [verify_saved(name) for name in ("ciel", "wafer")]
    check(profiles[0]["summary"] == profiles[1]["summary"], "hierarchical summaries")
    check_wafer_filter()
    check(controls["checker_commit"] == profiles[1]["checker_commit"] and
          controls["source_sha256"] == slot["source_sha256"] and
          after["extracted_sha256"] == profiles[1]["raw_sha256"] and
          after["report_sha256"] == profiles[1]["comparison_sha256"], "PROGRAM comparison binding")
    meta = json.loads((ROOT / "layout/CURRENT_LAYOUT.json").read_bytes())
    flags = json.loads((HERE / "STATUS.json").read_bytes())
    provenance = data("provenance.json")
    for key in ("config", "source"):
        expected = slot[key + "_sha256"]
        check(flags[key + "_sha256"] == expected and
              provenance[("project_" if key == "source" else "") + key + "_sha256"] == expected,
              key + " release metadata")
    check(flags["hierarchy"] == meta["checks"]["hierarchy"], "hierarchy metadata")
    check(flags["hierarchy"]["summary"] == profiles[0]["summary"] and
          flags["hierarchy"]["runner_exit"] == {r["profile"]: r["runner_exit"] for r in profiles},
          "hierarchy totals")
    for name in ("ciel", "wafer"):
        for report_file in ("result.json", "comparison.json", "comparison.log.gz"):
            check(RESULTS / "hierarchy" / name / report_file in files, "missing hierarchy evidence")
    rr = data("ring/ring_readback.json")
    rn = data("ring/ring_network.json")
    check(rr["user_sha256"] == sha(gds) and rn["context_sha256"] == rr["context_sha256"], "context")
    check(rr["joined_fingers"] == 162 and rr["full_width_metal2_seams"], "seams")
    with (RESULTS / "ring/seams.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    check(len(rows) == 162 and len({r["port"] for r in rows}) == 124, "seam table")
    check(rn["expected_net_count"] == 209 and not rn["splits"] and not rn["shorts"], "network")
    check(rn["native_pad_macro_terminal_probes"] == 2380 and rn["outer_metal5_pads"] == 88, "probes")
    odb = data("exchange_readback.json")
    for key, rel in [("gds", "gds/A44_A.gds"), ("def", "layout/def/A44_A.def"),
                     ("lef", "layout/lef/A44_A.lef"), ("odb", "layout/a44_20261213_DFT_BUFFER/A44_A_DFT_BUFFER.odb")]:
        check(sha(ROOT / rel) == odb[key + "_sha256"], rel)
    xor = odb["all_layer_polygon_xor_um2"]
    check(len(xor) == 35 and not any(xor.values()), "reconstruction XOR")
    control, original = report("mainOrg")
    expected, issues = report("organizer")
    check(control == expected and original == issues and sum(issues.values()) == 2, "DRC control")
    check({k[0] for k in original} == {"NW.2b_LV"}, "organizer markers")
    check(report("a6Full")[1] == issues, "pre-ECO control")
    for name in ["native", "nativeExtended", "shipOrg", "shipExtended", "shipFlatGds"]:
        cats, items = report(name)
        check(not items and (len(cats) == 763 if name.endswith("Extended") else cats == expected), name)
        if name != "shipFlatGds":
            check(drc["runs"][name]["sha256"] == sha(gds), name)
    flat = data("drc/flat_xor.json")
    check(flat["flat"] == drc["runs"]["shipFlatGds"]["sha256"] and flat["source"] == sha(gds)
          and not any(flat["xor_nm2"].values()), "flattened mask")
    filled = report("shipCUP")[1]
    blank = report("emptyCUP")[1]
    check(filled == blank and sum(filled.values()) == 7656 and len(filled) == 5104, "flat CUP delta")
    for name in ["ringClean", "ringEmpty", "shipCUP", "emptyCUP"]:
        check({m[0] for m in report(name)[1]} == {"CUP.3"}, name)
        target = rr["context_sha256"] if name in ["ringClean", "shipCUP"] else drc["empty_gds_sha256"]
        check(drc["runs"][name]["sha256"] == target, name)
    print(f"Verified {len(files)} files and saved reports. Slot DRC 0, flat LVS 124 pins, "
          "hierarchical Netgen PROGRAM 9, WEST 58 and top 124 pins, runner exits 0 (Ciel) and 5 "
          "(stock wafer warning), isolated filter proposal 0, 209 context nets, "
          "flat CUP.3 delta 0. No tools rerun.")


if __name__ == "__main__":
    drc = data("drc/summary.json")
    verify()
