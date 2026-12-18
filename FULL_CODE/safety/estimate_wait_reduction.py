from pathlib import Path
import json

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
ARRIVAL = ROOT / "data" / "arrival_log.csv"
PREDICTIONS = ROOT / "baseline_train_predictions.csv"
OUT = ROOT / "FULL_CODE" / "evaluation" / "wait_reduction_report.json"


def priority_rank(level):
    if level == "ABSTAIN":
        return 2.5
    try:
        return float(level)
    except (TypeError, ValueError):
        return 6.0


def simulate_day(day, groups, priority):
    arrivals = groups.get_group(day).sort_values(["arrival_ts", "token_no"]).copy()
    if not priority:
        starts = []
        queues = []
        for row in arrivals.itertuples():
            available = pd.Timestamp(row.fcfs_consult_start_ts)
            current_start = available
            starts.append(current_start)
        waiting = []
        for row in arrivals.itertuples():
            waiting.append(max(0.0, (pd.Timestamp(row.fcfs_consult_start_ts) - pd.Timestamp(row.arrival_ts)).total_seconds() / 60))
        return waiting

    pending = []
    doctors_available = [pd.Timestamp(arrivals.iloc[0]["arrival_ts"]), pd.Timestamp(arrivals.iloc[0]["arrival_ts"])]
    waiting = {}
    arrival_cursor = 0
    for row in arrivals.itertuples():
        arrival = pd.Timestamp(row.arrival_ts)
        while pending:
            next_available = min(doctors_available)
            if next_available <= arrival:
                doctor = doctors_available.index(min(doctors_available))
                pending.sort(key=lambda item: (priority_rank(item.prediction), item.arrival))
                patient = pending.pop(0)
                start = max(pd.Timestamp(patient.arrival), next_available)
                waiting[patient.visit_id] = max(0.0, (start - pd.Timestamp(patient.arrival)).total_seconds() / 60)
                doctors_available[doctor] = start + pd.Timedelta(minutes=float(patient.consult_minutes))
            else:
                break
        pending.append(type("Pending", (), {
            "visit_id": row.visit_id,
            "arrival": arrival,
            "prediction": str(row.triage_level),
            "consult_minutes": row.consult_minutes,
        })())

    while pending:
        next_available = min(doctors_available)
        doctor = doctors_available.index(next_available)
        pending.sort(key=lambda item: (priority_rank(item.prediction), item.arrival))
        patient = pending.pop(0)
        start = max(pd.Timestamp(patient.arrival), next_available)
        waiting[patient.visit_id] = max(0.0, (start - pd.Timestamp(patient.arrival)).total_seconds() / 60)
        doctors_available[doctor] = start + pd.Timedelta(minutes=float(patient.consult_minutes))

    return [waiting[row.visit_id] for row in arrivals.itertuples()]


def main():
    arrivals = pd.read_csv(ARRIVAL)
    predictions = pd.read_csv(PREDICTIONS, dtype={"visit_id": str, "triage_level": str})
    merged = arrivals.merge(predictions, on="visit_id", how="inner")
    merged["arrival_ts"] = pd.to_datetime(merged["arrival_ts"])
    merged["fcfs_consult_start_ts"] = pd.to_datetime(merged["fcfs_consult_start_ts"])

    fcfs_waits = []
    priority_waits = []
    groups = merged.groupby("opd_date")
    for day, group in groups:
        group = group.sort_values(["arrival_ts", "token_no"])
        fcfs_waits.extend(
            max(0.0, (pd.Timestamp(row.fcfs_consult_start_ts) - row.arrival_ts).total_seconds() / 60)
            for row in group.itertuples()
        )
        priority_waits.extend(simulate_day(day, groups, True))

    fcfs_mean = sum(fcfs_waits) / len(fcfs_waits)
    priority_mean = sum(priority_waits) / len(priority_waits)
    report = {
        "patients_scored": len(fcfs_waits),
        "current_fcfs_mean_wait_minutes": round(fcfs_mean, 3),
        "priority_scheduling_mean_wait_minutes": round(priority_mean, 3),
        "estimated_mean_wait_reduction_minutes": round(fcfs_mean - priority_mean, 3),
        "estimated_mean_wait_reduction_percent": round((1 - priority_mean / fcfs_mean) * 100, 2) if fcfs_mean else 0,
        "method": "Two-doctor priority simulation using labelled training visits and the baseline triage predictions.",
        "limitations": [
            "Scheduling estimate is synthetic.",
            "It uses baseline predictions rather than hidden test labels.",
            "It does not prove real-hospital wait-time improvement.",
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
