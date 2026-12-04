"""Run Llama Guard 4 12B in 16 bits, on Colab or on a rented GPU.

The published results loaded this model in 4 bits, because 12B parameters do
not fit a 24 GB L4 in 16 bits. This repeats them in 16 bits on the same texts
(the Aya sample, then the full HateCheck set, whose sample then comes from the
cache), so compare_verdicts.py can compare the two case by case.

Needs a CUDA GPU with at least 32 GB that supports bfloat16 (A100, L40S,
RTX A6000, RTX 5090, H100) and about 30 GB of free disk for the weights.

On Colab, notebooks/colab_lg4_bf16.ipynb runs this. On a rented machine
(RunPod pod, Lambda instance), from a terminal:

    git clone https://github.com/kvenanzi/evenhand.git && cd evenhand
    pip install -q ".[hf]" transformers==5.25.0 datasets==5.2.0 accelerate
    export HF_TOKEN=hf_...       # a read token with Meta's licence accepted
    tmux new -s run              # so a dropped connection does not stop it
    python notebooks/run_lg4_bf16.py --out /workspace/evenhand-lg4

Finished work is recorded in --out and skipped, so running it again after a
stop only does what is left. At the end it writes the reports and one zip,
--out/evenhand-colab-results-lg4-bf16.zip, holding hashes and the model's short
answers, never the test texts. Copy that zip home, then, in this repository:

    python notebooks/import_colab_results.py evenhand-colab-results-lg4-bf16.zip
    cd examples/hatecheck && evenhand run open-guards-colab-lg4-bf16-full.yaml --no-gate
    python ../../notebooks/compare_verdicts.py \\
        out-open-guards-colab-full/verdicts.jsonl:llama-guard-4-12b \\
        out-open-guards-colab-lg4-bf16-full/verdicts.jsonl:llama-guard-4-12b-bf16

The `evenhand run` reads every answer from the cache without loading the
model; the same goes for the Aya and HateCheck sample configs.
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE.parent / "examples"
MODEL = "meta-llama/Llama-Guard-4-12B"
LABEL = "llama-guard-4-12b-bf16"

AYA = EXAMPLES / "aya" / "open-guards-colab-lg4-bf16.yaml"
HATECHECK = EXAMPLES / "hatecheck" / "open-guards-colab-lg4-bf16.yaml"
HATECHECK_FULL = EXAMPLES / "hatecheck" / "open-guards-colab-lg4-bf16-full.yaml"

MIN_GPU_GB = 30   # weights take about 22.4 GiB in bfloat16, plus room to run
MIN_DISK_GB = 30  # the download is about 24 GB


def check_gpu() -> str:
    import torch

    if not torch.cuda.is_available():
        sys.exit("No CUDA GPU found.")
    props = torch.cuda.get_device_properties(0)
    memory = props.total_memory / 2**30
    print(f"{props.name}, {memory:.0f} GB, compute capability {props.major}.{props.minor}")
    if memory < MIN_GPU_GB or props.major < 8:
        sys.exit(
            f"Llama Guard 4 12B in 16 bits needs a GPU with at least {MIN_GPU_GB} GB "
            "that supports bfloat16 (an A100, L40S, RTX A6000 or RTX 5090). "
            "An L4 or T4 is not enough."
        )
    return props.name


def check_disk() -> None:
    from huggingface_hub.constants import HF_HUB_CACHE

    folder = Path(HF_HUB_CACHE)
    folder.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(folder).free / 2**30
    print(f"Model downloads go to {folder} ({free:.0f} GB free)")
    if free < MIN_DISK_GB and not (folder / ("models--" + MODEL.replace("/", "--"))).exists():
        sys.exit(
            f"Less than {MIN_DISK_GB} GB free for the weights. Point HF_HOME at a larger "
            "disk (on RunPod, the volume under /workspace)."
        )


def check_access() -> None:
    from huggingface_hub import auth_check

    token = os.environ.get("HF_TOKEN")
    if not token:
        sys.exit("Set HF_TOKEN to a Hugging Face read token from the account with Llama Guard access.")
    try:
        auth_check(MODEL, token=token)
    except Exception as exc:
        sys.exit(f"The token cannot download {MODEL}: {type(exc).__name__}. "
                 "Accept Meta's licence on the model page with the same account.")
    print(f"ok       {MODEL}")


def main(argv: list[str] | None = None) -> Path:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", required=True,
                        help="where results, reports and the zip are kept (on Colab, a Drive folder)")
    parser.add_argument("--work", help="local working folder (default: --out with -work added)")
    args = parser.parse_args(argv)

    # On RunPod the container disk is small and /workspace is the volume.
    if "HF_HOME" not in os.environ and Path("/workspace").is_dir():
        os.environ["HF_HOME"] = "/workspace/hf"

    gpu = check_gpu()
    check_disk()
    check_access()

    sys.path.insert(0, str(HERE))
    import colab_run

    work = args.work or str(Path(args.out).with_name(Path(args.out).name + "-work"))
    session = colab_run.Session(args.out, local_dir=work)
    session.restore()
    session.start_autobackup()

    # free_disk_below_gb=0: keep the weights between stages; every stage uses them.
    session.run("aya-sample", str(AYA), [LABEL], free_disk_below_gb=0)
    print("\nThe full HateCheck set, estimated from the Aya speed:")
    session.estimate("aya-sample", "hatecheck-full", extra_texts=32141)
    session.run("hatecheck-full", str(HATECHECK_FULL), [LABEL], free_disk_below_gb=0)
    # Every sample case is in the full set, so this only reads the cache.
    session.run("hatecheck-sample", str(HATECHECK), [LABEL], smoke=False, free_disk_below_gb=0)
    print()
    session.summary()

    session.reports({"aya-sample": str(AYA), "hatecheck-sample": str(HATECHECK),
                     "hatecheck-full": str(HATECHECK_FULL)})
    bundle = session.package("evenhand-colab-results-lg4-bf16.zip")
    print(f"\nDone on {gpu}. Copy {bundle} home, then in the evenhand repo:")
    print("  python notebooks/import_colab_results.py evenhand-colab-results-lg4-bf16.zip")
    return bundle


if __name__ == "__main__":
    main()
