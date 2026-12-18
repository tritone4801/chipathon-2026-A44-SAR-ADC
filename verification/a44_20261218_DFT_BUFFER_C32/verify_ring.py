"""Place the 552 organizer pad-ring instances and check all slot seams on the saved GDS."""
import argparse
import csv
from pathlib import Path
import re

import yaml

import sys,tarfile,json
from collections import defaultdict
import mask_utils as chip_metal
from mask_utils import check, digest, k, load_gds, put, um, write_hierarchy, mask
from verify_interface import main as verify_inputs, parse_def
def read_interface(folder):
    pins = parse_def(folder / "A44_A.def")
    interface = yaml.safe_load((folder / "A44_A_interface.yaml").read_bytes())
    mapping = yaml.safe_load((folder / "A44_A_pad_map.yaml").read_bytes())
    pads = {p["slot"]: p for p in mapping["pads"]}
    result = {}
    for pin in interface["pins"]:
        name = pin["project_pin"]
        slot = pin["padring_instance"]
        check(pads[slot]["pin_name"] == pin["user_pin_name"] and
              pads[slot]["cell"] == pin["cell"], name + " pad")
        boxes = [tuple(5*x for x in r["translated_user"]) for r in pin["rectangles"]]
        check((pin["direction"], pin["use"], sorted(boxes)) == pins[name], name + " DEF")
        result[name] = dict(slot=slot, terminal=pin["cell_terminal"], boxes=boxes)
    check(len(result) == len(interface["pins"]) == 124, "all slot pins")
    return result

ORIENT = {"N":0, "W":1, "S":2, "E":3, "FS":4, "FW":5, "FN":6, "FE":7}
RING = "A44_A_padring"
CONTEXT = "A44_A_IN_PADRING"
IO_GDS_SHA = "5cd8253ed1d973244acfd9379c6b5236e0e8dacb15b0eb542574f78004a5c75f"


def ring_terminals(text):
    section = text.split("PINS 211 ;")[1].split("END PINS")[0]
    pins = {}
    for name, body in re.findall(r"(?m)^- (\S+) \+ NET ([^;]+);",section):
        pins[name] = [(z, k.Box(*(int(s)*5 for s in coords))) for z,*coords in
                      re.findall(r"\+ LAYER (Metal\d) \( (\d+) (\d+) \) \( (\d+) (\d+) \)",body)]
    check(len(pins)==211,"ring external and interface pins")
    return pins


def assemble(folder, io, user, out):
    out.mkdir(parents=True,exist_ok=False)
    pins = read_interface(folder)
    interface=yaml.safe_load((folder/"A44_A_interface.yaml").read_bytes())
    offset=k.Trans(*(v*5 for v in interface["origin_dbu"]))
    raw=(folder/"A44_A_padring.def").read_text()
    defs=re.findall(r"(?m)^  - (\S+) (\S+)\s+\+ PLACED \( (\d+) (\d+) \)\s+(\w+) ;",raw)
    check(len(defs)==len({x[0] for x in defs})==552,"pad-ring component contract")
    with tarfile.open(folder/"A44.def.tgz") as t:
        official_hashes=set(json.load(t.extractfile("A44/project_defs/A/.def_build.json"))["inputs"]["files"].values())
    io_file=io/"gds/gf180mcu_fd_io.gds"
    check(digest(io_file)==IO_GDS_SHA,"organizer-version GF180D I/O mask library")
    masters=load_gds(io_file)
    ring=masters.create_cell(RING)
    poses={}
    lefs={}
    for slot,name,x,y,ori in defs:
        cell=masters.cell(name)
        if name not in lefs:
            f=io/("lef/"+name+".lef")
            lefs[name]=digest(f)
            check(lefs[name] in official_hashes,"organizer LEF digest "+name)
            dims,=re.findall(r"SIZE ([\d.]+) BY ([\d.]+) ;",f.read_text())
            bound=cell.bbox(masters.layer(0,0))
            check(bound==k.Box(0,0,*(round(float(d)*1000) for d in dims)),"I/O placement boundary "+name)
        rotate=ORIENT[ori]
        orient=k.Trans(rotate%4,rotate>=4,0,0)
        placed=cell.bbox(masters.layer(0,0)).transformed(orient)
        tr=k.Trans(int(x)*5-placed.left,int(y)*5-placed.bottom)*orient
        inst=ring.insert(k.CellInstArray(cell.cell_index(),tr))
        inst.set_property(61,slot)
        poses[slot]=(name,tr)
    ly=load_gds(user)
    block=ly.top_cell()
    padframe=ly.create_cell(RING)
    padframe.copy_tree(ring)
    ctx=ly.create_cell(CONTEXT)
    ctx.insert(k.CellInstArray(padframe.cell_index(),k.Trans()))
    ctx.insert(k.CellInstArray(block.cell_index(),offset))
    stream=out/(CONTEXT+".gds")
    write_hierarchy(ctx,stream)

    reread=load_gds(stream)
    top=reread.top_cell()
    ring_copy=reread.cell(RING)
    block_copy=reread.cell("A44_A")
    check(top.name==CONTEXT and [(i.trans) for i in top.each_inst() if i.cell.name=="A44_A"]==[offset],"slot transform")
    actual={i.property(61):(i.cell.name,i.trans) for i in ring_copy.each_inst()}
    check(actual==poses,"round trip of 552 placed masters and orientations")
    # Along each seam check continuous Metal2 across the complete finger width in both actual masks.
    rmetal=mask(ring_copy,36)
    umetal=mask(block_copy,36).transformed(offset)
    chip,metal=chip_metal.flat_metal_network(top)
    def net(z,point):
        n=chip.probe_net(metal[z],point)
        check(n is not None,"open at "+str(point))
        return n.cluster_id
    terminals=ring_terminals(raw)
    rows=[]
    net_by_name={}
    for spec in interface["pins"]:
        p=spec["project_pin"]
        slot=spec["padring_instance"]
        physical=slot if p in ("GND","VDD") else slot+"_"+spec["cell_terminal"]
        ids=set()
        for g in spec["rectangles"]:
            native,ext,local=[k.Box(*(5*v for v in g[key])) for key in ("top_level","extended_top_level","translated_user")]
            check((g["routing_layer"],native) in terminals[physical] and ext==local.transformed(offset),p+" registration")
            if slot.startswith("W"):
                check(native.right==ext.left and native.bottom==ext.bottom and native.top==ext.top,p+" west seam")
                face=k.Box(native.right-50,native.bottom,native.right,native.top)
                width=face.height()
            else:
                check(native.bottom==ext.top and native.left==ext.left and native.right==ext.right,p+" north seam")
                face=k.Box(native.left,native.bottom,native.right,native.bottom+50)
                width=face.width()
            check((k.Region(face)-rmetal).is_empty() and (k.Region(ext)-umetal).is_empty(),p+" physical seam metal")
            a,b=net(36,face.center()),net(36,ext.center())
            check(a==b,p+" disconnected native pad and user conductor")
            ids.add(a)
            rows.append([p,slot,spec["cell_terminal"],physical,*um(local),*um(ext),width*.001,a])
        check(len(ids)==1,p+" split pad fingers")
        net_by_name[p]=ids.pop()
        if p in ("GND","VDD","VREFP","VREFN","VINP","VINN"):
            # The analog and supply package pads are direct metal connections.
            for z,box in terminals[slot]:
                if z=="Metal5": check(net(81,box.center())==net_by_name[p],p+" external pad centre")
    check(len(rows)==162 and len(net_by_name)==len(set(net_by_name.values()))==len(pins),"crossed or shorted slot pins")
    with (out/"seams.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["port","slot","cell_terminal","ring_port","local_x0_um","local_y0_um",
            "local_x1_um","local_y1_um","global_x0_um","global_y0_um","global_x1_um","global_y1_um","seam_width_um","metal_cluster"])
        w.writerows(rows)
    put(out/"ring_readback.json",dict(context=CONTEXT,context_sha256=digest(stream),user_sha256=digest(user),
        padring_def_sha256=digest(folder/"A44_A_padring.def"),pdk_io_sha256=digest(io_file),organizer_matched_lefs=lefs,
        ring_instances=len(poses),slot_origin_um=[offset.disp.x*.001,offset.disp.y*.001],
        slot_ports=len(pins),physically_distinct_nets=len(set(net_by_name.values())),joined_fingers=len(rows),
        full_width_metal2_seams=True,external_analog_and_supply_metal5_centres=6))


    return reread,chip,metal

METAL = (34,36,42,46,81)


def pin_locations(lef):
    result={}
    for name,body in re.findall(r"(?ms)^  PIN (\w+)\s+(.*?)^  END \1\s*$",lef):
        rectangles=[]
        for layer,coords in re.findall(r"LAYER Metal([1-5]) ;\s*RECT ([\d.\- ]+) ;",body):
            b=k.Box(*(round(float(n)*1000) for n in coords.split()))
            rectangles.append((b.area(),int(layer),b))
        check(rectangles,"native terminal "+name)
        # The widest landing gives an interior sample independent of slot boundary coordinates.
        rectangles.sort(key=lambda v:(v[0],v[1]),reverse=True)
        _,level,b=rectangles[0]
        result[name]=(METAL[level-1],b.center())
    return result


def verify(folder,io,ringdir,ly,ex,layers):
    gds=ringdir/(CONTEXT+".gds")
    ctx=ly.top_cell()
    ring=ly.cell(RING)
    source=(folder/"A44_A_padring.v").read_text()
    aliases=dict(re.findall(r"(?m)^  assign (\w+) = (\w+);",source))
    contract={i:(master,dict(re.findall(r"\.(\w+)\((\w+)\)",pins)))
              for master,i,pins in re.findall(r"(?m)^  (gf180mcu_fd_io__\w+) (\w+) \(([^;]+)\);",source)}
    insts={i.property(61):i for i in ring.each_inst()}
    check(set(insts)==set(contract) and len(insts)==552,"ring instance inventory")
    sites={m:pin_locations((io/("lef/"+m+".lef")).read_text()) for m,_ in contract.values()}
    bynet=defaultdict(set)
    checks=0
    def sample(net,z,pt):
        n=ex.probe_net(layers[z],pt)
        check(n is not None,"missing native landing "+net+" "+str(pt))
        bynet[aliases.get(net,net)].add(n.cluster_id)
    for i,(master,pins) in contract.items():
        gi=insts[i]
        check(gi.cell.name==master and set(pins)==set(sites[master]),"native formal pins "+i)
        for pin,net in pins.items():
            z,pt=sites[master][pin]
            sample(net,z,gi.trans*pt)
            checks+=1
    ports=read_interface(folder)
    slot,= [i for i in ctx.each_inst() if i.cell.name=="A44_A"]
    for pin,r in ports.items():
        external=r["slot"] if pin in ("VDD","GND") else r["slot"]+"_"+r["terminal"]
        sample(external,36,slot.trans*k.Box(*r["boxes"][0]).center())
    package=ring_terminals((folder/"A44_A_padring.def").read_text())
    package_count=0
    for net,shapes in package.items():
        if not re.fullmatch(r"[NEWS]\d\d",net):
            continue
        bond,=[bb for z,bb in shapes if z=="Metal5"]
        sample(net,81,bond.center())
        package_count+=1
    splits={n:sorted(s) for n,s in bynet.items() if len(s)!=1}
    clustered=defaultdict(list)
    for n,cs in bynet.items():
        for c in cs:clustered[c].append(n)
    shorts={str(c):nets for c,nets in clustered.items() if len(nets)>1}
    rec=dict(context_sha256=digest(gds),organizer_verilog_sha256=digest(folder/"A44_A_padring.v"),
             ring_hard_macros=len(insts),native_pad_macro_terminal_probes=checks,slot_connections=len(ports),
             outer_metal5_pads=package_count,expected_net_count=len(bynet),splits=splits,shorts=shorts)
    put(ringdir/"ring_network.json",rec)
    check(checks == 2380 and len(bynet) == 209 and package_count == 88, "ring terminal and net counts")
    check(not splits and not shorts,"pad-ring connectivity differs from organizer netlist: "+str((splits,shorts))[:400])



if __name__=="__main__":
    if not __debug__:raise RuntimeError('Do not disable assertions')
    io,out=map(lambda a:Path(a).resolve(),sys.argv[1:])
    rec=Path(__file__).resolve().parent
    root=rec.parents[1]
    verify_inputs(root)
    args=assemble(rec/'organizer',io,root/'gds/A44_A.gds',out)
    verify(rec/'organizer',io,out,*args)
    print((out/'ring_network.json').read_text())
