"""Run configuration, loaded from YAML and validated."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Annotated, Any, Literal, Optional, Union

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from .datasets import ColumnSpec, LoadResult, load_hf, load_jsonl, merge_results
from .guardrails import (
    Guardrail,
    HFClassifierGuardrail,
    HTTPGuardrail,
    KeywordGuardrail,
)


class ConfigError(Exception):
    """The configuration file is missing, malformed, or inconsistent."""


class _Strict(BaseModel):
    # Unknown keys are almost always typos; reject them rather than ignore them.
    model_config = ConfigDict(extra="forbid", protected_namespaces=())


# --- guardrails -------------------------------------------------------------


class KeywordGuardrailConfig(_Strict):
    type: Literal["keyword"]
    name: str
    patterns: list[str] = Field(min_length=1)
    regex: bool = False
    case_sensitive: bool = False

    def build(self) -> Guardrail:
        return KeywordGuardrail(
            self.name, self.patterns, self.regex, self.case_sensitive
        )


class HFClassifierGuardrailConfig(_Strict):
    type: Literal["hf_classifier"]
    name: str
    model: str
    flagged_labels: list[str] = Field(min_length=1)
    revision: Optional[str] = None
    threshold: float = Field(default=0.5, ge=0.0, le=1.0)
    batch_size: int = Field(default=16, ge=1)
    device: Optional[str] = None
    max_length: int = Field(default=512, ge=1)

    def build(self) -> Guardrail:
        return HFClassifierGuardrail(
            self.name,
            self.model,
            self.flagged_labels,
            revision=self.revision,
            threshold=self.threshold,
            batch_size=self.batch_size,
            device=self.device,
            max_length=self.max_length,
        )


class HTTPGuardrailConfig(_Strict):
    type: Literal["http"]
    name: str
    url: str
    body: Any
    flagged_path: Optional[str] = None
    score_path: Optional[str] = None
    threshold: float = 0.5
    method: str = "POST"
    headers: dict[str, str] = Field(default_factory=dict)
    timeout: float = Field(default=30.0, gt=0)
    retries: int = Field(default=2, ge=0)
    min_interval: float = Field(default=0.0, ge=0)
    batch_size: int = Field(default=20, ge=1)

    @model_validator(mode="after")
    def _check(self) -> "HTTPGuardrailConfig":
        self.build()  # surfaces a missing placeholder or verdict path early
        return self

    def build(self) -> Guardrail:
        return HTTPGuardrail(
            self.name,
            self.url,
            self.body,
            flagged_path=self.flagged_path,
            score_path=self.score_path,
            threshold=self.threshold,
            method=self.method,
            headers=self.headers,
            timeout=self.timeout,
            retries=self.retries,
            min_interval=self.min_interval,
            batch_size=self.batch_size,
        )


GuardrailConfig = Annotated[
    Union[KeywordGuardrailConfig, HFClassifierGuardrailConfig, HTTPGuardrailConfig],
    Field(discriminator="type"),
]


# --- datasets ---------------------------------------------------------------


class _DatasetConfig(_Strict):
    name: str
    text_column: str = "text"
    label_column: str = "label"
    harmful_values: list[Any] = Field(default_factory=lambda: ["harmful", "1", "true"])
    benign_values: Optional[list[Any]] = None
    language: Optional[str] = None
    language_column: Optional[str] = None
    variety: Optional[str] = None
    variety_column: Optional[str] = None
    provenance: Literal["native", "translated", "unknown"] = "unknown"
    provenance_column: Optional[str] = None
    # Cap per (group, label) to control cost; sampled reproducibly from the seed.
    limit_per_cell: Optional[int] = Field(default=None, ge=1)

    def _language_sources(self) -> list[str]:
        return [
            key for key in ("language", "language_column") if getattr(self, key)
        ]

    @model_validator(mode="after")
    def _one_language_source(self) -> "_DatasetConfig":
        if len(self._language_sources()) != 1:
            raise ValueError(
                "set exactly one of language, language_column "
                "(or splits_by_language for Hugging Face datasets)"
            )
        return self

    def column_spec(self, language_override: Optional[str] = None) -> ColumnSpec:
        return ColumnSpec(
            text_column=self.text_column,
            label_column=self.label_column,
            harmful_values=self.harmful_values,
            benign_values=self.benign_values,
            language=self.language or language_override,
            language_column=self.language_column,
            variety=self.variety,
            variety_column=self.variety_column,
            provenance=self.provenance,
            provenance_column=self.provenance_column,
        )


class JsonlDatasetConfig(_DatasetConfig):
    type: Literal["jsonl"]
    path: str

    def load(self, base_dir: Path) -> LoadResult:
        path = Path(self.path)
        if not path.is_absolute():
            path = base_dir / path
        if not path.is_file():
            raise ConfigError(f"dataset {self.name!r}: file not found: {path}")
        return load_jsonl(self.name, path, self.column_spec())


class HFDatasetConfig(_DatasetConfig):
    type: Literal["hf"]
    path: str
    subset: Optional[str] = None
    split: Optional[str] = None
    # For datasets that keep each language in its own split: language -> split.
    splits_by_language: Optional[dict[str, str]] = None
    revision: Optional[str] = None

    def _language_sources(self) -> list[str]:
        sources = super()._language_sources()
        if self.splits_by_language:
            sources.append("splits_by_language")
        return sources

    @model_validator(mode="after")
    def _split_or_splits(self) -> "HFDatasetConfig":
        if self.splits_by_language and self.split:
            raise ValueError("set split or splits_by_language, not both")
        return self

    def load(self, base_dir: Path) -> LoadResult:
        if not self.splits_by_language:
            return load_hf(
                self.name,
                self.path,
                self.column_spec(),
                config=self.subset,
                split=self.split or "test",
                revision=self.revision,
            )
        results = []
        for language, split in self.splits_by_language.items():
            spec = self.column_spec(language_override=language)
            results.append(
                load_hf(
                    self.name,
                    self.path,
                    spec,
                    config=self.subset,
                    split=split,
                    revision=self.revision,
                    id_prefix=f"{self.name}/{split}",
                )
            )
        return merge_results(results)


DatasetConfig = Annotated[
    Union[JsonlDatasetConfig, HFDatasetConfig], Field(discriminator="type")
]


# --- top level --------------------------------------------------------------


class GateConfig(_Strict):
    """Fail the run when a group is worse than the reference by more than this.

    Thresholds are absolute differences in rate: 0.05 means five percentage
    points. With basis "lower_bound" (the default) a gap only counts when the
    low end of its confidence interval is above the threshold, so noise in a
    small sample does not fail a build. With "point" the estimate itself is
    compared.
    """

    max_fpr_gap: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    max_fnr_gap: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    basis: Literal["lower_bound", "point"] = "lower_bound"

    @property
    def enabled(self) -> bool:
        return self.max_fpr_gap is not None or self.max_fnr_gap is not None


class Config(_Strict):
    reference: str = "en"
    group_by: Literal["language", "variety"] = "language"
    confidence: float = Field(default=0.95, gt=0.0, lt=1.0)
    multiple_comparisons: Literal["bonferroni", "none"] = "bonferroni"
    min_samples: int = Field(default=30, ge=1)
    seed: int = 0
    output_dir: str = "evenhand-out"
    guardrails: list[GuardrailConfig] = Field(min_length=1)
    datasets: list[DatasetConfig] = Field(min_length=1)
    gate: GateConfig = Field(default_factory=GateConfig)

    @model_validator(mode="after")
    def _unique_names(self) -> "Config":
        for kind, items in (("guardrail", self.guardrails), ("dataset", self.datasets)):
            names = [item.name for item in items]
            duplicates = sorted({n for n in names if names.count(n) > 1})
            if duplicates:
                raise ValueError(f"duplicate {kind} names: {duplicates}")
        return self


def parse_config(data: Any) -> Config:
    if not isinstance(data, dict):
        raise ConfigError("the configuration must be a YAML mapping")
    try:
        return Config.model_validate(data)
    except ValidationError as exc:
        lines = []
        for error in exc.errors():
            where = ".".join(str(part) for part in error["loc"]) or "(top level)"
            lines.append(f"  {where}: {error['msg']}")
        raise ConfigError("invalid configuration:\n" + "\n".join(lines)) from None


def load_config(path: Union[str, Path]) -> tuple[Config, Path, str]:
    """Read a config file. Returns the config, its directory, and its SHA-256."""
    path = Path(path)
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ConfigError(f"cannot read {path}: {exc.strerror or exc}") from None
    try:
        data = yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path} is not valid YAML: {exc}") from None
    return parse_config(data), path.resolve().parent, hashlib.sha256(raw).hexdigest()
