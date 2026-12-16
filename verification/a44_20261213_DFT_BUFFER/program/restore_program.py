"""Reinsert the routed PROGRAM hierarchy, retaining the slot's two supply texts."""
from pathlib import Path
from collections import Counter
import sys, json, hashlib
import klayout.db as k

def read(f):
    l = k.Layout()
    l.read(str(f))
    return l

def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()

def textset(c, direct=False):
    out = Counter()
    for j in c.layout().layer_indices():
        it = c.begin_shapes_rec(j)
        if direct:
            it.max_depth = 0
        while not it.at_end():
            s = it.shape()
            if s.is_text():
                t = s.text
                out[(str(c.layout().get_info(j)), t.string, str(it.trans() * t.trans))] += 1
            it.next()
    return out

def mask(a, b):
    def region(c, layer):
        idx = c.layout().find_layer(*layer)
        return k.Region(c.begin_shapes_rec(idx)) if idx is not None else k.Region()
    ids = {(u.layer, u.datatype) for t in (a,b) for u in t.layout().layer_infos()}
    result = {}
    for key in sorted(ids):
        diff = region(a,key) ^ region(b,key)
        if not diff.is_empty():
            raise ValueError((a.name,key,diff.area()))
        result["%d/%d" % key] = diff.area()
    return result

def require(cond, label):
    if not cond:
        raise ValueError(label)

if __name__ == '__main__':
    before, routed, output = map(Path, sys.argv[1:])
    require(sha(before) == '6da79a447c41cf2231ef758eda8a5cbfcb634e583695eb601a21baf437cd539c', 'slot')
    require(sha(routed) == '23f5469b84de650a5cef4f7008ee85d3fcb08d705806f3bac07e8029156ab694', 'routed PROGRAM')
    slot, h = read(before), read(routed)
    name = 'A44_PROGRAM'
    program, m = slot.cell(name), h.top_cell()
    require(program.is_leaf() and m.name == name and slot.dbu == h.dbu == 0.001, 'inputs')
    mask(program, m)
    rail_layer = slot.find_layer(46,0)
    rails = [s.text.dup() for s in program.shapes(rail_layer).each() if s.is_text()]
    require(sorted(t.string for t in rails) == ['VDD','VSS'], 'supplies')
    program.clear()
    for j in h.layer_indices():
        if not m.shapes(j).is_empty():
            program.shapes(slot.layer(h.get_info(j))).insert(m.shapes(j))
    for t in rails:
        program.shapes(rail_layer).insert(t)
    created, checked = [], []
    for src in h.each_cell():
        if src.name == name:
            continue
        require(src.is_leaf(), src.name)
        dst = slot.cell(src.name)
        if dst is None:
            dst = slot.create_cell(src.name)
            dst.copy_tree(src)
            created.append(src.name)
        else:
            checked.append(src.name)
        mask(src,dst)
        require(textset(src) == textset(dst), src.name)
    for inst in m.each_inst():
        require(not inst.is_regular_array() and not inst.is_complex(), str(inst))
        program.insert(k.CellInstArray(slot.cell(inst.cell.name).cell_index(), inst.trans))
    opts = k.SaveLayoutOptions()
    opts.gds2_write_timestamps = False
    require(not output.exists(), 'use a fresh output path')
    slot.write(str(output), opts)
    a,b = read(before),read(output)
    x,y = a.cell(name),b.cell(name)
    ca,cb = textset(x),textset(y)
    require(ca == cb, (list((ca-cb).items())[:4],list((cb-ca).items())[:4]))
    require(sum(cb.values()) == 5290 and sum(textset(y,True).values()) == 9, 'labels')
    inst = Counter(u.cell.name for u in y.each_inst())
    require(inst == Counter(u.cell.name for u in m.each_inst()) and sum(inst.values())==876,'instances')
    require(a.top_cell().name == b.top_cell().name == 'A44_A', 'top')
    report = dict(previous_sha256=sha(before), routed_sha256=sha(routed), slot_sha256=sha(output),
                  cells=b.cells(), added=sorted(created), reused=sorted(checked),
                  program_instances=dict(sorted(inst.items())), direct_labels_before=sum(ca.values()),
                  direct_labels_after=sum(textset(y,True).values()), expanded_label_multiset_equal=True,
                  expanded_labels=sum(cb.values()), program_xor_nm2=mask(x,y),
                  slot_xor_nm2=mask(a.top_cell(),b.top_cell()))
    print(json.dumps(report,indent=2))
