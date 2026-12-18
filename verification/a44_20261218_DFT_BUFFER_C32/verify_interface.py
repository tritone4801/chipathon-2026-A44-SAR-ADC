"""Verify the archive, pin ordering and all physical pin shapes from the checkout."""
import json,hashlib,re,sys,tarfile,collections
from pathlib import Path as P
import yaml
import klayout.db as k
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def parse_def(path):
    t=path.read_text()
    scale=1000/int(re.search(r'UNITS DISTANCE MICRONS (\d+) ;',t)[1])
    assert scale in (1.,5.) and 'DESIGN A44_A ;' in t
    assert [int(float(x)*scale) for x in re.findall(r'\d+',re.search(r'DIEAREA .*?;',t)[0])]==[0,0,1110000,1110000]
    p={}
    for pin,net,d,u,g in re.findall(r'(?m)^- (\S+) \+ NET (\S+) \+ DIRECTION (\w+) \+ USE (\w+)([^;]*);',t.split('PINS 124 ;')[1].split('END PINS')[0]):
        assert pin not in p and pin==net and '+ FIXED ( 0 0 ) N' in g
        rows=re.findall(r'\+ LAYER Metal2 \( (\d+) (\d+) \) \( (\d+) (\d+) \)',g)
        assert rows and len(rows)==g.count('+ LAYER')
        p[pin]=(d,u,sorted(tuple(round(int(s)*scale) for s in row) for row in rows))
    assert len(p)==124
    return p
def main(root):
    assert __debug__
    v=root/'verification/a44_20261218_DFT_BUFFER_C32'
    o=v/'organizer'
    tgz=o/'A44.def.tgz'
    assert sha(tgz)=='f5401f8c7c714c34bbf5ada546733e715fc47577fb1b318104ed8dd4b84edcb1'
    with tarfile.open(tgz) as t:
        def read(n):return t.extractfile('A44/project_defs/A/'+n).read()
        for f in o.iterdir():
            if f!=tgz:assert f.read_bytes()==read(f.name)
        build=json.loads(read('.def_build.json'))
    info=root/'info.yaml'
    assert sha(info)==next(x for k,x in build['inputs']['files'].items() if k.endswith('/A44/info.yaml'))
    assert sha(o/'A44_A.def')==next(x for k,x in build['outputs'].items() if k.endswith('/A44_A.def'))
    declared=yaml.safe_load(info.read_bytes())
    mapping=yaml.safe_load((o/'A44_A_pad_map.yaml').read_bytes())['pads']
    assert len(mapping)==len(declared['pins'])==22
    for row,pad in zip(declared['pins'],mapping):
        assert row['name']==pad['pin_name'] and row['io_type']==pad['io_type']
        assert bool(row.get('secondary_esd'))==bool(pad.get('secondary_esd'))
    pads={p['slot']:p for p in mapping}
    assert list(pads)==['W%d'%n for n in range(12,23)]+['N%02d'%n for n in range(1,12)]
    interfaces=yaml.safe_load((o/'A44_A_interface.yaml').read_bytes())
    assert interfaces['origin_dbu']==[70000,295000] and not interfaces['blockages']
    spec={}
    for r in interfaces['pins']:
        slot=pads[r['padring_instance']]
        assert slot['pin_name']==r['user_pin_name'] and slot['cell']==r['cell']
        assert all(x['routing_layer']=='Metal2' for x in r['rectangles'])
        spec[r['project_pin']]=(r['direction'],r['use'],sorted(tuple(5*q for q in x['translated_user'])for x in r['rectangles']))
    pins=parse_def(o/'A44_A.def')
    assert pins==spec==parse_def(root/'layout/def/A44_A.def')
    lef=(root/'layout/lef/A44_A.lef').read_text()
    assert 'MACRO A44_A' in lef and 'SIZE 1110 BY 1110 ;' in lef
    lefp={}
    for n,b in re.findall(r'(?ms)^  PIN (\S+)\n(.*?)^  END \1$',lef):
        assert set(re.findall(r'LAYER (\S+) ;',b))=={'Metal2'}
        rects=sorted(tuple(round(1000*float(x)) for x in a.split())for a in re.findall(r'RECT ([\d. ]+) ;',b))
        lefp[n]=(re.search(r'DIRECTION (\w+)',b)[1],re.search(r'USE (\w+)',b)[1],rects)
    assert pins==lefp
    names=re.search(r'(?im)^\.subckt A44_A (.+)$',(v/'A44_A_DFT_BUFFER_C32.spice').read_text())[1].split()
    assert list(pins)==names
    labels=(v/'ports.tcl').read_text().splitlines()
    assert len(labels)==4*len(pins)
    cfg=json.loads((root/declared['project']['lvs_config']).read_bytes())
    assert cfg['LAYOUT_FILE']=='$UPRJ_ROOT/gds/A44_A.gds'
    assert cfg['LVS_SPICE_FILES']==['$UPRJ_ROOT/verification/a44_20261218_DFT_BUFFER_C32/A44_A_DFT_BUFFER_C32.spice']
    gds=root/cfg['LAYOUT_FILE'].removeprefix('$UPRJ_ROOT/')
    l=k.Layout()
    l.read(str(gds))
    top=l.top_cell()
    assert top.name=='A44_A' and l.dbu==.001 and top.bbox()==k.Box(0,0,1110000,1110000)
    assert not any(s.name.startswith('gf180mcu_fd_io__') for s in l.each_cell())
    shapes=list(top.shapes(l.layer(36,10)).each())
    boxes=collections.Counter(str(s.box)for s in shapes if s.is_box())
    texts=collections.Counter((s.text.string,s.text.x,s.text.y)for s in shapes if s.is_text())
    metal=k.Region(top.begin_shapes_rec(l.layer(36,0))).merged()
    for ix,(name,(direction,use,rs)) in enumerate(pins.items()):
        x,y,x2,y2=[5*q for q in next(t for t in interfaces['pins'] if t['project_pin']==name)['rectangles'][0]['translated_user']]
        loc=f'{(x+x2)/2000:.4f}um {(y+y2)/2000:.4f}um'
        assert labels[4*ix:4*ix+3]==[f'box values {loc} {loc}',f'label {{{name}}} center m2',f'port make {ix}']
        for b in rs:
            box=k.Box(*b)
            boxes[str(box)]-=1
            texts[(name,box.center().x,box.center().y)]-=1
            assert (k.Region(box)-metal).is_empty()
    assert not any(boxes.values()) and not any(texts.values()) and len(shapes)==324
    for layer in (22,30,34,36,42,46,81):assert k.Region(top.begin_shapes_rec(l.layer(layer,4))).is_empty()
    print(json.dumps(dict(status='PASS',GDS=sha(gds),team_pads=22,formals=124,metal2_rectangles=162,slot_um=[1110,1110],offset_um=[350,1475])))
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Do not disable assertions')
    main(P(__file__).resolve().parents[2])
