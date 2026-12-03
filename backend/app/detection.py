"""
Wildlife Detection Engine — Microsoft MegaDetector V5 + YOLOv8x + YOLOv11 Fire/Smoke
======================================================================================
Uses Microsoft's MegaDetector (pip install megadetector) as PRIMARY detector:
  - Trained on MILLIONS of camera-trap images
  - Used by 80+ conservation organizations worldwide
  - Detects: Animals, Persons (poachers), Vehicles

Falls back to YOLOv8x for species classification when MegaDetector
detects an "animal" (MegaDetector doesn't classify species, only categories).

Fire & Smoke detection runs in parallel using a dedicated YOLOv11 model
trained on 21,527 images (Kaggle Smoke & Fire Detection dataset).

Architecture:
  1. MegaDetector detects presence of animal/person/vehicle (highest accuracy)
  2. YOLOv8x classifies the species from the cropped detection region
  3. YOLOv11 Fire/Smoke model runs on every frame for wildfire early warning
  4. Combined results give detection accuracy, species ID, AND fire/smoke alerts
"""

import cv2
import numpy as np
import asyncio
import uuid
import os
import time
import logging
from datetime import datetime
from typing import AsyncGenerator, Optional
from dataclasses import dataclass, field

from .config import settings

# Setup logging
os.makedirs("./logs", exist_ok=True)
logging.basicConfig(
    filename="./logs/detection.log",
    filemode="a",
    level=logging.INFO,
    format="%(asctime)s:%(levelname)s:%(name)s:%(message)s",
)
logger = logging.getLogger("wildlife_detector")


@dataclass
class Detection:
    """Represents a single animal detection in a frame."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    species: str = ""
    confidence: float = 0.0
    bbox: tuple = (0, 0, 0, 0)  # x1, y1, x2, y2
    frame_number: int = 0
    timestamp: float = 0.0
    threat_level: str = "low"  # low, medium, high, critical
    image_path: str = ""
    category: str = ""  # animal, person, vehicle (from MegaDetector)


@dataclass
class FrameResult:
    """Result of processing a single frame."""
    frame_number: int
    timestamp: float
    detections: list = field(default_factory=list)
    annotated_frame: Optional[np.ndarray] = None
    has_threat: bool = False


# Threat level classification
THREAT_LEVELS = {
    # Critical
    "bear": "critical", "elephant": "critical", "tiger": "critical",
    "lion": "critical", "leopard": "critical", "crocodile": "critical",
    "hippopotamus": "critical", "rhino": "critical", "rhinoceros": "critical",
    "cheetah": "critical", "poacher": "critical", "person": "critical",
    "fire": "critical",  # Wildfire — immediate danger
    # High
    "wolf": "high", "hyena": "high", "gorilla": "high", "snake": "high",
    "coyote": "high", "moose": "high", "wild boar": "high", "buffalo": "high",
    "vehicle": "high", "smoke": "high",  # Smoke — early fire warning
    # Medium
    "fox": "medium", "monkey": "medium", "deer": "medium", "kangaroo": "medium",
    "wild_dog": "medium", "wild_cat": "medium", "raccoon": "medium",
    "antelope": "medium", "horse": "medium",
    # Low
    "giraffe": "low", "zebra": "low", "bird": "low", "rabbit": "low",
    "squirrel": "low", "koala": "low", "panda": "low", "flamingo": "low",
}

# Colors for bounding boxes based on threat level (BGR)
THREAT_COLORS = {
    "critical": (0, 0, 255),     # Red
    "high": (0, 100, 255),       # Orange
    "medium": (0, 200, 255),     # Yellow
    "low": (0, 255, 0),          # Green
}

# MegaDetector category IDs
MD_CATEGORIES = {
    1: "animal",
    2: "person",
    3: "vehicle",
}


class WildlifeDetector:
    """
    Production-grade detection engine combining:
    1. Microsoft MegaDetector V5 — world's best wildlife presence detector
    2. YOLOv8x — for species classification of detected animals

    This dual-model approach gives the highest possible accuracy:
    - MegaDetector ensures no animal is missed (trained on millions of images)
    - YOLOv8x classifies the species from the detected region
    """

    def __init__(self):
        self._megadetector = None
        self._yolo_classifier = None
        self._fire_smoke_model = None
        self._loaded = False
        self._md_available = False
        self._yolo_available = False
        self._fire_smoke_available = False

    def load_model(self):
        """Load MegaDetector and YOLOv8x models."""
        if self._loaded:
            return

        print("[DETECTOR] Loading Microsoft MegaDetector V5 + YOLOv8x...")

        # === Load MegaDetector ===
        try:
            from detection import run_detector
            self._megadetector = run_detector.load_detector('MDV5A')
            self._md_available = True
            print("[DETECTOR] ✓ MegaDetector V5A loaded (Microsoft AI for Good Lab)")
            print("[DETECTOR]   Trained on millions of camera-trap images")
            print("[DETECTOR]   Categories: Animal, Person, Vehicle")
        except (ImportError, ModuleNotFoundError) as e:
            print(f"[DETECTOR] ✗ MegaDetector unavailable: {e}")
            print("[DETECTOR]   Note: MegaDetector V5 requires Python ≤3.12 due to YOLOv5 dependency.")
            print("[DETECTOR]   Using YOLOv8x as primary detector (still highly accurate).")
            self._md_available = False
        except Exception as e:
            print(f"[DETECTOR] ✗ MegaDetector load failed: {e}")
            print("[DETECTOR]   Falling back to YOLOv8x...")
            self._md_available = False

        # === Load YOLOv8 for species detection ===
        # Speed vs Accuracy tradeoff:
        #   yolov8n.pt = 3.2M params, fastest (~2ms/frame GPU)
        #   yolov8s.pt = 11.2M params, fast + good accuracy (~5ms/frame GPU)  ← RECOMMENDED
        #   yolov8m.pt = 25.9M params, balanced (~10ms/frame GPU)
        #   yolov8l.pt = 43.7M params, accurate but slow
        #   yolov8x.pt = 68.2M params, most accurate but very slow on CPU
        try:
            from ultralytics import YOLO
            import torch

            model_path = settings.YOLO_MODEL_PATH if settings.YOLO_MODEL_PATH else "yolov8x.pt"
            self._yolo_classifier = YOLO(model_path)

            # Enable GPU acceleration on Mac (MPS) or NVIDIA (CUDA)
            if torch.backends.mps.is_available():
                self._device = "mps"
                print("[DETECTOR]   🚀 Apple MPS GPU acceleration enabled")
            elif torch.cuda.is_available():
                self._device = "cuda"
                print("[DETECTOR]   🚀 NVIDIA CUDA GPU acceleration enabled")
            else:
                self._device = "cpu"
                print("[DETECTOR]   ⚡ Running on CPU")

            self._yolo_available = True
            print(f"[DETECTOR] ✓ YOLOv8 loaded ({model_path}) on {self._device}")
            print(f"[DETECTOR]   {len(self._yolo_classifier.names)} classes available")
        except Exception as e:
            print(f"[DETECTOR] ✗ YOLOv8 load failed: {e}")
            self._yolo_available = False
            self._device = "cpu"

        if not self._md_available and not self._yolo_available:
            raise RuntimeError("No detection model available! Install megadetector or ultralytics.")

        # === Load YOLOv11 Fire & Smoke Detection Model ===
        if settings.FIRE_SMOKE_ENABLED:
            try:
                from ultralytics import YOLO

                fire_model_path = settings.FIRE_SMOKE_MODEL_PATH
                if os.path.exists(fire_model_path):
                    self._fire_smoke_model = YOLO(fire_model_path)
                    self._fire_smoke_available = True
                    print(f"[DETECTOR] ✓ Fire/Smoke YOLOv11 loaded ({fire_model_path})")
                    print(f"[DETECTOR]   Classes: {self._fire_smoke_model.names}")
                    print("[DETECTOR]   Dataset: 21,527 images | mAP@0.5: 0.606 | ~50 FPS")
                    logger.info(f"Fire/Smoke model loaded: {fire_model_path}")
                else:
                    print(f"[DETECTOR] ⚠ Fire/Smoke model not found at {fire_model_path}")
                    print("[DETECTOR]   Run `python train_fire_smoke.py` to train/download the model")
                    print("[DETECTOR]   Fire & smoke detection will be DISABLED")
                    self._fire_smoke_available = False
            except Exception as e:
                print(f"[DETECTOR] ✗ Fire/Smoke model load failed: {e}")
                self._fire_smoke_available = False
        else:
            print("[DETECTOR] ℹ Fire/Smoke detection disabled in config")

        self._loaded = True
        print("[DETECTOR] ✓ Detection engine ready")
        logger.info("Detection engine loaded successfully")

    def _run_megadetector(self, frame: np.ndarray) -> list:
        """
        Run MegaDetector on a frame.
        Returns list of (category, confidence, bbox_normalized) tuples.
        MegaDetector returns bboxes as [x, y, width, height] normalized 0-1.
        """
        if not self._md_available:
            return []

        from PIL import Image

        # Convert BGR to RGB PIL Image
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(rgb_frame)

        # Run MegaDetector
        result = self._megadetector.generate_detections_one_image(pil_image)

        detections = []
        h, w = frame.shape[:2]

        for det in result.get('detections', []):
            conf = det['conf']
            if conf < settings.CONFIDENCE_THRESHOLD:
                continue

            category_id = int(det['category'])
            category = MD_CATEGORIES.get(category_id, "unknown")

            # Convert normalized [x, y, w, h] to pixel [x1, y1, x2, y2]
            bbox_norm = det['bbox']  # [x_min, y_min, width, height] normalized
            x1 = int(bbox_norm[0] * w)
            y1 = int(bbox_norm[1] * h)
            x2 = int((bbox_norm[0] + bbox_norm[2]) * w)
            y2 = int((bbox_norm[1] + bbox_norm[3]) * h)

            detections.append({
                "category": category,
                "confidence": conf,
                "bbox": (x1, y1, x2, y2),
            })

        return detections

    def _classify_species_yolo(self, frame: np.ndarray, bbox: tuple) -> tuple:
        """
        Use YOLOv8x to classify species within a detected region.
        Returns (species_name, confidence) or (None, 0).
        """
        if not self._yolo_available:
            return (None, 0.0)

        x1, y1, x2, y2 = bbox
        h, w = frame.shape[:2]

        # Add padding for better classification
        pad = 20
        x1 = max(0, x1 - pad)
        y1 = max(0, y1 - pad)
        x2 = min(w, x2 + pad)
        y2 = min(h, y2 + pad)

        crop = frame[y1:y2, x1:x2]
        if crop.size == 0:
            return (None, 0.0)

        # Run YOLOv8 on the cropped region
        results = self._yolo_classifier(crop, verbose=False, conf=0.3)

        best_species = None
        best_conf = 0.0

        for result in results:
            if result.boxes is not None:
                for box in result.boxes:
                    class_id = int(box.cls[0])
                    class_name = self._yolo_classifier.names[class_id].lower()
                    confidence = float(box.conf[0])

                    # Map COCO class to wildlife species
                    mapped = self._map_coco_to_wildlife(class_name)
                    if mapped and confidence > best_conf:
                        best_species = mapped
                        best_conf = confidence

        return (best_species, best_conf)

    def _run_yolo_full_frame(self, frame: np.ndarray) -> list:
        """
        Run YOLOv8 on full frame with optimizations:
        - Resizes to 640px for faster inference
        - Uses GPU (MPS/CUDA) if available
        - Maps detections back to original frame coordinates
        """
        if not self._yolo_available:
            return []

        h, w = frame.shape[:2]

        # Resize for faster inference (640px is YOLO's native size)
        scale = 640 / max(h, w)
        if scale < 1.0:
            resized = cv2.resize(frame, (int(w * scale), int(h * scale)))
        else:
            resized = frame
            scale = 1.0

        results = self._yolo_classifier(
            resized,
            verbose=False,
            conf=settings.CONFIDENCE_THRESHOLD,
            device=self._device,
            imgsz=640,
        )
        detections = []

        for result in results:
            if result.boxes is not None:
                for box in result.boxes:
                    class_id = int(box.cls[0])
                    class_name = self._yolo_classifier.names[class_id].lower()
                    confidence = float(box.conf[0])

                    species = self._map_coco_to_wildlife(class_name)
                    if species is None:
                        continue

                    # Scale bbox back to original frame size
                    bbox_scaled = box.xyxy[0].cpu().numpy().astype(int)
                    if scale < 1.0:
                        bbox_scaled = (bbox_scaled / scale).astype(int)
                    bbox = tuple(bbox_scaled)

                    threat_level = self._get_threat_level(species)

                    det = Detection(
                        species=species,
                        confidence=confidence,
                        bbox=bbox,
                        threat_level=threat_level,
                        category="animal",
                    )
                    detections.append(det)

        return detections

    def _run_fire_smoke_detection(self, frame: np.ndarray) -> list:
        """
        Run YOLOv11 fire/smoke model on full frame.
        Returns list of Detection objects for fire and smoke detections.
        Model classes: 0 = smoke, 1 = fire (from Kaggle dataset training).
        """
        if not self._fire_smoke_available:
            return []

        h, w = frame.shape[:2]

        # Resize for inference (640px native YOLO size)
        scale = 640 / max(h, w)
        if scale < 1.0:
            resized = cv2.resize(frame, (int(w * scale), int(h * scale)))
        else:
            resized = frame
            scale = 1.0

        results = self._fire_smoke_model(
            resized,
            verbose=False,
            conf=settings.FIRE_SMOKE_CONFIDENCE_THRESHOLD,
            device=self._device,
            imgsz=640,
        )

        detections = []

        for result in results:
            if result.boxes is not None:
                for box in result.boxes:
                    class_id = int(box.cls[0])
                    class_name = self._fire_smoke_model.names[class_id].lower()
                    confidence = float(box.conf[0])

                    # Normalize class name (handle variations in dataset labeling)
                    if "fire" in class_name:
                        species = "fire"
                        threat_level = "critical"
                        category = "fire"
                    elif "smoke" in class_name:
                        species = "smoke"
                        threat_level = "high"
                        category = "smoke"
                    else:
                        # Unknown fire/smoke class — skip
                        continue

                    # Scale bbox back to original frame size
                    bbox_scaled = box.xyxy[0].cpu().numpy().astype(int)
                    if scale < 1.0:
                        bbox_scaled = (bbox_scaled / scale).astype(int)
                    bbox = tuple(bbox_scaled)

                    det = Detection(
                        species=species,
                        confidence=confidence,
                        bbox=bbox,
                        threat_level=threat_level,
                        category=category,
                    )
                    detections.append(det)

        if detections:
            fire_count = sum(1 for d in detections if d.species == "fire")
            smoke_count = sum(1 for d in detections if d.species == "smoke")
            logger.warning(f"🔥 Fire/Smoke detected! Fire: {fire_count}, Smoke: {smoke_count}")

        return detections

    def _map_coco_to_wildlife(self, class_name: str) -> Optional[str]:
        """Map COCO/YOLO class names to wildlife species."""
        # Direct wildlife matches
        wildlife_classes = {
            "bear", "elephant", "zebra", "giraffe", "horse", "cow",
            "dog", "cat", "bird", "sheep", "deer",
        }

        # COCO to wildlife mapping
        coco_map = {
            "bear": "bear",
            "elephant": "elephant",
            "zebra": "zebra",
            "giraffe": "giraffe",
            "horse": "horse",
            "cow": "buffalo",
            "dog": "wild_dog",
            "cat": "wild_cat",
            "bird": "bird",
            "sheep": "sheep",
            "deer": "deer",
        }

        if class_name in coco_map:
            return coco_map[class_name]

        # Check threat levels dict for custom model classes
        if class_name in THREAT_LEVELS:
            return class_name

        return None

    def _get_threat_level(self, species: str) -> str:
        """Get threat level for a species."""
        return THREAT_LEVELS.get(species, "medium")

    def _annotate_frame(self, frame: np.ndarray, detections: list) -> np.ndarray:
        """Draw bounding boxes, labels, and status bar on frame."""
        annotated = frame.copy()
        h, w = annotated.shape[:2]

        for det in detections:
            x1, y1, x2, y2 = det.bbox
            color = THREAT_COLORS.get(det.threat_level, (0, 255, 0))

            # Thicker box for critical threats
            thickness = 4 if det.threat_level == "critical" else 3

            # Special colors for person/vehicle/fire/smoke
            if det.category == "person":
                color = (255, 0, 255)  # Magenta for poacher
            elif det.category == "vehicle":
                color = (255, 100, 0)  # Cyan for vehicle
            elif det.category == "fire":
                color = (0, 0, 255)    # Bright red for fire
                thickness = 5
            elif det.category == "smoke":
                color = (128, 128, 255)  # Light red/pink for smoke
                thickness = 4

            cv2.rectangle(annotated, (int(x1), int(y1)), (int(x2), int(y2)), color, thickness)

            # Label
            if det.category == "person":
                label = f"POACHER ({det.confidence:.0%}) CRITICAL"
            elif det.category == "vehicle":
                label = f"VEHICLE ({det.confidence:.0%}) HIGH"
            elif det.category == "fire":
                label = f"🔥 FIRE ({det.confidence:.0%}) CRITICAL"
            elif det.category == "smoke":
                label = f"💨 SMOKE ({det.confidence:.0%}) HIGH"
            else:
                label = f"{det.species.upper()} ({det.confidence:.0%}) {det.threat_level.upper()}"

            label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.65, 2)
            cv2.rectangle(
                annotated,
                (int(x1), int(y1) - label_size[1] - 12),
                (int(x1) + label_size[0] + 12, int(y1)),
                color, -1,
            )
            cv2.putText(
                annotated, label,
                (int(x1) + 6, int(y1) - 6),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2,
            )

        return annotated

    def _save_detection_frame(self, frame: np.ndarray, detection: Detection, video_id: str) -> str:
        """Save a cropped detection image."""
        x1, y1, x2, y2 = [int(c) for c in detection.bbox]
        h, w = frame.shape[:2]
        pad = 30
        x1 = max(0, x1 - pad)
        y1 = max(0, y1 - pad)
        x2 = min(w, x2 + pad)
        y2 = min(h, y2 + pad)

        crop = frame[y1:y2, x1:x2]
        filename = f"{video_id}_{detection.species}_{detection.frame_number}_{detection.id[:8]}.jpg"
        filepath = os.path.join(settings.UPLOAD_DIR, "detections", filename)
        if crop.size > 0:
            cv2.imwrite(filepath, crop)
        return filepath

    async def process_video(
        self,
        video_path: str,
        video_id: str,
        frame_skip: int = 5,
        progress_callback=None,
    ) -> AsyncGenerator[FrameResult, None]:
        """
        Process a video frame-by-frame using MegaDetector + YOLOv8x.
        Yields FrameResult for each processed frame.
        """
        self.load_model()

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        frame_number = 0

        print(f"[DETECTOR] Processing video: {total_frames} frames, {fps:.1f} FPS")
        print(f"[DETECTOR] Mode: {'MegaDetector + YOLOv8x' if self._md_available else 'YOLOv8x Only'}")
        logger.info(f"Processing video {video_id}: {total_frames} frames")

        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                frame_number += 1
                if frame_number % frame_skip != 0:
                    continue

                timestamp = frame_number / fps

                # === Run Detection ===
                detections = []

                if self._md_available:
                    # PRIMARY: MegaDetector for detection
                    md_results = await asyncio.to_thread(self._run_megadetector, frame)

                    for md_det in md_results:
                        category = md_det["category"]
                        bbox = md_det["bbox"]
                        md_conf = md_det["confidence"]

                        if category == "person":
                            det = Detection(
                                species="poacher",
                                confidence=md_conf,
                                bbox=bbox,
                                frame_number=frame_number,
                                timestamp=timestamp,
                                threat_level="critical",
                                category="person",
                            )
                            det.image_path = self._save_detection_frame(frame, det, video_id)
                            detections.append(det)

                        elif category == "vehicle":
                            det = Detection(
                                species="vehicle",
                                confidence=md_conf,
                                bbox=bbox,
                                frame_number=frame_number,
                                timestamp=timestamp,
                                threat_level="high",
                                category="vehicle",
                            )
                            det.image_path = self._save_detection_frame(frame, det, video_id)
                            detections.append(det)

                        elif category == "animal":
                            # Use YOLOv8x to classify species
                            species, species_conf = await asyncio.to_thread(
                                self._classify_species_yolo, frame, bbox
                            )

                            if species is None:
                                species = "unidentified_animal"
                                species_conf = md_conf

                            threat_level = self._get_threat_level(species)

                            det = Detection(
                                species=species,
                                confidence=max(md_conf, species_conf),
                                bbox=bbox,
                                frame_number=frame_number,
                                timestamp=timestamp,
                                threat_level=threat_level,
                                category="animal",
                            )
                            det.image_path = self._save_detection_frame(frame, det, video_id)
                            detections.append(det)
                else:
                    # FALLBACK: YOLOv8x only
                    yolo_dets = await asyncio.to_thread(self._run_yolo_full_frame, frame)
                    for det in yolo_dets:
                        det.frame_number = frame_number
                        det.timestamp = timestamp
                        det.image_path = self._save_detection_frame(frame, det, video_id)
                    detections = yolo_dets

                # === Fire & Smoke Detection (runs on every frame) ===
                if self._fire_smoke_available:
                    fire_smoke_dets = await asyncio.to_thread(self._run_fire_smoke_detection, frame)
                    for det in fire_smoke_dets:
                        det.frame_number = frame_number
                        det.timestamp = timestamp
                        det.image_path = self._save_detection_frame(frame, det, video_id)
                    detections.extend(fire_smoke_dets)

                # Annotate frame
                annotated = self._annotate_frame(frame, detections)

                # Save annotated frame periodically
                if detections or frame_number % (frame_skip * 10) == 0:
                    frame_path = os.path.join(
                        settings.UPLOAD_DIR, "frames", f"{video_id}_frame_{frame_number}.jpg"
                    )
                    cv2.imwrite(frame_path, annotated)

                frame_result = FrameResult(
                    frame_number=frame_number,
                    timestamp=timestamp,
                    detections=detections,
                    annotated_frame=annotated,
                    has_threat=len(detections) > 0,
                )

                if progress_callback:
                    progress = (frame_number / total_frames) * 100
                    await progress_callback(progress, frame_result)

                yield frame_result
                await asyncio.sleep(0.01)

        finally:
            cap.release()
            print(f"[DETECTOR] Video processing complete. Processed {frame_number} frames.")
            logger.info(f"Video {video_id} processing complete")

    async def process_single_frame(self, frame: np.ndarray) -> FrameResult:
        """Process a single frame (for live camera feeds)."""
        self.load_model()

        detections = []

        if self._md_available:
            md_results = self._run_megadetector(frame)

            for md_det in md_results:
                category = md_det["category"]
                bbox = md_det["bbox"]
                md_conf = md_det["confidence"]

                if category == "person":
                    det = Detection(
                        species="poacher", confidence=md_conf,
                        bbox=bbox, threat_level="critical", category="person",
                    )
                    detections.append(det)
                elif category == "vehicle":
                    det = Detection(
                        species="vehicle", confidence=md_conf,
                        bbox=bbox, threat_level="high", category="vehicle",
                    )
                    detections.append(det)
                elif category == "animal":
                    species, species_conf = self._classify_species_yolo(frame, bbox)
                    if species is None:
                        species = "unidentified_animal"
                        species_conf = md_conf
                    threat_level = self._get_threat_level(species)
                    det = Detection(
                        species=species, confidence=max(md_conf, species_conf),
                        bbox=bbox, threat_level=threat_level, category="animal",
                    )
                    detections.append(det)
        else:
            detections = self._run_yolo_full_frame(frame)

        # === Fire & Smoke Detection (runs on every frame) ===
        if self._fire_smoke_available:
            fire_smoke_dets = self._run_fire_smoke_detection(frame)
            detections.extend(fire_smoke_dets)

        # === CLIP Zero-Shot Classification (refines species with custom labels) ===
        # When custom species are set, FILTER detections to only show what user asked for
        try:
            from .clip_classifier import clip_classifier
            if clip_classifier.is_loaded and clip_classifier.custom_species:
                filtered_detections = []
                allowed = [s.lower() for s in clip_classifier.custom_species]
                for det in detections:
                    species_lower = det.species.lower()
                    # Check if this detection matches any allowed species
                    if any(a in species_lower or species_lower in a for a in allowed):
                        filtered_detections.append(det)
                    # For generic "animal" detections, run CLIP to check
                    elif det.category == "animal":
                        x1, y1, x2, y2 = [int(c) for c in det.bbox]
                        h, w = frame.shape[:2]
                        x1, y1 = max(0, x1), max(0, y1)
                        x2, y2 = min(w, x2), min(h, y2)
                        crop = frame[y1:y2, x1:x2]
                        if crop.size > 0:
                            result = clip_classifier.classify_crop(crop)
                            if result and result["confidence"] > 0.5:
                                if result["species"].lower() in allowed:
                                    det.species = result["species"]
                                    det.confidence = result["confidence"]
                                    det.threat_level = self._get_threat_level(det.species)
                                    filtered_detections.append(det)
                detections = filtered_detections
        except Exception:
            pass  # CLIP is optional — don't break detection if it fails

        annotated = self._annotate_frame(frame, detections)

        return FrameResult(
            frame_number=0,
            timestamp=0.0,
            detections=detections,
            annotated_frame=annotated,
            has_threat=len(detections) > 0,
        )

    def get_video_info(self, video_path: str) -> dict:
        """Get video file metadata."""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return {"error": "Cannot open video"}
        info = {
            "total_frames": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
            "fps": cap.get(cv2.CAP_PROP_FPS),
            "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            "duration_seconds": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) / max(cap.get(cv2.CAP_PROP_FPS), 1),
        }
        cap.release()
        return info

    def get_model_info(self) -> dict:
        """Get information about loaded models."""
        return {
            "megadetector": {
                "available": self._md_available,
                "version": "MegaDetector V5A (Microsoft AI for Good Lab)",
                "description": "Trained on millions of camera-trap images, used by 80+ organizations",
            },
            "yolo": {
                "available": self._yolo_available,
                "model": settings.YOLO_MODEL_PATH or "yolov8x.pt",
                "description": "YOLOv8 Extra-Large for species classification",
            },
            "fire_smoke": {
                "available": self._fire_smoke_available,
                "model": settings.FIRE_SMOKE_MODEL_PATH,
                "description": "YOLOv11 Fire & Smoke Detection (21,527 images, mAP@0.5: 0.606)",
                "classes": ["smoke", "fire"],
            },
            "mode": "MegaDetector + YOLOv8x (Dual-Model)" if self._md_available else "YOLOv8x (Single-Model Fallback)",
        }


# Singleton instance
detector = WildlifeDetector()
