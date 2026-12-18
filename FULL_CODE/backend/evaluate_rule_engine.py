import argparse
import json
import sys
import tempfile
from pathlib import Path

import pandas as pd

from triage_engine import assess_payload


BACKEND_DIR = Path(__file__).resolve().parent
FULL_CODE_DIR = BACKEND_DIR.parent
PROJECT_ROOT = FULL_CODE_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"
EVALUATION_DIR = FULL_CODE_DIR / "evaluation"
sys.path.insert(0, str(PROJECT_ROOT))
import evaluate as official_evaluator


def build_predictions(holdout: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for record in holdout.to_dict(orient="records"):
        result = assess_payload(record)
        level = result["triage_level"]
        rows.append({
            "visit_id": record["visit_id"],
            "triage_level": level,
            "department": result["department"] or "",
            "red_flags": ";".join(result["red_flags"]),
            "confidence": "",
        })
    return pd.DataFrame(
        rows,
        columns=["visit_id", "triage_level", "department", "red_flags", "confidence"],
    )


def evaluate_holdout(fraction: float) -> dict:
    intake = pd.read_csv(DATA_DIR / "intake_train.csv")
    labels = pd.read_csv(DATA_DIR / "train_labels.csv")
    joined = intake.merge(labels, on="visit_id", how="inner", validate="one_to_one")
    joined = joined.sort_values(["arrival_ts", "visit_id"], kind="stable").reset_index(drop=True)
    if len(joined) != len(intake) or len(joined) != len(labels):
        raise ValueError("Intake and label visit IDs do not form a complete one-to-one match.")

    holdout_count = max(1, int(round(len(joined) * fraction)))
    development_count = len(joined) - holdout_count
    holdout = joined.iloc[development_count:].copy()
    predictions = build_predictions(holdout)
    truth = holdout[[
        "visit_id", "triage_level", "department", "true_emergency", "red_flags", "assessable",
    ]].copy()

    with tempfile.TemporaryDirectory(prefix="smartcare-rule-eval-") as temp_dir:
        temp_path = Path(temp_dir)
        prediction_path = temp_path / "predictions.csv"
        truth_path = temp_path / "truth.csv"
        predictions.to_csv(prediction_path, index=False)
        truth.to_csv(truth_path, index=False)
        parsed_predictions = official_evaluator.load_submission(str(prediction_path))
        parsed_truth = official_evaluator.load_truth(str(truth_path))
        metrics = official_evaluator.score(parsed_predictions, parsed_truth)

    result = {
        "evaluation_protocol": "Chronological holdout: final portion of labelled training visits by arrival_ts.",
        "engine": "Live deterministic rules and keyword matching from backend/triage_engine.py.",
        "training_or_fitting_performed": False,
        "fraction": fraction,
        "development_visits": development_count,
        "holdout_visits": holdout_count,
        "holdout_start": str(holdout["arrival_ts"].iloc[0]),
        "holdout_end": str(holdout["arrival_ts"].iloc[-1]),
        "hidden_test_evaluated": False,
        "metrics": metrics,
        "limitations": [
            "This is a time-based validation on labelled training data, not the hidden test set.",
            "The engine is deterministic and was not trained or calibrated on this split.",
            "The dataset uses synthetic labels and does not establish clinical safety.",
        ],
    }
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate the live rule engine on a chronological labelled holdout."
    )
    parser.add_argument("--holdout-fraction", type=float, default=0.2)
    parser.add_argument(
        "--out",
        type=Path,
        default=EVALUATION_DIR / "live_engine_holdout_score.json",
    )
    args = parser.parse_args()
    if not 0 < args.holdout_fraction < 1:
        parser.error("--holdout-fraction must be greater than 0 and less than 1")

    result = evaluate_holdout(args.holdout_fraction)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    official_evaluator.report(result["metrics"])
    print(f"\nWrote live-engine holdout report to {args.out}")


if __name__ == "__main__":
    main()
