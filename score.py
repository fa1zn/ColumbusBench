"""Rebuild ColumbusBench scores from first-attempt decisions and employment data."""
import argparse
import csv
import math
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"


def read(name):
    with (DATA / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def index(rows, *fields):
    result = {}
    for row in rows:
        key = tuple(row[f] for f in fields)
        if len(key) == 1:
            key = key[0]
        require(key not in result, f"Duplicate entry {key}")
        result[key] = row
    return result


def check(value, expected, label, tolerance=0.000501):
    require(math.isclose(value, float(expected), abs_tol=tolerance),
            f"{label} calculated {value}, recorded {expected}")


def weights(tasks):
    jobs = index(read("occupations"), "SOC")
    workflows = index(read("workflows"), "ID")
    total = sum(int(j["Jobs"]) for j in jobs.values() if j["Workflow_IDs"])
    require(total == 161880 and len(workflows) == 21, "Unexpected coverage")
    local = defaultdict(float)
    for soc, job in jobs.items():
        links = job["Workflow_IDs"].split()
        require(len(set(links)) == len(links) == int(job["Workflows"]), soc)
        if not links:
            continue
        for link in links:
            require(soc in workflows[link]["SOC"].split(), link)
            for suffix in "AB":
                local[link + suffix] += int(job["Jobs"]) / total / len(links) / 2
    groups = Counter(t["Function"] for t in tasks.values())
    require(set(local) == set(tasks) and len(groups) == 8, "Invalid crosswalk")
    balanced = {k: 1 / len(groups) / groups[t["Function"]] for k, t in tasks.items()}
    for key, table in (("weight", local), ("balanced", balanced)):
        check(sum(table.values()), 1, key, 1e-10)
        for k, value in table.items():
            check(value, tasks[k][key], k, 1e-10)
    return local, balanced


def calculate():
    tasks = index(read("tasks"), "Case")
    models = index(read("models"), "Model")
    first = index(read("attempts"), "Model", "Case")
    limits = index(read("versions"), "Case")
    retry = index(read("retries"), "Model", "Case")
    original = index(read("scores"), "Name")
    followup = index(read("comparison"), "Model")
    require(len(models) == 18 and len(tasks) == 42, "Panel size changed")
    require(set(models) == set(original) == set(followup), "Model mismatch")
    require(set(first) == {(m, k) for m in models for k in tasks}, "Incomplete panel")
    stopped = {p for p, r in first.items() if r["Outcome"] == "output_limit"}
    require(set(retry) == stopped and len(stopped) == 189, "Retry eligibility mismatch")
    local, balanced = weights(tasks)
    for pair, row in first.items():
        require(row["Limit"] == limits[pair[1]]["Final_max_tokens"], pair)
        if pair in retry:
            r = retry[pair]
            require(r["Original_limit"] == row["Limit"] and
                    int(r["Retry_limit"]) == 2 * int(row["Limit"]), pair)
    for k, task in tasks.items():
        require(sum(first[m, k]["Outcome"] == "pass" for m in models)
                == int(task["Passes"]), k)
    output = []
    for m in models:
        base = {k: first[m, k]["Outcome"] for k in tasks}
        extra = {k: r["State"] for (model, k), r in retry.items() if model == m}
        revised = {**base, **extra}
        require(set(base.values()) | set(extra.values()) <= {"pass", "fail", "output_limit"}, m)
        old, new = original[m], followup[m]
        for outcome, field in (("pass", "Passed"), ("fail", "Failed"), ("output_limit", "Output_limit")):
            require(list(base.values()).count(outcome) == int(old[field]), m)
        added = Counter(extra.values())
        for field, value in [("Retried", len(extra)), ("New_passes", added["pass"]),
                             ("Failed_checks", added["fail"]), ("Still_limited", added["output_limit"])]:
            require(int(new[field]) == value, m)
        for stage, decisions, key in [("Original", base, "First_passes"), ("Retry", revised, "Total_passes")]:
            passed = [k for k in tasks if decisions[k] == "pass"]
            points = 100 * sum(local[k] for k in passed)
            equal = 100 * sum(balanced[k] for k in passed)
            require(len(passed) == int(new[key]), m)
            check(points, new[stage + "_local"], m)
            check(equal, new[stage + "_balanced"], m)
            if stage == "Original":
                check(points, old["Columbus_pct"], m)
                check(equal, old["Balanced_pct"], m)
                check(100 * len(passed) / len(tasks), old["Pass_rate"], m)
            output.append((stage, m, len(passed), round(points, 3)))
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retry", action="store_true", help="Show the separate retry comparison")
    stage = "Retry" if parser.parse_args().retry else "Original"
    rows = [r for r in calculate() if r[0] == stage]
    print(f"{stage} | {sum(r[2] for r in rows)} passes across 756 model-task pairs")
    print(f"{'Model':36} {'Passed':>7} {'Score':>8}")
    for _, model, passed, points in sorted(rows, key=lambda r: (-r[3], r[1])):
        print(f"{model:36} {passed:4}/42 {points:8.1f}")
