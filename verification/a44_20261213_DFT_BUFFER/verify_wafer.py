"""Compare the pinned wafer runner with a private copy using the proposed GF180D filter."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

from verify_hierarchy import (CONFIG, GDS, HERE, ROOT, SOURCE, SC, check_layout,
                              check_records, read, require, sha, verify_saved, write)

FILTER = Path("tech/gf180mcuD/known_abstract_filter.awk")
PATCH = HERE / "gf180-ppolyf_s.patch"
STOCK = HERE / "results/hierarchy/wafer"
SAVED = HERE / "results/wafer_filter"
FILTER_HASHES = {"stock": "38f072b0978347742eeb58fc7e3821f55e85bb46adb70d3826863a48244d314e",
                 "proposal": "6b539d36b3e45700b99133bad0f9c318acc54122249b9ee6c138f67326027665"}
BUFFER = "A44_INPUT_BUFFER"
KELVIN = "XRkelvinP VOUTP SENSEP VSS ppolyf_s r_width=4u r_length=7.365u"
FAULTS = {
    "length": (KELVIN, KELVIN.replace("7.365u", "12u")),
    "width": (KELVIN, KELVIN.replace("4u", "6u")),
    "bulk": (KELVIN, KELVIN.replace("VSS", "VDD")),
    "connection": (KELVIN, KELVIN.replace("SENSEP", "SENSEN")),
    "missing": (KELVIN, ""),
    "type": (KELVIN, KELVIN.replace("ppolyf_s", "ppolyf_u")),
    "unknown": (KELVIN, KELVIN.replace("ppolyf_s", "ppolyf_s_other")),
    "program": ("XstateA da POR_RELEASE", "XstateA db POR_RELEASE"),
}


def check_fault(key, rows, code):
    cell = "A44_PROGRAM" if key == "program" else BUFFER
    row, = [r for r in rows if r.get("name") == [cell, cell]]
    if key in ("length", "width"):
        prop = "r_" + key
        values = (7.37e-6, 12e-6) if key == "length" else (4e-6, 6e-6)
        pair, = row["properties"]
        require(code == 6 and len(pair) == 2 and "RkelvinP" in pair[1][0], key)
        for side, target in zip(pair, values):
            (label, value), = side[1]
            require(label == prop and float(value) == target, key + " property")
    else:
        require(code == 4 and row.get("badnets"), key + " fault missed")


def check_saved(folder=SAVED):
    original = verify_saved("wafer")
    result = read(folder / "result.json")
    require(result["checker_commit"] == original["checker_commit"] and
            result["patch_sha256"] == sha(PATCH) and result["filters"] == FILTER_HASHES, "checker")
    require(result["exit"] == {"stock": 5, "proposal": 0}, "unexpected runner result")
    for key in ("gds_sha256", "source_sha256", "config_sha256", "raw_sha256", "json_sha256"):
        require(result[key] == original[key], key)
    logs = [gzip.decompress(p.read_bytes()) for p in
            (STOCK / "comparison.log.gz", folder / "proposal.log.gz")]
    require(hashlib.sha256(logs[1]).hexdigest() == result["proposal_report_sha256"], "report")
    require(logs[0].split(b"\nWarning: device level")[0] ==
            logs[1].split(b"\nNotice: LVS completed")[0], "changed Netgen report")
    fills = [SC + "__fill_" + n + " contains no devices" for n in ("32", "64")]
    require(logs[1].decode().splitlines()[-2:] == fills, "unexpected abstract views")
    require(result["unlisted_stock"] == ["ppolyf_s is a black box in the layout and source",
                                         "ppolyf_s contains no devices"], "classification")
    raw = gzip.decompress((folder / "faults.json.gz").read_bytes())
    require(hashlib.sha256(raw).hexdigest() == result["faults_sha256"], "fault evidence")
    reports = json.loads(raw)
    require(reports.keys() == FAULTS.keys(), "incomplete controls")
    for key, (before, after) in FAULTS.items():
        codes = result["fault_exits"][key]
        require(len(codes) == 2 and codes[0] == codes[1], key + " divergent exit")
        changed = SOURCE.read_text().replace(before, after, 1).encode()
        require(result["fault_sources"][key] == hashlib.sha256(changed).hexdigest(), key)
        check_fault(key, reports[key], codes[0])
    return result


def replay(out):
    saved = verify_saved("wafer")
    stock = Path(os.environ["LVS_ROOT"]).resolve()
    pdk = Path(os.environ["PDK_ROOT"]).resolve() / "gf180mcuD"
    lib = pdk / "libs.ref" / SC / "spice" / (SC + ".spice")
    proposal = out / "checker"
    extract_tech = pdk / "libs.tech/magic/gf180mcuD-extract.tech"
    require(sha(extract_tech) == "8b29ea04ec6dcf293259494a7715b88f5636c2a4fd8ac3a5ba6b4a5ff74e8c9d",
            "expected Ciel GF180D extraction models")
    require("device rsubcircuit ppolyf_s" in extract_tech.read_text(), "resistor model")
    require(not out.is_relative_to(stock) and not out.is_relative_to(ROOT) and
            not any(" " in str(p) for p in (out, stock, ROOT, pdk)), "use a fresh external path")
    require(sha(stock / FILTER) == FILTER_HASHES["stock"], "use the pinned unmodified filter")
    for rel, digest in saved["inputs"].items():
        require(sha(stock / rel) == digest, rel)
    out.mkdir(parents=True, exist_ok=False)
    shutil.copytree(stock, proposal, symlinks=True, ignore=shutil.ignore_patterns(".git"))
    subprocess.run(["git", "apply", str(PATCH)], cwd=proposal, check=True)
    require(sha(proposal / FILTER) == FILTER_HASHES["proposal"], "patch")
    for p in proposal.rglob("*"):
        if p.is_file() and p.relative_to(proposal) != FILTER:
            require(sha(p) == sha(stock / p.relative_to(proposal)), p.name)
    # A similarly named project cell must still be reported.
    probe = ("Matching pins of ppolyf_s_other in circuits 1 and 2\n"
             "Circuit ppolyf_s_other contains no devices.\n")
    actual = subprocess.check_output(["awk", "-f", proposal / FILTER], input=probe.encode())
    require(actual == probe.encode(), "filter matches non-primitives")
    runners = {"stock": stock, "proposal": proposal}

    def run(job):
        profile, key = job
        runner = runners[profile]
        d = out / profile / key
        work = d / "check"
        work.mkdir(parents=True)
        command = [runner / "run_full_lvs"]
        config = CONFIG
        if key != "positive":
            # Reuse each runner's own positive extraction, byte for byte.
            base = out / profile / "positive/check"
            (work / "ext").mkdir()
            for rel in ("layout.cells", "verilog.cells", "ext.log", "ext/abstract.glob",
                        "ext/A44_A.layout.spice"):
                shutil.copyfile(base / rel, work / rel)
            before, after = FAULTS[key]
            source = d / "source.spice"
            text = SOURCE.read_text()
            require(text.count(before) == 1, key + " source")
            source.write_text(text.replace(before, after, 1))
            config = d / "config.json"
            write(config, dict(read(CONFIG), LVS_SPICE_FILES=[str(source)]))
            command.append("--noextract")
        env = dict(os.environ, UPRJ_ROOT=str(ROOT), PDK_ROOT=str(pdk.parent), PDK=pdk.name,
                   LVS_ROOT=str(runner), WORK_ROOT=str(work), LOG_ROOT=str(work), SIGNOFF_ROOT=str(work))
        with (d / "run.log").open("wb") as log:
            code = subprocess.run(command + [config], cwd=d, env=env, stdout=log,
                                  stderr=subprocess.STDOUT).returncode
        (d / "exit.code").write_text(str(code) + "\n")
        raw = work / "ext/A44_A.layout.spice"
        require(sha(raw) == saved["raw_sha256"], key + " extraction")
        require(not (work / "ignore.glob").read_text().strip(), "ignored cell")
        rows = read(work / "lvs.json")
        if key == "positive":
            check_layout(raw, lib)
            require(sha(work / "lvs.json") == saved["json_sha256"], "changed comparisons")
            require("electrically shorted" not in (work / "ext.log").read_text(), "pin warning")
            check_records(rows, (work / "lvs.report").read_text())
            buffer, = [r for r in rows if r.get("name") == [BUFFER, BUFFER]]
            require(all(dict(x)["ppolyf_s"] == 2 for x in buffer["devices"]), "Kelvin pair")
        else:
            check_fault(key, rows, code)
        return code

    def pair(key):
        jobs = [(profile, key) for profile in runners]
        with ThreadPoolExecutor(2) as pool:
            codes = list(pool.map(run, jobs))
        a, b = [out / profile / key / "check" for profile in runners]
        for rel in ("lvs.json", "gf180mcuD_setup.tcl", "ext/abstract.glob", "flatten.glob",
                    "noflatten.glob", "ignore.glob"):
            require(sha(a / rel) == sha(b / rel), key + " differs in " + rel)
        return codes

    exits = dict(zip(runners, pair("positive")))
    a, b = [out / profile / "positive/check" for profile in runners]
    require(sha(a / "lvs.report") == saved["comparison_sha256"], "stock report")
    abstract = set((a / "ext/abstract.glob").read_text().splitlines())
    notices = (a / "lvs.unflattened").read_text().splitlines()
    unlisted = [line for line in notices if line.split()[0] not in abstract]
    require(notices == saved["wrapper_notices"] and
            (b / "lvs.unflattened").read_text().splitlines() == notices[2:], "notices")
    fault_exits = {key: pair(key) for key in FAULTS}
    require(sha(stock / FILTER) == FILTER_HASHES["stock"], "original checker modified")
    evidence = out / "evidence"
    evidence.mkdir()
    faults = json.dumps({key: read(out / "stock" / key / "check/lvs.json") for key in FAULTS},
                        indent=2).encode()
    (evidence / "faults.json.gz").write_bytes(gzip.compress(faults, mtime=0))
    (evidence / "proposal.log.gz").write_bytes(gzip.compress((b / "lvs.report").read_bytes(), mtime=0))
    write(evidence / "result.json", dict(
        checker_commit=saved["checker_commit"], patch_sha256=sha(PATCH), filters=FILTER_HASHES,
        gds_sha256=sha(GDS), config_sha256=sha(CONFIG), source_sha256=sha(SOURCE),
        raw_sha256=saved["raw_sha256"], json_sha256=saved["json_sha256"], exit=exits,
        proposal_report_sha256=sha(b / "lvs.report"), unlisted_stock=unlisted,
        faults_sha256=hashlib.sha256(faults).hexdigest(), fault_exits=fault_exits,
        fault_sources={k: sha(out / "stock" / k / "source.spice") for k in FAULTS}))
    check_saved(evidence)
    print("run_full_lvs exits", exits, "identical extraction and Netgen records")
    print("Rejected faults (stock, proposal)", fault_exits)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    replay(parser.parse_args().output.resolve())
