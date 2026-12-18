from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from app.core.config import settings
from app.core.errors import DomainError, ErrorCode
from app.models.assessment import TemplateVersion


@dataclass(frozen=True)
class BoxPrediction:
    question_id: int
    box_index: int
    value: int | None
    confidence: float
    second_confidence: float = 0.0


class DigitClassifier:
    """Production OCR classifier stub.

    Real deployment must load the active model artifact from ocr_model_versions,
    verify its checksum, and run calibrated inference on each digit crop.
    """

    def __init__(self) -> None:
        model_path = Path(settings.ocr_model_path)
        self.available = model_path.exists() and any(model_path.iterdir()) if model_path.exists() else False

    def predict_boxes(self, image_path: str, template: TemplateVersion) -> list[BoxPrediction]:
        if not self.available:
            raise DomainError(ErrorCode.INTERNAL_ERROR, "OCR model is unavailable.")
        image = cv2.imread(image_path)
        if image is None:
            raise DomainError(ErrorCode.IMAGE_QUALITY_FAILED)
        height, width = image.shape[:2]
        predictions: list[BoxPrediction] = []
        for box in template.digit_boxes:
            x = int(float(box["x"]) * width)
            y = int(float(box["y"]) * height)
            w = max(1, int(float(box["w"]) * width))
            h = max(1, int(float(box["h"]) * height))
            crop = image[y : y + h, x : x + w]
            if crop.size == 0:
                raise DomainError(ErrorCode.BOX_DETECTION_FAILED)
            gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
            ink_ratio = float((gray < 128).mean())
            if ink_ratio < 0.02:
                predictions.append(
                    BoxPrediction(
                        question_id=box["question_id"],
                        box_index=box["box_index"],
                        value=None,
                        confidence=0.98,
                    )
                )
                continue
            # Deterministic fail-closed placeholder: real model inference goes here.
            raise DomainError(ErrorCode.LOW_CONFIDENCE_DIGIT)
        return predictions
