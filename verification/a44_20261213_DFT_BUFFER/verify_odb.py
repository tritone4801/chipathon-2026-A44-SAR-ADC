"""Reconstruct mask polygons from a separately reopened OpenDB and compare to the routed GDS."""
import argparse
from collections import Counter,defaultdict
from pathlib import Path
import sys

import mask_utils as chip_metal
from mask_utils import check,digest,get,k,load_gds,put
M = (34,36,42,46,81)
C = (35,38,40,41)
LAYER = {**{n:"Metal"+str(j+1) for j,n in enumerate(M)},**{n:"Via"+str(j+1) for j,n in enumerate(C)}}
def boxlist(box):
    return [box.left,box.bottom,box.right,box.top]


def aperture_table(cell, allow, for_top=False):
    ly=cell.layout(); result=defaultdict(list)
    for num in M:
        layer=ly.find_layer(num,10)
        if layer is None:
            continue
        shapes=list(cell.shapes(layer).each())
        rectangles=[s.box for s in shapes if s.is_box()]
        for s in shapes:
            if not s.is_text() or s.text.string not in allow:
                continue
            xy=k.Point(s.text.x,s.text.y)
            candidates=[b for b in rectangles if b.contains(xy)]
            if not candidates:
                if for_top:
                    raise ValueError("missing aperture "+s.text.string)
                # Some regional PG labels identify a rail without a pin-purpose box.
                # The selected landing must be wholly inside the actual drawing.
                nm=20
                rect=k.Box(xy.x-nm,xy.y-nm,xy.x+nm,xy.y+nm)
                metal=k.Region(cell.begin_shapes_rec(ly.layer(num,0)))
                check((k.Region(rect)-metal).is_empty(),f"missing physical contact {cell.name}/{s.text.string} at {xy}")
                candidates=[rect]
            b=min(candidates,key=lambda b:b.area())
            row=(num,tuple(boxlist(b)),xy.x,xy.y)
            if row not in result[s.text.string]:
                result[s.text.string].append(row)
    check(set(result)==set(allow), f"pin mismatch {cell.name}: {set(allow)-set(result)}")
    return dict(result)


ODB_ORIENT={"R0":0,"R90":1,"R180":2,"R270":3,"MX":4,"MXR90":5,"MY":6,"MYR90":7}


def main(a):
    data=get(a.database/"opendb_readback.json")
    check(data["techlef_sha256"]=="842b186318d53844561af4ec530b4e30d8ba519bcc58d512a363ef255acc7abd",
          "Use the GF180D 7t5v0 nominal technology LEF from the organizer's Ciel revision.")
    registered=get(a.exchange/"registration.json")
    check(data["source_def_sha256"]==digest(a.exchange/"A44_A.def") and data["odb_sha256"]==digest(a.database/"A44_A.odb"),"ODB binding")
    check(data["source_lef_sha256"]==digest(a.exchange/"A44_A.lef") and digest(a.gds)==registered["source_gds_sha256"],"LEF/GDS binding")
    ly=load_gds(a.gds); top=ly.top_cell()
    ex,probes=chip_metal.flat_metal_network(top)
    physical=defaultdict(set)
    def sample(net,z,x,y):
        measured=ex.probe_net(probes[z],k.Point(x,y))
        check(measured is not None,"open "+net)
        physical[net].add(measured.cluster_id)
    check(data["die_nm"]==boxlist(top.bbox()),"chip boundary")
    pins=aperture_table(top,data["ports"],True)
    for name, rows in pins.items():
        true=sorted((LAYER[z],tuple(box)) for z,box,_,_ in rows)
        actual=sorted((layer,tuple(box)) for layer,box in data["ports"][name]["rects"])
        lef=sorted((layer,tuple(box)) for layer,box in data["top_lef_ports"][name])
        check(true==actual==lef,"misregistered top aperture: "+name)
        for z,_,x,y in rows:sample(data["ports"][name]["net"],z,x,y)
    plane=load_gds(a.exchange/"fixed_parent_planes.gds")
    for cell in plane.top_cells():
        new=ly.create_cell(cell.name)
        for idx in plane.layer_indices():
            dest=ly.layer(plane.get_info(idx))
            for s in cell.shapes(idx).each():new.shapes(dest).insert(s)
    result=ly.create_cell("A44_OPENDB_MASK_RECONSTRUCTION")
    points={}
    for name,d in data["instances"].items():
        cell=ly.cell(d["master"]); bound=cell.bbox()
        check(boxlist(bound)==registered["master_local_bbox_nm"][cell.name],"registration bbox "+cell.name)
        o=ODB_ORIENT[d["orient"]]; b=bound.transformed(k.Trans(o%4,o>=4,0,0))
        dx=d["bbox_nm"][0]-b.left;dy=d["bbox_nm"][1]-b.bottom
        tr=k.Trans(o%4,o>=4,dx,dy)
        check(boxlist(bound.transformed(tr))==d["bbox_nm"],"instance bounds "+name)
        result.insert(k.CellInstArray(cell.cell_index(),tr))
        points[name]=(cell,tr)
    for inst,(cell,tr) in points.items():
        bindings={n.split("/",1)[1]:net for n,net in data["hard_pin_nets"].items() if n.startswith(inst+"/")}
        if not bindings:continue
        for pin,aps in aperture_table(cell,bindings).items():
            for z,_,x,y in aps:
                pos=tr*k.Point(x,y);sample(bindings[pin],z,pos.x,pos.y)
    inverse={v:k for k,v in LAYER.items()}
    counts=Counter()
    for net,layer,b in data["swire_shapes"]:
        box=k.Box(*b);p=box.center();counts[layer]+=1
        if layer.startswith("R3_CUT"):
            i=int(layer[-1])-1
            for z in (M[i],C[i],M[i+1]):result.shapes(ly.layer(z,0)).insert(box)
            sample(net,C[i],p.x,p.y)
        else:
            z=inverse[layer];result.shapes(ly.layer(z,0)).insert(box);sample(net,z,p.x,p.y)
    check(all(len(c)==1 for c in physical.values()),"wrong conductor assigned to a named DEF net")
    check(len({c for bucket in physical.values() for c in bucket})==len(physical),"multiple DEF nets for one physical component")
    xor={}
    for idx in ly.layer_indices():
        a_region=k.Region(top.begin_shapes_rec(idx)); b_region=k.Region(result.begin_shapes_rec(idx))
        diff=a_region^b_region
        xor[str(ly.get_info(idx))]=round(diff.area()*ly.dbu**2,8)
        check(diff.is_empty(),f"mask difference on {ly.get_info(idx)}: {diff.bbox()}, area {xor[str(ly.get_info(idx))]} um2")
    put(a.output,dict(status="PASS_OPENDB_RECONSTRUCTION",gds_sha256=digest(a.gds),def_sha256=data["source_def_sha256"],
        techlef_sha256=data["techlef_sha256"],lef_sha256=data["source_lef_sha256"],
        odb_sha256=data["odb_sha256"],top="A44_A",die_nm=data["die_nm"],
        instances=len(points),editable_ECO_shapes=dict(counts),physical_DEF_nets=len(physical),hard_pin_nets=len(data["hard_pin_nets"]),
        chip_BTerms=len(pins),chip_BTerm_apertures=sum(map(len,pins.values())),all_layer_polygon_xor_um2=xor,
        scope="Reconstructs the selected stream from reopened OpenDB placements and routed boxes, native GDS hard masters and the two fixed parent planes. Compares every mask layer and the GDS, DEF and LEF port apertures."))


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ("gds","exchange","database","output"):ap.add_argument(key,type=Path)
    main(ap.parse_args())
