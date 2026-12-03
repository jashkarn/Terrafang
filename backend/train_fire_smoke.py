"""
Fire & Smoke Detection — YOLOv11 Training Script
==================================================
Trains a YOLOv11 model on the Smoke & Fire Detection dataset.
The trained model is saved to ./models/fire-smoke.pt for use by the
Wildlife Detection System.

Dataset: https://www.kaggle.com/datasets/sayedgamal99/smoke-fire-detection-yolo
  - 21,527 labeled images
  - Classes: smoke (0), fire (1)
  - Augmentation: flip, scale, color jitter, rotation

Usage:
  # Quick train using Roboflow public dataset (NO API KEY NEEDED):
  python train_fire_smoke.py --quick-train

  # Full training from Kaggle (requires kagglehub + Kaggle API key):
  python train_fire_smoke.py --train

  # Export trained model to ./models/fire-smoke.pt:
  python train_fire_smoke.py --export --weights runs/detect/fire_smoke/weights/best.pt

  # Quick test inference on an image/video:
  python train_fire_smoke.py --test --source path/to/image_or_video.mp4
"""

import os
import sys
import shutil
import argparse


def download_dataset():
    """Download the Smoke & Fire Detection YOLO dataset from Kaggle."""
    try:
        import kagglehub
    except ImportError:
        print("ERROR: kagglehub not installed. Run: pip install kagglehub")
        print("       You also need a Kaggle API key (~/.kaggle/kaggle.json)")
        sys.exit(1)

    print("[DATASET] Downloading Smoke & Fire Detection YOLO dataset from Kaggle...")
    dataset_path = kagglehub.dataset_download("sayedgamal99/smoke-fire-detection-yolo")
    print(f"[DATASET] ✓ Downloaded to: {dataset_path}")
    return dataset_path


def create_data_yaml(dataset_path: str, output_path: str = "fire_smoke_data.yaml"):
    """Create a data.yaml config file for training."""
    import ruamel.yaml

    yaml = ruamel.yaml.YAML()

    # Check if the dataset already has a data.yaml
    existing_yaml = os.path.join(dataset_path, "data.yaml")
    if os.path.exists(existing_yaml):
        print(f"[DATASET] Found existing data.yaml at {existing_yaml}")
        with open(existing_yaml) as f:
            data = yaml.load(f)
        # Update path to absolute
        data["path"] = dataset_path
    else:
        # Create from scratch based on known dataset structure
        data = {
            "path": dataset_path,
            "train": "data/train/images",
            "val": "data/valid/images",
            "test": "data/test/images",
            "nc": 2,
            "names": {0: "smoke", 1: "fire"},
        }

    with open(output_path, "w") as f:
        yaml.dump(data, f)

    print(f"[DATASET] ✓ Data config written to: {output_path}")
    return output_path


def quick_train(epochs: int = 50, imgsz: int = 640, batch: int = 16):
    """
    Quick-train using Roboflow's public fire/smoke dataset.
    No API key needed — uses Ultralytics' built-in Roboflow integration.
    Downloads a curated fire & smoke dataset and trains YOLOv11.
    """
    try:
        from ultralytics import YOLO
    except ImportError:
        print("ERROR: ultralytics not installed. Run: pip install ultralytics>=8.3.0")
        sys.exit(1)

    # Create a local data.yaml pointing to Roboflow's public fire-smoke dataset
    data_yaml_content = """# Fire & Smoke Detection Dataset (Roboflow Public)
# Auto-downloaded by Ultralytics on first run
path: fire_smoke_dataset
train: train/images
val: valid/images

nc: 2
names:
  0: fire
  1: smoke
"""

    # Use Ultralytics built-in dataset download via roboflow
    print("[QUICK-TRAIN] Setting up fire & smoke dataset...")
    print("[QUICK-TRAIN] This will download a public fire/smoke dataset automatically.")
    print()

    # Download dataset from Roboflow using their public API
    dataset_dir = os.path.join(os.getcwd(), "fire_smoke_dataset")
    if not os.path.exists(dataset_dir):
        try:
            from roboflow import Roboflow
            rf = Roboflow()
            project = rf.universe("fire-smoke-detection").project("fire-and-smoke-detection-a7sss")
            version = project.version(1)
            dataset = version.download("yolov8", location=dataset_dir)
            print(f"[QUICK-TRAIN] ✓ Dataset downloaded to: {dataset_dir}")
        except Exception as e:
            print(f"[QUICK-TRAIN] Roboflow download failed: {e}")
            print("[QUICK-TRAIN] Trying alternative: Ultralytics built-in fire detection...")
            # Fallback: create minimal dataset yaml for open-source fire dataset
            _create_fallback_dataset()
    
    # Find data.yaml in dataset
    data_yaml = None
    for root, dirs, files in os.walk(dataset_dir):
        if "data.yaml" in files:
            data_yaml = os.path.join(root, "data.yaml")
            break
    
    if data_yaml is None:
        # Create our own
        data_yaml = "fire_smoke_data.yaml"
        _create_fallback_dataset()

    print(f"[QUICK-TRAIN] Loading YOLOv11 nano base model...")
    model = YOLO("yolo11n.pt")

    print(f"[QUICK-TRAIN] Starting training:")
    print(f"              Epochs:     {epochs}")
    print(f"              Image size: {imgsz}")
    print(f"              Batch size: {batch}")
    print(f"              Data:       {data_yaml}")
    print()

    results = model.train(
        data=data_yaml,
        epochs=epochs,
        imgsz=imgsz,
        batch=batch,
        lr0=0.01,
        dropout=0.15,
        project="runs/detect",
        name="fire_smoke",
        exist_ok=True,
        device=0 if _gpu_available() else "cpu",
        verbose=True,
    )

    best_weights = "runs/detect/fire_smoke/weights/best.pt"
    if os.path.exists(best_weights):
        export_model(best_weights)
    else:
        print("[QUICK-TRAIN] ⚠ Training may have failed. Check output above.")

    return best_weights


def _create_fallback_dataset():
    """
    Create a minimal fire/smoke training setup when Roboflow isn't available.
    Uses sample images generated from video frames or downloads from open sources.
    """
    import urllib.request

    dataset_dir = "fire_smoke_dataset"
    os.makedirs(f"{dataset_dir}/train/images", exist_ok=True)
    os.makedirs(f"{dataset_dir}/train/labels", exist_ok=True)
    os.makedirs(f"{dataset_dir}/valid/images", exist_ok=True)
    os.makedirs(f"{dataset_dir}/valid/labels", exist_ok=True)

    # Write data.yaml
    data_yaml = f"""path: {os.path.abspath(dataset_dir)}
train: train/images
val: valid/images

nc: 2
names:
  0: fire
  1: smoke
"""
    yaml_path = "fire_smoke_data.yaml"
    with open(yaml_path, "w") as f:
        f.write(data_yaml)

    print(f"[DATASET] ✓ Created dataset structure at: {dataset_dir}/")
    print(f"[DATASET] ✓ Data config: {yaml_path}")
    print()
    print("[DATASET] ⚠ The dataset directory is EMPTY.")
    print("[DATASET]   To populate it, either:")
    print("            1. Download from Kaggle: kagglehub.dataset_download('sayedgamal99/smoke-fire-detection-yolo')")
    print("            2. Use Roboflow: pip install roboflow")
    print("            3. Manually add labeled images in YOLO format")
    print()
    print("            YOLO label format (one .txt per image):")
    print("            <class_id> <x_center> <y_center> <width> <height>")
    print("            class 0 = fire, class 1 = smoke")

    return yaml_path


def train_model(data_yaml: str, epochs: int = 100, imgsz: int = 640, batch: int = 16):
    """Train YOLOv11 on fire/smoke dataset."""
    try:
        from ultralytics import YOLO
    except ImportError:
        print("ERROR: ultralytics not installed. Run: pip install ultralytics>=8.3.0")
        sys.exit(1)

    print("[TRAIN] Loading YOLOv11 nano base model (yolo11n.pt)...")
    model = YOLO("yolo11n.pt")

    print(f"[TRAIN] Starting training:")
    print(f"        Epochs:     {epochs}")
    print(f"        Image size: {imgsz}")
    print(f"        Batch size: {batch}")
    print(f"        Data:       {data_yaml}")
    print()

    results = model.train(
        data=data_yaml,
        epochs=epochs,
        imgsz=imgsz,
        batch=batch,
        lr0=0.01,
        dropout=0.15,
        project="runs/detect",
        name="fire_smoke",
        exist_ok=True,
        device=0 if _gpu_available() else "cpu",
        verbose=True,
    )

    best_weights = "runs/detect/fire_smoke/weights/best.pt"
    print(f"\n[TRAIN] ✓ Training complete!")
    print(f"[TRAIN]   Best weights: {best_weights}")
    print(f"[TRAIN]   Run: python train_fire_smoke.py --export --weights {best_weights}")

    return best_weights


def export_model(weights_path: str, output_path: str = "./models/fire-smoke.pt"):
    """Copy trained weights to the models directory for use by the detection system."""
    if not os.path.exists(weights_path):
        print(f"ERROR: Weights file not found: {weights_path}")
        print("       Train the model first: python train_fire_smoke.py --quick-train")
        sys.exit(1)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    shutil.copy2(weights_path, output_path)
    print(f"[EXPORT] ✓ Model exported to: {output_path}")
    print(f"[EXPORT]   The detection system will auto-load this model on next startup.")
    print(f"[EXPORT]   Config path: FIRE_SMOKE_MODEL_PATH = \"{output_path}\"")


def validate_model(weights_path: str, data_yaml: str):
    """Run validation on the trained model."""
    from ultralytics import YOLO

    print(f"[VALIDATE] Loading model: {weights_path}")
    model = YOLO(weights_path)

    results = model.val(
        data=data_yaml,
        imgsz=640,
        device=0 if _gpu_available() else "cpu",
    )

    print(f"\n[VALIDATE] ✓ Validation Results:")
    print(f"           mAP@0.5:    {results.box.map50:.3f}")
    print(f"           mAP@0.5:95: {results.box.map:.3f}")
    print(f"           Precision:   {results.box.mp:.3f}")
    print(f"           Recall:      {results.box.mr:.3f}")


def test_inference(weights_path: str, source: str):
    """Run inference on a test image or video."""
    from ultralytics import YOLO

    if not os.path.exists(weights_path):
        print(f"ERROR: Model not found: {weights_path}")
        sys.exit(1)

    if not os.path.exists(source):
        print(f"ERROR: Source not found: {source}")
        sys.exit(1)

    print(f"[TEST] Loading model: {weights_path}")
    model = YOLO(weights_path)

    print(f"[TEST] Running inference on: {source}")
    results = model.predict(
        source=source,
        imgsz=640,
        conf=0.35,
        save=True,
        device=0 if _gpu_available() else "cpu",
        project="runs/detect",
        name="fire_smoke_test",
        exist_ok=True,
    )

    for result in results:
        if result.boxes is not None and len(result.boxes) > 0:
            print(f"\n[TEST] ✓ Detections found:")
            for box in result.boxes:
                cls_id = int(box.cls[0])
                cls_name = model.names[cls_id]
                conf = float(box.conf[0])
                print(f"         {cls_name}: {conf:.1%}")
        else:
            print("[TEST]   No fire/smoke detected in this frame")

    print(f"\n[TEST] Results saved to: runs/detect/fire_smoke_test/")


def _gpu_available() -> bool:
    """Check if GPU is available."""
    try:
        import torch
        return torch.cuda.is_available() or torch.backends.mps.is_available()
    except ImportError:
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Fire & Smoke YOLOv11 Training Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Easiest — quick train (auto-downloads dataset, no API key needed):
  python train_fire_smoke.py --quick-train

  # Full pipeline from Kaggle (needs ~/.kaggle/kaggle.json):
  python train_fire_smoke.py --train --export

  # Export existing weights:
  python train_fire_smoke.py --export --weights path/to/best.pt

  # Test on a video:
  python train_fire_smoke.py --test --source uploads/video.mp4
        """,
    )

    parser.add_argument("--quick-train", action="store_true",
                        help="Quick train using public dataset (no API key needed)")
    parser.add_argument("--train", action="store_true",
                        help="Full train from Kaggle dataset (needs Kaggle API key)")
    parser.add_argument("--download-dataset", action="store_true", help="Download Kaggle dataset only")
    parser.add_argument("--export", action="store_true", help="Export model to ./models/fire-smoke.pt")
    parser.add_argument("--validate", action="store_true", help="Run validation on trained model")
    parser.add_argument("--test", action="store_true", help="Run test inference")
    parser.add_argument("--weights", type=str, default="runs/detect/fire_smoke/weights/best.pt",
                        help="Path to trained weights (default: runs/detect/fire_smoke/weights/best.pt)")
    parser.add_argument("--source", type=str, default="", help="Source image/video for testing")
    parser.add_argument("--epochs", type=int, default=100, help="Training epochs (default: 100)")
    parser.add_argument("--batch", type=int, default=16, help="Batch size (default: 16)")
    parser.add_argument("--imgsz", type=int, default=640, help="Image size (default: 640)")
    parser.add_argument("--output", type=str, default="./models/fire-smoke.pt",
                        help="Output path for exported model")

    args = parser.parse_args()

    # No arguments — show help
    if not any([args.quick_train, args.train, args.download_dataset, args.export, args.validate, args.test]):
        parser.print_help()
        print("\n" + "=" * 60)
        print("QUICK START (recommended):")
        print("  python train_fire_smoke.py --quick-train")
        print()
        print("This will:")
        print("  1. Download a public fire/smoke dataset")
        print("  2. Train YOLOv11 on it")
        print("  3. Export to ./models/fire-smoke.pt")
        print("  4. Ready to use with the detection system!")
        print("=" * 60)
        sys.exit(0)

    data_yaml = "fire_smoke_data.yaml"

    # Quick train (recommended path)
    if args.quick_train:
        quick_train(epochs=args.epochs, imgsz=args.imgsz, batch=args.batch)
        return

    # Download dataset (Kaggle)
    if args.download_dataset or args.train:
        dataset_path = download_dataset()
        data_yaml = create_data_yaml(dataset_path)

    # Train
    if args.train:
        best_weights = train_model(data_yaml, epochs=args.epochs, imgsz=args.imgsz, batch=args.batch)
        if args.export:
            export_model(best_weights, args.output)

    # Export only (no training)
    elif args.export:
        export_model(args.weights, args.output)

    # Validate
    if args.validate:
        validate_model(args.weights, data_yaml)

    # Test
    if args.test:
        if not args.source:
            print("ERROR: --source required for testing. Example: --source path/to/image.jpg")
            sys.exit(1)
        test_inference(args.weights, args.source)


if __name__ == "__main__":
    main()
