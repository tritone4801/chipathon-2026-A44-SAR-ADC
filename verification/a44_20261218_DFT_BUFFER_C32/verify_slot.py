"""Check the exact files selected by info.yaml and lvs_config.json in a fresh directory.
Requires PyYAML, Magic >= 8.3.693, netgen and the Ciel GF180MCU-D installation.
"""
from pathlib import Path
import os,sys,re,subprocess,hashlib,json,shutil
import yaml
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def sub(f):return f.read_text(errors='replace')
def require(test,why):
    if not test:raise RuntimeError(why)
def run(cmd,out,log):
    with (out/log).open('wb') as f:subprocess.run(cmd,cwd=out,stdout=f,stderr=subprocess.STDOUT,check=True)
    return sub(out/log)
def check_xc8(out, source):
    before = sha(out / "layout.spice")
    old = "XC8 VTOP GND cap_mim_2f0_m4m5_noshield c_width=5.33e-6 c_length=5.055e-6"
    new = "XC8 VTOP GND cap_mim_2f0_m4m5_noshield c_width=1.264e-5 c_length=2.05e-6"
    text = sub(source)
    require(text.count(old) == 1, "expected XC8 card")
    altered = out / "former_xc8.spice"
    altered.write_text(text.replace(old, new))
    trial = out / "former_xc8.tcl"
    script = sub(out / "netgen.tcl").replace(str(source), str(altered))
    trial.write_text(script.replace("comparison.log", "former_xc8.log"))
    run(["netgen", "-batch", "source", str(trial)], out, "former_xc8.stdout")
    records = json.loads((out / "former_xc8.json").read_bytes())
    errors = [p for r in records for p in r.get("properties", [])]
    require(sha(out / "layout.spice") == before and len(errors) == 2, "XC8 sensitivity")
    for a, b in errors:
        require("cap_mim" in a[0] and "cap_mim" in b[0], "XC8 device type")
        for side, wl in ((a, (5.33e-6, 5.055e-6)), (b, (1.264e-5, 2.05e-6))):
            dims = dict(side[1])
            require((float(dims["c_width"]), float(dims["c_length"])) == wl, "XC8 dimensions")
    result = dict(change="Restore only the former XC8 dimensions in a copy of the source.",
                  outcome="REJECT_PROPERTY_MISMATCH", raw_layout_sha256=before,
                  altered_source_sha256=sha(altered), properties=errors)
    (out / "negative_control.json").write_text(json.dumps(result, indent=2) + "\n")


def main(root,out):
    out.mkdir(exist_ok=False,parents=True)
    rec=root/'verification/a44_20261218_DFT_BUFFER_C32'
    project=yaml.safe_load((root/'info.yaml').read_bytes())
    config=root/project['project']['lvs_config']
    cfg=json.loads(config.read_bytes())
    pdk=Path(os.environ['PDK_ROOT'])/'gf180mcuD'
    sc=cfg['STD_CELL_LIBRARY']
    lib=pdk/f'libs.ref/{sc}/spice/{sc}.spice'
    setup=pdk/'libs.tech/netgen/gf180mcuD_setup.tcl'
    rc=pdk/'libs.tech/magic/gf180mcuD.magicrc'
    top=cfg['TOP_SOURCE']
    require(top=='A44_A' and cfg['TOP_LAYOUT'] in (top,'$TOP_SOURCE'),'top')
    def path(s):return root/s.removeprefix('$UPRJ_ROOT/')
    gds=path(cfg['LAYOUT_FILE'])
    source,=[path(v) for v in cfg['LVS_SPICE_FILES']]
    require(not any(cfg['LVS_VERILOG_FILES']) and not any(cfg['LVS_IGNORE']),'standalone SPICE only')
    require(sha(lib)=='0e126c5e10e45e705a83acfa47f6fd2c4ef0357e99c339dec43cdc16bfb13664','cell library mismatch')
    # This independent control always expands the entire slot. Check the public
    # hierarchy settings here too, then exercise them in verify_hierarchy.py.
    from verify_hierarchy import check_config
    check_config(cfg)
    ports=rec/'ports.tcl'
    names=re.findall(r'(?m)^label \{([^}]+)\} center m2',sub(ports))
    formals=re.search(r'(?im)^\.subckt A44_A ([^\n]+)',sub(source))[1].split()
    require(len(set(names))==len(formals)==124 and formals==names,'formal order')
    require(not re.search(r'(?im)^\.subckt +gf180',sub(source)),'duplicate PDK definitions')
    require(len(project['pins'])==22 and (root/project['project']['export_control']).is_file(),'declaration')
    tcl=out/'extract.tcl'
    tcl.write_text(f"""proc execute {{}} {{
    drc off
    locking disable
    crashbackups stop
    gds rescale false
    gds readonly true
    gds read {{{gds}}}
    load A44_A
    select top cell
    box values -20um -20um 1130um 1130um
    drc on
    drc euclidean on
    drc style drc(full)
    drc check
    drc catchup
    puts "DRC_FULL_COUNT [drc list count total]"
    set fd [open reasons.txt w]
    puts $fd [drc listall why]
    close $fd
    drc off
    select top cell
    flatten -nolabels SLOT_FLAT
    load SLOT_FLAT
    select top cell
    source {{{ports}}}
    if {{[port last] != 123}} {{error "wrong port count"}}
    select top cell
    extract style ngspice()
    extract do local
    extract no capacitance
    extract no coupling
    extract path [pwd]
    extract all
    ext2spice lvs
    ext2spice hierarchy off
    ext2spice subcircuits top on
    ext2spice merge none
    ext2spice scale off
    ext2spice cthresh infinite
    ext2spice rthresh infinite
    ext2spice extresist off
    ext2spice -p [pwd] -o layout.spice SLOT_FLAT
    puts "SLOT_EXPORT_COMPLETE"
}}
if {{[catch {{execute}} problem]}} {{puts stderr "EXPORT_FAILURE $problem";exit 1}}
quit -noprompt
""")
    log=run(['magic','-dnull','-noconsole','-rcfile',str(rc),str(tcl)],out,'magic.log')
    require('Reading "A44_A".' in log and 'DRC style is now "drc(full)"' in log and 'SLOT_EXPORT_COMPLETE' in log,'incomplete GDS read')
    require(re.search(r'(?m)^DRC_FULL_COUNT 0$',log) and not re.search(r'(?i)couldn.t be read|missing cell|Error:|EXPORT_FAILURE|not defined in this file',log),'DRC or import')
    layout=out/'layout.spice'
    raw=sub(layout)
    require(len(raw)>1000000 and 'SLOT_FLAT' in raw,'empty extract')
    src=out/'netgen.tcl'
    src.write_text(f"""set layout [readnet spice {{{layout}}}]
set source [readnet spice /dev/null]
readnet spice {{{lib}}} $source
readnet spice {{{source}}} $source
lvs "$layout SLOT_FLAT" "$source {top}" {{{setup}}} {{{out/'comparison.log'}}} -json
""")
    run(['netgen','-batch','source',str(src)],out,'netgen.log')
    records=json.loads((out/'comparison.json').read_bytes())
    last=records[-1]
    require('Final result: Circuits match uniquely.' in sub(out/'comparison.log'),'unique match')
    for r in records:
        for tag in ('badnets','badelements','properties'):
            require(not r.get(tag),tag)
    require(last['pins'][0]==last['pins'][1] and set(last['pins'][0])==set(names),'pin comparison')
    require(last['nets']==[11041,11041] and last['devices'][0]==last['devices'][1],'device/net counts')
    result=dict(status='PASS',top=top,magic_drc=0,unique=True,top_pins=len(names),nets=last['nets'],
        devices=last['devices'][0],badnets=0,badelements=0,properties=0,
        comparison_sections=len(records),extracted_netlist_changes=0,layout_flat_name='SLOT_FLAT',
        gds_sha256=sha(gds),source_sha256=sha(source),config_sha256=sha(config),info_sha256=sha(root/'info.yaml'),
        ports_sha256=sha(ports),sc_sha256=sha(lib),setup_sha256=sha(setup),raw_sha256=sha(layout),
        comparison_sha256=sha(out/'comparison.log'),magic_banner=log.strip().splitlines()[0].split(' - ')[0])
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
    if "--check-xc8" in sys.argv[2:]:
        check_xc8(out, source)
if __name__=='__main__':main(Path(__file__).resolve().parents[2],Path(sys.argv[1]).resolve())
