"""Check the frozen scenarios with production rounds and independent cash-flow equations."""
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
from math import fsum, isclose
from pathlib import Path
import csv
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from reference_artha import rounds
from reference_energia import extend, npv, read, recalculate, watts_and_utilities


def check(observed, expected, where="result"):
    if isinstance(expected, dict):
        for key, value in expected.items():
            check(observed[key], value, f"{where}/{key}")
    elif isinstance(expected, list):
        for i, (left, right) in enumerate(zip(observed, expected, strict=True)):
            check(left, right, f"{where}/{i}")
    elif isinstance(expected, (float, int)) and not isinstance(expected, bool):
        if observed is None or not isclose(observed, expected, rel_tol=2e-12, abs_tol=5e-8):
            raise ValueError(f"{where}: {observed} differs from {expected}")
    elif observed != expected:
        raise ValueError(f"{where}: {observed!r} differs from {expected!r}")


def digest(path):
    data = (ROOT / path).read_bytes()
    return {"sha256": sha256(data).hexdigest(), "bytes": len(data)}


def fixture():
    # Solve y = (x/4)/(1-1/10), then substitute in the first equation.
    x = 1 / (1 - F(1, 5) - F(1, 10) * F(1, 4) / F(9, 10))
    y = x * F(1, 4) / F(9, 10)
    # Differentiate the explicitly eliminated solution in the import-substitution fraction.
    x_prime = -x*x*F(1, 10)*F(1, 4)/F(9, 10)
    y_prime = (x_prime-x)*F(1, 4)/F(9, 10)
    return {"output": [float(x), float(y)], "derivative": [float(x_prime), float(y_prime)],
            "share": float(F(25, 139)/y), "zero": 0}


def economy(panel, final):
    r = rounds(panel, final)
    adjustment = fsum(x*a/g for x, a, g in zip(r["output"], panel["adjustments"], panel["output"], strict=True))
    return {**{key: fsum(values) for key, values in r.items()},
            "adjustment": adjustment,
            "closure": fsum(final)-fsum([*r["valueAdded"], *r["importedInputs"], adjustment]),
            "sectorOutput": r["output"], "sectorVA": r["valueAdded"],
            "sectorIntermediateImports": r["importedInputs"]}


def design(cfg, base, spec, racks):
    c = base["capacity"]
    devices = racks*c["gpusPerServer"]*c["serversPerRack"]
    limits = cfg["limits"] | spec.get("limits", {})
    changes = {field: spec.get(field, {}) for field in ("finance", "tariff", "operations")}
    changes["capacity"] = cfg["designs"][spec["design"]] | dict(gpus=devices, contractKVA=limits["gridKVA"],
                                                               workFraction=cfg["equipment"]["workFraction"])
    ratio = devices / cfg["equipment"]["referenceDevices"]
    changes["costs"] = {k: ratio*base["costs"][k] for k in cfg["equipment"]["scaledFixedCosts"]}
    return extend(base, changes), limits


def verify_candidate(cfg, inp, limits, codes, panel, mapping, spec, saved):
    c, o = inp["capacity"], inp["operations"]
    physics, _, _ = watts_and_utilities(inp, 1, o["reserveShare"])
    check(saved["physical"], {key: physics[key] for key in ("installedGPUHours", "availableGPUHours",
          "itKWh", "facilityKWh", "peakKVA", "billingKVA")} | {"waterM3": physics["siteWaterM3"]})
    schedule, finance, capital_total = recalculate(inp)
    check(saved["timeline"], schedule)
    check(saved["finance"], {key: finance[key] for key in ("projectNPV", "equityNPV", "firstPaymentGapYear",
          "minDSCR", "unmetPayments")} | {"minimumScheduledEquityCash": min(
              row["equityCash"] for row in schedule if row["operatingYear"]>0)})
    service = []
    for ramp, reserved in [(o["yearOneRamp"], o["reserveShare"]), (1, o["reserveShare"]), (1, 0)]:
        calc, _, _ = watts_and_utilities(inp, ramp, reserved)
        paid = calc["reservedGPUHours"]
        actual = paid*cfg["equipment"]["reservedUseFraction"]*ramp
        if actual+calc["spotGPUHours"]>calc["activeGPUHours"]+1e-8:
            raise ValueError("Sold service cannot be physically delivered.")
        service.append(dict(active=calc["activeGPUHours"], paidReservation=paid, usedReservation=actual, soldSpot=calc["spotGPUHours"]))
    check(saved["service"], service)
    final = dict.fromkeys(codes, 0.0)
    domestic, imported = [], []
    capital = {}
    for rule, line in zip(mapping["categories"], saved["bill"]["lines"], strict=True):
        key, sector = rule["capitalKey"], rule["industry"]
        amount = inp["costs"][key] if sector else c["gpus"]*inp["costs"]["gpuPerDevice"]
        share = rule["higher"] if spec["profile"] else rule["lower"]
        assert (key == "gpu" and share == 0) if sector is None else key != "gpu"
        part = share*amount
        if sector:
            final[sector] += part/1e6
        domestic.append(part)
        imported.append(amount-part)
        capital[key] = amount
        check(line, dict(capitalKey=key, industry=sector, amount=amount,
                         share=share, domestic=part, imported=amount-part))
    check(saved["bill"], dict(demand=list(final.values()), domestic=fsum(domestic), directImports=fsum(imported)))
    check(saved["capital"], capital | {"total": capital_total})
    check(capital_total, fsum([*domestic, *imported]))
    impact = economy(panel, list(final.values()))
    check(saved["economy"], impact)
    assert abs(impact["closure"]) < 5e-8
    resource = [("hardware", c["gpus"], limits["availableDevices"]),
                ("network", c["gpus"], limits["networkDevices"]),
                ("rack", physics["maxRackKW"], c["rackLimitKW"]),
                ("grid", physics["peakKVA"], limits["gridKVA"]),
                ("overhead-cooling", physics["peakITKW"]*(c["pue"]-1), limits["coolingKWEquivalent"]),
                ("water", physics["siteWaterM3"], limits["waterM3Year"]),
                ("capital", capital_total, limits["capitalUSD"])]
    check(saved["resources"], [dict(name=n, actual=a, limit=l) for n, a, l in resource])
    blockers = [n for n, a, l in resource if a > l+1e-8]
    bounds = []
    for code, limit in spec.get("sector", {}).items():
        required = impact["sectorOutput"][codes.index(code)]
        bounds.append(dict(code=code, required=required, limit=limit, shortfall=max(0, required-limit)))
        if required>limit+1e-8:
            blockers.append(f"domestic:{code}")
    share = min([1, *(b["limit"]/b["required"] for b in bounds if b["required"]>0)])
    check(saved["delivery"], {"share": share, "bounds": bounds})
    check(saved["blockers"], blockers)
    return not blockers


def verify_replacement(cfg, base, racks, result):
    start = cfg["replacement"]["decisionOperatingYear"]
    expected = []
    for decline in cfg["replacement"]["annualPriceFactor"]:
        spec = dict(design="efficient", operations=dict(annualPriceFactor=decline, replacementYear=start))
        model, _ = design(cfg, base, spec, racks)
        f, o, c = model["finance"], model["operations"], model["costs"]
        rows, _, _ = recalculate(model)
        decision_rows = [row for row in rows if row["operatingYear"] >= start]
        for retention in cfg["replacement"]["retainedWorkAndSpotShare"]:
            cap = {name: model["capacity"][name]*retention for name in ("workFraction", "billFraction")}
            kept = extend(model, {"capacity": cap})
            physical, power, water = watts_and_utilities(kept, 1, 0)
            kept_cost = fsum((power, water, physical["activeGPUHours"]*c["variablePerActiveHour"], c["annualFixed"]))
            keep_cash = [0.0]
            for row in decision_rows:
                year = row["operatingYear"]
                revenue = physical["spotGPUHours"]*o["spotPerHour"]*decline**(year-1)
                keep_cash.append(fsum((revenue, -kept_cost, row["workingCapital"], row["terminal"])))
            keep = npv(keep_cash, f["projectRate"])
            renew = npv([0, *(r["projectCash"] for r in decision_rows)], f["projectRate"])
            expected.append(dict(annualPriceFactor=decline, retention=retention, streams=dict(renew=renew, keep=keep),
                                 advantage=renew-keep, decision="renew" if renew>keep else "keep"))
    check(result, expected, "replacement")


def verify_history(cfg, rail, saved):
    check(saved["matchedTreatmentOutcomeRows"], 0)
    check(saved["identification"], "unavailable")
    data = {row["period"]["endYear"]: row["cells"] for row in rail["national"] if row["period"]["complete"]}
    for year, row in zip(cfg["chronosPeriods"], saved["national"], strict=True):
        stock, electrified, ton, tonne_km = (data[year][key]["value"] for key in ("route", "electric", "tonnes", "ntkm"))
        check(row, dict(routeKm=stock, electrifiedKm=electrified, tonnesMillion=ton, tonneKmBillion=tonne_km,
                        electrification=electrified/stock, meanHaulKm=1000*tonne_km/ton))
    for row in saved["exactAggregateCounterexample"]:
        t, c = row["treated"], row["control"]
        check(row["aggregate"], [t[i]+c[i] for i in range(2)])
        check(row["differenceInDifferences"], (t[1]-t[0])-(c[1]-c[0]))
    assert {r["differenceInDifferences"] for r in saved["exactAggregateCounterexample"]} == {-20, 20}


def main():
    path = "research/infrastructure-capacity/protocol.json"
    cfg = read(path)
    archive = f"research/evidence/{cfg['id']}"
    summary = read(f"{archive}/summary.json")
    manifest = read(f"{archive}/manifest.json")
    check(manifest["protocol"], digest(path))
    check(manifest["outputs"]["summary.json"], digest(f"{archive}/summary.json"))
    check(manifest["inputs"], {key: digest(value) for key, value in cfg["inputs"].items()})
    parents = {key: read(value) for key, value in cfg["inputs"].items()}
    base, panels, mapping = parents["energia"]["base"], parents["artha"]["panels"], parents["nexus"]
    panel = panels["2024"]
    codes = [r["code"] for r in panel["industries"]]
    check(summary["industryCodes"], codes)
    checked = 0
    for spec, case in zip(cfg["cases"], summary["cases"], strict=True):
        check(case["id"], spec["id"])
        feasible = [0]
        for racks, row in enumerate(case["candidates"], 1):
            model, limits = design(cfg, base, spec, racks)
            check(row["racks"], racks)
            check(row["gpus"], model["capacity"]["gpus"])
            if verify_candidate(cfg, model, limits, codes, panel, mapping, spec, row):
                feasible.append(racks)
            checked += 1
        check(len(case["candidates"]), limits["spaceRacks"])
        check(case["selectedRacks"], max(feasible))
    case = next(c for c in summary["cases"] if c["id"] == "efficient-high")
    reference = case["candidates"][case["selectedRacks"]-1]
    demand = reference["bill"]["demand"]
    analysis = summary["sensitivity"]
    check(analysis["earlier"], economy(panels["2023"], demand))
    check(analysis["original"], economy(panel, demand))
    i, j = (codes.index(cfg["procurementSensitivity"][k]) for k in ("supplier", "customer"))
    edge = panel["transactions"][i][j]
    value = edge/panel["output"][j]
    new = deepcopy(panel)
    shifted = edge*cfg["procurementSensitivity"]["replacedShare"]
    new["transactions"][i][j] -= shifted
    new["imports"][j] += shifted
    check(analysis["substituted"], economy(new, demand))
    delta = [0.0]*len(codes)
    delta[i] = -value*economy(panel, demand)["sectorOutput"][j]
    check(analysis["tangent"], rounds(panel, delta)["output"])
    check(summary["fixture"], fixture())
    verify_replacement(cfg, base, case["selectedRacks"], summary["replacement"])
    verify_history(cfg, parents["chronos"], summary["history"])
    print(f"Verified {checked} rack candidates, each cash, energy and production balance, four replacement comparisons and the historical gate.")


if __name__ == "__main__":
    if "--fixtures" in sys.argv:
        print(json.dumps(fixture()))
    else:
        main()
