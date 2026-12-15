"""Train and evaluate the Scikit-learn admission forecasting model on synthetic data."""

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from intelligence.data_generation.generator import generate_synthetic_hospital_data
from intelligence.forecasting.admission_forecaster import train_and_evaluate_forecaster


def main() -> None:
    dataset = generate_synthetic_hospital_data(seed=42)
    model_dir = ROOT_DIR / "intelligence" / "trained_models"
    report = train_and_evaluate_forecaster(dataset.admissions, model_dir=model_dir, random_seed=42)
    print("Trained model:", report["model_name"], report["model_version"])
    print("Baseline MAE:", report["baseline_metrics"]["mae"])
    print("Selected Model MAE:", report["selected_model_metrics"]["mae"])
    print("Beats Baseline:", report["beats_baseline"])
    print("Report saved to:", model_dir / "evaluation_report.json")


if __name__ == "__main__":
    main()
