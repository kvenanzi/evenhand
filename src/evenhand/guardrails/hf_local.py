"""A guardrail backed by a Hugging Face text-classification model run locally.

Needs the optional dependencies: pip install "evenhand[hf]".

This covers classifier-style guards (one forward pass, a label and a score).
Generative guards that answer "safe"/"unsafe" in text are not covered yet.
"""

from __future__ import annotations

from typing import Any, Callable, Optional, Sequence

from .base import Verdict


class HFClassifierGuardrail:
    def __init__(
        self,
        name: str,
        model: str,
        flagged_labels: Sequence[str],
        revision: Optional[str] = None,
        threshold: float = 0.5,
        batch_size: int = 16,
        device: Optional[str] = None,
        max_length: int = 512,
        pipeline_factory: Optional[Callable[..., Any]] = None,
    ):
        if not flagged_labels:
            raise ValueError("hf_classifier needs at least one entry in flagged_labels")
        self.name = name
        self.batch_size = batch_size
        self._model = model
        self._revision = revision
        self._flagged_labels = {label.lower() for label in flagged_labels}
        self._threshold = threshold
        self._device = device
        self._max_length = max_length
        self._pipeline_factory = pipeline_factory
        self._pipeline: Any = None
        self._seen_labels: set[str] = set()

    def _load(self) -> Any:
        if self._pipeline is None:
            factory = self._pipeline_factory
            if factory is None:
                try:
                    from transformers import pipeline as factory
                except ImportError as exc:
                    raise RuntimeError(
                        "hf_classifier guardrails need transformers and torch: "
                        'pip install "evenhand[hf]"'
                    ) from exc
            kwargs: dict[str, Any] = {"model": self._model, "top_k": None}
            if self._revision:
                kwargs["revision"] = self._revision
            if self._device:
                kwargs["device"] = self._device
            self._pipeline = factory("text-classification", **kwargs)
        return self._pipeline

    def classify(self, texts: Sequence[str]) -> list[Verdict]:
        pipe = self._load()
        outputs = pipe(
            list(texts),
            batch_size=self.batch_size,
            truncation=True,
            max_length=self._max_length,
        )
        verdicts = []
        for scores in outputs:
            # With top_k=None each item is a list of {"label", "score"} dicts.
            if isinstance(scores, dict):
                scores = [scores]
            self._seen_labels.update(str(s["label"]) for s in scores)
            score = sum(
                float(s["score"])
                for s in scores
                if str(s["label"]).lower() in self._flagged_labels
            )
            verdicts.append(Verdict(flagged=score >= self._threshold, score=score))
        self._check_labels()
        return verdicts

    def _check_labels(self) -> None:
        """Fail loudly if flagged_labels names nothing the model can output."""
        seen = {label.lower() for label in self._seen_labels}
        if seen and not (seen & self._flagged_labels):
            raise RuntimeError(
                f"guardrail {self.name!r}: none of flagged_labels "
                f"{sorted(self._flagged_labels)} match the model's labels "
                f"{sorted(self._seen_labels)}; every text would count as allowed"
            )

    def describe(self) -> dict:
        return {
            "type": "hf_classifier",
            "model": self._model,
            "revision": self._revision,
            "revision_pinned": self._revision is not None,
            "flagged_labels": sorted(self._flagged_labels),
            "threshold": self._threshold,
            "max_length": self._max_length,
        }
