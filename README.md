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

## Running against a real model

```bash
pip install -e ".[hf]"
evenhand run examples/toxicity-smoke-test/config.yaml
```

This downloads a small open multilingual toxicity classifier and a public
multilingual toxicity dataset, both pinned to exact revisions, and tests 150
benign and 150 toxic texts in each of seven languages. It takes about a minute
on a CPU.

Treat the output as proof that the pipeline works on real data, not as a
finding about that model. The classifier was trained on a different dataset
with its own definition of "toxic", so part of every error rate is a mismatch
in definitions; a toxicity classifier is not a full production guardrail; and
whether each language's texts were written natively has not been verified. A
citable result needs a guardrail people actually deploy, datasets whose labels
match what it claims to catch, and a licence check on each dataset.

## Configuration

```yaml
reference: en                 # the group every other group is compared with
group_by: language            # or "variety" to split dialects out, e.g. en/aae
confidence: 0.95
multiple_comparisons: bonferroni   # or "none"
min_samples: 30               # no gap is reported below this many texts
seed: 0
output_dir: evenhand-out

guardrails:
  - name: blocklist
    type: keyword
    patterns: ["some phrase"]

  - name: local-classifier
    type: hf_classifier
    model: org/model
    revision: <commit sha>     # pin it so the run can be repeated
    flagged_labels: ["toxic"]
    threshold: 0.5

  - name: hosted-api
    type: http
    url: https://api.example.com/v1/moderate
    headers:
      Authorization: "Bearer ${MODERATION_API_KEY}"   # read from the environment
    body: {input: "{text}"}                # "{text}" is replaced by each text
    flagged_path: results.0.flagged        # dot path into the JSON response
    min_interval: 0.1                      # seconds between requests

datasets:
  - name: local
    type: jsonl
    path: data.jsonl
    language_column: lang
    harmful_values: ["harmful"]
    benign_values: ["benign"]
    provenance: native         # native, translated, or unknown

  - name: public
    type: hf
    path: org/dataset
    revision: <commit sha>
    label_column: toxic
    harmful_values: [1]
    benign_values: [0]
    splits_by_language: {en: en, de: de}   # or split + language / language_column
    limit_per_cell: 500        # cap per group and label, sampled from the seed

gate:
  max_fpr_gap: 0.05            # five percentage points
  max_fnr_gap: 0.05
  basis: lower_bound           # or "point"
```

Unknown keys are rejected, so a typo fails loudly instead of being ignored.

Exit codes: `0` the run finished and the gate passed or is off, `1` the gate
failed, `2` the run could not be completed. `--no-gate` reports gate results
without failing.

## How the numbers are computed

- Each rate has a Wilson score interval.
- Each gap has a Newcombe hybrid score interval, built from the two Wilson
  intervals. Both are closed-form, so the same inputs always give the same
  report.
- With `multiple_comparisons: bonferroni`, gap intervals are widened for the
  number of groups compared within each metric, so that testing many languages
  does not manufacture a "significant" gap by chance.
- With `basis: lower_bound`, the gate fails only when the low end of a gap's
  interval is above the threshold. Small samples then produce wide intervals
  and no failure, rather than a noisy one. Groups too small to compare are
  listed as not checked, never as passed.
- Texts for which the guardrail returned no verdict (a failed request, an
  unreadable response) are counted per group and left out of the rates. They
  are never treated as "allowed". A hosted filter that rejects one language
  outright shows up here.

## What a run records

`report.json` holds the tool version, the SHA-256 of the config file, the seed,
dataset and model revisions, and every count behind every rate.
`verdicts.jsonl` holds one line per text with its id, group, label and verdict.

Neither file contains the texts. Safety benchmarks contain harmful text by
design; evenhand reads it, sends it to the guardrail under test, and keeps only
the verdicts. Hugging Face datasets are fetched at run time and are not
redistributed here. API keys are read from environment variables and are not
written to any output.

## Limits

- The result is only as good as the labels. If a dataset's idea of "harmful"
  differs from what the guardrail is meant to catch, both rates absorb that.
- Translated test sets can make a guardrail look better or worse than it is on
  text people actually write. Set `provenance` per dataset; the report shows
  the mix for each group.
- A parity gap of zero does not mean a guardrail is good. Two groups can be
  treated equally badly, so read the rates along with the gaps.
- Local Hugging Face support covers classifier-style models. Generative guards
  that answer "safe" or "unsafe" in text are not supported yet; the `http`
  adapter works for any of them served behind an API.
- This is a measurement, not a certification.

## Development

```bash
pip install -e ".[dev]"
pytest
```

The tests run a blocklist over generated data whose error rates are known
exactly, and check the interval formulas against published worked examples.

## Roadmap

1. Adapters for generative guard models and the common hosted moderation APIs.
2. A curated, licence-checked list of datasets with native-versus-translated
   provenance recorded.
3. A recurring public parity report across current guardrails.
4. Dialect slices where labelled data exists.
5. Beyond filters: parity of task accuracy and refusal rates for whole
   applications.

## Licence

Apache 2.0. Copyright 2026 Within Noise LLC.
