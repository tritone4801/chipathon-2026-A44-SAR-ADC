"""Run the organizer checker as shipped and validate every Netgen comparison."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def check_config(c):
    key = hashlib.sha256((json.dumps(c, indent=2)+"\n").encode()).hexdigest()
    if key != "71281bef0ccddfa9e50307d59743259aa199f12d358d95342aa98481c3d8bd7b":
        raise ValueError("Unexpected configuration")


SC = "gf180mcu_fd_sc_mcu7t5v0"
SOURCE = HERE/"A44_A_DFT_BUFFER_C32.spice"
GDS = ROOT/"gds/A44_A.gds"
CONFIG = ROOT/"lvs_config.json"
CHECKER = "22e8ccf9368b89c30d5f017784e3ce9b478bf884"


def check(ok, why):
    if not ok:
        raise ValueError(why)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def compare(rows, report):
    check("Final result: Circuits match uniquely." in report, "Netgen comparison")
    pins = re.search(r"(?im)^\.subckt A44_A (.+)$", SOURCE.read_text())[1].split()
    cells = {}
    for r in rows:
        check(not any(r.get(t) for t in ("badnets", "badelements", "properties")), "mismatch")
        check(r["pins"][0] == r["pins"][1], "pin mismatch")
        if "name" not in r:
            continue
        a, b = r["name"]
        check(a == b and a not in cells, a)
        check(r["nets"][0] == r["nets"][1] and sorted(r["devices"][0]) == sorted(r["devices"][1]), a)
        cells[a] = dict(pins=len(r["pins"][0]), nets=r["nets"][0], devices=sum(n for _, n in r["devices"][0]))
    check(rows[-1]["name"] == ["A44_A"]*2 and set(rows[-1]["pins"][0]) == set(pins), "slot pins")
    for name, ports, nets in (("A44_A", 124, 532), ("A44_PROGRAM", 9, 18),
                              ("A44_R3_SAR_WEST", 58, 871), ("A44_R3_DFT_EAST", 33, 459),
                              ("A44_INPUT_BUFFER", 6, 30)):
        check((cells[name]["pins"], cells[name]["nets"]) == (ports, nets), name)
    check(cells["A44_PROGRAM"]["devices"] == 12, "PROGRAM logic")
    check(sum(n.startswith(SC+"__") for n in cells) == 82, "standard cell coverage")
    return cells


def inspect(out, runner, pdk, paired):
    d = out/"check"
    raw = d/"ext/A44_A.layout.spice"
    lib = pdk/"libs.ref"/SC/"spice"/(SC+".spice")
    deck = (d/"lvs.script").read_text()
    check(sha(lib) == "0e126c5e10e45e705a83acfa47f6fd2c4ef0357e99c339dec43cdc16bfb13664", "PDK SPICE")
    check(all(deck.count("readnet spice {"+str(f)+"}") == 1 for f in (SOURCE, raw, lib)), "source bindings")
    check(not (d/"ignore.glob").read_text().strip(), "ignored cells")
    check("A44_PROGRAM" not in (d/"ext/flatglob.glob").read_text().splitlines(), "flattened PROGRAM")
    rows = read(d/"lvs.json")
    cells = compare(rows, (d/"lvs.report").read_text())
    notices = (d/"lvs.unflattened").read_text().splitlines()
    if not paired:
        check(not notices, "unreviewed stock checker notices")
    before = sha(raw)
    original = SOURCE.read_text()
    library = lib.read_text()
    start = library.index(".SUBCKT "+SC+"__nand2_1 ")
    nand = library[:start]+library[start:].replace("W=8.2e-07", "W=1.64e-06", 1)
    well = original.replace("XRref VDD BN VDD ppolyf_u r_width=2u r_length=17.65u",
                            "XRref VDD BN VDD ppolyf_u r_width=2u r_length=25u", 1)
    program = original.replace("XstateA da POR_RELEASE", "XstateA db POR_RELEASE", 1)
    controls = {}
    for key, ref, text in (("direct", SOURCE, original), ("nand", lib, nand),
                           ("resistor", SOURCE, well), ("program", SOURCE, program)):
        path = out/(key+".spice")
        path.write_text(text)
        script = deck.replace(str(d/"lvs.report"), str(out/(key+".log")))
        script = script.replace(str(ref), str(path)).replace(" -blackbox ", " ")
        check("-blackbox" not in script and str(path) in script, key)
        tcl = out/(key+".tcl")
        tcl.write_text(script)
        with (out/(key+".stdout")).open("wb") as fp:
            subprocess.run(["netgen", "-batch", "source", str(tcl)], cwd=out,
                           stdout=fp, stderr=subprocess.STDOUT, check=True)
        trial = read(out/(key+".json"))
        check(sha(raw) == before, "changed extraction")
        if key == "direct":
            check(sha(path) == sha(SOURCE) and trial == rows, "comparison without -blackbox")
            compare(trial, (out/"direct.log").read_text())
        elif key == "program":
            bad, = [r for r in trial if r.get("name") == ["A44_PROGRAM"]*2]
            check(sha(path) != sha(ref) and bad.get("badnets") and
                  "Final result: Circuits match uniquely." not in (out/"program.log").read_text(),
                  "PROGRAM miswire not rejected")
            controls[key] = dict(cell="A44_PROGRAM", change="XstateA D from da to db",
                                 bad_net_groups=len(bad["badnets"]), altered_sha256=sha(path))
        else:
            bad, = [r for r in trial if r.get("properties")]
            name = SC+"__nand2_1" if key == "nand" else "A44_INPUT_BUFFER"
            check(sha(path) != sha(ref) and bad["name"] == [name]*2, key+" negative control")
            controls[key] = dict(cell=name, properties=bad["properties"], altered_sha256=sha(path))
    evidence = out/"evidence"
    evidence.mkdir()
    for source, dest in [(d/"lvs.report","comparison.log"), (d/"lvs.json","comparison.json"),
                         (out/"run.log","run.log"), (out/"direct.log","direct.log")]:
        (evidence/(dest+".gz")).write_bytes(gzip.compress(source.read_bytes(), mtime=0))
    rec = dict(profile="Ciel paired" if paired else "stock wafer.space-run1", checker_commit=CHECKER,
               runner_exit=int((out/"exit.code").read_text()), wrapper_notices=notices, netgen_unique=True,
               identical_without_blackbox=True, gds_sha256=sha(GDS), source_sha256=sha(SOURCE),
               config_sha256=sha(CONFIG), sc_sha256=sha(lib), raw_sha256=before, comparison_sha256=sha(d/"lvs.report"),
               json_sha256=sha(d/"lvs.json"), runner_files={str(f.relative_to(runner)): sha(f) for f in (
                   runner/"run_full_lvs",runner/"run_extract",runner/"tech/magicrc",
                   runner/"tech/gf180mcuD/known_abstract_filter.awk",runner/"tech/gf180mcuD/gf180mcuD_setup.tcl")},
               magic_tech_sha256=sha(pdk/"libs.tech/magic/gf180mcuD.tech"), controls=controls,
               named_comparisons=len(cells), comparison_sections=len(rows), cells=cells)
    (evidence/"result.json").write_text(json.dumps(rec,indent=2)+"\n")
    print(rec["profile"], "exit", rec["runner_exit"], "matched", len(cells), "named cells. All controls rejected.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path)
    ap.add_argument("--ciel", action="store_true", help="Repeat with Ciel technology files in a private checker copy")
    args = ap.parse_args()
    check_config(read(CONFIG))
    pdk = Path(os.environ["PDK_ROOT"]).resolve()/"gf180mcuD"
    checkout = Path(os.environ["LVS_ROOT"]).resolve()
    check(sha(checkout/"run_full_lvs") == "f2ceac3e9b3cfb7bdd6ffdf37b79a150565be7baf7a56d5c4bc40df6fe13c551", "checker revision")
    out = args.output.resolve()
    check(not out.is_relative_to(checkout) and not any(" " in str(f) for f in (out,ROOT,checkout,pdk)), "paths")
    out.mkdir(exist_ok=False, parents=True)
    runner = checkout
    if args.ciel:
        runner = out/"checker"
        # The upstream nowell link may dangle. The normal extraction uses Ciel wells.
        shutil.copytree(checkout, runner, ignore=shutil.ignore_patterns(".git"), ignore_dangling_symlinks=True)
        tech = runner/"tech/gf180mcuD"
        for f in (pdk/"libs.tech/magic").glob("*.tech"):
            shutil.copyfile(f, tech/f.name)
        shutil.copyfile(pdk/"libs.tech/netgen/gf180mcuD_setup.tcl", tech/"gf180mcuD_setup.tcl")
    work = str(out/"check")
    env = dict(os.environ, PDK=pdk.name, PDK_ROOT=str(pdk.parent), UPRJ_ROOT=str(ROOT),
               LVS_ROOT=str(runner), WORK_ROOT=work, LOG_ROOT=work, SIGNOFF_ROOT=work)
    with (out/"run.log").open("wb") as fp:
        proc = subprocess.run([str(runner/"run_full_lvs"), str(CONFIG)], cwd=out,
                              env=env, stdout=fp, stderr=subprocess.STDOUT)
    (out/"exit.code").write_text(str(proc.returncode)+"\n")
    inspect(out, runner, pdk, args.ciel)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
