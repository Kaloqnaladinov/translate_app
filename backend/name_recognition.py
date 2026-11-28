
"""
Bulgarian named-entity recognition for Translate App.

Uses a pretrained Bulgarian BERT NER model.
The model is downloaded automatically on first use.
"""

from __future__ import annotations

from threading import Lock
from typing import Any


MODEL_ID = "rmihaylov/bert-base-ner-theseus-bg"

_ner_pipeline = None
_pipeline_lock = Lock()


class NameRecognitionError(Exception):
    """Raised when the NER model cannot be loaded or used."""


def _get_pipeline():
    """Load the model once and reuse it."""

    global _ner_pipeline

    if _ner_pipeline is not None:
        return _ner_pipeline

    with _pipeline_lock:
        if _ner_pipeline is not None:
            return _ner_pipeline

        try:
            from transformers import pipeline

            _ner_pipeline = pipeline(
                task="token-classification",
                model=MODEL_ID,
                tokenizer=MODEL_ID,
                aggregation_strategy="simple",
                device=-1,
            )

        except Exception as exc:
            raise NameRecognitionError(
                f"Could not load Bulgarian NER model: {exc}"
            ) from exc

    return _ner_pipeline


def recognize_named_entities(text: str) -> list[dict[str, Any]]:
    """
    Recognize people, locations and organizations in Bulgarian text.

    Returns entities with their original text positions.
    """

    if not isinstance(text, str):
        raise NameRecognitionError("Text must be a string.")

    text = text.strip()

    if not text:
        return []

    try:
        ner = _get_pipeline()
        predictions = ner(text, truncation=True)

    except Exception as exc:
        raise NameRecognitionError(
            f"NER prediction failed: {exc}"
        ) from exc

    entities = []

    for item in predictions:
        raw_type = str(
            item.get("entity_group")
            or item.get("entity")
            or ""
        )

        entity_type = (
            raw_type
            .replace("B-", "")
            .replace("I-", "")
            .upper()
        )

        type_mapping = {
            "PER": "PERSON",
            "PERSON": "PERSON",
            "LOC": "LOCATION",
            "LOCATION": "LOCATION",
            "ORG": "ORGANIZATION",
            "ORGANIZATION": "ORGANIZATION",
        }

        normalized_type = type_mapping.get(entity_type)

        if not normalized_type:
            continue

        start = item.get("start")
        end = item.get("end")

        if not isinstance(start, int) or not isinstance(end, int):
            continue

        if start < 0 or end > len(text) or start >= end:
            continue

        entities.append({
            "text": text[start:end],
            "type": normalized_type,
            "start": start,
            "end": end,
            "confidence": round(
                float(item.get("score", 0.0)),
                4,
            ),
        })

    return entities
