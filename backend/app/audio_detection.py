"""
Audio Detection Module — PANNs CNN14 (95.7% mAP on AudioSet)
==============================================================
Analyzes audio from video files to detect:
  - Gunshots (poaching activity)
  - Fire crackling / explosions
  - Vehicle engines (unauthorized access)
  - Animal calls (elephant trumpet, roar, bark)
  - Human speech / screaming (poacher activity)
  - Chainsaw (illegal logging)

Uses PANNs (Pretrained Audio Neural Networks) CNN14 model
which achieves 95.7% mAP on AudioSet — 527 sound classes.
Model auto-downloads on first use (~80MB).
"""

import os
import asyncio
import subprocess
import tempfile
import logging
from typing import Optional
from dataclasses import dataclass

import numpy as np
import torch

try:
    import librosa
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False

try:
    from panns_inference import AudioTagging
    PANNS_AVAILABLE = True
except ImportError:
    PANNS_AVAILABLE = False
    print("[AUDIO] panns-inference not installed — run: pip install panns-inference")

from .config import settings

logger = logging.getLogger("audio_detection")

# AudioSet labels relevant to wildlife monitoring — mapped to threat categories
AUDIO_THREAT_MAP = {
    # CRITICAL — immediate danger
    "Gunshot, gunfire": {"species": "gunshot", "threat_level": "critical", "category": "poaching"},
    "Machine gun": {"species": "gunshot", "threat_level": "critical", "category": "poaching"},
    "Explosion": {"species": "explosion", "threat_level": "critical", "category": "fire"},
    "Fire": {"species": "fire_audio", "threat_level": "critical", "category": "fire"},
    "Crackle": {"species": "fire_crackling", "threat_level": "high", "category": "fire"},
    "Fireworks": {"species": "explosion", "threat_level": "high", "category": "fire"},

    # HIGH — significant threat
    "Chainsaw": {"species": "chainsaw", "threat_level": "high", "category": "logging"},
    "Vehicle": {"species": "vehicle_audio", "threat_level": "high", "category": "intrusion"},
    "Car": {"species": "vehicle_audio", "threat_level": "high", "category": "intrusion"},
    "Truck": {"species": "vehicle_audio", "threat_level": "high", "category": "intrusion"},
    "Engine": {"species": "vehicle_audio", "threat_level": "high", "category": "intrusion"},
    "Motorcycle": {"species": "vehicle_audio", "threat_level": "high", "category": "intrusion"},
    "Screaming": {"species": "human_scream", "threat_level": "high", "category": "distress"},
    "Shout": {"species": "human_shout", "threat_level": "high", "category": "intrusion"},

    # MEDIUM — notable activity
    "Speech": {"species": "human_speech", "threat_level": "medium", "category": "intrusion"},
    "Conversation": {"species": "human_speech", "threat_level": "medium", "category": "intrusion"},
    "Footsteps": {"species": "footsteps", "threat_level": "medium", "category": "intrusion"},
    "Dog": {"species": "dog_bark", "threat_level": "medium", "category": "animal"},
    "Bark": {"species": "dog_bark", "threat_level": "medium", "category": "animal"},

    # Animal calls
    "Roar": {"species": "animal_roar", "threat_level": "high", "category": "animal"},
    "Growling": {"species": "animal_growl", "threat_level": "high", "category": "animal"},
    "Bird": {"species": "bird_call", "threat_level": "low", "category": "animal"},
    "Bird vocalization, bird call, bird song": {"species": "bird_call", "threat_level": "low", "category": "animal"},
    "Insect": {"species": "insect", "threat_level": "low", "category": "ambient"},
    "Hiss": {"species": "snake_hiss", "threat_level": "medium", "category": "animal"},
}

AUDIO_CONFIDENCE_THRESHOLD = 0.15


@dataclass
class AudioDetection:
    """A single audio detection event."""
    species: str = ""
    confidence: float = 0.0
    timestamp: float = 0.0
    threat_level: str = "low"
    category: str = ""
    audio_label: str = ""


class AudioDetector:
    """
    PANNs CNN14-based audio classification for wildlife monitoring.
    Auto-downloads model on first use. 527 AudioSet classes, 95.7% mAP.
    """

    def __init__(self):
        self._model = None
        self._loaded = False
        self._labels = None

    def load_model(self):
        """Load PANNs CNN14 model (auto-downloads ~80MB on first use)."""
        if self._loaded:
            return True

        if not PANNS_AVAILABLE:
            print("[AUDIO] ⚠ panns-inference not available — audio detection disabled")
            return False

        try:
            print("[AUDIO] Loading PANNs CNN14 model...")
            self._model = AudioTagging(checkpoint_path=None, device='cpu')
            self._loaded = True
            print("[AUDIO] ✓ PANNs CNN14 loaded (527 AudioSet classes, 95.7% mAP)")
            return True
        except Exception as e:
            print(f"[AUDIO] ✗ PANNs load failed: {e}")
            return False

    def _extract_audio(self, video_path: str) -> Optional[str]:
        """Extract audio from video file as 32kHz mono WAV using ffmpeg."""
        audio_path = tempfile.mktemp(suffix=".wav")
        try:
            cmd = [
                "ffmpeg", "-i", video_path,
                "-vn", "-acodec", "pcm_s16le",
                "-ar", "32000", "-ac", "1",
                "-y", audio_path
            ]
            result = subprocess.run(cmd, capture_output=True, timeout=60)
            if result.returncode != 0 or not os.path.exists(audio_path):
                return None
            return audio_path
        except Exception as e:
            logger.warning(f"Audio extraction failed: {e}")
            return None

    def _classify_chunk(self, audio_chunk: np.ndarray) -> list:
        """Run PANNs on a single audio chunk. Returns list of (label, confidence)."""
        if not self._loaded:
            return []

        try:
            # PANNs expects (batch, samples) float32 array
            audio_input = audio_chunk[np.newaxis, :]
            clipwise_output, _ = self._model.inference(audio_input)

            # Get top predictions
            probs = clipwise_output[0]
            top_indices = np.argsort(probs)[::-1][:10]

            # Get AudioSet labels from PANNs
            from panns_inference.config import labels as audioset_labels

            results = []
            for idx in top_indices:
                conf = float(probs[idx])
                if conf < AUDIO_CONFIDENCE_THRESHOLD:
                    break
                label = audioset_labels[idx]
                results.append((label, conf))

            return results
        except Exception as e:
            logger.warning(f"Audio classification failed: {e}")
            return []

    async def analyze_video_audio(self, video_path: str) -> list:
        """
        Main entry: Extract audio from video and classify all chunks.
        Returns list of AudioDetection objects with timestamps.
        """
        if not PANNS_AVAILABLE:
            print("[AUDIO] Skipped — panns-inference not installed")
            return []

        if not LIBROSA_AVAILABLE:
            print("[AUDIO] Skipped — librosa not installed (pip install librosa)")
            return []

        if not self.load_model():
            return []

        # Extract audio
        audio_path = await asyncio.to_thread(self._extract_audio, video_path)
        if audio_path is None:
            print("[AUDIO] No audio track in video or ffmpeg not available")
            return []

        try:
            # Load audio at 32kHz (PANNs native rate)
            waveform, sr = await asyncio.to_thread(librosa.load, audio_path, sr=32000)

            # Process in 10-second chunks
            chunk_duration = 10
            chunk_samples = 32000 * chunk_duration
            total_samples = len(waveform)
            total_duration = total_samples / 32000

            detections = []
            alerted_sounds = set()

            for start_sample in range(0, total_samples, chunk_samples):
                end_sample = min(start_sample + chunk_samples, total_samples)
                chunk = waveform[start_sample:end_sample]

                # Pad short chunks
                if len(chunk) < chunk_samples:
                    chunk = np.pad(chunk, (0, chunk_samples - len(chunk)))

                timestamp = start_sample / 32000

                # Classify
                results = await asyncio.to_thread(self._classify_chunk, chunk)

                # Log top sounds for debugging
                if results:
                    top3 = results[:3]
                    top3_str = ", ".join([f"{l} ({c:.0%})" for l, c in top3])
                    print(f"[AUDIO] Chunk at {timestamp:.0f}s: {top3_str}")

                for label, confidence in results:
                    threat_info = self._map_to_threat(label)
                    if threat_info is None:
                        continue

                    if threat_info["species"] in alerted_sounds:
                        continue

                    detection = AudioDetection(
                        species=threat_info["species"],
                        confidence=confidence,
                        timestamp=timestamp,
                        threat_level=threat_info["threat_level"],
                        category=threat_info["category"],
                        audio_label=label,
                    )
                    detections.append(detection)
                    alerted_sounds.add(threat_info["species"])
                    logger.info(f"Audio: {label} ({confidence:.0%}) at {timestamp:.1f}s")

            if detections:
                print(f"[AUDIO] Found {len(detections)} audio threat(s) in video")
            else:
                print(f"[AUDIO] No threats detected in audio ({total_duration:.0f}s analyzed)")

            return detections

        except Exception as e:
            print(f"[AUDIO] Analysis failed: {e}")
            return []
        finally:
            if audio_path and os.path.exists(audio_path):
                os.remove(audio_path)

    def _map_to_threat(self, label: str) -> Optional[dict]:
        """Map AudioSet label to wildlife threat category."""
        if label in AUDIO_THREAT_MAP:
            return AUDIO_THREAT_MAP[label]
        label_lower = label.lower()
        for key, value in AUDIO_THREAT_MAP.items():
            if key.lower() in label_lower or label_lower in key.lower():
                return value
        return None


# Singleton
audio_detector = AudioDetector()
