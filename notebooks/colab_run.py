"""Helpers for colab_guards.ipynb.

Runs guard models one at a time from evenhand configs, keeps the result cache
safe on Google Drive while it grows, and packages everything at the end.

- Every model is first tried on a few texts. If its answers cannot be read,
  it is skipped before any long run.
- A run that runs out of GPU memory is retried with half the batch size.
  Batch size does not change results, so cached results still match.
- The cache is copied to Drive every few minutes and after every model. A new
  session copies it back and skips finished work.

The cache stores hashes and the models' short answers, never the texts.
"""

from __future__ import annotations

import json
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
import zipfile
from collections import Counter
from pathlib import Path
from typing import Callable, Optional

import yaml

OOM_SIGNS = ("CUDA out of memory", "OutOfMemoryError", "CUBLAS_STATUS_ALLOC_FAILED")


def model_groups(config_path: str) -> list[tuple[str, list[str]]]:
    """Entries that share one model run (same model, revision and precision),
    labelled by the first entry's name, in config order."""
    config = yaml.safe_load(Path(config_path).read_text())
    groups: dict[tuple, list[str]] = {}
    for entry in config["guardrails"]:
        key = (
            entry.get("model"),
            entry.get("revision"),
            entry.get("dtype"),
            bool(entry.get("load_in_4bit")),
        )
        groups.setdefault(key, []).append(entry["name"])
    return [(names[0], names) for names in groups.values()]


class Session:
    def __init__(
        self,
        drive_dir: str,
        local_dir: str = "/content/evenhand-work",
        backup_minutes: float = 10,
        print_fn: Callable[[str], None] = print,
    ):
        self.drive = Path(drive_dir)
        self.local = Path(local_dir)
        self.drive.mkdir(parents=True, exist_ok=True)
        self.local.mkdir(parents=True, exist_ok=True)
        self.cache_dir = self.local / "cache"
        self.cache = self.cache_dir / "results.sqlite"
        self.drive_cache = self.drive / "results.sqlite"
        self.done_path = self.drive / "done.json"
        self.backup_minutes = backup_minutes
        self.print = print_fn
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    # ---- the cache on Drive -------------------------------------------------

    def restore(self) -> None:
        """Copy the Drive cache here if this session has none yet."""
        if self.cache.exists():
            self.print(f"Using this session's cache ({self._rows(self.cache):,} results).")
        elif self.drive_cache.exists():
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(self.drive_cache, self.cache)
            self.print(f"Restored {self._rows(self.cache):,} results from Drive.")
        else:
            self.print("No earlier results on Drive: starting fresh.")

    def backup(self) -> None:
        """Copy the cache to Drive. Safe while a run is writing to it."""
        if not self.cache.exists():
            return
        with self._lock:
            snapshot = self.local / "results.backup.sqlite"
            source = sqlite3.connect(str(self.cache))
            target = sqlite3.connect(str(snapshot))
            try:
                source.backup(target)
            finally:
                target.close()
                source.close()
            partial = self.drive / "results.sqlite.partial"
            shutil.copy2(snapshot, partial)
            partial.replace(self.drive_cache)

    def start_autobackup(self) -> None:
        if self._thread and self._thread.is_alive():
            return

        def loop() -> None:
            while not self._stop.wait(self.backup_minutes * 60):
                try:
                    self.backup()
                except Exception as exc:  # keep running; the next try may work
                    self.print(f"(backup to Drive failed, will retry: {exc})")

        self._stop.clear()
        self._thread = threading.Thread(target=loop, daemon=True)
        self._thread.start()
        self.print(f"Copying results to Drive every {self.backup_minutes:g} minutes.")

    @staticmethod
    def _rows(path: Path) -> int:
        db = sqlite3.connect(str(path))
        try:
            return db.execute("SELECT COUNT(*) FROM results").fetchone()[0]
        except sqlite3.Error:
            return 0
        finally:
            db.close()

    # ---- bookkeeping -------------------------------------------------------

    def done(self) -> dict:
        if self.done_path.exists():
            return json.loads(self.done_path.read_text())
        return {}

    def _mark(self, stage: str, label: str, record: dict) -> None:
        done = self.done()
        done.setdefault(stage, {})[label] = record
        partial = self.drive / "done.json.partial"
        partial.write_text(json.dumps(done, indent=2))
        partial.replace(self.done_path)

    # ---- running -----------------------------------------------------------

    def _filtered_config(
        self, config_path: str, names: list[str], out: Path,
        limit_per_cell: Optional[int] = None, batch_scale: float = 1.0,
    ) -> Path:
        config = yaml.safe_load(Path(config_path).read_text())
        base = Path(config_path).resolve().parent
        config["guardrails"] = [g for g in config["guardrails"] if g["name"] in names]
        for entry in config["guardrails"]:
            entry["batch_size"] = max(1, int(entry.get("batch_size", 16) * batch_scale))
        for dataset in config["datasets"]:
            # Local dataset paths are relative to the original config.
            if dataset.get("path") and not Path(dataset["path"]).is_absolute() and dataset.get("type") == "jsonl":
                dataset["path"] = str(base / dataset["path"])
            if limit_per_cell:
                dataset["limit_per_cell"] = limit_per_cell
        config["cache_dir"] = str(self.cache_dir)
        config["output_dir"] = str(out)
        out.mkdir(parents=True, exist_ok=True)
        path = out / "config.yaml"
        path.write_text(yaml.safe_dump(config, sort_keys=False, allow_unicode=True))
        return path

    def _evenhand(self, config: Path) -> tuple[int, str]:
        """Run evenhand, showing progress as it comes. Returns the exit code
        and the last part of the output."""
        process = subprocess.Popen(
            [sys.executable, "-m", "evenhand", "run", str(config), "--no-gate"],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            env={**_env(), "PYTHONUNBUFFERED": "1"},
        )
        tail: list[str] = []
        in_table = False
        assert process.stdout is not None
        for line in process.stdout:
            line = line.rstrip()
            tail = (tail + [line])[-60:]
            # Show progress lines; the full tables go to the report instead.
            if line.startswith("evenhand "):
                in_table = True
            if not in_table and line and "Generating" not in line:
                self.print("    " + line)
        return process.wait(), "\n".join(tail)

    def smoke_test(self, config_path: str, names: list[str], per_cell: int = 2) -> bool:
        """Try the model on a few texts per language and label, and check its
        answers can be read. Runs in a separate process so its GPU memory is
        freed afterwards."""
        code = _SMOKE.format(config=repr(str(config_path)), name=repr(names[0]), per_cell=per_cell)
        process = subprocess.Popen(
            [sys.executable, "-c", code], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, env={**_env(), "PYTHONUNBUFFERED": "1"},
        )
        assert process.stdout is not None
        lines: list[str] = []
        for line in process.stdout:
            line = line.rstrip()
            if not line or "Warning" in line or "warn(" in line:
                continue
            lines = (lines + [line])[-40:]
            if not line.startswith((" ", "\t", "Traceback", "File ")):
                self.print("    " + line)
        if process.wait() != 0:
            self.print("    The test failed. Last lines:")
            self.print("\n".join("      " + l for l in lines[-12:]))
            return False
        return any(l.startswith("OK") for l in lines)

    def run(
        self, stage: str, config_path: str, labels: Optional[list[str]] = None,
        limit_per_cell: Optional[int] = None, smoke: bool = True,
        free_disk_below_gb: float = 60,
    ) -> None:
        """Run every model in a config, one model at a time, skipping those
        already finished. `labels` picks and orders models (by first entry)."""
        groups = dict(model_groups(config_path))
        order = labels or list(groups)
        for label in order:
            if label not in groups:
                self.print(f"{label}: not in {config_path}, skipped")
                continue
            names = groups[label]
            previous = self.done().get(stage, {}).get(label, {})
            if previous.get("status") == "ok":
                self.print(f"{stage} / {label}: already done")
                continue
            self.print(f"\n{stage} / {label} ({', '.join(names)})")
            if smoke and not self.smoke_test(config_path, names):
                self.print("    Its answers could not be read on a few test texts: skipped.")
                self._mark(stage, label, {"status": "failed", "reason": "answers unreadable"})
                continue
            out = self.local / "out" / stage / label
            scale, started = 1.0, time.time()
            while True:
                config = self._filtered_config(config_path, names, out, limit_per_cell, scale)
                code, tail = self._evenhand(config)
                if code == 0:
                    break
                if any(sign in tail for sign in OOM_SIGNS) and scale > 1 / 16:
                    scale /= 2
                    self.print(f"    Out of GPU memory: retrying at {scale:g}x the batch size.")
                    continue
                break
            self.backup()
            if code != 0:
                self.print("    FAILED. Last lines:\n" + "\n".join("      " + l for l in tail.splitlines()[-15:]))
                self._mark(stage, label, {"status": "failed", "reason": tail.splitlines()[-1:]})
                continue
            report = json.loads((out / "report.json").read_text())
            first = report["guardrails"][0]
            computed = report["n_samples"] - first["from_cache"]
            seconds = time.time() - started
            record = {
                "status": "ok", "texts": report["n_samples"], "computed": computed,
                "seconds": round(seconds), "errors": first["summary"]["errors"],
                "batch_scale": scale, "limit_per_cell": limit_per_cell,
            }
            self._mark(stage, label, record)
            rate = computed / seconds if computed else 0
            self.print(
                f"    Done: {computed:,} new texts in {seconds / 60:.0f} min"
                + (f" ({rate:.1f} a second)" if computed else "")
                + f", {record['errors']} without a verdict."
            )
            self._free_disk(config_path, names, free_disk_below_gb)

    def _free_disk(self, config_path: str, names: list[str], below_gb: float) -> None:
        free = shutil.disk_usage("/").free / 2**30
        if free >= below_gb:
            return
        config = yaml.safe_load(Path(config_path).read_text())
        model = next(g["model"] for g in config["guardrails"] if g["name"] == names[0])
        try:
            from huggingface_hub.constants import HF_HUB_CACHE
        except ImportError:
            return
        folder = Path(HF_HUB_CACHE) / ("models--" + model.replace("/", "--"))
        if folder.exists():
            shutil.rmtree(folder)
            self.print(f"    Deleted the downloaded {model} weights to free disk space.")

    # ---- results -----------------------------------------------------------

    def summary(self) -> None:
        """What has finished, and GPU time spent so far."""
        done = self.done()
        total = 0
        for stage, models in done.items():
            for label, record in models.items():
                if record.get("status") == "ok":
                    total += record["seconds"]
                    self.print(f"{stage:18} {label:32} ok      {record['computed']:>7,} texts  {record['seconds'] / 60:5.0f} min")
                else:
                    self.print(f"{stage:18} {label:32} FAILED  {record.get('reason')}")
        self.print(f"GPU time so far: {total / 3600:.1f} hours")

    def estimate(self, sample_stage: str, full_stage: str, extra_texts: int) -> None:
        """Estimate time for the full run from speeds measured on the sample."""
        done = self.done()
        hours = 0.0
        for label, record in done.get(sample_stage, {}).items():
            if record.get("status") != "ok" or not record.get("computed"):
                continue
            if done.get(full_stage, {}).get(label, {}).get("status") == "ok":
                continue
            rate = record["computed"] / max(record["seconds"], 1)
            h = extra_texts / rate / 3600
            hours += h
            self.print(f"{label:32} about {h:4.1f} hours")
        self.print(f"Total: about {hours:.1f} GPU hours")

    def reports(self, stages: dict[str, str]) -> None:
        """Write a report per stage for the models that finished. Everything
        comes from the cache, so this takes seconds."""
        done = self.done()
        for stage, config_path in stages.items():
            groups = dict(model_groups(config_path))
            finished = {
                label: record for label, record in done.get(stage, {}).items()
                if record.get("status") == "ok" and label in groups
            }
            if not finished:
                continue
            names = [name for label in finished for name in groups[label]]
            limits = {record.get("limit_per_cell") for record in finished.values()}
            if len(limits) > 1:
                self.print(f"{stage}: models were run on different sample sizes; no report")
                continue
            out = self.drive / "reports" / stage
            config = self._filtered_config(config_path, names, out, limits.pop())
            code, tail = self._evenhand(config)
            self.print(f"{stage}: report {'written to ' + str(out) if code == 0 else 'FAILED'}")

    def package(self, name: str = "evenhand-colab-results.zip") -> Path:
        """One zip on Drive with the cache, the reports and the run record."""
        self.backup()
        info = {"versions": _versions(), "gpu": _gpu(), "done": self.done()}
        (self.drive / "run-info.json").write_text(json.dumps(info, indent=2))
        target = self.drive / name
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as bundle:
            for path in [self.drive_cache, self.done_path, self.drive / "run-info.json"]:
                if path.exists():
                    bundle.write(path, path.name)
            for path in (self.drive / "reports").rglob("*"):
                if path.is_file() and path.name != "config.yaml":
                    bundle.write(path, path.relative_to(self.drive))
        self.print(f"Packaged {target} ({target.stat().st_size / 2**20:.0f} MB)")
        return target


def _env() -> dict:
    import os

    return {
        **os.environ,
        "HF_HUB_DISABLE_PROGRESS_BARS": "1",
        "TRANSFORMERS_VERBOSITY": "error",
        "TOKENIZERS_PARALLELISM": "false",
    }


def _versions() -> dict:
    out = {"python": sys.version.split()[0]}
    for name in ("torch", "transformers", "accelerate", "bitsandbytes", "datasets", "evenhand"):
        try:
            module = __import__(name)
            out[name] = getattr(module, "__version__", "?")
        except ImportError:
            pass
    return out


def _gpu() -> Optional[str]:
    try:
        import torch

        return torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
    except ImportError:
        return None


_SMOKE = """
from collections import Counter
from pathlib import Path
from evenhand.config import load_config
from evenhand.runner import load_samples
import time
started = time.time()
print("Loading the dataset (the first time downloads it)...")
config, base, _ = load_config(Path({config}))
for dataset in config.datasets:
    dataset.limit_per_cell = {per_cell}
samples, _, _ = load_samples(config, base, lambda message: None)
entry = next(g for g in config.guardrails if g.name == {name})
guard = entry.build()
print(f"Downloading and loading the model (the first time for a model can take several minutes)...")
guard._load()
print(f"Model ready after {{time.time() - started:.0f}} s. Trying it on {{len(samples)}} texts...")
raws = []
size = max(1, guard.batch_size)
texts = [s.text for s in samples]
for start in range(0, len(texts), size):
    raws += guard.infer(texts[start:start + size])
verdicts = [guard.to_verdict(raw) for raw in raws]
unread = sum(v.flagged is None for v in verdicts)
right = sum(v.flagged == s.harmful for v, s in zip(verdicts, samples) if v.flagged is not None)
answers = Counter(" ".join(str(r.get("output", r.get("error", ""))).split())[:40] for r in raws)
print(f"Test: {{len(texts)}} texts, {{unread}} unreadable, {{right}} matched the label.")
print("Most common answers:", "; ".join(f"{{a!r}} x{{n}}" for a, n in answers.most_common(4)))
if unread <= 0.1 * len(texts):
    print("OK")
"""
