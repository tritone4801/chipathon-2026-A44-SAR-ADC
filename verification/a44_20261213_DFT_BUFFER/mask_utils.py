"""Mask reading and connectivity shared by the DEF and ring checks."""
import hashlib,json
import klayout.db as k
METALS=(34,36,42,46,81)
CUTS=(35,38,40,41)

def mask(top,layer,kind=0):
    return k.Region(top.begin_shapes_rec(top.layout().layer(layer,kind))).merged()

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check(flag, msg):
    if not flag:
        raise ValueError(msg)


def get(path):
    return json.loads(path.read_bytes())


def put(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def load_gds(path):
    layout = k.Layout()
    layout.read(str(path))
    check(layout.dbu == .001, "Unexpected stream grid: " + str(path))
    return layout


def um(rect):
    return [round(n*.001, 3) for n in (rect.left, rect.bottom, rect.right, rect.top)]


def write_hierarchy(cell, path):
    opts = k.SaveLayoutOptions()
    opts.format = "GDS2"
    opts.gds2_write_timestamps = False
    opts.select_cell(cell.cell_index())
    cell.layout().write(str(path), opts)


def flat_metal_network(top):
    ly=top.layout();ex=k.LayoutToNetlist(top.name,ly.dbu)
    layers={}
    def reg(i,d=0):return k.Region(top.begin_shapes_rec(ly.layer(i,d)))
    cap,defn=reg(75),reg(117,5)
    top_electrode=cap&defn
    cap_via=reg(41)&reg(81)&top_electrode
    for i in (*METALS,*CUTS):
        region=reg(i)
        if i==36 and ly.find_layer(110,12) is not None:
            # A marked M2 resistor separates its two metal terminals in the
            # interconnect graph. The extracted device connects those terminals.
            region=region-(reg(110,5)&reg(110,12))
        if i==41:
            # GF180D GDS input rule distinguishes ordinary M4/M5 vias
            # from M5 contacts to the MIM top electrode.
            region=region-cap-(defn&reg(46))
        ex.register(region,"L"+str(i));ex.connect(region)
        layers[i]=region
    for lo,cut,hi in zip(METALS,CUTS,METALS[1:]):
        ex.connect(layers[lo],layers[cut]);ex.connect(layers[cut],layers[hi])
    ex.register(top_electrode,"MIM_TOP");ex.register(cap_via,"MIM_TOP_CONTACT")
    ex.connect(top_electrode);ex.connect(cap_via)
    ex.connect(layers[81],cap_via);ex.connect(cap_via,top_electrode)
    ex.extract_netlist()
    return ex,layers
