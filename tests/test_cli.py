import json
import math
import subprocess
import sys
import unittest

class CLIEntryPointTests(unittest.TestCase):
    def run_cli(self,*args,ok=True):
        p=subprocess.run([sys.executable,"-m","mep_toolbox",*args],capture_output=True,text=True,encoding="utf-8")
        if ok:
            self.assertEqual(p.returncode,0,p.stderr)
        else:
            self.assertNotEqual(p.returncode,0)
        return p

    def test_unit_list_and_conversion(self):
        self.assertEqual(json.loads(self.run_cli("units","--dimension","flow").stdout)["cfm"],"flow")
        self.assertAlmostEqual(json.loads(self.run_cli("convert","1","TR","kW").stdout)["output"],3.516852842)
        self.assertIn("Incompatible",self.run_cli("convert","1","m","kg",ok=False).stderr)
        self.assertIn("Unknown unit",self.run_cli("convert","1","gal","L",ok=False).stderr)

    def test_duct(self):
        r=json.loads(self.run_cli("duct","2400","--velocity","5","--aspect-ratio","2").stdout)
        self.assertAlmostEqual(r["area_m2"],2/15)
        self.assertIn("greater than zero",self.run_cli("duct","0",ok=False).stderr)

    def test_pipe(self):
        r=json.loads(self.run_cli("pipe","2","--bore","40").stdout)
        self.assertAlmostEqual(r["checked_velocity_m_s"],.002/(math.pi*.04**2/4))
        self.assertIn("greater than zero",self.run_cli("pipe","1","--bore","0",ok=False).stderr)

    def test_electrical(self):
        r=json.loads(self.run_cli("electrical","20","--demand",".8","--voltage","400","--pf",".9","--phase","3").stdout)
        self.assertAlmostEqual(r["estimated_line_current_a"],16000/(math.sqrt(3)*400*.9))
        self.assertIn("Power factor",self.run_cli("electrical","20","--pf","0",ok=False).stderr)

    def test_lighting(self):
        r=json.loads(self.run_cli("lighting","10","8","300","3200",".7",".8","--watts","32").stdout)
        self.assertEqual(r["fixtures"],14)
        self.assertAlmostEqual(r["estimated_maintained_lux"],313.6)

    def test_boq(self):
        r=json.loads(self.run_cli("boq","--line","Cable","m","125","2.50","--line","Isolator","No.","4","35","--tax","5").stdout)
        self.assertEqual(r["total"],"475.13")
        self.assertIn("Tax percentage",self.run_cli("boq","--line","Cable","m","125","2.50","--tax","101",ok=False).stderr)

    def test_help_and_version(self):
        self.assertIn("boq",self.run_cli("--help").stdout)
        self.assertEqual(self.run_cli("--version").stdout.strip(),"0.1.0")

if __name__=="__main__":
    unittest.main()
