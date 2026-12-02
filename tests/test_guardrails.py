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
