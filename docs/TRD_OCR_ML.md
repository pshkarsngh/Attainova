# TRD — OCR and Digit Model

**Related:** [TRD.md](./TRD.md) · [Security](./TRD_SECURITY.md) · [Architecture](./TRD_ARCHITECTURE.md)

Goal: read handwritten marks from a **controlled template** with confidence, and reject anything uncertain. This document covers template geometry, preprocessing, model, training, thresholds, and evaluation.

---

## 1. Design Constraints

1. Students write **one digit per fixed box**; no free-form handwriting recognition.
2. Marks are never guessed: low confidence → automatic rejection with reason code.
3. Identity is verified from QR **before** any digit inference.
4. Model version and per-box confidence are persisted for every prediction.
5. Everything runs locally with a trainable PyTorch model first; cloud OCR is a P2 fallback.

---

## 2. Marksheet Template Specification

| Property | Value |
|---|---|
| Page | A4, 300 DPI → 2480 × 3508 px |
| QR region | top-right, normalized `x: 0.78–0.97, y: 0.02–0.13` |
| Fiducials | solid black squares at 4 corners, normalized ~`0.04` inset |
| Header | student name, roll no, subject, exam, semester, template code |
| Digit boxes | fixed rectangles per `exam_questions.box_count` |
| Labels | question no + max marks printed beside each group |
| Instructions | "One digit per box. Leave blank boxes empty. Do not write outside boxes." |
| Version | printed `marksheet-v1` matching `template_versions.code` |

Coordinates are stored **normalized (0–1)** in `template_versions.digit_boxes`; pixel values are derived at runtime from detected page size. This makes the template robust to phone resolution changes.

Example coordinate entry:

```json
{ "question_id": 14, "box_index": 0, "x": 0.12, "y": 0.28, "w": 0.018, "h": 0.026 }
```

Generated templates are stored under `backend/assets/templates/` and served only to the owning student or teacher.

---

## 3. Image Preprocessing

Order matters; each step is a separate function in `ml/preprocess.py` so it can be unit tested.

1. **Decode** with OpenCV; enforce max dimension 4096 px; re-encode original for storage without EXIF.
2. **QR detection** with `cv2.QRCodeDetector`; if not found, try upscaling + adaptive threshold once.
3. **Quality gate**:
   - Laplacian variance < 100 → `IMAGE_QUALITY_FAILED` (blur).
   - Mean brightness < 40 or > 230 → `IMAGE_QUALITY_FAILED`.
   - Fiducials missing → `BOX_DETECTION_FAILED`.
4. **Perspective correction**: detect 4 fiducials, sort corners, warp to canonical A4 canvas via homography.
5. **Grayscale + CLAHE** for contrast normalization (clip limit 2.0, tile 8×8).
6. **Deskew** using fiducial angle; rotate if |angle| > 0.5°.
7. **Box crop** using normalized coordinates; add 10% padding.
8. **Normalize** crop to 32×32 grayscale; pad to preserve aspect ratio; scale to `[0,1]`; subtract dataset mean, divide std.
9. **Reject box** if ink coverage outside expected range (mostly empty or mostly filled) → `BOX_DETECTION_FAILED`.

---

## 4. Inference Pipeline

```text
upload → QR verify (security §5) → quality gate → warp → crop each box
       → model.predict(crop) → (class, confidence, second_class, second_confidence)
       → aggregate per question → range check → accept/reject → persist
```

Aggregation: a question with `n` boxes forms an integer by treating `empty` as blank digit position; confidences combine by **minimum** (weakest digit determines question confidence).

---

## 5. Model

### Architecture

```text
Input 1×32×32 grayscale
Conv2d(1→32, 3×3, pad=1) → BatchNorm → ReLU → MaxPool(2)      # 16×16
Conv2d(32→64, 3×3, pad=1) → BatchNorm → ReLU → MaxPool(2)      # 8×8
Conv2d(64→128, 3×3, pad=1) → BatchNorm → ReLU → GlobalAvgPool   # 128
Linear(128→256) → ReLU → Dropout(0.3) → Linear(256→11) → Softmax
```

Classes: index `0..9` = digits, index `10` = `empty`.

### Loss and optimizer

- Cross-entropy; class weights if own samples are imbalanced.
- AdamW, lr `1e-3`, weight decay `1e-4`, batch 64, epochs 30–50.
- Early stopping on validation accuracy (patience 5); deterministic seed.

### Calibration

- Temperature scaling fitted on validation set; temperature stored in `metrics.json`.
- Confidence reported is calibrated softmax max, not raw logits.

---

## 6. Dataset Plan

| Source | Use |
|---|---|
| MNIST | Pretraining on digit shapes |
| EMNIST digits | Additional handwriting styles |
| Synthetic rendered boxes | Exact template geometry + empty class |
| Own template samples (collected from demo users) | Fine-tuning to real handwriting/camera conditions |

Split by **writer/sheet**, not random crop, to avoid leakage: 70% train / 15% validation / 15% test.

Augmentation:

- rotation ±10°, translation ±10%, scale 0.9–1.1
- brightness ±20%, contrast ±20%
- Gaussian blur σ 0–1.5
- slight perspective warp
- empty boxes with faint noise (simulate pencil shading)

Class balance: roughly equal digit counts + 15–20% empty examples.

---

## 7. Thresholds and Rejection Rules

Defaults (configurable in `.env`):

| Rule | Default | Failure code |
|---|---|---:|
| Per-box confidence `p_max` ≥ | 0.90 | `LOW_CONFIDENCE_DIGIT` |
| Top-2 confidence gap ≥ | 0.25 | `AMBIGUOUS_DIGIT` |
| Question confidence (min box) ≥ | 0.85 | `LOW_CONFIDENCE_DIGIT` |
| `empty` class confidence ≥ | 0.95 | `LOW_CONFIDENCE_DIGIT` |
| Marks ≤ question max | must hold | `MARK_OUT_OF_RANGE` |

Rule: if **any** required box fails, the entire submission is rejected. No partial marks, no imputation.

Rejection reason codes are the union of [Security §5](./TRD_SECURITY.md#5-validation-order-fail-closed) and the table above.

---

## 8. Evaluation Gates

Before a model version can be activated:

| Metric | Gate |
|---|---:|
| Overall accuracy, clean template | ≥ 98% |
| Overall accuracy, normal mobile photos | ≥ 95% |
| Per-digit recall (each 0–9) | ≥ 95% |
| Empty-box recall | ≥ 97% |
| Cross-student wrong-sheet acceptance | 0 |
| Low-confidence test rejection | 100% |
| Confusion matrix | reviewed and stored in `metrics.json` |

Evaluation set must include multiple writers, phones, lighting conditions, and slight rotations. Synthetic-only success is **not** sufficient for activation.

---

## 9. Model Registry and Versioning

`ocr_model_versions` row per trained artifact:

```json
{
  "version": "digit-cnn-v1",
  "artifact_path": "models/digit-cnn-v1/model.pt",
  "metrics": {
    "clean_accuracy": 0.987,
    "mobile_accuracy": 0.956,
    "empty_recall": 0.981,
    "temperature": 1.4,
    "confusion_matrix": [[...]]
  },
  "is_active": true
}
```

- Exactly one active version.
- Artifact checksum stored; activation audited.
- Every `submission` and `ocr_prediction` references the model version used.
- Rollback = activate previous version; old predictions keep their original version.

---

## 10. Training Harness

```powershell
# build synthetic + augment dataset
python -m app.ml.dataset --out data/ocr_dataset

# train
python -m app.ml.train --data data/ocr_dataset --out models/digit-cnn-v1 --epochs 50

# evaluate before activation
python -m app.ml.train --evaluate models/digit-cnn-v1 --test data/ocr_dataset/test
```

Training output: `model.pt`, `metrics.json`, `labels.json`, `preprocess.json` (mean/std/temperature). All four are versioned together.

---

## 11. Retraining Workflow

1. Collect rejected/low-confidence crops with teacher consent (no marks guessed).
2. Label crops; add to dataset with writer/sheet grouping.
3. Retrain with same seed and augmentation config.
4. Compare against active version on fixed test set.
5. Activate only if all §8 gates pass; audit activation.
6. Monitor next 50 submissions for accuracy drift.

---

## 12. Failure Philosophy

| Situation | Correct behavior |
|---|---|
| QR missing | Reject immediately; never run OCR |
| One digit unclear | Reject whole sheet |
| Two digits equally likely | Reject as ambiguous |
| Mark exceeds max | Reject as out of range |
| Model unavailable | Submission stays `created`/`failed`; do not accept |
| Confidence below threshold but digit "looks right" | Reject; re-upload |

This is intentional: a small re-upload cost is preferable to wrong marks or fraud.
