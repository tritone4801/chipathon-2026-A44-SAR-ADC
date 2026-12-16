"""Check the actual project hierarchy and replay Netgen. See README.md for tools."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from build_lvs_source import LIB_SHA, PROJECT, SC, WEST, EAST, LIMIT

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
GDS = ROOT / "gds/A44_A.gds"
CONFIG = ROOT / "lvs_config.json"
SOURCE = HERE / PROJECT
ALIASES = HERE / "lvs_aliases.csv"
TOP = "A44_A"
CORE = "A44_SAR_ADC_CORE_1000_R3_DUMMY_FILL_REPAIR"
RX = "R3P_A44_R3_RAIL_RX"
TAPS = {"R3P_endcap", "R3P_fill_1", "R3P_fill_2", "R3P_filltie", "R3P_filltie$1"}
PROGRAM = "A44_PROGRAM"
PROGRAM_FILL = Counter({SC + "__fill_1": 615, SC + "__endcap": 20, SC + "__filltie": 18})
PROFILES = {
    "ciel": ("4957b9911777b6720ca1130e258e3d8fd9b24179",
             "88a91ba53a0db6ec57dfdc236a79a340d3e5a8df0311d919131cac5632f160a8"),
    "wafer": ("088d07b5e374b9b1e7e5c5463b6a7c9c6be4cb2a",
              "f2ceac3e9b3cfb7bdd6ffdf37b79a150565be7baf7a56d5c4bc40df6fe13c551"),
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf8")


def check_config(cfg):
    expected = {CORE, LIMIT, "R3P_endcap", "R3P_fill_1", "R3P_fill_2", "R3P_filltie*",
                "R3E_endcap", "R3E_filltie"}
    require(cfg["STD_CELL_LIBRARY"] == SC and cfg["TOP_SOURCE"] == TOP
            and cfg["TOP_LAYOUT"] == "$TOP_SOURCE", "top or library")
    require(cfg["LAYOUT_FILE"] == "$UPRJ_ROOT/gds/A44_A.gds" and
            cfg["LVS_SPICE_FILES"] == ["$UPRJ_ROOT/" + SOURCE.relative_to(ROOT).as_posix()],
            "project files")
    require(cfg["INCLUDE_CONFIGS"] == ["$LVS_ROOT/tech/$PDK/lvs_config.base.json"],
            "base configuration")
    require(cfg["EXTRACT_FLATGLOB"] == [""], "Magic import boundary")
    require(set(cfg["LVS_FLATTEN"]) == expected and len(cfg["LVS_FLATTEN"]) == len(expected),
            "unexpected Netgen flatten selection")
    for key in ("EXTRACT_ABSTRACT", "LVS_IGNORE", "LVS_NOFLATTEN", "LVS_VERILOG_FILES"):
        require(not any(cfg[key]), key)


def blocks(text):
    result = {}
    for m in re.finditer(r"(?ims)^\.subckt\s+(\S+)[^\n]*\n.*?^\.ends[^\n]*", text):
        require(m[1] not in result, "duplicate definition " + m[1])
        result[m[1]] = m[0].splitlines()
    return result


def aliases():
    with ALIASES.open(newline="") as f:
        rows = list(csv.reader(f))[1:]
    names = dict(rows)
    require(len(names) == len(rows) == 97, "alias table")
    return names


def check_source():
    check_config(read(CONFIG))
    source = blocks(SOURCE.read_text())
    names = aliases()
    private = {n for n in names if n.startswith("R3P_")}
    require(set(names) <= source.keys() and len(private) == 85, "missing physical definitions")
    require(private == {n for n in source if n.startswith("R3P_")}, "unexpected R3P model")
    require(not any(n.startswith(SC + "__") for n in source), "duplicate PDK definitions")
    for name in TAPS:
        require(len(source[name]) == 2, "nonempty tap or endcap " + name)
    require([s.split()[0] for s in source[LIMIT][1:-1]] == ["Xlimit"] and
            " nfet_03v3 " in source[LIMIT][1], "RX limiter device")
    return source, private


def instances(body):
    return Counter(line.split()[-1] for line in body if line.startswith("X"))


def check_layout(raw, library):
    import klayout.db as kdb
    source, private = check_source()
    models = blocks(library.read_text())
    require(sha(library) == LIB_SHA, "Ciel standard library")
    for new, old in aliases().items():
        if old.startswith(SC + "__"):
            ref = models[old].copy()
            for j in (0, -1):
                ref[j] = ref[j].replace(old, new, 1)
            require(ref == source[new], "model identity " + new)
    layout = kdb.Layout()
    layout.read(str(GDS))
    require(layout.top_cell().name == TOP, "GDS top")
    gds_names = {c.name for c in layout.each_cell()}
    require(set(aliases()) <= gds_names, "aliases absent from layout")
    require({n for n in gds_names if n.startswith("R3P_") and not n.startswith("R3P_VIA_")}
            == private, "GDS vs source R3P coverage")
    counts = {}
    for name in (WEST, RX, EAST, "EQT__EQ_CLOCK_DRIVER"):
        placed = Counter()
        for inst in layout.cell(name).each_inst():
            child = inst.cell.name
            if not re.match(r"^(?:R3[PE]_|EQT__)?VIA_", child):
                placed[child] += inst.size()
        calls = instances(source[name])
        require(placed == calls, f"{name} placement and call counts {placed-calls} {calls-placed}")
        counts[name] = dict(sorted(calls.items()))
    # A continued .subckt header adds pins. A continued X call adds arguments.
    extracted = blocks(re.sub(r"\n\+[ \t]*", " ", raw.read_text()))
    require({n for n in extracted if n.startswith("R3P_")} == private - TAPS,
            "active R3P library coverage")
    active = instances(source[PROGRAM])
    require(len(active) == 7 and sum(active.values()) == 12, "PROGRAM reference")
    macro = layout.cell(PROGRAM)
    placed = Counter()
    vias = 0
    for inst in macro.each_inst():
        if inst.cell.name.startswith("VIA_"):
            vias += inst.size()
        else:
            placed[inst.cell.name] += inst.size()
    require(placed == active + PROGRAM_FILL and vias == 211, "PROGRAM placed hierarchy")
    labels = Counter(s.text.string for j in layout.layer_indices()
                     for s in macro.shapes(j).each() if s.is_text())
    ports = Counter(source[PROGRAM][0].split()[2:])
    require(labels == ports and sum(labels.values()) == 9, "PROGRAM direct labels")
    body = extracted[PROGRAM]
    require(Counter(body[0].split()[2:]) == ports and
            not any(line.startswith(("+", "R")) for line in body), "PROGRAM extracted terminals")
    extracted_calls = instances(body)
    require(extracted_calls - PROGRAM_FILL == active and not (extracted_calls - placed),
            "PROGRAM extracted logic")
    counts[PROGRAM] = dict(sorted(active.items()))
    return counts


def check_records(records, report):
    source, private = check_source()
    require(report.count("Final result:") == 1 and "Final result: Circuits match uniquely." in report,
            "hierarchical comparison did not match uniquely")
    require("unmatched subcell R3P_" not in report and "property errors:" not in report,
            "unmatched R3P instance or parameter error")
    cells = {}
    for row in records:
        require(not any(row.get(k) for k in ("badnets", "badelements", "properties")),
                f"differences in {row.get('name')}")
        p, q = row["pins"]
        require(p == q and "(no matching pin)" not in p, "pin difference")
        if "name" not in row:  # Primitive pin equivalences
            require(set(row) == {"pins"}, "unidentified comparison")
            continue
        name, other = row["name"]
        require(name == other and name not in cells, "ambiguous cell comparison " + name)
        for k in ("nets", "devices"):
            require(row[k][0] == row[k][1], f"{name} {k}")
        cells[name] = row
    require({n for n in cells if n.startswith("R3P_")} == private - TAPS - {LIMIT},
            "WEST leaf lost from comparison")
    for name in (TOP, WEST, EAST, RX, "EQT__EQ_CLOCK_DRIVER", "EQ_TRACK_TG16",
                 "A44_VREF_CDM_SINGLE", "A44_INPUT_BUFFER", PROGRAM):
        pins = cells[name]["pins"][0]
        require(sorted(pins) == sorted(source[name][0].split()[2:]), name + " formal pins")
    require(records[-1]["name"] == [TOP, TOP], "wrong comparison root")
    summaries = {}
    for name, expected in [(WEST, (58, 871, 1345)), (PROGRAM, (9, 18, 12)),
                           (TOP, (124, 532, 1099))]:
        row = cells[name]
        observed = len(row["pins"][0]), row["nets"][0], sum(n for _, n in row["devices"][0])
        require(observed == expected, name + " comparison totals")
        summaries[name] = dict(zip(("ports", "nets", "devices"), observed))
    require(dict(cells[WEST]["devices"][0]) == instances(source[WEST]) - Counter(
        {name: n for name, n in instances(source[WEST]).items() if name in TAPS}),
        "WEST active instance inventory")
    require(dict(cells[PROGRAM]["devices"][0]) == instances(source[PROGRAM]) and
            all(n in cells for n in instances(source[PROGRAM])), "PROGRAM cell comparisons")
    return summaries


def validate_controls(controls):
    expected = {
        "nand": ("R3P_nand2_1", "w", 8.2e-7, 1.64e-6),
        "kelvin": ("A44_INPUT_BUFFER", "r_length", 7.37e-6, 12e-6)
    }
    fault = controls["program"]
    require(fault["cell"] == PROGRAM and fault["bad_net_groups"] > 0 and
            fault["change"] == "XstateA D from da to db", "PROGRAM miswire not detected")
    for key, (cell, field, layout, altered) in expected.items():
        record = controls[key]
        require(record["cell"] == cell and len(record["properties"]) == 1, key + " sensitivity")
        a, b = record["properties"][0]
        for side, number in ((a, layout), (b, altered)):
            name, value = side[1][0]
            require(name.lower() == field and float(value) == number, key + " property values")


def capture_evidence(profile, out, code, runner, pdk):
    """Check every named stage, then repeat on identical extraction without -blackbox."""
    d = out / "check"
    lib = pdk / "libs.ref" / SC / "spice" / (SC + ".spice")
    raw = d / "ext" / ("A44_A.gds.spice" if profile == "ciel" else "A44_A.layout.spice")
    counts = check_layout(raw, lib)
    extract_log = (d / "ext.log").read_text()
    require("Extracting A44_PROGRAM into A44_PROGRAM.ext:" in extract_log and
            "electrically shorted" not in extract_log, "PROGRAM extraction or port conflicts")
    report = (d / "lvs.report").read_text()
    rows = read(d / "lvs.json")
    summary = check_records(rows, report)
    require((d / "ignore.glob").read_text().strip() == "", "ignored cells")
    require(PROGRAM not in (d / "ext/flatglob.glob").read_text().splitlines(), "PROGRAM flattened")
    require(code == (0 if profile == "ciel" else 5), "review checker status")
    notices = (d / "lvs.unflattened").read_text().splitlines()
    allowed = ({"pfet_05v0", "nfet_05v0", "pfet_03v3", "nfet_03v3", "ppolyf_s"}
               if profile == "ciel" else {"ppolyf_s", SC + "__fill_32", SC + "__fill_64"})
    require({line.split()[0] for line in notices} == allowed, "unreviewed primitive or abstract cell")

    deck = (d / "lvs.script").read_text()
    require(str(SOURCE) in deck and str(raw) in deck and str(lib) in deck, "wrong comparison files")
    before = sha(raw)
    original = SOURCE.read_text()
    start = original.index(".SUBCKT R3P_nand2_1 ")
    nand = original[:start] + original[start:].replace("W=8.2e-07", "W=1.64e-06", 1)
    kelvin = original.replace("XRkelvinP VOUTP SENSEP VSS ppolyf_s r_width=4u r_length=7.365u",
                              "XRkelvinP VOUTP SENSEP VSS ppolyf_s r_width=4u r_length=12u")
    program = original.replace("XstateA da POR_RELEASE", "XstateA db POR_RELEASE", 1)
    controls = {}
    for key, text in (("direct", original), ("nand", nand), ("kelvin", kelvin), ("program", program)):
        path = out / (key + ".spice")
        path.write_text(text)
        # Run the actual circuit check with no -blackbox and no edited extraction.
        script = deck.replace(str(d / "lvs.report"), str(out / (key + ".log")))
        script = script.replace(str(SOURCE), str(path)).replace(" -blackbox ", " ")
        require("-blackbox" not in script and str(path) in script, key)
        tcl = out / (key + ".tcl")
        tcl.write_text(script)
        with (out / (key + ".stdout")).open("wb") as fp:
            subprocess.run(["netgen", "-batch", "source", str(tcl)], cwd=out,
                           stdout=fp, stderr=subprocess.STDOUT, check=True)
        trial = read(out / (key + ".json"))
        require(sha(raw) == before, "changed extraction")
        if key == "direct":
            require(sha(path) == sha(SOURCE) and trial == rows, "comparison without -blackbox")
            check_records(trial, (out / "direct.log").read_text())
        elif key == "program":
            bad, = [r for r in trial if r.get("name") == [PROGRAM, PROGRAM]]
            require(sha(path) != sha(SOURCE) and bad.get("badnets") and
                    "Final result: Circuits match uniquely." not in (out / "program.log").read_text(),
                    "PROGRAM miswire not rejected")
            controls[key] = dict(cell=PROGRAM, change="XstateA D from da to db",
                                 bad_net_groups=len(bad["badnets"]), altered_source_sha256=sha(path))
        else:
            bad, = [r for r in trial if r.get("properties")]
            require(sha(path) != sha(SOURCE), "ineffective negative control")
            controls[key] = dict(cell=bad["name"][0], properties=bad["properties"],
                                 altered_source_sha256=sha(path))
    validate_controls(controls)
    evidence = out / "evidence"
    evidence.mkdir()
    shutil.copyfile(d / "lvs.json", evidence / "comparison.json")
    (evidence / "comparison.log.gz").write_bytes(gzip.compress((d / "lvs.report").read_bytes(), mtime=0))
    write(evidence / "result.json", dict(
        profile=profile, checker_commit=PROFILES[profile][0], runner_exit=code,
        wrapper_notices=notices, netgen_unique=True, identical_without_blackbox=True,
        source_sha256=sha(SOURCE), gds_sha256=sha(GDS), config_sha256=sha(CONFIG),
        aliases_sha256=sha(ALIASES), sc_sha256=sha(lib), raw_sha256=before,
        comparison_sha256=sha(d / "lvs.report"), json_sha256=sha(d / "lvs.json"),
        inputs={str(f.relative_to(runner)): sha(f) for f in (
            runner / "run_full_lvs", runner / "run_extract", runner / "tech/magicrc",
            runner / "tech/gf180mcuD/lvs_config.base.json",
            runner / "tech/gf180mcuD/gf180mcuD_setup.tcl")},
        magic_tech_sha256=sha(pdk / "libs.tech/magic/gf180mcuD.tech"),
        instance_counts=counts, summary=summary, controls=controls))
    print(profile, "run_full_lvs exit", code, "Netgen unique match", summary,
          "no -blackbox replay identical, both property controls and PROGRAM miswire rejected")


def verify_saved(profile):
    path = HERE / "results/hierarchy" / profile
    result = read(path / "result.json")
    require(result["profile"] == profile and result["checker_commit"] == PROFILES[profile][0]
            and result["inputs"]["run_full_lvs"] == PROFILES[profile][1], "checker version")
    for key, ref in (("source", SOURCE), ("gds", GDS), ("config", CONFIG), ("aliases", ALIASES),
                     ("json", path / "comparison.json")):
        require(result[key + "_sha256"] == sha(ref), key + " binding")
    require(result["runner_exit"] == (0 if profile == "ciel" else 5), "runner status")
    require(result["sc_sha256"] == LIB_SHA and result["identical_without_blackbox"]
            and result["netgen_unique"], "replay status")
    log = gzip.decompress((path / "comparison.log.gz").read_bytes())
    require(hashlib.sha256(log).hexdigest() == result["comparison_sha256"], "report hash")
    rows = read(path / "comparison.json")
    require(check_records(rows, log.decode()) == result["summary"], "summary")
    source, _ = check_source()
    for key in (WEST, EAST, RX, "EQT__EQ_CLOCK_DRIVER", PROGRAM):
        require(result["instance_counts"][key] == instances(source[key]), key + " source calls")
    validate_controls(result["controls"])
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--profile", choices=PROFILES, default="ciel")
    args = p.parse_args()
    check_config(read(CONFIG))
    pdk = Path(os.environ["PDK_ROOT"]).resolve() / "gf180mcuD"
    checkout = Path(os.environ["LVS_ROOT"]).resolve()
    require(sha(checkout / "run_full_lvs") == PROFILES[args.profile][1],
            "wrong extra_be_checks checkout")
    out = args.output.resolve()
    require(not out.is_relative_to(checkout) and
            not any(" " in str(f) for f in (out, ROOT, checkout, pdk)),
            "use a fresh directory outside the checker and paths without spaces")
    out.mkdir(exist_ok=False, parents=True)
    runner = checkout
    if args.profile == "ciel":
        # Use matching Magic and Netgen files only in an isolated copy. Never
        # modify the live PDK or a shared extra_be_checks checkout.
        runner = out / "checker"
        shutil.copytree(checkout, runner, ignore=shutil.ignore_patterns(".git"))
        tech = runner / "tech/gf180mcuD"
        for f in (pdk / "libs.tech/magic").glob("*.tech"):
            shutil.copyfile(f, tech / f.name)
        shutil.copyfile(pdk / "libs.tech/netgen/gf180mcuD_setup.tcl", tech / "gf180mcuD_setup.tcl")
    work = str(out / "check")
    env = dict(os.environ, PDK=pdk.name, PDK_ROOT=str(pdk.parent), UPRJ_ROOT=str(ROOT),
               LVS_ROOT=str(runner), WORK_ROOT=work, LOG_ROOT=work, SIGNOFF_ROOT=work)
    with (out / "run.log").open("wb") as fp:
        proc = subprocess.run([str(runner / "run_full_lvs"), str(CONFIG)], cwd=out,
                              env=env, stdout=fp, stderr=subprocess.STDOUT)
    (out / "exit.code").write_text(str(proc.returncode) + "\n")
    capture_evidence(args.profile, out, proc.returncode, runner, pdk)
    # Preserve the wrapper's own exit status even when the circuit matches.
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
