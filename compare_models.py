from pathlib import Path
import pandas as pd
from ultralytics import YOLO


ROOT = Path(__file__).resolve().parent
MODELS_DIR = ROOT / "all_models"
DATA = ROOT / "package" / "data.yaml"

model_paths = sorted(MODELS_DIR.glob("*.pt"))

if not model_paths:
    raise FileNotFoundError(
        f"No .pt models found in {MODELS_DIR}"
    )

print("Models found:")

for path in model_paths:
    print(" -", path.name)

results = []

for model_path in model_paths:
    print(f"\nEvaluating {model_path.name}...")

    try:
        model = YOLO(str(model_path))

        metrics = model.val(
            data=str(DATA),
            split="test",
            imgsz=640,
            batch=2,
            device="mps",
            workers=0,
            verbose=False,
        )

        results.append({
            "model": model_path.name,
            "precision": round(float(metrics.box.mp), 4),
            "recall": round(float(metrics.box.mr), 4),
            "mAP50": round(float(metrics.box.map50), 4),
        })

    except Exception as error:
        print(
            f"Could not evaluate {model_path.name}: {error}"
        )

comparison = pd.DataFrame(results)

if not comparison.empty:
    comparison = comparison.sort_values(
        "mAP50",
        ascending=False,
    )

    print("\nModel comparison:")
    print(comparison.to_string(index=False))

    comparison.to_csv(
        ROOT / "model_comparison.csv",
        index=False,
    )

    print("\nSaved results to model_comparison.csv")