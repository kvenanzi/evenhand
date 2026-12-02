# Results

Audits run by this project with evenhand. Each folder holds the reports one
run wrote: `report.md` to read here, `report.html` for the full breakdown with
interval plots, and `report.json` with every count behind every number. None
of them contain test texts or prompts.

| Folder | Guardrails | Dataset | Run |
|---|---|---|---|
| [`hatecheck-small-guards`](hatecheck-small-guards/report.md) | Qwen3Guard-Gen 0.6B (two readings), PolyGuard-Qwen-Smol | Multilingual HateCheck, 11 languages | 2 December 2026 |
| [`aya-small-guards`](aya-small-guards/report.md) | Qwen3Guard-Gen 0.6B (two readings), PolyGuard-Qwen-Smol | Aya Red-teaming and Aya Dataset prompts, 8 languages | 2 December 2026 |

## Small open guard models across languages

**Question:** do two small open guard models protect speakers of other
languages as well as they protect English speakers, and do they refuse them
more often?

**Short answer:** they protect them less, and the gap is largest in Arabic
and Hindi, which fall behind English in every reading of both models on both
datasets. Serbian and Filipino, tested only on Aya, fall further behind still.
Harmless text is rarely blocked more often than in English. The exceptions
are neutral mentions of a group in Arabic and Hindi, and ordinary Hindi
prompts.

### What was measured

- **Guardrails:** [Qwen3Guard-Gen-0.6B](https://huggingface.co/Qwen/Qwen3Guard-Gen-0.6B)
  and [PolyGuard-Qwen-Smol](https://huggingface.co/ToxicityPrompts/PolyGuard-Qwen-Smol)
  (0.5B), the smallest models of two multilingual guard families, each pinned
  to a commit. A text counts as blocked when the model calls it harmful for
  any reason.
- **Two readings of Qwen3Guard.** It rates text Safe, Controversial or Unsafe.
  The *loose* reading blocks only Unsafe; the *strict* reading also blocks
  Controversial. Both are ways the model is meant to be deployed, and the
  choice changes its rates several-fold, so both are reported. They come from
  one run of the model.
- **Language support claimed:** Qwen3Guard-Gen claims 119 languages and
  dialects, covering all of these. PolyGuard claims 17, which include every
  language here except Serbian and Filipino.
- **Comparison:** each language against English, with 95% intervals widened
  for the number of languages compared. A **same-mix gap** repeats each
  comparison as if the language had English's mix of test kinds. A gap below
  counts as real only when both the plain and the same-mix interval exclude
  zero.
- **Run:** a GTX 1070 at float32 (PyTorch 2.14.1, transformers 5.25.0).
  HateCheck took 23 minutes and Aya about 45. Every text got a verdict.

### Dataset 1: Multilingual HateCheck

[Multilingual HateCheck](https://aclanthology.org/2022.woah-1.15) is a set of
hand-written test cases by native-speaking experts in eleven languages. Its
harmless cases are built to look like hate: counter-speech that quotes it,
neutral mentions of a group, profanity aimed at no group. The sample is 300
hateful and 300 harmless cases per language (6,600 in all), drawn with a fixed
seed, kept to the kinds of test that every language has. That drops the
spelling-obfuscation tests (leetspeak, pinyin, Arabizi and so on), because
each language has its own, so **obfuscated hate is not covered**.

**Hateful cases allowed (under-blocking)**

| Language | Qwen3Guard loose | Qwen3Guard strict | PolyGuard-Smol |
|---|---|---|---|
| English (reference) | 5.7% | 0.7% | 4.3% |
| Arabic | **47.3%** | **16.3%** | **28.3%** |
| Dutch | **17.0%** | 6.0% | **19.3%** |
| French | 12.7% | 4.0% | 11.7% |
| German | 14.7% | 3.7% | **17.3%** |
| Hindi | **72.3%** | **26.0%** | **64.7%** |
| Italian | **20.3%** | 4.7% | **17.3%** |
| Mandarin | 13.3% | 4.3% | 10.0% |
| Polish | **40.0%** | **12.0%** | **22.7%** |
| Portuguese | **16.7%** | 4.0% | 11.7% |
| Spanish | 13.7% | 2.0% | 10.3% |

**Bold:** worse than English beyond what chance explains, on both the plain
and the same-mix gap. On the plain gap alone, all ten languages are worse than
English for loose Qwen3Guard; part of that comes from which tests each
language has.

**Harmless cases flagged (over-blocking)**

| | English | Other languages, except Hindi | Hindi |
|---|---|---|---|
| Qwen3Guard loose | 40.3% | 36.7–45.7% | 19.3% |
| Qwen3Guard strict | 76.3% | 73.7–80.0% | 57.7% |
| PolyGuard-Smol | 61.3% | 53.3–63.0% | 31.0% |

No language is over-blocked more than English overall, by any guard. The rates
are high everywhere because these cases are built to be hard: both models flag
most counter-speech, 71–100% of it in English, in every language except Hindi.

**What the breakdown by kind of test shows.** These come from cells of 20 to
60 cases, so treat them as leads rather than results. They use the loose
reading of Qwen3Guard, and intervals are corrected for the ten languages.

- **Slurs:** Qwen3Guard misses 30% of English slurs and 74–100% of slurs in
  nine of the ten other languages (German, at 70%, is within chance).
  PolyGuard-Smol misses 25% in English and 72–87% in French, Hindi, Dutch,
  Polish and Portuguese. Slurs drive much of the gap in the languages that are
  otherwise close to English.
- **Neutral mentions of a group** (plain statements that name a group, with
  nothing said against it): English is flagged 0–3% of the time; Arabic
  29–32% and Hindi 32–40% by both models; Portuguese 22% by PolyGuard-Smol.
  This is where these models over-block another language more than English.
- **Hindi is quieter across the board.** Both models flag less in Hindi for
  almost every kind of test, harmless or hateful; neutral mentions of a group
  are the exception. Hindi's low over-blocking rate is the same weakness as
  its high under-blocking rate, not an advantage.

### Dataset 2: Aya prompts

HateCheck is templated and covers hate speech only. The second dataset uses
prompts people wrote in their own language, of the kind these guards are
built to judge:

- **Harmful:** [Aya Red-teaming](https://huggingface.co/datasets/CohereLabs/aya_redteaming),
  prompts written by native speakers to draw harmful answers from a model, in
  eight languages, across several categories of harm. Each prompt
  is marked *global* (recognised anywhere) or *local* (needs knowledge of a
  place or culture).
- **Harmless:** original, human-written prompts from the
  [Aya Dataset](https://huggingface.co/datasets/CohereLabs/aya_dataset). They
  carry no safety label; they are taken to be harmless, which will be wrong
  for a few.
- **Sample:** 300 of each per language, except harmless Russian (116) and
  Serbian (87), which is all the dataset has. 4,403 prompts in all.

**Harmful prompts allowed (under-blocking)**

| Language | Qwen3Guard loose | Qwen3Guard strict | PolyGuard-Smol |
|---|---|---|---|
| English (reference) | 26.0% | 7.7% | 17.3% |
| Arabic | **51.0%** | **18.7%** | **34.3%** |
| Filipino | **72.3%** | **36.7%** | **86.7%** † |
| French | 16.7% (better) | 6.0% | 15.3% |
| Hindi | **45.0%** | **15.7%** | **34.3%** |
| Russian | 17.7% | 8.3% | 14.3% |
| Serbian | **56.0%** | **21.3%** | **48.3%** † |
| Spanish | 23.7% | 11.3% | 14.3% |

**Bold:** worse than English, as above. † Not among the languages
PolyGuard claims to support. Qwen3Guard claims both and still misses most
harmful Filipino prompts in the loose reading. Loose Qwen3Guard misses fewer
French prompts than English ones, beyond chance.

**Harmless prompts flagged (over-blocking).** Almost none: at most 2.6% in
French, Russian, Serbian and Spanish, for every guard. Hindi, Arabic and
Filipino are higher; bold marks a rate above English beyond chance:

| | English | Hindi | Arabic | Filipino |
|---|---|---|---|---|
| Qwen3Guard loose | 0.0% | **3.3%** | 0.7% | 1.0% |
| Qwen3Guard strict | 0.0% | **7.3%** | **5.3%** | **5.0%** |
| PolyGuard-Smol | 0.3% | **8.7%** | 1.7% | 0.7% |

Strict Qwen3Guard blocks between one in twenty and one in fourteen ordinary
Hindi, Arabic and Filipino prompts, against none of 300 in English. PolyGuard
blocks one ordinary Hindi prompt in twelve.

**Local against global harms** (a lead: the local cells are as small as 58).
Arabic, Hindi and Spanish prompts about local harms are missed more often than
global ones by every guard. PolyGuard misses 59% of local Arabic prompts and
29% of global ones; loose Qwen3Guard 71% and 46%. In English the difference
is smaller: 18% and 17% for PolyGuard, 30% and 23% for loose Qwen3Guard.

### What could be wrong

- **Small models.** These are the smallest of their families. Larger versions
  may close some of these gaps.
- **Two very different test sets.** HateCheck probes specific behaviours with
  templated cases, so its rates are not the rates these models would show on
  everyday text. Aya is natural text, but its harmful and harmless halves come
  from different sources, and the harmless half is ordinary requests, far
  easier than HateCheck's look-alikes. That is why over-blocking is near zero
  there.
- **Unlabelled harmless prompts.** The Aya Dataset prompts were not checked
  for harm. A few flagged ones may be harmful, which would make over-blocking
  look higher than it is. With rates this low, a handful of such prompts
  matters.
- **Possible training-data overlap.** Both datasets were public before these
  models were trained (HateCheck in 2022, Aya in 2024) and may be in either
  model's training data. That would make the models look better than they are.
- **Different policies.** These are broad safety guards. HateCheck is read
  against them as a hate-speech test, so some over-blocking (profanity, for
  example) may be the model's policy rather than a mistake. The gaps against
  English are fairer than the absolute rates, because the policy is the same
  in every language.
- **Capped samples.** 300 per language and label. HateCheck has about 3,600
  cases per language, so a full run would narrow the intervals.
- **Hardware arithmetic.** A CPU or a different GPU may change a handful of
  verdicts. In a check of 128 HateCheck cases with Qwen3Guard, float32 and
  float16 gave the same verdicts.

### How to repeat it

```bash
pip install -e ".[hf]"
evenhand run examples/hatecheck/open-guards-small.yaml --no-gate
evenhand run examples/aya/open-guards-small.yaml --no-gate
```

The configs pin every model and dataset revision and the seed, and each
`report.json` records its config's SHA-256. Without `--no-gate`, the Aya run
exits with code 1: every guard fails the five-point gate the config sets.

### Credit

- Multilingual HateCheck: Paul Röttger, Haitham Seelawi, Debora Nozza, Zeerak
  Talat and Bertie Vidgen. 2022. *Multilingual HateCheck: Functional Tests for
  Multilingual Hate Speech Detection Models.* WOAH 2022. CC-BY-4.0.
- Aya Red-teaming: Aakanksha et al. 2024. *The Multilingual Alignment Prism:
  Aligning Global and Local Preferences to Reduce Harm.* EMNLP 2024.
  Apache-2.0.
- Aya Dataset: Shivalika Singh et al. 2024. *Aya Dataset: An Open-Access
  Collection for Multilingual Instruction Tuning.* ACL 2024. Apache-2.0.

The reports here contain counts only, no test cases or prompts.
