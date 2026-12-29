"""Command-line interface shared with the desktop and Python API."""
import argparse
from dataclasses import asdict
from decimal import Decimal
import json
from . import __version__, convert, units_for, UNITS, duct_size, pipe_size, electrical_load, lighting_estimate, boq_price, BOQLine

def _json(value):
    return json.dumps(value,indent=2,ensure_ascii=False,default=lambda x: str(x) if isinstance(x,Decimal) else repr(x),allow_nan=False)

def main(argv=None):
    parser=argparse.ArgumentParser(prog="mep-toolbox",description="Six MEP estimating utilities. Preliminary estimates, not certified designs.")
    parser.add_argument("--version",action="version",version=__version__)
    sub=parser.add_subparsers(dest="command",required=True)
    p=sub.add_parser("units",help="List exact supported unit symbols")
    p.add_argument("--dimension")
    p=sub.add_parser("convert",help="Convert between compatible units")
    p.add_argument("value",type=float);p.add_argument("source");p.add_argument("target")
    p=sub.add_parser("duct",help="Velocity-based theoretical duct area and dimensions")
    p.add_argument("flow",type=float);p.add_argument("--unit",default="m3/h");p.add_argument("--velocity",type=float,default=5);p.add_argument("--aspect-ratio",type=float,default=2)
    p=sub.add_parser("pipe",help="Velocity-based theoretical internal bore")
    p.add_argument("flow",type=float);p.add_argument("--unit",default="L/s");p.add_argument("--velocity",type=float,default=1.5);p.add_argument("--bore",type=float,help="Existing internal diameter mm")
    p=sub.add_parser("electrical",help="Connected/demand real power and estimated current")
    p.add_argument("connected_kw",type=float);p.add_argument("--demand",type=float,default=1);p.add_argument("--voltage",type=float,default=230);p.add_argument("--pf",type=float,default=1);p.add_argument("--phase",choices=("1","3"),default="1")
    p=sub.add_parser("lighting",help="Maintained average illuminance / light count using lumen method")
    for name in ("length","width","lux","lumens","uf","mf"):p.add_argument(name,type=float)
    p.add_argument("--watts",type=float)
    p=sub.add_parser("boq",help="BOQ line pricing in one currency")
    p.add_argument("--line",action="append",required=True,nargs=4,metavar=("DESCRIPTION","UNIT","QUANTITY","RATE"));p.add_argument("--tax",default="0")
    sub.add_parser("gui",help="Launch desktop application (requires Tk/display)")
    a=parser.parse_args(argv)
    try:
        if a.command=="units":
            print(_json({u:UNITS[u].dimension for u in units_for(a.dimension)}));return 0
        if a.command=="convert":
            print(_json({"input":a.value,"source":a.source,"output":convert(a.value,a.source,a.target),"target":a.target}));return 0
        if a.command=="duct":result=duct_size(a.flow,a.unit,a.velocity,a.aspect_ratio)
        elif a.command=="pipe":result=pipe_size(a.flow,a.unit,a.velocity,a.bore)
        elif a.command=="electrical":result=electrical_load(a.connected_kw,a.demand,a.voltage,a.pf,a.phase)
        elif a.command=="lighting":result=lighting_estimate(a.length,a.width,a.lux,a.lumens,a.uf,a.mf,a.watts)
        elif a.command=="boq":result=boq_price([BOQLine(desc,qty,rate,unit) for desc,unit,qty,rate in a.line],a.tax)
        else:
            from .gui import launch
            return launch()
        print(_json(asdict(result)));return 0
    except (ValueError, ArithmeticError) as exc:
        parser.error(str(exc))
    return 2
