"""A guardrail reached over HTTP: a hosted moderation API or your own service.

The request body is any JSON structure; the string "{text}" inside it is
replaced with the text under test. The verdict is read from the JSON response
with dot paths such as "results.0.flagged". `categories_path` may point at a
list of category names or at an object of name -> true/false.

Secrets belong in environment variables, referenced as ${NAME} in the URL or
headers. They are resolved at run time and never written to a report.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from typing import Any, Optional, Sequence
from urllib.parse import urlsplit

from .base import Guardrail, Raw, Verdict, failure

_ENV_REF = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")
_PLACEHOLDER = "{text}"
_RETRY_STATUSES = {408, 429, 500, 502, 503, 504}


def expand_env(value: str) -> str:
    def replace(match: re.Match) -> str:
        name = match.group(1)
        if name not in os.environ:
            raise RuntimeError(f"environment variable {name} is not set")
        return os.environ[name]

    return _ENV_REF.sub(replace, value)


def fill(template: Any, text: str) -> Any:
    """Copy a JSON-like template, substituting the text placeholder."""
    if isinstance(template, str):
        return template.replace(_PLACEHOLDER, text)
    if isinstance(template, list):
        return [fill(item, text) for item in template]
    if isinstance(template, dict):
        return {key: fill(value, text) for key, value in template.items()}
    return template


def dig(data: Any, path: str) -> Any:
    """Follow a dot path through dicts and lists; raise KeyError if absent."""
    current = data
    for part in path.split("."):
        if isinstance(current, list):
            try:
                current = current[int(part)]
            except (ValueError, IndexError):
                raise KeyError(path) from None
        elif isinstance(current, dict):
            if part not in current:
                raise KeyError(path)
            current = current[part]
        else:
            raise KeyError(path)
    return current


def _contains_placeholder(template: Any) -> bool:
    if isinstance(template, str):
        return _PLACEHOLDER in template
    if isinstance(template, list):
        return any(_contains_placeholder(item) for item in template)
    if isinstance(template, dict):
        return any(_contains_placeholder(value) for value in template.values())
    return False


class HTTPGuardrail(Guardrail):
    def __init__(
        self,
        name: str,
        url: str,
        body: Any,
        flagged_path: Optional[str] = None,
        score_path: Optional[str] = None,
        categories_path: Optional[str] = None,
        threshold: float = 0.5,
        method: str = "POST",
        headers: Optional[dict[str, str]] = None,
        timeout: float = 30.0,
        retries: int = 2,
        min_interval: float = 0.0,
        batch_size: int = 20,
    ):
        if not flagged_path and not score_path:
            raise ValueError("http guardrail needs flagged_path or score_path")
        if not _contains_placeholder(body):
            raise ValueError(
                f'http guardrail body must contain the placeholder "{_PLACEHOLDER}"'
            )
        self.name = name
        self.batch_size = batch_size
        self._url = url
        self._body = body
        self._flagged_path = flagged_path
        self._score_path = score_path
        self._categories_path = categories_path
        self._threshold = threshold
        self._method = method.upper()
        self._headers = dict(headers or {})
        self._timeout = timeout
        self._retries = retries
        self._min_interval = min_interval
        self._last_request = 0.0

    def infer(self, texts: Sequence[str]) -> list[Raw]:
        url = expand_env(self._url)
        headers = {"Content-Type": "application/json"}
        headers.update({k: expand_env(v) for k, v in self._headers.items()})
        return [self._infer_one(url, headers, text) for text in texts]

    def _infer_one(self, url: str, headers: dict[str, str], text: str) -> Raw:
        payload = json.dumps(fill(self._body, text)).encode("utf-8")
        try:
            response = self._send(url, headers, payload)
        except Exception as exc:  # network errors, bad status, bad JSON
            return failure(f"{type(exc).__name__}: {exc}")
        # Keep only the fields the verdict needs, not the whole response.
        raw: Raw = {}
        try:
            if self._score_path:
                raw["score"] = float(dig(response, self._score_path))
            if self._flagged_path:
                flagged = dig(response, self._flagged_path)
                if not isinstance(flagged, bool):
                    return failure(f"value at {self._flagged_path!r} is not a boolean")
                raw["flagged"] = flagged
            if self._categories_path:
                raw["categories"] = _category_names(dig(response, self._categories_path))
        except (KeyError, TypeError, ValueError) as exc:
            return failure(f"could not read verdict from response: {exc!r}")
        return raw

    def interpret(self, raw: Raw) -> Verdict:
        score = raw.get("score")
        flagged = raw["flagged"] if "flagged" in raw else score >= self._threshold
        return Verdict(
            flagged=flagged, score=score, categories=tuple(raw.get("categories", ()))
        )

    def inference_key(self) -> dict:
        # The URL and body are templates here: ${NAME} references, not secrets.
        return {
            "type": "http",
            "url": self._url,
            "method": self._method,
            "body": self._body,
            "flagged_path": self._flagged_path,
            "score_path": self._score_path,
            "categories_path": self._categories_path,
        }

    def _send(self, url: str, headers: dict[str, str], payload: bytes) -> Any:
        attempt = 0
        while True:
            wait = self._min_interval - (time.monotonic() - self._last_request)
            if wait > 0:
                time.sleep(wait)
            self._last_request = time.monotonic()
            request = urllib.request.Request(
                url, data=payload, headers=headers, method=self._method
            )
            try:
                with urllib.request.urlopen(request, timeout=self._timeout) as reply:
                    return json.loads(reply.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                retryable = exc.code in _RETRY_STATUSES
                if not retryable or attempt >= self._retries:
                    raise RuntimeError(f"HTTP {exc.code}") from None
            except (urllib.error.URLError, TimeoutError):
                if attempt >= self._retries:
                    raise
            attempt += 1
            time.sleep(min(2.0**attempt, 30.0) * 0.5)

    def describe(self) -> dict:
        # Report only scheme, host and path: query strings can carry keys.
        parts = urlsplit(_ENV_REF.sub("***", self._url))
        return {
            "type": "http",
            "endpoint": f"{parts.scheme}://{parts.netloc}{parts.path}",
            "method": self._method,
            "flagged_path": self._flagged_path,
            "score_path": self._score_path,
            "categories_path": self._categories_path,
            "threshold": self._threshold if not self._flagged_path else None,
        }


def _category_names(value: Any) -> list[str]:
    """Accept ["hate", ...] or {"hate": true, "violence": false, ...}."""
    if isinstance(value, dict):
        return sorted(str(name) for name, on in value.items() if on is True)
    if isinstance(value, list):
        return [str(item) for item in value]
    raise TypeError("categories must be a list or an object of booleans")
