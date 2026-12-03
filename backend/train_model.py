"""
Wildlife YOLO Model Training Script
====================================
Trains a YOLOv8 model on a custom wildlife dataset from Roboflow.
This replicates the training approach from the wildlife-yolo-detector notebook
but is adapted for the project's backend structure.

Usage:
    python train_model.py                    # Train with defaults
    python train_model.py --epochs 50        # Custom epochs
    python train_model.py --model yolov8s.pt # Use small model instead of large
    python train_model.py --resume           # Resume interrupted training

Prerequisites:
    pip install ultralytics roboflow supervision

The trained model (best.pt) will be automatically copied to ./models/best.pt
for use by the detection system.
"""

import os
import sys
import shutil
import argparse
from pathlib import Path

# Add parent dir so we can import config
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def download_dataset(api_key: str, workspace: str, project: str, version: int):
    """Download wildlife dataset from Roboflow."""
    from roboflow import Roboflow

    print(f"[TRAIN] Downloading dataset from Roboflow...")
    print(f"  Workspace: {workspace}")
    print(f"  Project: {project}")
    print(f"  Version: {version}")

    rf = Roboflow(api_key=api_key)
    project_ref = rf.workspace(workspace).project(project)
    dataset = project_ref.version(version).download("yolov8")

    print(f"[TRAIN] Dataset downloaded to: {dataset.location}")
    return dataset.location


def train_model(
    dataset_path: str,
    base_model: str = "yolov8l.pt",
    epochs: int = 100,
    img_size: int = 640,
    batch_size: int = 16,
    project_name: str = "wildlife_detection",
    run_name: str = "train",
    resume: bool = False,
):
    """Train YOLOv8 model on the wildlife dataset."""
    from ultralytics import YOLO

    data_yaml = os.path.join(dataset_path, "data.yaml")
    if not os.path.exists(data_yaml):
        # Try common alternative paths
        for alt in ["data.yaml", f"{dataset_path}/data.yaml"]:
            if os.path.exists(alt):
                data_yaml = alt
                break
        else:
            raise FileNotFoundError(
                f"data.yaml not found in {dataset_path}. "
                f"Contents: {os.listdir(dataset_path)}"
            )

    print(f"\n{'='*60}")
    print(f"  WILDLIFE YOLO MODEL TRAINING")
    print(f"{'='*60}")
    print(f"  Base model:  {base_model}")
    print(f"  Dataset:     {data_yaml}")
    print(f"  Epochs:      {epochs}")
    print(f"  Image size:  {img_size}")
    print(f"  Batch size:  {batch_size}")
    print(f"  Project:     {project_name}")
    print(f"  Resume:      {resume}")
    print(f"{'='*60}\n")

    # Load base model
    model = YOLO(base_model)

    # Train
    results = model.train(
        data=data_yaml,
        epochs=epochs,
        imgsz=img_size,
        batch=batch_size,
        project=project_name,
        name=run_name,
        patience=20,       # Early stopping patience
        save=True,
        save_period=10,    # Save checkpoint every 10 epochs
        plots=True,
        resume=resume,
        # Augmentation settings for wildlife
        hsv_h=0.015,
        hsv_s=0.7,
        hsv_v=0.4,
        degrees=10.0,
        translate=0.1,
        scale=0.5,
        fliplr=0.5,
        mosaic=1.0,
        mixup=0.1,
    )

    print(f"\n[TRAIN] Training complete!")
    print(f"  Results saved to: {results.save_dir}")

    return results


def export_model(results_dir: str, output_path: str = "./models/best.pt"):
    """Copy the best trained model to the models directory."""
    best_pt = os.path.join(results_dir, "weights", "best.pt")

    if not os.path.exists(best_pt):
        print(f"[ERROR] best.pt not found at {best_pt}")
        return False

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    shutil.copy2(best_pt, output_path)

    file_size_mb = os.path.getsize(output_path) / (1024 * 1024)
    print(f"\n[TRAIN] Model exported successfully!")
    print(f"  Source: {best_pt}")
    print(f"  Output: {output_path}")
    print(f"  Size:   {file_size_mb:.1f} MB")
    print(f"\n  The detection system will automatically use this model on next restart.")

    return True


def validate_model(model_path: str, data_yaml: str = None):
    """Run validation on the trained model."""
    from ultralytics import YOLO

    print(f"\n[TRAIN] Validating model: {model_path}")
    model = YOLO(model_path)

    if data_yaml and os.path.exists(data_yaml):
        metrics = model.val(data=data_yaml)
        print(f"  mAP50:    {metrics.box.map50:.4f}")
        print(f"  mAP50-95: {metrics.box.map:.4f}")
        print(f"  Precision: {metrics.box.mp:.4f}")
        print(f"  Recall:    {metrics.box.mr:.4f}")
    else:
        # Just verify model loads and can infer
        print(f"  Model classes: {model.names}")
        print(f"  Number of classes: {len(model.names)}")
        print(f"  Model loaded successfully!")


def train_from_local_dataset(dataset_path: str, **kwargs):
    """Train using a local dataset (already downloaded)."""
    if not os.path.exists(dataset_path):
        raise FileNotFoundError(f"Dataset path not found: {dataset_path}")

    return train_model(dataset_path=dataset_path, **kwargs)


def main():
    parser = argparse.ArgumentParser(description="Train Wildlife YOLO Detection Model")

    parser.add_argument("--epochs", type=int, default=100, help="Number of training epochs (default: 100)")
    parser.add_argument("--model", type=str, default="yolov8l.pt", help="Base YOLO model (default: yolov8l.pt)")
    parser.add_argument("--img-size", type=int, default=640, help="Training image size (default: 640)")
    parser.add_argument("--batch", type=int, default=16, help="Batch size (default: 16)")
    parser.add_argument("--resume", action="store_true", help="Resume interrupted training")
    parser.add_argument("--dataset", type=str, default=None, help="Path to local dataset (skip Roboflow download)")
    parser.add_argument("--output", type=str, default="./models/best.pt", help="Output model path")
    parser.add_argument("--validate-only", type=str, default=None, help="Only validate an existing model")

    # Roboflow settings
    parser.add_argument("--rf-key", type=str, default=None, help="Roboflow API key")
    parser.add_argument("--rf-workspace", type=str, default=None, help="Roboflow workspace")
    parser.add_argument("--rf-project", type=str, default=None, help="Roboflow project")
    parser.add_argument("--rf-version", type=int, default=1, help="Roboflow dataset version")

    args = parser.parse_args()

    # Validate-only mode
    if args.validate_only:
        validate_model(args.validate_only)
        return

    # Determine dataset source
    dataset_path = args.dataset

    if dataset_path is None:
        # Download from Roboflow
        # Try loading from .env / config
        try:
            from app.config import settings
            api_key = args.rf_key or settings.ROBOFLOW_API_KEY
            workspace = args.rf_workspace or settings.ROBOFLOW_WORKSPACE
            project = args.rf_project or settings.ROBOFLOW_PROJECT
            version = args.rf_version or settings.ROBOFLOW_VERSION
        except ImportError:
            api_key = args.rf_key or os.environ.get("ROBOFLOW_API_KEY", "")
            workspace = args.rf_workspace or os.environ.get("ROBOFLOW_WORKSPACE", "")
            project = args.rf_project or os.environ.get("ROBOFLOW_PROJECT", "")
            version = args.rf_version

        if not api_key:
            print("[ERROR] No Roboflow API key provided.")
            print("  Options:")
            print("    1. Set ROBOFLOW_API_KEY in backend/.env")
            print("    2. Pass --rf-key YOUR_KEY")
            print("    3. Use --dataset /path/to/local/dataset")
            sys.exit(1)

        if not workspace or not project:
            print("[ERROR] Roboflow workspace and project required.")
            print("  Set ROBOFLOW_WORKSPACE and ROBOFLOW_PROJECT in .env")
            print("  Or pass --rf-workspace and --rf-project")
            sys.exit(1)

        dataset_path = download_dataset(api_key, workspace, project, version)

    # Train
    results = train_model(
        dataset_path=dataset_path,
        base_model=args.model,
        epochs=args.epochs,
        img_size=args.img_size,
        batch_size=args.batch,
        resume=args.resume,
    )

    # Export best model
    export_model(str(results.save_dir), args.output)

    # Validate
    validate_model(args.output, os.path.join(dataset_path, "data.yaml") if dataset_path else None)

    print(f"\n{'='*60}")
    print(f"  TRAINING COMPLETE")
    print(f"  Model saved to: {args.output}")
    print(f"  Restart the backend to use the new model.")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
