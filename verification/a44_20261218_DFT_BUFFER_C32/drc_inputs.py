"""Prepare a mask-equivalent flat slot and an empty-ring control for DRC."""
from pathlib import Path
import sys
from mask_utils import check, digest, k, load_gds, put, write_hierarchy


def prepare(assembled, out):
    out.mkdir(parents=True, exist_ok=False)
    source = Path(__file__).resolve().parents[2]/"gds/A44_A.gds"
    a = load_gds(source)
    flat = out/"flat.gds"
    a.top_cell().flatten(True)
    write_hierarchy(a.top_cell(), flat)
    a, b = load_gds(source), load_gds(flat)
    check(b.cells() == 1 and b.top_cell().name == "A44_A", "flat slot")
    areas = {}
    for i in a.layer_indices():
        info = a.get_info(i)
        delta = k.Region(a.top_cell().begin_shapes_rec(i)) ^ k.Region(b.top_cell().begin_shapes_rec(b.layer(info)))
        check(delta.is_empty(), str(info))
        areas[str(info)] = delta.area()
    assembly = load_gds(assembled)
    top = assembly.top_cell()
    check(sorted(i.cell.name for i in top.each_inst()) == ["A44_A", "A44_A_padring"], "context")
    check(sum(1 for _ in assembly.cell("A44_A_padring").each_inst()) == 552, "I/O count")
    slot, = (i for i in top.each_inst() if i.cell.name == "A44_A")
    slot.delete()
    empty = out/"empty.gds"
    write_hierarchy(top, empty)
    put(out/"inputs.json", dict(source=digest(source), flat=digest(flat), xor_nm2=areas,
                                 assembly=digest(assembled), empty=digest(empty)))


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
