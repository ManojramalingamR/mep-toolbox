import math
import unittest
from decimal import Decimal
from mep_toolbox import convert, units_for, UNITS, duct_size, pipe_size, electrical_load, lighting_estimate, boq_price, BOQLine

class ConversionTests(unittest.TestCase):
    def test_exact_lengths(self):
        self.assertAlmostEqual(convert(1,"ft","m"),.3048)
        self.assertAlmostEqual(convert(12,"in","ft"),1)
        self.assertAlmostEqual(convert(1,"mi","km"),1.609344)

    def test_flow_and_volume(self):
        self.assertAlmostEqual(convert(1000,"cfm","m3/h"),1699.01079552)
        self.assertAlmostEqual(convert(1,"L/s","m3/h"),3.6)
        self.assertAlmostEqual(convert(1,"gal-us","L"),3.785411784)
        self.assertAlmostEqual(convert(1,"gal-imp","L"),4.54609)
        self.assertAlmostEqual(convert(1,"gpm-us","L/min"),3.785411784)
        self.assertAlmostEqual(convert(1,"m³/h","L/s"),1/3.6)

    def test_area_mass_velocity(self):
        self.assertAlmostEqual(convert(1,"ft2","m2"),.09290304)
        self.assertAlmostEqual(convert(1,"lb","kg"),.45359237)
        self.assertAlmostEqual(convert(1,"tonne","kg"),1000)
        self.assertAlmostEqual(convert(60,"km/h","m/s"),50/3)
        self.assertAlmostEqual(convert(60,"ft/min","ft/s"),1)
        self.assertAlmostEqual(convert(3600,"kg/h","kg/s"),1)
        self.assertAlmostEqual(convert(1,"fc","lux"),10.7639104167)

    def test_pressure(self):
        self.assertAlmostEqual(convert(1,"psi","Pa"),6894.757293168,places=6)
        self.assertAlmostEqual(convert(1,"bar","kPa"),100)
        self.assertAlmostEqual(convert(101325,"Pa","atm"),1)
        self.assertAlmostEqual(convert(1,"inH2O","Pa"),249.08891,places=5)

    def test_energy_and_capacity(self):
        self.assertAlmostEqual(convert(1,"TR","kW"),3.516852842066667)
        self.assertAlmostEqual(convert(12000,"Btu/h","TR"),1)
        self.assertAlmostEqual(convert(1,"Btu","J"),1055.05585262)
        self.assertAlmostEqual(convert(1,"kWh","MJ"),3.6)
        self.assertAlmostEqual(convert(1,"hp-mech","W"),745.69987158227,places=7)

    def test_temperatures_and_delta(self):
        self.assertAlmostEqual(convert(32,"degF","degC"),0)
        self.assertAlmostEqual(convert(100,"degC","degF"),212)
        self.assertAlmostEqual(convert(-40,"°C","°F"),-40)
        self.assertAlmostEqual(convert(0,"K","degC"),-273.15)
        self.assertAlmostEqual(convert(18,"degF-delta","degC-delta"),10)
        self.assertAlmostEqual(convert(-10,"degC-delta","degF-delta"),-18)

    def test_roundtrips_all_units(self):
        for dim in set(u.dimension for u in UNITS.values()):
            symbols=units_for(dim)
            reference=symbols[0]
            for name in symbols:
                with self.subTest(dimension=dim,unit=name):
                    self.assertAlmostEqual(convert(convert(42,name,reference),reference,name),42,places=7)

    def test_errors(self):
        for value,a,b in [(1,"m","L"),(1,"degC","degC-delta"),(1,"gal","L"),(1,"gpm","L/min"),(-1,"K","degC"),(-274,"degC","K"),(float("nan"),"m","ft"),(float("inf"),"m","ft"),("bad","m","ft"),(1e308,"km","mm")]:
            with self.subTest(value=value,a=a,b=b),self.assertRaises(ValueError):
                convert(value,a,b)
        with self.assertRaises(ValueError):units_for("unknown")

class DuctTests(unittest.TestCase):
    def test_known_example(self):
        r=duct_size(2400,"m3/h",5,2)
        self.assertAlmostEqual(r.area_m2,2/15)
        self.assertAlmostEqual(r.round_internal_diameter_mm,math.sqrt(4*(2/15)/math.pi)*1000)
        self.assertAlmostEqual(r.rectangular_width_mm/r.rectangular_height_mm,2)
        self.assertAlmostEqual(r.rectangular_width_mm*r.rectangular_height_mm/1e6,r.area_m2)

    def test_invalid(self):
        for kwargs in [dict(flow=0),dict(flow=-1),dict(flow=1,velocity_m_s=0),dict(flow=1,aspect_ratio=.5),dict(flow=1,flow_unit="m"),dict(flow=float("inf"))]:
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):duct_size(**kwargs)

class PipeTests(unittest.TestCase):
    def test_known_example(self):
        r=pipe_size(2,"L/s",1.5,40)
        self.assertAlmostEqual(r.area_m2,.002/1.5)
        self.assertAlmostEqual(r.theoretical_internal_diameter_mm,math.sqrt(4*.002/1.5/math.pi)*1000)
        self.assertAlmostEqual(r.checked_velocity_m_s,.002/(math.pi*.04**2/4))
        self.assertIsNone(pipe_size(1).checked_velocity_m_s)

    def test_invalid(self):
        for k in [dict(flow=0),dict(flow=1,velocity_m_s=-1),dict(flow=1,check_bore_mm=0),dict(flow=1,flow_unit="kg/s")]:
            with self.subTest(k=k),self.assertRaises(ValueError):pipe_size(**k)

class ElectricalTests(unittest.TestCase):
    def test_balanced_three_phase(self):
        r=electrical_load(20,.8,400,.9,3)
        self.assertEqual(r.demand_kw,16)
        self.assertAlmostEqual(r.apparent_kva,16/.9)
        self.assertAlmostEqual(r.estimated_line_current_a,16000/(math.sqrt(3)*400*.9))

    def test_single_phase_and_zero(self):
        self.assertAlmostEqual(electrical_load(2,1,230,.8,"1").estimated_line_current_a,2000/(230*.8))
        self.assertEqual(electrical_load(4,0).estimated_line_current_a,0)
        self.assertEqual(electrical_load(0).demand_kw,0)

    def test_invalid(self):
        for k in [dict(connected_kw=-1),dict(connected_kw=1,power_factor=0),dict(connected_kw=1,power_factor=1.1),dict(connected_kw=1,voltage_v=0),dict(connected_kw=1,demand_factor=1.2),dict(connected_kw=1,phase="2")]:
            with self.subTest(k=k),self.assertRaises(ValueError):electrical_load(**k)

class LightingTests(unittest.TestCase):
    def test_room(self):
        r=lighting_estimate(10,8,300,3200,.7,.8,32)
        self.assertEqual(r.fixtures,14)
        self.assertAlmostEqual(r.estimated_maintained_lux,313.6)
        self.assertEqual(r.connected_lighting_w,448)
        self.assertIsNone(lighting_estimate(1,1,100,100,1,1).connected_lighting_w)
        self.assertEqual(lighting_estimate(1,1,100,100,1,1).fixtures,1)

    def test_invalid(self):
        for args in [(0,1,100,100,1,1),(1,1,0,100,1,1),(1,1,100,0,1,1),(1,1,100,100,0,1),(1,1,100,100,1,1.1),(1,1,100,100,1,1,-5),(1,1,float("nan"),100,1,1)]:
            with self.subTest(args=args),self.assertRaises(ValueError):lighting_estimate(*args)

class BOQTests(unittest.TestCase):
    def test_rounding(self):
        r=boq_price([BOQLine("Cable", "125","2.50","m"),BOQLine("Isolator","4","35","No.")],5)
        self.assertEqual(r.subtotal,Decimal("452.50"))
        self.assertEqual(r.tax_amount,Decimal("22.63"))
        self.assertEqual(r.total,Decimal("475.13"))
        r=boq_price([BOQLine("A","1","0.005"),BOQLine("B","1","0.005")])
        self.assertEqual(r.total,Decimal("0.02"))

    def test_invalid(self):
        for lines,tax in [([],0),([BOQLine("","1","1")],0),([BOQLine("A","-1","1")],0),([BOQLine("A","1","NaN")],0),([BOQLine("A","1","1")],101),([BOQLine("A","1","1")],-1),([BOQLine("A","1","1","")],0)]:
            with self.subTest(lines=lines,tax=tax),self.assertRaises(ValueError):boq_price(lines,tax)

if __name__=="__main__":
    unittest.main()
