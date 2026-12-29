"""Small transparent engineering estimates; not equipment selection or design approval."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
import math
from .units import convert

def _finite(value, name: str, *, positive=False, nonnegative=False) -> float:
    try:
        number = float(value)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite")
    if positive and number <= 0:
        raise ValueError(f"{name} must be greater than zero")
    if nonnegative and number < 0:
        raise ValueError(f"{name} cannot be negative")
    return number

def _fraction(value, name: str, *, allow_zero=False) -> float:
    number = _finite(value, name)
    if number > 1 or number < 0 or (not allow_zero and number == 0):
        low = "0" if allow_zero else "greater than 0"
        raise ValueError(f"{name} must be {low} and at most 1")
    return number

def _check_result(*values) -> None:
    if any(not math.isfinite(x) for x in values):
        raise ValueError("Calculated value is outside the supported numeric range")

@dataclass(frozen=True)
class DuctResult:
    flow_m3_s: float
    area_m2: float
    round_internal_diameter_mm: float
    rectangular_width_mm: float
    rectangular_height_mm: float
    target_velocity_m_s: float

def duct_size(flow, flow_unit="m3/h", velocity_m_s=5.0, aspect_ratio=2.0) -> DuctResult:
    """Area = Q/V; aspect ratio width/height. Exact theoretical clear dimensions."""
    q = convert(_finite(flow,"Airflow",positive=True), flow_unit, "m3/s")
    v = _finite(velocity_m_s,"Velocity",positive=True)
    r = _finite(aspect_ratio,"Aspect ratio",positive=True)
    if r < 1:
        raise ValueError("Width/height aspect ratio must be at least 1")
    a = q / v
    if a <= 0:
        raise ValueError("Calculated duct area is below the supported numeric range")
    d = math.sqrt(4*a/math.pi)*1000
    w = math.sqrt(a*r)*1000
    h = math.sqrt(a/r)*1000
    _check_result(q,a,d,w,h)
    return DuctResult(q,a,d,w,h,v)

@dataclass(frozen=True)
class PipeResult:
    flow_m3_s: float
    area_m2: float
    theoretical_internal_diameter_mm: float
    target_velocity_m_s: float
    checked_internal_diameter_mm: float | None
    checked_velocity_m_s: float | None

def pipe_size(flow, flow_unit="L/s", velocity_m_s=1.5, check_bore_mm=None) -> PipeResult:
    """Continuity-only estimate; no pressure loss, nominal diameter or code selection."""
    q = convert(_finite(flow,"Liquid flow",positive=True),flow_unit,"m3/s")
    v = _finite(velocity_m_s,"Velocity",positive=True)
    a=q/v
    if a <= 0:
        raise ValueError("Calculated pipe area is below the supported numeric range")
    d=math.sqrt(4*a/math.pi)*1000
    bore=actual_v=None
    if check_bore_mm is not None:
        bore=_finite(check_bore_mm,"Actual internal bore",positive=True)
        bore_area=math.pi/4*(bore/1000)**2
        if bore_area <= 0:
            raise ValueError("Internal bore is too small for calculation")
        actual_v=q/bore_area
        _check_result(actual_v)
    _check_result(q,a,d)
    return PipeResult(q,a,d,v,bore,actual_v)

@dataclass(frozen=True)
class ElectricalResult:
    connected_kw: float
    demand_kw: float
    apparent_kva: float
    estimated_line_current_a: float
    phase: str
    voltage_v: float
    power_factor: float

def electrical_load(connected_kw, demand_factor=1.0, voltage_v=230, power_factor=1.0, phase="1") -> ElectricalResult:
    """Real connected load, demand, apparent VA and AC line current.

    Assumes input real electrical kW, sinusoidal steady state, one phase or
    balanced three phase. Three-phase voltage is line-to-line.
    """
    p = _finite(connected_kw,"Connected electrical input kW",nonnegative=True)
    df = _fraction(demand_factor,"Demand factor",allow_zero=True)
    v = _finite(voltage_v,"Voltage",positive=True)
    pf = _fraction(power_factor,"Power factor")
    phase = str(phase).strip()
    if phase not in {"1","3"}:
        raise ValueError("Phase must be 1 or 3")
    demand = p*df
    apparent = demand/pf
    current = 1000*apparent/(v*(math.sqrt(3) if phase=="3" else 1))
    _check_result(demand,apparent,current)
    return ElectricalResult(p,demand,apparent,current,phase,v,pf)

@dataclass(frozen=True)
class LightingResult:
    area_m2: float
    calculated_fixtures: float
    fixtures: int
    estimated_maintained_lux: float
    connected_lighting_w: float | None

def lighting_estimate(length_m, width_m, target_lux, lumens_per_fixture, utilization_factor, maintenance_factor, watts_per_fixture=None) -> LightingResult:
    """Lumen method: N = ceil(E*A / (F*UF*MF)). Uses luminaire lumens."""
    l=_finite(length_m,"Length",positive=True)
    w=_finite(width_m,"Width",positive=True)
    e=_finite(target_lux,"Target lux",positive=True)
    f=_finite(lumens_per_fixture,"Lumens per fixture",positive=True)
    uf=_fraction(utilization_factor,"Utilization factor")
    mf=_fraction(maintenance_factor,"Maintenance factor")
    area=l*w
    useful=f*uf*mf
    if area <= 0 or useful <= 0:
        raise ValueError("Room area or usable lumens are outside the supported range")
    number=e*area/useful
    _check_result(area,number)
    if number > 10**12:
        raise ValueError("Fixture estimate is too large for a practical room calculator")
    count=math.ceil(number)
    actual=count*useful/area
    power=None
    if watts_per_fixture is not None:
        power=count*_finite(watts_per_fixture,"Watts per fixture",nonnegative=True)
        _check_result(power)
    _check_result(actual)
    return LightingResult(area,number,count,actual,power)

def _decimal(value, name: str) -> Decimal:
    try:
        n=Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"{name} must be a decimal number") from exc
    if not n.is_finite() or n<0 or n>Decimal("1e15"):
        raise ValueError(f"{name} must be finite, nonnegative and at most 1e15")
    # Keep arithmetic and display bounded.
    if n != 0 and n.adjusted() < -12:
        raise ValueError(f"{name} is too small for a practical BOQ")
    return n

@dataclass(frozen=True)
class BOQLine:
    description: str
    quantity: Decimal | str | float
    rate: Decimal | str | float
    unit: str = "No."

@dataclass(frozen=True)
class BOQItem:
    description: str
    unit: str
    quantity: Decimal
    rate: Decimal
    amount: Decimal

@dataclass(frozen=True)
class BOQResult:
    items: tuple[BOQItem,...]
    subtotal: Decimal
    tax_percent: Decimal
    tax_amount: Decimal
    total: Decimal

def boq_price(lines, tax_percent=0) -> BOQResult:
    """Prices rounded HALF_UP per line and tax to 2 decimals; one currency only."""
    tax=_decimal(tax_percent,"Tax percentage")
    if tax>100:
        raise ValueError("Tax percentage cannot exceed 100")
    output=[]
    cents=Decimal("0.01")
    with localcontext() as ctx:
        ctx.prec=64
        for line in lines:
            desc=str(line.description).strip()
            unit=str(line.unit).strip()
            if not desc or not unit:
                raise ValueError("Every BOQ item needs a description and unit")
            qty=_decimal(line.quantity,"Quantity")
            rate=_decimal(line.rate,"Unit rate")
            amount=(qty*rate).quantize(cents,rounding=ROUND_HALF_UP)
            output.append(BOQItem(desc,unit,qty,rate,amount))
        if not output:
            raise ValueError("At least one BOQ line is required")
        subtotal=sum((i.amount for i in output),Decimal(0))
        tax_amount=(subtotal*tax/100).quantize(cents,rounding=ROUND_HALF_UP)
        total=subtotal+tax_amount
    return BOQResult(tuple(output),subtotal,tax,tax_amount,total)
