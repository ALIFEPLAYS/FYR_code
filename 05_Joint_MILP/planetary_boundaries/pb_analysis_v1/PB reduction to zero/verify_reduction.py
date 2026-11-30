"""Independently check the caps, reported impacts, method equivalence and original sheets."""
import math
from itertools import zip_longest
from openpyxl import load_workbook

TITLE = "PB reduction to zero"


def verify(path, previous=None):
    wb = load_workbook(path, data_only=True, read_only=True)
    try:
        base = list(wb["BAU"].values)[11:20]
        table = list(wb[TITLE].values)
        cases = [r for r in table if r[2] in ("GVA","GVA/SQ","SQ") and isinstance(r[3],(int,float))]
        assert len(cases) == 297
        for j, ref in enumerate(base):
            for method, col in (("GVA",3),("GVA/SQ",7),("SQ",5)):
                series = [r for r in cases if r[1:3] == (ref[0],method)]
                assert len(series)==11
                failed = False
                previous_cost = None
                for step,r in enumerate(series):
                    near = math.isclose
                    fraction = (10-step)/10
                    assert r[0] == f"Z{j+1:02}-{step:02}" and r[3] == fraction
                    assert near(r[4],ref[2]/ref[col]) and near(r[5],r[4]*fraction)
                    assert near(r[9],ref[2]*fraction)
                    if r[6] == "Inferred infeasible":
                        assert failed
                    if r[6] == "Proven infeasible":
                        failed = True
                    if r[7] is not None:
                        assert not failed and r[20] >= 4000-1e-5
                        assert near(r[8]/ref[col],r[10]) and near(r[10],r[11+j])
                        assert r[8]/ref[2] <= fraction+1e-7
                        for k, boundary in enumerate(base):
                            assert near(r[21+k]/boundary[col], r[11+k], abs_tol=1e-12)
                        assert previous_cost is None or r[7] >= previous_cost-1
                        previous_cost = r[7]
                    else:
                        assert r[8] is None and all(x is None for x in r[10:21])
        assert not any(c in ("#REF!","#VALUE!","#DIV/0!","#NAME?") for row in table for c in row)
    finally:
        wb.close()
    if previous:
        old = load_workbook(previous,read_only=True)
        new = load_workbook(path,read_only=True)
        try:
            assert [n for n in new.sheetnames if n!=TITLE] == [n for n in old.sheetnames if n!=TITLE]
            for name in old.sheetnames:
                if name==TITLE:
                    continue
                for r,s in zip_longest(old[name].values,new[name].values,fillvalue=()):
                    for x,y in zip_longest(r,s):
                        if isinstance(x,(float,int)) and isinstance(y,(float,int)):
                            assert math.isclose(x,y,rel_tol=1e-13,abs_tol=1e-19),(name,x,y)
                        else:
                            assert x==y,(name,x,y)
        finally:
            old.close()
            new.close()
    print("Verified all 297 method-specific caps.")


if __name__ == "__main__":
    from pathlib import Path
    verify(Path(__file__).resolve().parents[2]/"results"/"v1"/"BAU_vs_Cost_Minimisation.xlsx")

