import csv
from io import StringIO
from pathlib import Path
import subprocess
import sys
import unittest

from metric_fractions import export

ROOT = Path(__file__).parent
SAMPLE = (ROOT / "example.csv").read_text(encoding="utf-8")


def result(data, basis, totals=False):
    out = StringIO()
    export(StringIO(data), out, "r", "c", ["m1", "m2"], basis, totals)
    return {(x["kind"], x["row"], x["column"], x["metric"]): x
            for x in csv.DictReader(StringIO(out.getvalue()))}


class Tests(unittest.TestCase):
    def test_three_denominators_and_independent_metrics(self):
        for mode, den, fraction in (("table","100","1/10"),("row","40","1/4"),("column","70","1/7")):
            data = result(SAMPLE, mode)
            first = data["cell","a","x","m1"]
            self.assertEqual((first["denominator"],first["fraction"]),(den,fraction))
            self.assertEqual(data["cell","a","x","m2"]["fraction"],"1")
            changed = result(SAMPLE.replace("1000","705555"), mode)
            self.assertEqual(first,changed["cell","a","x","m1"])

    def test_subtotals(self):
        for mode, row_frac, col_frac in (("row","1","7/10"),("column","2/5","1"),("table","2/5","7/10")):
            data = result(SAMPLE, mode, True)
            self.assertEqual(data["row_total","a","","m1"]["fraction"],row_frac)
            self.assertEqual(data["column_total","","x","m1"]["fraction"],col_frac)
            self.assertEqual(data["grand_total","","","m2"]["value"],"1000")

    def test_null_duplicate_zero_and_precision(self):
        data = result('r,c,m1,m2\na,x,0.1,\na,x,0.2,\nb,x,-0.3,1\n', "table", True)
        self.assertEqual(data["cell","a","x","m1"]["value"], "3/10")
        self.assertEqual(data["cell","a","x","m1"]["status"], "zero-denominator")
        self.assertEqual(data["cell","a","x","m2"]["status"], "missing")
        self.assertEqual(data["grand_total","","","m2"]["value"], "1")

    def test_reject_bad_input_before_first_output(self):
        for data in [SAMPLE+"c,x,bad,0\n", SAMPLE+"c,x,1\n", SAMPLE+" ,x,1,0\n",
                     SAMPLE.replace("m2","m1"), SAMPLE+"\n", SAMPLE+'c,"unclosed\n']:
            out = StringIO()
            with self.subTest(data=data), self.assertRaises((csv.Error,ValueError)):
                export(StringIO(data),out,"r","c",["m1","m2"],"table")
            self.assertEqual(out.getvalue(),"")

    def test_cli_utf8_and_embedded_line_endings(self):
        cmd = [sys.executable, "-B", str(ROOT/"metric_fractions.py"), "-", "--row", "r",
               "--column", "c", "--metric", "m", "--basis", "table"]
        data = '\ufeffr,c,m\r\n"A\rB",\u7532,5\r\n"A\r\nB",\u4e59,10\r\n'
        run = subprocess.run(cmd, input=data.encode("utf-8"), capture_output=True, check=True)
        rows = list(csv.DictReader(StringIO(run.stdout.decode("utf-8"), newline="")))
        self.assertEqual([(row["row"],row["column"],row["fraction"]) for row in rows],
                         [("A\rB","\u7532","1/3"),("A\r\nB","\u4e59","2/3")])

    def test_cli(self):
        cmd=[sys.executable,str(ROOT/"metric_fractions.py"),"-","--row","r","--column","c",
             "--metric","m1","--metric","m2","--basis","row"]
        good=subprocess.run(cmd,input=SAMPLE,text=True,capture_output=True,check=True)
        self.assertEqual(next(csv.DictReader(StringIO(good.stdout)))["fraction"], "1/4")
        bad=subprocess.run(cmd,input=SAMPLE+"b,y,broken,0\n",text=True,capture_output=True)
        self.assertEqual((bad.returncode,bad.stdout),(2,""))
