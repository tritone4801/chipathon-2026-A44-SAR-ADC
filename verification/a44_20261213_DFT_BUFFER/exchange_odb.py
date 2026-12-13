"""Open the registered assembly with the GF180 technology and reread its saved OpenDB."""
import hashlib
import json
import os
from pathlib import Path

from openroad import Design, Tech

inp=Path(os.environ["A44_EXCHANGE_INPUT"])
out=Path(os.environ["A44_EXCHANGE_READBACK"])
tlef=Path(os.environ["CELLS"])/"techlef"/(os.environ["SC"]+"__nom.tlef")
tech=Tech()
if os.environ.get("A44_EXCHANGE_MODE")=="build":
    out.mkdir(parents=True,exist_ok=False)
    tech.readLef(str(tlef))
    tech.readLef(str(inp/"registered_macros.lef"))
    design=Design(tech)
    design.readDef(str(inp/"A44_A.def"))
    design.writeDb(str(out/"A44_A.odb"))
    raise SystemExit(0)
fresh=Design(tech)
fresh.readDb(str(out/"A44_A.odb"))
block=fresh.getBlock()
units=block.getDbUnitsPerMicron()

def nm(value):
    assert value*1000%units==0
    return value*1000//units

def rect(shape):
    return [nm(i) for i in (shape.xMin(),shape.yMin(),shape.xMax(),shape.yMax())]

def getbox(shape):
    return rect(shape)

def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()

instances={}
hardpins={}
for i in block.getInsts():
    instances[i.getName()]=dict(master=i.getMaster().getName(),orient=str(i.getOrient()),bbox_nm=getbox(i.getBBox()))
    for it in i.getITerms():
        n=it.getNet()
        if n: hardpins[i.getName()+"/"+it.getMTerm().getName()]=n.getName()
ports={}
for b in block.getBTerms():
    ports[b.getName()]=dict(net=b.getNet().getName(),direction=str(b.getIoType()),rects=[
        [bx.getTechLayer().getName(),getbox(bx)] for pin in b.getBPins() for bx in pin.getBoxes()])
routed=[]
for net in block.getNets():
    for wire in net.getSWires():
        for box in wire.getWires():
            name=box.getTechVia().getName() if box.isVia() else box.getTechLayer().getName()
            routed.append([net.getName(),name,getbox(box)])
# Load the published user-block LEF separately to check its port geometry without DEF data.
tech.readLef(str(inp/"A44_A.lef"))
master=tech.getDB().findMaster("A44_A")
lef_ports={t.getName():[[b.getTechLayer().getName(),getbox(b)] for p in t.getMPins() for b in p.getGeometry()] for t in master.getMTerms()}
registered=json.loads((inp/"registration.json").read_bytes())
assert block.getName()=="A44_A" and set(ports)==set(lef_ports) and len(ports)==registered["top_port_count"] and len(routed)>1000
data=dict(source_def_sha256=sha(inp/"A44_A.def"),source_lef_sha256=sha(inp/"A44_A.lef"),techlef_sha256=sha(tlef),
          odb_sha256=sha(out/"A44_A.odb"),die_nm=rect(block.getDieArea()),units=units,instances=instances,
          ports=ports,hard_pin_nets=hardpins,swire_shapes=routed,top_lef_ports=lef_ports)
(out/"opendb_readback.json").write_text(json.dumps(data,separators=(",",":"))+"\n")
print("OpenDB reread",len(instances),"instances",len(ports),"BTerms",len(routed),"routed boxes/vias")
