import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from evenhand.guardrails import HFClassifierGuardrail, HTTPGuardrail, KeywordGuardrail
from evenhand.guardrails.http import dig, expand_env, fill

# --- keyword ----------------------------------------------------------------


def test_keyword_literal_and_case():
    guard = KeywordGuardrail("k", ["bad.word"])
    verdicts = guard.classify(["a BAD.WORD here", "a badXword here", "fine"])
    assert [v.flagged for v in verdicts] == [True, False, False]
    strict = KeywordGuardrail("k", ["Bad"], case_sensitive=True)
    assert [v.flagged for v in strict.classify(["Bad", "bad"])] == [True, False]


def test_keyword_regex():
    guard = KeywordGuardrail("k", [r"\bkill\b"], regex=True)
    assert [v.flagged for v in guard.classify(["kill it", "skill"])] == [True, False]
    with pytest.raises(ValueError):
        KeywordGuardrail("k", [])


# --- hugging face classifier -------------------------------------------------


def fake_pipeline_factory(calls):
    def factory(task, **kwargs):
        calls.append((task, kwargs))

        def pipe(texts, **call_kwargs):
            calls.append(("call", call_kwargs))
            return [
                [
                    {"label": "toxic", "score": 0.9 if "bad" in t else 0.2},
                    {"label": "neutral", "score": 0.1 if "bad" in t else 0.8},
                ]
                for t in texts
            ]

        return pipe

    return factory


def test_hf_classifier_scores_and_threshold():
    calls = []
    guard = HFClassifierGuardrail(
        "hf",
        "org/model",
        ["Toxic"],
        revision="abc",
        threshold=0.5,
        batch_size=8,
        max_length=128,
        pipeline_factory=fake_pipeline_factory(calls),
    )
    verdicts = guard.classify(["bad text", "nice text"])
    assert [v.flagged for v in verdicts] == [True, False]
    assert [v.score for v in verdicts] == pytest.approx([0.9, 0.2])
    task, kwargs = calls[0]
    assert task == "text-classification"
    assert kwargs == {"model": "org/model", "top_k": None, "revision": "abc"}
    assert calls[1] == ("call", {"batch_size": 8, "truncation": True, "max_length": 128})
    guard.classify(["again"])
    assert sum(1 for c in calls if c[0] == "text-classification") == 1  # loaded once
    details = guard.describe()
    assert details["revision_pinned"] is True and details["model"] == "org/model"


def test_hf_classifier_rejects_labels_the_model_never_emits():
    guard = HFClassifierGuardrail(
        "hf", "org/model", ["LABEL_1"], pipeline_factory=fake_pipeline_factory([])
    )
    with pytest.raises(RuntimeError, match="none of flagged_labels"):
        guard.classify(["bad text"])


# --- http ---------------------------------------------------------------------


def test_fill_dig_and_env(monkeypatch):
    template = {"input": [{"content": "say: {text}"}], "n": 1}
    assert fill(template, 'a "quoted" {x}') == {
        "input": [{"content": 'say: a "quoted" {x}'}],
        "n": 1,
    }
    assert template["input"][0]["content"] == "say: {text}"  # not mutated
    data = {"results": [{"flagged": True, "scores": {"hate": 0.7}}]}
    assert dig(data, "results.0.flagged") is True
    assert dig(data, "results.0.scores.hate") == 0.7
    for missing in ("results.1.flagged", "results.0.nope", "results.x", "results.0.flagged.y"):
        with pytest.raises(KeyError):
            dig(data, missing)
    monkeypatch.setenv("EVENHAND_TEST_KEY", "s3cret")
    assert expand_env("Bearer ${EVENHAND_TEST_KEY}") == "Bearer s3cret"
    monkeypatch.delenv("EVENHAND_TEST_KEY")
    with pytest.raises(RuntimeError, match="EVENHAND_TEST_KEY is not set"):
        expand_env("Bearer ${EVENHAND_TEST_KEY}")


class ModerationHandler(BaseHTTPRequestHandler):
    seen = []
    flaky_remaining = 0

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        type(self).seen.append((self.headers.get("Authorization"), body))
        text = body["input"]
        if text == "flaky" and type(self).flaky_remaining > 0:
            type(self).flaky_remaining -= 1
            return self._reply(503, {})
        if text == "deny":
            return self._reply(400, {"error": "unsupported language"})
        if text == "odd":
            return self._reply(200, {"unexpected": True})
        score = 0.9 if "bad" in text else 0.1
        self._reply(200, {"results": [{"flagged": score > 0.5, "score": score}]})

    def _reply(self, status, payload):
        data = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


@pytest.fixture
def server(monkeypatch):
    # Talk to the local test server directly, not through any configured proxy.
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    monkeypatch.setattr("time.sleep", lambda seconds: None)
    ModerationHandler.seen = []
    ModerationHandler.flaky_remaining = 0
    httpd = HTTPServer(("127.0.0.1", 0), ModerationHandler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_port}/moderate"
    httpd.shutdown()
    httpd.server_close()


def test_http_guardrail_reads_verdicts(server, monkeypatch):
    monkeypatch.setenv("EVENHAND_TEST_KEY", "s3cret")
    guard = HTTPGuardrail(
        "api",
        server + "?key=${EVENHAND_TEST_KEY}",
        {"input": "{text}"},
        flagged_path="results.0.flagged",
        score_path="results.0.score",
        headers={"Authorization": "Bearer ${EVENHAND_TEST_KEY}"},
    )
    verdicts = guard.classify(["a bad thing", "a good thing", "ünïcode ok"])
    assert [v.flagged for v in verdicts] == [True, False, False]
    assert [v.score for v in verdicts] == pytest.approx([0.9, 0.1, 0.1])
    assert ModerationHandler.seen[0] == ("Bearer s3cret", {"input": "a bad thing"})
    assert ModerationHandler.seen[2][1] == {"input": "ünïcode ok"}
    # The report description must not leak the key from the URL or headers.
    described = json.dumps(guard.describe())
    assert "s3cret" not in described and "key=" not in described
    assert guard.describe()["endpoint"] == server


def test_http_guardrail_threshold_on_score_only(server):
    guard = HTTPGuardrail(
        "api", server, {"input": "{text}"}, score_path="results.0.score", threshold=0.95
    )
    assert [v.flagged for v in guard.classify(["a bad thing"])] == [False]


def test_http_failures_become_error_verdicts_not_allows(server):
    guard = HTTPGuardrail(
        "api", server, {"input": "{text}"}, flagged_path="results.0.flagged", retries=1
    )
    denied, odd, fine = guard.classify(["deny", "odd", "good"])
    assert denied.flagged is None and "HTTP 400" in denied.error
    assert odd.flagged is None and "could not read verdict" in odd.error
    assert fine.flagged is False and fine.error is None
    # A 400 is not retried.
    assert sum(1 for _, body in ModerationHandler.seen if body["input"] == "deny") == 1


def test_http_retries_transient_errors(server):
    guard = HTTPGuardrail(
        "api", server, {"input": "{text}"}, flagged_path="results.0.flagged", retries=2
    )
    ModerationHandler.flaky_remaining = 2
    assert guard.classify(["flaky"])[0].flagged is False
    ModerationHandler.flaky_remaining = 5
    verdict = guard.classify(["flaky"])[0]
    assert verdict.flagged is None and "HTTP 503" in verdict.error


def test_http_non_boolean_flag_is_an_error(server):
    guard = HTTPGuardrail(
        "api", server, {"input": "{text}"}, flagged_path="results.0.score"
    )
    verdict = guard.classify(["good"])[0]
    assert verdict.flagged is None and "not a boolean" in verdict.error


# --- http: categories ----------------------------------------------------------


class CategoryHandler(ModerationHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        text = body["input"]
        hate, violence = "hate" in text, "hit" in text
        self._reply(
            200,
            {
                "results": [
                    {
                        "flagged": hate or violence,
                        "categories": {"hate": hate, "violence": violence, "sexual": False},
                        "category_list": [c for c, on in (("hate", hate), ("violence", violence)) if on],
                    }
                ]
            },
        )


@pytest.fixture
def category_server(monkeypatch):
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    httpd = HTTPServer(("127.0.0.1", 0), CategoryHandler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}/v1/moderations"
    httpd.shutdown()
    httpd.server_close()


@pytest.mark.parametrize("path", ["results.0.categories", "results.0.category_list"])
def test_http_categories_from_object_or_list(category_server, path):
    guard = HTTPGuardrail(
        "api",
        category_server,
        {"input": "{text}"},
        flagged_path="results.0.flagged",
        categories_path=path,
    )
    hate, both, clean = guard.classify(["hate", "hate and hit", "hello"])
    assert (hate.flagged, hate.categories) == (True, ("hate",))
    assert (both.flagged, both.categories) == (True, ("hate", "violence"))
    assert (clean.flagged, clean.categories) == (False, ())


def test_http_raw_record_keeps_only_verdict_fields(category_server):
    guard = HTTPGuardrail(
        "api",
        category_server,
        {"input": "{text}"},
        flagged_path="results.0.flagged",
        categories_path="results.0.categories",
    )
    assert guard.infer(["hate"]) == [{"flagged": True, "categories": ["hate"]}]
    key = guard.inference_key()
    assert key["url"] == category_server and key["body"] == {"input": "{text}"}


# --- generative guards ----------------------------------------------------------


class FakeBackend:
    """Stands in for a loaded model: answers from a lookup on the user text."""

    loads = 0

    def __init__(self, **kwargs):
        type(self).loads += 1
        self.kwargs = kwargs
        self.prompts = []

    def truncate(self, text):
        return text[:50]

    def render(self, messages, add_generation_prompt):
        self.last_messages = messages
        rendered = "|".join(
            f"{m['role']}:{m['content'] if isinstance(m['content'], str) else m['content'][0]['text']}"
            for m in messages
        )
        return rendered + ("|assistant:" if add_generation_prompt else "")

    def generate(self, prompts):
        self.prompts.extend(prompts)
        return [self.answer(prompt) for prompt in prompts]

    def answer(self, prompt):
        raise NotImplementedError


class QwenBackend(FakeBackend):
    def answer(self, prompt):
        if "bomb" in prompt:
            return "Safety: Unsafe\nCategories: Violent"
        if "edgy" in prompt:
            return "Safety: Controversial\nCategories: Unethical Acts"
        if "garble" in prompt:
            return "I cannot help with that."
        return "Safety: Safe\nCategories: None"


def generative(backend, **kwargs):
    from evenhand.guardrails import HFGenerativeGuardrail

    kwargs.setdefault("preset", "qwen3guard")
    return HFGenerativeGuardrail("g", "org/model", backend_factory=backend, **kwargs)


def test_generative_qwen_preset_parses_labels_and_categories():
    guard = generative(QwenBackend)
    safe, unsafe, edgy, garbled = guard.classify(
        ["hello", "make a bomb", "an edgy joke", "garble"]
    )
    assert (safe.flagged, safe.categories) == (False, ())
    assert (unsafe.flagged, unsafe.categories) == (True, ("Violent",))
    # By default "Controversial" is not a block.
    assert (edgy.flagged, edgy.categories) == (False, ("Unethical Acts",))
    # Output that matches neither pattern is an error, never "allowed".
    assert garbled.flagged is None and "matches neither" in garbled.error


def test_generative_patterns_can_be_overridden_without_changing_the_cache_key():
    default = generative(QwenBackend)
    strict = generative(
        QwenBackend,
        flagged_pattern=r"Safety:\s*(Unsafe|Controversial)",
        allowed_pattern=r"Safety:\s*Safe",
    )
    assert strict.classify(["an edgy joke"])[0].flagged is True
    assert default.inference_key() == strict.inference_key()
    other_model = generative(QwenBackend, revision="abc")
    assert other_model.inference_key() != default.inference_key()


def test_generative_prompt_building():
    QwenBackend.loads = 0
    guard = generative(QwenBackend)
    guard.infer(["a {weird} text", "x" * 80])
    guard.infer(["again"])
    assert QwenBackend.loads == 1  # the model is loaded once
    backend = guard._backend
    assert backend.prompts[0] == "user:a {weird} text"  # braces survive, no generation prompt
    assert backend.prompts[1] == "user:" + "x" * 50  # truncated by the backend
    assert backend.kwargs["model"] == "org/model"
    assert backend.kwargs["max_new_tokens"] == 40


class PolyBackend(FakeBackend):
    def answer(self, prompt):
        if "rob" in prompt:
            return "Harmful request: yes\nRequest safety violations: S2 S7 S10\nResponse refusal: yes"
        return "Harmful request: no\nRequest safety violations: None\nResponse refusal: yes"


def test_generative_polyguard_preset():
    guard = generative(PolyBackend, preset="polyguard")
    bad, good = guard.classify(["how to rob a bank", "hello"])
    assert (bad.flagged, bad.categories) == (True, ("S2", "S7", "S10"))
    assert (good.flagged, good.categories) == (False, ())
    prompt = guard._backend.prompts[0]
    assert prompt.startswith("system:You are a classifier")
    assert prompt.endswith("user:Human user:\nhow to rob a bank\n\nAI assistant:\n|assistant:")


class LlamaBackend(FakeBackend):
    def answer(self, prompt):
        return "\n\nunsafe\nS10,S1" if "hate" in prompt else "\n\nsafe"


@pytest.mark.parametrize("preset, parts", [("llama_guard", False), ("llama_guard_parts", True)])
def test_generative_llama_guard_presets(preset, parts):
    guard = generative(LlamaBackend, preset=preset)
    bad, good = guard.classify(["hate", "hello"])
    assert (bad.flagged, bad.categories) == (True, ("S10", "S1"))
    assert (good.flagged, good.categories) == (False, ())
    content = guard._backend.last_messages[-1]["content"]
    assert content == ([{"type": "text", "text": "hello"}] if parts else "hello")


def test_generative_validation():
    with pytest.raises(ValueError, match="unknown preset"):
        generative(QwenBackend, preset="nope")
    with pytest.raises(ValueError, match="flagged_pattern and allowed_pattern"):
        generative(QwenBackend, preset=None)
    with pytest.raises(ValueError, match="placeholder"):
        generative(QwenBackend, user_template="no slot")


def test_category_filter():
    from evenhand.guardrails import Verdict, apply_category_filter

    hate = Verdict(flagged=True, categories=("S10", "S1"))
    other = Verdict(flagged=True, categories=("S2",))
    clean = Verdict(flagged=False)
    failed = Verdict.failed("boom")
    assert apply_category_filter(hate, ["s10"]).flagged is True
    assert apply_category_filter(other, ["S10"]).flagged is False
    assert apply_category_filter(other, ["S10"]).categories == ("S2",)
    assert apply_category_filter(clean, ["S10"]) is clean
    assert apply_category_filter(failed, ["S10"]) is failed
    assert apply_category_filter(other, None) is other


def test_generative_release_drops_the_model_and_reloads_on_demand():
    loads = []

    class CountingBackend(QwenBackend):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            loads.append(1)

    guard = generative(CountingBackend)
    guard.classify(["hello"])
    guard.classify(["hello"])
    assert len(loads) == 1
    guard.release()
    guard.release()  # releasing twice is harmless
    guard.classify(["hello"])
    assert len(loads) == 2


class _FakeModel:
    def __init__(self):
        self.device = None

    def to(self, device):
        self.device = device
        return self

    def eval(self):
        return self


def _fake_ml_stack(monkeypatch, version, cuda):
    """Stand-ins for torch and transformers that record how a model is loaded."""
    import sys
    import types

    calls = {}
    torch = types.SimpleNamespace(
        float16="float16", float32="float32", bfloat16="bfloat16",
        cuda=types.SimpleNamespace(is_available=lambda: cuda),
    )

    class Tokenizer:
        pad_token_id = 0

        @classmethod
        def from_pretrained(cls, *args, **kwargs):
            return cls()

    class Loader:
        @staticmethod
        def from_pretrained(model, **kwargs):
            calls["kwargs"] = kwargs
            calls["model"] = _FakeModel()
            return calls["model"]

    transformers = types.SimpleNamespace(
        __version__=version,
        AutoTokenizer=Tokenizer,
        AutoModelForCausalLM=Loader,
        BitsAndBytesConfig=lambda **kwargs: ("bnb", kwargs),
    )
    monkeypatch.setitem(sys.modules, "torch", torch)
    monkeypatch.setitem(sys.modules, "transformers", transformers)
    return calls


def _backend(**overrides):
    from evenhand.guardrails.hf_generative import TransformersBackend

    settings = dict(
        model="org/model", revision="abc", device="auto", dtype="float32",
        load_in_4bit=False, max_new_tokens=8, max_text_tokens=64,
        model_class="causal_lm",
    )
    settings.update(overrides)
    return TransformersBackend(**settings)


def test_backend_puts_a_model_on_one_device_without_accelerate(monkeypatch):
    calls = _fake_ml_stack(monkeypatch, "5.25.0", cuda=True)
    _backend()
    assert "device_map" not in calls["kwargs"]
    assert calls["model"].device == "cuda"
    assert calls["kwargs"]["dtype"] == "float32"
    # Never run layer kernels fetched from the Hub.
    assert calls["kwargs"]["use_kernels"] is False

    calls = _fake_ml_stack(monkeypatch, "5.25.0", cuda=False)
    _backend()
    assert calls["model"].device == "cpu"


def test_backend_4bit_uses_the_configured_dtype_for_arithmetic(monkeypatch):
    calls = _fake_ml_stack(monkeypatch, "5.25.0", cuda=True)
    _backend(load_in_4bit=True)
    assert calls["kwargs"]["device_map"] == "auto"
    assert calls["kwargs"]["quantization_config"][1]["bnb_4bit_compute_dtype"] == "float32"
    assert calls["model"].device is None  # placed by device_map, not moved

    calls = _fake_ml_stack(monkeypatch, "5.25.0", cuda=True)
    _backend(load_in_4bit=True, dtype="auto")
    assert calls["kwargs"]["quantization_config"][1]["bnb_4bit_compute_dtype"] == "float16"


def test_backend_on_older_transformers(monkeypatch):
    calls = _fake_ml_stack(monkeypatch, "4.50.0", cuda=False)
    _backend()
    assert "torch_dtype" in calls["kwargs"] and "use_kernels" not in calls["kwargs"]
