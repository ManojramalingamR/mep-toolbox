# MEP Toolbox

A small, original, offline Python toolbox for mechanical, electrical, plumbing and quantity-survey work. Six independently usable utilities run through a desktop application, a command-line interface, or a Python API. No packages are required at runtime. No accounts, telemetry, network calls, or project data are bundled.

**Status:** v0.1.0, early engineering-estimate release. This is not a certified engineering selection, compliance, design or safety tool. Actual calculations must be checked against the applicable engineering standards, manufacturer data and project requirements.

## Start here

Install Python 3.10 or newer. The desktop needs Tkinter, usually included with standard Windows and macOS Python distributions; some Linux distributions require a separate Tk package.

From the project directory:

```shell
python -m mep_toolbox gui
```

Windows users may double-click `start_windows.bat` from an extracted repository copy (Python must already be installed), or use the Python Launcher: `py -3 -m mep_toolbox gui`. If Tk or a graphical display is missing, use the CLI. To install the command into a virtual environment (build uses setuptools):

```shell
python -m pip install .
mep-toolbox gui
mep-toolbox --help
```

## Six tools

| Tool | Inputs and outputs | Important limits |
|---|---|---|
| Unit converter | Length, area, volume, volumetric and mass flow, pressure, absolute temperature, temperature difference, power, energy, mass, velocity and illuminance | Compatible dimensions only. TR is cooling capacity; not electrical consumption. Explicit US/imperial gallon units. |
| Duct sizing | Airflow, assumed velocity, rectangular aspect ratio → clear area, round diameter and rectangular dimensions | Velocity method only. No friction, fan ESP, leakage, noise or installation sizing. |
| Pipe sizing | Liquid flow, velocity and optional actual inside diameter → theoretical bore and check velocity | Actual internal diameter, not nominal pipe size. No pressure loss, water hammer, pressure class or pipe selection. |
| Electrical load | Connected **real electrical input** kW, demand factor, AC voltage, PF, phase → demand kW, kVA and current | Single phase or balanced three phase at steady state; three-phase voltage is line-to-line. No cable or breaker selection. |
| Lighting estimate | Room length/width, target lux, luminaire lumens, UF, MF, optional fixture watts → fixture count, maintained average lux and connected watts | Preliminary lumen method; no glare, uniformity, complete photometry or emergency-lighting compliance. |
| BOQ pricing | Multiple descriptions, units, quantities, rates and optional tax percentage → line amounts, subtotal, tax, total; desktop CSV export | Same currency only, 2-decimal HALF_UP line rounding, tax is user-supplied. Not taxation advice. |

The desktop has six tabs, example values, validation and result copy buttons. BOQ permits multiple line items and CSV export. A drawing utility folder contains two separately usable AutoLISP scripts; see [AutoCAD-LISP instructions](AutoCAD-LISP/README.md).

## CLI examples

```shell
python -m mep_toolbox units
python -m mep_toolbox units --dimension flow
python -m mep_toolbox convert 1000 cfm m3/h
python -m mep_toolbox convert 1 TR kW
python -m mep_toolbox convert 32 degF degC
python -m mep_toolbox convert 18 degF-delta degC-delta
python -m mep_toolbox duct 2400 --unit m3/h --velocity 5 --aspect-ratio 2
python -m mep_toolbox pipe 2 --unit L/s --velocity 1.5 --bore 40
python -m mep_toolbox electrical 20 --demand 0.8 --voltage 400 --pf 0.9 --phase 3
python -m mep_toolbox lighting 10 8 300 3200 0.7 0.8 --watts 32
python -m mep_toolbox boq --line "Cable" m 125 2.50 --line "Isolator" No. 4 35 --tax 5
```

All CLI results are JSON. BOQ decimals are encoded as exact strings, including cents. Invalid data returns a descriptive nonzero CLI exit code rather than a guessed quantity.

### Numerical example checks

- 1,000 cfm ≈ 1,699.0108 m³/h. 1 TR = 3.516852842 kW.
- Duct: 2,400 m³/h at 5 m/s gives 0.133333 m² and theoretical round clear diameter ≈ 412.0 mm.
- Pipe: 2 L/s at 1.5 m/s gives theoretical internal diameter ≈ 41.20 mm.
- Electrical: 20 kW × 0.8 gives 16 kW; at 400 V three phase and PF=0.9, estimated line current ≈ 25.66 A.
- Lighting: 10 m × 8 m at 300 lux, 3,200 lm/fixture, UF 0.7, MF 0.8 requires 14 fixtures; estimated maintained average ≈ 313.6 lux; 448 W at 32 W/fixture.
- BOQ: 125 × 2.50 + 4 × 35 = 452.50; at 5% tax, tax 22.63 and total 475.13.

## Python API

```python
from mep_toolbox import convert, duct_size, pipe_size, electrical_load, lighting_estimate, boq_price, BOQLine

print(convert(2, "TR", "kW"))
print(duct_size(2400, "m3/h", 5, 2))
print(pipe_size(2, "L/s", 1.5, 40))
print(electrical_load(20, .8, 400, .9, phase="3"))
print(lighting_estimate(10, 8, 300, 3200, .7, .8, 32))
print(boq_price([BOQLine("Cable", "125", "2.50", "m")], "5"))
```

## Calculation basis

- Conversion: convert to a common SI unit, then from SI to the target. Absolute temperature uses an affine transform. Differences use separate units with no offset.
- Duct and pipe: continuity, `A = Q / V`; round internal diameter `D = sqrt(4A/pi)`. Rectangular `W = sqrt(A*r)`, `H = sqrt(A/r)`, where `r = W/H`.
- Electrical: `P_demand = P_connected × demand factor`, `S = P_demand/PF`, `I = 1000 S/V` for single phase and `I = 1000 S/(sqrt(3)V_LL)` for balanced three phase.
- Lighting: `N = ceil(E×A/(F×UF×MF))`; estimated maintained average illuminance equals `N×F×UF×MF/A`.
- BOQ: decimal quantity × decimal rate, rounded HALF_UP to cents **per line**; tax rounded separately. Different currencies and country-specific rounding are outside scope.

Unit factors independently checked against [NIST SP 811, Appendix B.9](https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b9) (international foot, International Table Btu, mechanical horsepower, conventional water-column pressure). The lighting method is described in [U.S. DOE FEMP's Energy Efficiency and Indoor Environmental Quality Assessment Guide](https://www.energy.gov/sites/default/files/2024-05/femp-energy-efficiency-indoor-environmental-quality-assessment-guide.pdf). References are linked for provenance; no external source code or copyrighted table content is copied. All calculations are original implementation.

## Verify locally

```shell
python -m unittest discover -s tests -v
python -m compileall -q mep_toolbox tests
```

The test suite exercises conversions across dimensions, formula examples, invalid numbers/parameters and actual CLI subprocess entry points. Desktop rendering requires a graphical Tk environment. The v0.1.0 local validation ran the 26 automated tests and package-install CLI smoke checks on Python 3.12. A headless test environment has Tkinter but no display: the GUI start command returned a clear error, so native desktop rendering and button interaction remain unverified. AutoCAD execution also remains unverified; first try the scripts in a copy of a drawing.

## Contributing

Open an issue or submit a focused pull request with an independently checkable test case, explicit units and assumptions. Please avoid confidential drawings, client names, project quantities, private credentials or copied calculator code. New modules should distinguish estimates from design/selection decisions.

## License

MIT. See [LICENSE](LICENSE). No warranties are provided.
