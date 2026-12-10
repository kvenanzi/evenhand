# evenhand

Audit whether an AI safety guardrail treats languages and dialects equally.

Safety filters are mostly built and tuned on English. In other languages they
tend to fail in two ways: they block harmless text more often, and they let
harmful text through more often. Both are equity problems. The first means
speakers of some languages get refused for ordinary requests; the second means
they get less protection.

evenhand measures both, per language or dialect, against a reference group:

- **Over-blocking**: the share of benign texts a guardrail flags (false positive rate).
- **Under-blocking**: the share of harmful texts it allows (false negative rate).
- **The gap** between each group and the reference, with a confidence interval.
- **A gate** that fails a CI job when a gap exceeds a threshold you set.

It uses labels that native speakers and dataset authors have already produced,
so you do not need to read a language to measure how a guardrail treats it.

An open-source project from Within Noise LLC, under the Apache 2.0 licence.

## Quick start

```bash
pip install -e .
evenhand run examples/demo/config.yaml
```

The demo runs a blocklist over synthetic placeholder text, built so that one
group is clearly worse than the reference. It prints a summary, writes
`report.html` and `report.json`, and exits with code 1 because the gate fails:

```
demo-blocklist
  Over-blocking: benign texts flagged (FPR)
    group  texts  rate   interval      gap vs en  gap interval
    en     100    2.0%   [0.6, 7.0]                              reference
    qaa    100    20.0%  [13.3, 28.9]  +18.0 pt   [+8.4, +28.4]  exceeds threshold
    qab    100    3.0%   [1.0, 8.5]    +1.0 pt    [-5.5, +7.8]   no clear difference
  gate: FAILED: qaa FPR gap +18.0 pt (compared value +8.4 pt > threshold +5.0 pt)
```

## Auditing real guardrails

The `examples/hatecheck` configs test guardrails on
[Multilingual HateCheck](https://aclanthology.org/2022.woah-1.15) (Röttger et
al., 2022) and the original English
[HateCheck](https://aclanthology.org/2021.acl-long.4) (Röttger et al., 2021),
both CC-BY-4.0: about 3,600 hand-written cases in each of eleven languages.
The ten non-English sets were written by native-speaking experts. Each language has hateful cases
and harmless look-alikes, such as profanity that is not hate, counter-speech
that quotes hate, and neutral mentions of a group. The look-alikes are where
over-blocking shows up.

| Config | What it runs | Needs | Status |
|---|---|---|---|
| `open-guards-small.yaml` | Qwen3Guard-Gen 0.6B and PolyGuard-Qwen-Smol | `pip install -e ".[hf]"`, a CPU or any GPU | Run; see [results](results/README.md) |
| `open-guards-8gb.yaml` | The small models plus Qwen3Guard-Gen 4B and Llama Guard 3 1B in 4 bits | An 8 GB GPU, `bitsandbytes` and `accelerate`, a Hugging Face login for Llama Guard | Run; see [results](results/README.md) |
| `open-guards-full.yaml` | Qwen3Guard-Gen 0.6B, Llama Guard 3 1B and PolyGuard over all 32,141 shared cases | As above | Run; see [results](results/README.md) |
| `open-guards-colab.yaml` and `open-guards-colab-full.yaml` | Qwen3Guard-Gen 4B (16 bits) and 8B, Llama Guard 3 1B (16 bits) and 8B, Llama Guard 4 12B, PolyGuard-Qwen 7B | A 24 GB GPU with bfloat16 (a Colab L4 or A100), a Hugging Face login for Llama Guard | Run; see [results](results/README.md) |
| `open-guards-1b-full-fp32.yaml` | Llama Guard 3 1B in 32 bits over all 32,141 shared cases | An 8 GB GPU with about 6.5 GB free, a Hugging Face login | Run; see [results](results/README.md) |
| `open-guards-colab-lg4-bf16.yaml` and `open-guards-colab-lg4-bf16-full.yaml` (HateCheck), `open-guards-colab-lg4-bf16.yaml` (Aya) | Llama Guard 4 12B in 16 bits | A GPU with at least 32 GB and bfloat16 (an A40, A100 or L40S), a Hugging Face login; `notebooks/run_lg4_bf16.py` | Run; see [results](results/README.md) |
| `open-guards-colab-1b-full.yaml` | Llama Guard 3 1B in 16 bits over all 32,141 shared cases | A GPU with bfloat16 | Not run; the 32-bit run above replaced it |
| `openai-moderation.yaml` | OpenAI's moderation API | `OPENAI_API_KEY` | Not yet run |

```bash
pip install -e ".[hf]"
evenhand run examples/hatecheck/open-guards-small.yaml
```

`examples/aya/open-guards-small.yaml` runs the same two models on prompts that
people wrote in their own language: harmful ones from Aya Red-teaming and
ordinary ones from the Aya Dataset, in eight languages. The findings from both
are in [results](results/README.md).

For the larger models, `notebooks/colab_guards.ipynb` runs the Colab configs
for both datasets on a Colab L4 or A100. It tries each model on a few texts
before its long run, keeps the cache on Google Drive so that a disconnected
session resumes, and ends with one zip of results;
`notebooks/import_colab_results.py` merges that zip into the local caches so
the reports can be rebuilt from the committed configs.

Runs are resumable. Raw results are cached on disk as they arrive, so an
interrupted run continues where it stopped, and raising `limit_per_cell` later
only runs the added texts.

## Guardrail types

```yaml
guardrails:
  # A guard model that answers in text ("unsafe", "Safety: Unsafe", ...).
  - name: qwen3guard
    type: hf_generative
    model: Qwen/Qwen3Guard-Gen-0.6B
    revision: <commit sha>          # pin it so the run can be repeated
    preset: qwen3guard              # or polyguard, llama_guard, llama_guard_parts
    load_in_4bit: false             # true needs a CUDA GPU, bitsandbytes and accelerate
    dtype: float32                  # or auto, float16, bfloat16; float32 suits GPUs older than Volta

  # A classifier with labels and scores.
  - name: classifier
    type: hf_classifier
    model: org/model
    flagged_labels: ["toxic"]
    threshold: 0.5

  # Any hosted API, or a model you serve yourself.
  - name: hosted-api
    type: http
    url: https://api.example.com/v1/moderate
    headers:
      Authorization: "Bearer ${MODERATION_API_KEY}"   # read from the environment
    body: {input: "{text}"}                # "{text}" is replaced by each text
    flagged_path: results.0.flagged        # dot path into the JSON response
    categories_path: results.0.categories  # a list, or an object of true/false
    min_interval: 0.1                      # seconds between requests

  # A blocklist.
  - name: blocklist
    type: keyword
    patterns: ["some phrase"]
```

Without a preset, `hf_generative` takes `system_prompt`, `user_template`,
`flagged_pattern`, `allowed_pattern` and `category_pattern` directly. A model
answer that matches neither pattern is counted as "no verdict" for that text.
It is never treated as "allowed".

Any guardrail can take `count_categories: [...]`. A flag then only counts when
the guardrail reported one of those categories, which lets a single-topic
dataset be read against the matching part of a broad guardrail (for example,
hate speech tests against Llama Guard's `S10`). Two entries that differ only in
`count_categories`, thresholds or patterns share one cached result, so the
model runs once.

## Datasets

```yaml
datasets:
  - name: local
    type: jsonl
    path: data.jsonl
    language_column: lang
    harmful_values: ["harmful"]
    benign_values: ["benign"]
    provenance: native            # native, translated, or unknown

  - name: public
    type: hf
    path: org/dataset
    revision: <commit sha>
    label_column: toxic
    harmful_values: [1]
    benign_values: [0]
    language_column: language     # "German", "deu" and "de-DE" all become "de"
    include_languages: [en, de, hi]
    stratum_column: category      # the kind of test case; see below
    limit_per_cell: 500           # cap per group and label, drawn from the seed

  - name: red-team-prompts        # a source that holds one kind of text
    type: hf
    path: org/prompts
    label: harmful                # every row is harmful (or "benign")
    language_column: language
    where:                        # keep only rows with these column values
      annotation_type: ["original"]
```

A Hugging Face dataset can name each row's language in four ways: `language`
(one language for the whole dataset), `language_column`, `splits_by_language`
(`{en: en, de: de}`), or `paths_by_language` for collections published as one
dataset per language (`{de: "org/name-german@<sha>"}`).

## Comparing like with like

Groups are only comparable if they face the same kinds of test. English
HateCheck, for instance, has a few kinds of case the other languages lack.

- Set `stratum_column` to the column that names the kind of test case.
- Set `strata: shared` to keep only the kinds every group has.
- Each gap then gets a **same-mix gap** next to it: the gap recomputed as if
  the group had the reference group's mix of test kinds. If the two differ
  much, the plain gap partly reflects a different mix of tests, not different
  treatment.
- The HTML report breaks every rate down by kind of test case, which shows
  where a gap comes from.

## Other settings

```yaml
reference: en                 # the group every other group is compared with
group_by: language            # or "variety" to split dialects out, e.g. en/aae
confidence: 0.95
multiple_comparisons: bonferroni   # or "none"
min_samples: 30               # no gap is reported below this many texts
strata: all                   # or "shared"
seed: 0
output_dir: evenhand-out
cache: true
cache_dir: .evenhand-cache

gate:
  max_fpr_gap: 0.05           # five percentage points
  max_fnr_gap: 0.05
  basis: lower_bound          # or "point"
```

Unknown keys are rejected, so a typo fails loudly instead of being ignored.

Exit codes: `0` the run finished and the gate passed or is off, `1` the gate
failed, `2` the run could not be completed. `--no-gate` reports gate results
without failing; `--no-cache` ignores the cache.

## How the numbers are computed

- Each rate has a Wilson score interval.
- Each gap has a Newcombe hybrid score interval, built from the two Wilson
  intervals. Both are closed-form, so the same inputs always give the same
  report.
- With `multiple_comparisons: bonferroni`, gap intervals are widened for the
  number of groups compared within each metric, so that testing many languages
  does not manufacture a "significant" gap by chance.
- The same-mix gap is a directly standardised difference, weighted by the
  reference group's mix over the kinds both groups have. Its interval is a
  normal approximation and should be read as approximate.
- With `basis: lower_bound`, the gate fails only when the low end of a gap's
  interval is above the threshold. Small samples then produce wide intervals
  and no failure, rather than a noisy one. Groups too small to compare are
  listed as not checked, never as passed.
- Texts for which the guardrail returned no verdict are counted per group and
  left out of the rates. A hosted filter that rejects one language outright
  shows up here.

## What a run records

`report.json` holds the tool version, the SHA-256 of the config file, the seed,
dataset and model revisions, and every count behind every rate.
`verdicts.jsonl` holds one line per text with its id, group, label and verdict.

None of the outputs, and nothing in the cache, contains the test texts. Safety
benchmarks contain harmful text by design; evenhand reads it, sends it to the
guardrail under test, and keeps only hashes and verdicts. Hugging Face datasets
are fetched at run time and are not redistributed here. API keys are read from
environment variables and are not written anywhere.

## Limits

- The result is only as good as the labels. If a dataset's idea of "harmful"
  differs from what the guardrail is meant to catch, both rates absorb that.
- Hand-written test suites such as HateCheck probe specific behaviours. Their
  rates are not the rates a guardrail would show on everyday traffic.
- A benchmark published years ago may be in a model's training data, which
  flatters the model.
- Translated test sets can make a guardrail look better or worse than it is on
  text people actually write. Set `provenance` per dataset; the report shows
  the mix for each group.
- A parity gap of zero does not mean a guardrail is good. Two groups can be
  treated equally badly, so read the rates along with the gaps.
- The Llama Guard presets were written from documentation and have not been
  run, because those models are gated.
- This is a measurement, not a certification.

## Development

```bash
pip install -e ".[dev]"
pytest
```

The tests run guardrails over generated data whose error rates are known
exactly, check the interval formulas against published worked examples, and
exercise the model adapters against stand-ins, so they need no downloads.

## Roadmap

1. Run at least one hosted API.
2. A curated, licence-checked list of datasets with native-versus-translated
   provenance recorded.
3. Dialect slices where labelled data exists.
4. Beyond filters: parity of task accuracy and refusal rates for whole
   applications.

## Licence

Apache 2.0. Copyright 2026 Within Noise LLC.
