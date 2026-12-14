"""Rebuild the submission SPICE from the pre-fix circuit and the Ciel 7t5v0 library.

Usage: python3 build_lvs_source.py /path/to/parent.spice /fresh/output
The output is separate from the checked-in source. See README.md for the pinned inputs.
"""
import argparse
import csv
import hashlib
import os
from pathlib import Path
import re

SC = "gf180mcu_fd_sc_mcu7t5v0"
WEST = "A44_R3_SAR_WEST"
EAST = "A44_R3_DFT_EAST"
RX = "A44_R3_RAIL_RX"
LIMIT = "R3P_A44_R3_RX_LIMIT"
DRIVER = "EQ_CLOCK_DRIVER"
PROJECT = "A44_A_DFT_BUFFER.spice"
BASE_SHA = "deddac96aaa91427973c4485fb572b1e3625fa8991057d3547fb53a7b362ba94"
LIB_SHA = "0e126c5e10e45e705a83acfa47f6fd2c4ef0357e99c339dec43cdc16bfb13664"


def checked(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Unexpected input {path}")
    return data.decode("utf8")


def alias(parent, cell):
    short = cell.removeprefix(SC + "__")
    if parent == WEST:
        return "R3P_" + short
    if parent == RX:
        return "R3P_" + short + "$1"
    if parent == EAST and short in ("filltie", "endcap"):
        return "R3E_" + short
    if parent == DRIVER:
        return "EQT__" + cell
    return cell


def build(source, library):
    blocks = {m[1]: m[0] for m in re.finditer(
        r"(?ims)^\.subckt +(\S+)[^\n]*\n.*?^\.ends[^\n]*", library)}
    renamed = {}
    names = {}

    def copy_model(old, new):
        raw = blocks[old].splitlines()
        if new in names and names[new] != old:
            raise ValueError("Ambiguous library alias " + new)
        names[new] = old
        # Only the declaration and optional .ends name may change.
        raw[0] = raw[0].replace(old, new, 1)
        raw[-1] = raw[-1].replace(old, new, 1)
        renamed[new] = "\n".join(raw)
        return new

    body = []
    parent = ""
    limiter = None
    for line in source.splitlines():
        if line.lower().startswith(".subckt "):
            parent = line.split()[1]
        if parent == "A44_VREF_CDM_SINGLE":
            # Pin order and all connections are preserved.
            line = re.sub(r"\bPAD\b", "ASIG5V", re.sub(r"\bCORE\b", "to_gate", line))
        if line.startswith("X") and line.split()[-1] in blocks:
            cell = line.split()[-1]
            new = alias(parent, cell)
            if new != cell:
                line = line[:-len(cell)] + copy_model(cell, new)
        if parent == RX and line.startswith("Xlimit "):
            if limiter or not line.startswith("Xlimit midpoint ENABLE RAW VSS nfet_03v3 "):
                raise ValueError("Unexpected receiver limiter")
            # The macro has one MOS with unlabelled terminals. Keep the original
            # device card verbatim inside its physical cell boundary.
            limiter = f".subckt {LIMIT} midpoint ENABLE RAW VSS\n{line}\n.ends {LIMIT}"
            line = "Xlimit midpoint ENABLE RAW VSS " + LIMIT
            # Two real tap placements in each RX. This PDK view contains no devices.
            tap = copy_model(SC + "__filltie", "R3P_filltie$1")
            if len(renamed[tap].splitlines()) != 2:
                raise ValueError("Unexpected tap model")
            body.extend(["Xtap0 VDD VSS " + tap, "Xtap1 VDD VSS " + tap])
        if line.lower().startswith(".ends"):
            parent = ""
        line = re.sub(r"\bA44_R3_RAIL_RX\b", "R3P_" + RX, line)
        line = re.sub(r"\bEQ_CLOCK_DRIVER\b", "EQT__" + DRIVER, line)
        body.append(line)
    if len(renamed) != 94 or not limiter:
        raise ValueError("Incomplete mapping")
    header = (
        "* A44_A_DFT_BUFFER LVS source. See build_lvs_source.py and README.md.\n"
        "* The following GF180 7t5v0 definitions have been renamed to match GDS masters.\n"
        "* Device cards and pin order are unchanged. See LICENSE.GF180-2.0.txt.\n"
        + library[:library.index(".SUBCKT")])
    definitions = [renamed[n] for n in sorted(renamed)]
    circuit = header + "\n\n".join(definitions + [
        "* A44 project circuit", limiter, "\n".join(body)]) + "\n"
    names.update({"R3P_" + RX: RX, LIMIT: "Xlimit nfet_03v3", "EQT__" + DRIVER: DRIVER})
    return circuit, names


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("parent", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    lib = Path(os.environ["PDK_ROOT"]) / "gf180mcuD/libs.ref" / SC / "spice" / (SC + ".spice")
    circuit, aliases = build(checked(args.parent, BASE_SHA), checked(lib, LIB_SHA))
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / PROJECT).write_text(circuit, encoding="utf8", newline="\n")
    with (args.out / "lvs_aliases.csv").open("w", encoding="utf8", newline="") as f:
        rows = csv.writer(f, lineterminator="\n")
        rows.writerow(["gds_and_spice_name", "original_reference"])
        rows.writerows(sorted(aliases.items()))


if __name__ == "__main__":
    main()
