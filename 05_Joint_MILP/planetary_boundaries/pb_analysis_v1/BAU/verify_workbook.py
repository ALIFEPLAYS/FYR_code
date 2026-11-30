"""Check the delivered workbook's cached Excel results and indexed sweep CSV."""
import csv
import math
from collections import Counter, defaultdict
from itertools import zip_longest
from pathlib import Path

from openpyxl import load_workbook


def near(left, right, atol=1e-7):
    assert math.isclose(left, right, abs_tol=atol, rel_tol=1e-10), (left, right)


def verify(workbook, decisions):
    book = load_workbook(workbook, read_only=True, data_only=True)
    try:
        tabs = book.sheetnames[:15]
        if len(book.sheetnames) != 15:
            import sys
            sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"PB reduction to zero"))
            from verify_reduction import verify as check_reduction
            assert book.sheetnames[15:] == ["PB reduction to zero"]
            check_reduction(workbook)
        assert len(tabs) == 15
        assert tabs[:4] == ["BAU", "Cost minimisation", "SOS constrained", "SOS cap sweep"]
        assert tabs[-2:] == ["Minimum transgression", "Peak SOS utilisation"]
        names = tabs[4:13]
        methods = ["GVA", "GVA/SQ", "SQ"]
        rows = {ws.title: list(ws.values) for ws in book}
    finally:
        book.close()
    for name, table in rows.items():
        assert all(x not in ("#REF!", "#VALUE!", "#DIV/0!", "#NAME?", "#N/A", "#NUM!", "#NULL!")
                   for row in table for x in row), name
    reference = rows["BAU"]
    if "100% wind electricity" in reference[2][1]:
        energy = {r[2]:r[3] for r in reference if r[:2] == ("R1","is_block.E")}
        sales = [r[3] for r in reference if r[:2] == ("R1","Sales")]
        assert len(sales) == 5 and min(sales) >= 800-1e-5
        assert len(energy) == 6 and all(abs(energy[f"j{j},grid"])<1e-8 for j in range(1,4))
        assert sum(energy[f"j{j},wind"] for j in range(1,4)) > 0
    scale = reference[8][2]
    if "100% wind electricity" in reference[2][1]:
        peaks = [row[4] for row in rows["Peak SOS utilisation"] if row[0] == "Peak utilisation"]
        near(peaks[0]/scale,peaks[1])
    allocations = {}
    for i, name in enumerate(names):
        indicator, unit, impact, gva, global_use, sq, gva_use, hybrid = reference[11+i][:8]
        assert indicator == name and unit
        near(sq, impact/global_use, 1e-17)
        near(gva_use, impact/gva)
        near(hybrid, gva*scale, 1e-17)
        allocations[name] = [gva, hybrid, sq]
    anchor = reference[8][1]
    anchor_row = reference[11+names.index(anchor)]
    near(anchor_row[2]/anchor_row[7], anchor_row[4])
    assert anchor == max(names, key=lambda n: reference[11+names.index(n)][6])

    common = {}
    sweep = {}
    for sheet in [*tabs[:4], *tabs[-2:]]:
        table = rows[sheet]
        cases = []
        for j, row in enumerate(table):
            if row[:3] != ("Run ID", "Method", "Cap"):
                continue
            run, method, cap, status, cost, delivered, gap = table[j+1][:7]
            k = next(k for k in range(j+2, j+7) if table[k][0] == "Indicator")
            impacts = table[k+1:k+10]
            assert [x[0] for x in impacts] == names
            cases.append(run)
            valid = cost is not None
            if valid:
                assert delivered >= 4000-1e-5 and (gap <= 1.001e-9 or status == "Optimal")
                for i, (name, unit, impact, *values) in enumerate(impacts):
                    assert unit == reference[11+i][1]
                    for usage, allocation in zip(values[:3], allocations[name]):
                        near(usage, impact/allocation)
                    if cap is not None:
                        assert values[methods.index(method)] <= cap + 1e-7
                if sheet in tabs[-2:]:
                    objective = table[k+10]
                    near(objective[2], objective[4], 1e-5)
                    selected = [x[3+methods.index(method)] for x in impacts]
                    if sheet == tabs[-2]:
                        near(sum(100*max(0,v-1) for v in selected),objective[2],1e-5)
                    else:
                        assert sum(x[6] for x in impacts) == 1
                        selected_index = next(i for i,x in enumerate(impacts) if x[6])
                        near(selected[selected_index],max(selected))
                        near(max(selected),objective[2])
            else:
                assert all(x[2:6] == (None,)*4 for x in impacts)
            if sheet == "SOS cap sweep":
                sweep[run] = (method, cap, valid)
            else:
                common[run] = (cost, status)
        if sheet in tabs[:3]:
            assert cases == {"BAU":["R1"], "Cost minimisation":["R2"],
                             "SOS constrained":["R3","R4","R5"]}[sheet]
        elif sheet in tabs[-2:]:
            assert len(cases) == 3
    assert common["R1"][0] >= common["R2"][0] - .51
    for j, method in enumerate(methods):
        endpoint = rows["SOS cap sweep"][3+j][2]
        expected = [1.0]
        if endpoint > 1 + 1e-10:
            expected += [v/10 for v in range(11,math.ceil(endpoint*10)) if v/10 < endpoint-1e-10]
            expected.append(endpoint)
        caps = [v[1] for v in sweep.values() if v[0] == method]
        for actual, wanted in zip_longest(caps, expected):
            near(actual, wanted)
    counts = Counter()
    for target in names:
        table = rows[target]
        i = names.index(target)
        for method in methods:
            start = reference[11+i][2] / allocations[target][methods.index(method)]
            group = [r for r in table if r[1] == method and isinstance(r[2], (float,int))]
            if start < 1-1e-10:
                assert len(group) == 1 and group[0][4] == "Already below 100%"
                counts["already below (series)"] += 1
                continue
            near(group[0][3],start)
            near(group[-1][3],1)
            for j,r in enumerate(group):
                near(r[2],start)
                near(r[3], max(1,start-.1*j))
                counts[r[4]] += 1
                if r[5] is not None:
                    assert r[6+i] <= r[3]+1e-7
                    for b,n in enumerate(names):
                        near(r[6+b],r[15+b]/allocations[n][methods.index(method)])
                else:
                    assert all(v is None for v in r[6:24])
    keys = defaultdict(set)
    with Path(decisions).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        assert reader.fieldnames == ["run_id","method","cap_ratio","decision","indices","value","unit"]
        for r in reader:
            key = r["run_id"]
            method, cap, valid = sweep[key]
            assert valid and method == r["method"] and r["unit"]
            near(float(r["cap_ratio"]), cap)
            var = (r["decision"],r["indices"])
            assert var not in keys[key]
            keys[key].add(var)
            assert math.isfinite(float(r["value"]))
    assert set(keys) == {key for key, v in sweep.items() if v[2]}
    assert all(v == next(iter(keys.values())) for v in keys.values())
    print(f"Verified {len(tabs)} sheets, {len(sweep)} sweep points, "
          f"{sum(len(v) for v in keys.values())} CSV decisions and {dict(counts)} in the individual series.")


if __name__ == "__main__":
    import sys
    root = Path(__file__).resolve().parents[2] / "results" / "v1"
    verify(*(sys.argv[1:] or [root / "BAU_vs_Cost_Minimisation.xlsx", root / "SOS_cap_sweep_decisions.csv"]))

