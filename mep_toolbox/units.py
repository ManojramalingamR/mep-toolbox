"""Dimension-safe unit conversion using SI as the common reference."""
from dataclasses import dataclass
import math
from types import MappingProxyType

@dataclass(frozen=True)
class Unit:
    symbol: str
    dimension: str
    scale: float
    offset: float = 0.0  # SI = value * scale + offset

_FT = 0.3048
_IN = 0.0254
_LB = 0.45359237
_G0 = 9.80665
_US_GAL = 231 * _IN**3
_IMP_GAL = 0.00454609
_BTU = 1055.05585262  # International Table
_PSI = _LB * _G0 / _IN**2
_DATA = [
    Unit("mm","length",.001), Unit("cm","length",.01), Unit("m","length",1),
    Unit("km","length",1000), Unit("in","length",_IN), Unit("ft","length",_FT),
    Unit("yd","length",.9144), Unit("mi","length",1609.344),
    Unit("mm2","area",1e-6), Unit("cm2","area",1e-4), Unit("m2","area",1),
    Unit("ft2","area",_FT**2), Unit("in2","area",_IN**2), Unit("ha","area",10000),
    Unit("m3","volume",1), Unit("L","volume",.001), Unit("mL","volume",1e-6),
    Unit("ft3","volume",_FT**3), Unit("gal-us","volume",_US_GAL), Unit("gal-imp","volume",_IMP_GAL),
    Unit("m3/s","flow",1), Unit("m3/h","flow",1/3600), Unit("L/s","flow",.001),
    Unit("L/min","flow",.001/60), Unit("L/h","flow",.001/3600),
    Unit("cfm","flow",_FT**3/60), Unit("gpm-us","flow",_US_GAL/60),
    Unit("gpm-imp","flow",_IMP_GAL/60),
    Unit("Pa","pressure",1), Unit("kPa","pressure",1000), Unit("MPa","pressure",1e6),
    Unit("bar","pressure",1e5), Unit("mbar","pressure",100), Unit("psi","pressure",_PSI),
    Unit("atm","pressure",101325), Unit("mmH2O","pressure",9.80665),
    Unit("inH2O","pressure",249.08891), Unit("ftH2O","pressure",2989.06692),
    Unit("K","temperature",1), Unit("degC","temperature",1,273.15),
    Unit("degF","temperature",5/9,273.15-32*5/9),
    Unit("K-delta","temperature-difference",1), Unit("degC-delta","temperature-difference",1),
    Unit("degF-delta","temperature-difference",5/9),
    Unit("W","power",1), Unit("kW","power",1000), Unit("MW","power",1e6),
    Unit("hp-mech","power",550*_FT*_LB*_G0), Unit("Btu/h","power",_BTU/3600),
    Unit("TR","power",12000*_BTU/3600),
    Unit("J","energy",1), Unit("kJ","energy",1000), Unit("MJ","energy",1e6),
    Unit("Wh","energy",3600), Unit("kWh","energy",3.6e6), Unit("Btu","energy",_BTU),
    Unit("g","mass",.001), Unit("kg","mass",1), Unit("tonne","mass",1000),
    Unit("lb","mass",_LB), Unit("oz","mass",_LB/16),
    Unit("kg/s","mass-flow",1), Unit("kg/h","mass-flow",1/3600),
    Unit("lb/h","mass-flow",_LB/3600),
    Unit("m/s","velocity",1), Unit("m/min","velocity",1/60), Unit("km/h","velocity",1000/3600),
    Unit("ft/s","velocity",_FT), Unit("ft/min","velocity",_FT/60),
    Unit("mph","velocity",1609.344/3600),
    Unit("lux","illuminance",1), Unit("fc","illuminance",1/_FT**2),
]
UNITS = MappingProxyType({u.symbol:u for u in _DATA})
_ALIASES = {
    "m²":"m2","ft²":"ft2","in²":"in2","mm²":"mm2","cm²":"cm2",
    "m³":"m3","ft³":"ft3","m³/s":"m3/s","m³/h":"m3/h",
    "°C":"degC","°F":"degF","C":"degC","F":"degF","celsius":"degC","fahrenheit":"degF","kelvin":"K",
    "CFM":"cfm","CMH":"m3/h","l/s":"L/s","l/min":"L/min","l/h":"L/h",
    "litre":"L","liter":"L","l":"L","BTU":"Btu","BTU/h":"Btu/h",
    "tr":"TR","ton-refrigeration":"TR","ton-refrigerating":"TR",
}
def resolve_unit(symbol: str) -> Unit:
    key = str(symbol).strip()
    key = _ALIASES.get(key, key)
    if key not in UNITS:
        raise ValueError(f"Unknown unit {symbol!r}. Use 'units' to list exact symbols. US/imperial gallons must be explicit.")
    return UNITS[key]

def units_for(dimension: str | None = None) -> tuple[str, ...]:
    if dimension is not None and dimension not in {u.dimension for u in UNITS.values()}:
        raise ValueError(f"Unknown dimension {dimension!r}")
    return tuple(u.symbol for u in UNITS.values() if dimension is None or u.dimension == dimension)

def convert(value: float, source: str, target: str) -> float:
    """Convert a finite quantity within one physical dimension.

    Absolute temperatures below 0 K are rejected. Temperature differences
    use the separate -delta units; no offsets are applied to differences.
    """
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Value must be a finite number") from exc
    if not math.isfinite(number):
        raise ValueError("Value must be finite")
    a, b = resolve_unit(source), resolve_unit(target)
    if a.dimension != b.dimension:
        raise ValueError(f"Incompatible dimensions: {a.dimension} and {b.dimension}")
    si = number * a.scale + a.offset
    if a.dimension == "temperature" and si < -1e-10:
        raise ValueError("Absolute temperature cannot be below 0 K")
    if a.dimension == "temperature":
        si = max(0.0, si)
    result = (si - b.offset) / b.scale
    if not math.isfinite(result):
        raise ValueError("Converted value is too large")
    return result
