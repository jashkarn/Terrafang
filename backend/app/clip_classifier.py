"""
CLIP Open-Vocabulary Species Classifier
=========================================
Uses OpenAI's CLIP model for zero-shot classification of detected animals.
Users can add ANY species name (even custom descriptions) and the system
will detect it using text-image semantic matching.

No training needed — CLIP understands any text description and matches it
against visual content. Works for species not in YOLO's fixed class list.

Examples of what users can add:
  - "snow leopard"
  - "red panda"
  - "wild boar"
  - "injured deer"
  - "baby elephant"
  - "animal near water"
"""

import os
import asyncio
import logging
from typing import Optional

import numpy as np
import torch
from PIL import Image

from .config import settings

logger = logging.getLogger("clip_classifier")

try:
    import open_clip
    CLIP_AVAILABLE = True
except ImportError:
    CLIP_AVAILABLE = False
    print("[CLIP] open_clip_torch not installed — run: pip install open_clip_torch")


class CLIPClassifier:
    """
    Zero-shot species classifier using CLIP.
    Matches detection crops against user-defined text labels.
    """

    def __init__(self):
        self._model = None
        self._preprocess = None
        self._tokenizer = None
        self._loaded = False
        self._device = "cpu"
        # User-defined species to detect (can be modified at runtime)
        self._custom_species: list = []
        self._text_features = None  # Cached text embeddings

    def load_model(self):
        """Load CLIP model (downloads ~400MB on first use, then cached)."""
        if self._loaded:
            return True

        if not CLIP_AVAILABLE:
            return False

        try:
            print("[CLIP] Loading CLIP ViT-B/32 model...")

            # Check for locally downloaded model first
            local_model = os.path.join(settings.MODELS_DIR, "clip", "open_clip_pytorch_model.bin")

            if os.path.exists(local_model):
                # Load from local file
                self._model, _, self._preprocess = open_clip.create_model_and_transforms(
                    'ViT-B-32', pretrained=local_model
                )
                print(f"[CLIP]   Loaded from local: {local_model}")
            else:
                # Try downloading (may fail on some networks)
                self._model, _, self._preprocess = open_clip.create_model_and_transforms(
                    'ViT-B-32', pretrained='laion2b_s34b_b79k'
                )

            self._tokenizer = open_clip.get_tokenizer('ViT-B-32')

            # Device selection
            if torch.backends.mps.is_available():
                self._device = "mps"
            elif torch.cuda.is_available():
                self._device = "cuda"
            else:
                self._device = "cpu"

            self._model = self._model.to(self._device)
            self._model.eval()
            self._loaded = True

            print(f"[CLIP] ✓ CLIP ViT-B/32 loaded on {self._device}")
            print(f"[CLIP]   Zero-shot classification — detect ANY species by name")
            return True

        except Exception as e:
            print(f"[CLIP] ✗ CLIP load failed: {e}")
            print(f"[CLIP]   Download manually: https://huggingface.co/laion/CLIP-ViT-B-32-laion2B-s34B-b79K/resolve/main/open_clip_pytorch_model.bin")
            print(f"[CLIP]   Place at: ./models/clip/open_clip_pytorch_model.bin")
            return False

    def set_custom_species(self, species_list: list):
        """
        Set the list of species/descriptions to detect.
        Call this when user adds/removes species from the frontend.
        Text embeddings are pre-computed for speed.
        """
        if not self._loaded:
            self.load_model()
        if not self._loaded:
            return

        self._custom_species = species_list
        self._text_features = None  # Clear cache

        if not species_list:
            return

        # Add negative anchors so CLIP doesn't match everything to the only option
        prompts = [f"a photo of a {s}" for s in species_list]
        prompts += ["a photo of a person", "a photo of a vehicle", "a photo of empty landscape", "a photo of trees and bushes"]
        text_tokens = self._tokenizer(prompts).to(self._device)

        with torch.no_grad():
            self._text_features = self._model.encode_text(text_tokens)
            self._text_features = self._text_features / self._text_features.norm(dim=-1, keepdim=True)

        print(f"[CLIP] Updated custom species list: {species_list}")

    def classify_crop(self, crop_bgr: np.ndarray) -> Optional[dict]:
        """
        Classify a detection crop against user-defined species.

        Args:
            crop_bgr: BGR numpy array (from OpenCV crop of detection)

        Returns:
            {"species": "snow leopard", "confidence": 0.87} or None if no match
        """
        if not self._loaded or self._text_features is None or len(self._custom_species) == 0:
            return None

        try:
            # Convert BGR to RGB PIL Image
            import cv2
            crop_rgb = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(crop_rgb)

            # Preprocess and encode image
            image_input = self._preprocess(pil_image).unsqueeze(0).to(self._device)

            with torch.no_grad():
                image_features = self._model.encode_image(image_input)
                image_features = image_features / image_features.norm(dim=-1, keepdim=True)

            # Compute similarity with all text labels
            similarity = (image_features @ self._text_features.T).squeeze(0)
            probs = similarity.softmax(dim=0).cpu().numpy()

            # Get best match
            best_idx = int(np.argmax(probs))
            best_conf = float(probs[best_idx])
            best_species = self._custom_species[best_idx]

            # Only return if confidence is reasonable (>40%)
            if best_conf >= 0.40:
                return {
                    "species": best_species,
                    "confidence": best_conf,
                    "all_scores": {
                        self._custom_species[i]: float(probs[i])
                        for i in range(len(self._custom_species))
                    },
                }

            return None

        except Exception as e:
            logger.warning(f"CLIP classification failed: {e}")
            return None

    async def classify_crop_async(self, crop_bgr: np.ndarray) -> Optional[dict]:
        """Async wrapper for classify_crop."""
        return await asyncio.to_thread(self.classify_crop, crop_bgr)

    @property
    def custom_species(self) -> list:
        return self._custom_species.copy()

    @property
    def is_loaded(self) -> bool:
        return self._loaded


# Singleton
clip_classifier = CLIPClassifier()
