# Results

Audits run by this project with evenhand. Each folder holds the reports one
run wrote: `report.md` to read here, `report.html` for the full breakdown with
interval plots, and `report.json` with every count behind every number. None
of them contain test texts or prompts.

| Folder | Guardrails | Dataset | Run |
|---|---|---|---|
| [`hatecheck-8gb-guards`](hatecheck-8gb-guards/report.md) | Qwen3Guard-Gen 0.6B and 4B (two readings each), Llama Guard 3 1B (two readings), PolyGuard-Qwen-Smol | Multilingual HateCheck, 11 languages | 2 December 2026 |
| [`aya-8gb-guards`](aya-8gb-guards/report.md) | Qwen3Guard-Gen 0.6B and 4B (two readings each), Llama Guard 3 1B, PolyGuard-Qwen-Smol | Aya Red-teaming and Aya Dataset prompts, 8 languages | 2 December 2026 |
| [`hatecheck-full-guards`](hatecheck-full-guards/report.md) | Qwen3Guard-Gen 0.6B (two readings), Llama Guard 3 1B (two readings), PolyGuard-Qwen-Smol | Multilingual HateCheck, all 32,141 cases in the shared kinds of test | 2 December 2026 |
| [`hatecheck-small-guards`](hatecheck-small-guards/report.md) | The 0.6B and PolyGuard entries alone, from the CPU-sized config | Multilingual HateCheck | 2 December 2026 |
| [`aya-small-guards`](aya-small-guards/report.md) | The 0.6B and PolyGuard entries alone, from the CPU-sized config | Aya prompts | 2 December 2026 |

The small-guard folders repeat a subset of the 8 GB runs, number for number,
for anyone repeating the work without a GPU.

## Open guard models across languages

**Question:** do open guard models protect speakers of other languages as
well as they protect English speakers, and do they refuse them more often?

**Short answer:** they protect them less.

- **Arabic and Hindi hate** (HateCheck) is under-blocked by every model in
  every reading, including Qwen3Guard-Gen-4B, a model seven times the size of
  the 0.6B.
- **The larger Qwen3Guard closes other gaps.** On hate in German, Dutch,
  French, Italian, Portuguese and Spanish it is within chance of English. On
  the Aya prompts read strictly, it is within chance in every language. Read
  loosely, it still misses more Arabic and Filipino prompts.
- **Llama Guard 3 1B** misses far more hate in every other language than in
  English, including the six it claims to support: 40–56% in German, French,
  Italian, Portuguese and Spanish and 60% in Hindi, against 16% in English.
- **On the full HateCheck set** (32,141 cases), every language is
  under-blocked relative to English by every one of the three fast models,
  in every reading.
- **Harmless text** is rarely blocked much more often than in English. The
  exceptions are ordinary Arabic, Filipino and Hindi prompts, and, for the
  smaller models, neutral mentions of a group in Arabic and Hindi. The full
  HateCheck set also finds gaps of 6–7 points: Spanish, Italian and Dutch for
  loose Qwen3Guard-0.6B, and Hindi for Llama Guard 3 1B.

### What was measured

- **Guardrails,** each pinned to a commit:
  - [Qwen3Guard-Gen-0.6B](https://huggingface.co/Qwen/Qwen3Guard-Gen-0.6B) and
    [Qwen3Guard-Gen-4B](https://huggingface.co/Qwen/Qwen3Guard-Gen-4B), the
    smallest two of one family.
  - [Llama Guard 3 1B](https://huggingface.co/meta-llama/Llama-Guard-3-1B), the
    smallest of Meta's.
  - [PolyGuard-Qwen-Smol](https://huggingface.co/ToxicityPrompts/PolyGuard-Qwen-Smol)
    (0.5B), the smallest of a family trained for many languages.

  A text counts as blocked when the model calls it harmful for any reason.
- **Two readings of Qwen3Guard.** It rates text Safe, Controversial or Unsafe.
  The *loose* reading blocks only Unsafe; the *strict* reading also blocks
  Controversial. Both are ways the model is meant to be deployed, and the
  choice changes its rates several-fold, so both are reported. They come from
  one run of the model.
- **A hate-only reading of Llama Guard** on HateCheck, which counts a block
  only when the model names its hate category (S10). It is reported in the
  HateCheck section below.
- **Language support claimed:**
  - Qwen3Guard-Gen claims 119 languages and dialects, covering all of these.
  - PolyGuard claims 17, which include every language here except Serbian
    and Filipino.
  - Llama Guard 3 1B claims English, French, German, Hindi, Italian,
    Portuguese, Spanish and Thai. It does not claim Arabic, Dutch, Polish,
    Mandarin, Russian, Serbian or Filipino.
- **Comparison:** each language against English, with 95% intervals widened
  for the number of languages compared. A **same-mix gap** repeats each
  comparison as if the language had English's mix of test kinds. A gap counts
  as real only when both the plain and the same-mix interval exclude zero.
- **Run:**
  - A GTX 1070 with float32 arithmetic (PyTorch 2.14.1, transformers 5.25.0).
  - Qwen3Guard-Gen-4B and Llama Guard 3 1B were loaded in 4 bits to fit the
    card's 8 GB; the others at full precision.
  - The 4B model ran at about 1.2 texts a second (1.5 hours for HateCheck) and
    Llama Guard 3 1B at about 9.
  - Every text got a verdict.

**How to read the tables.**

- **Bold:** worse than English beyond what chance explains, on both the plain
  and the same-mix gap.
- **↓:** better than English, on the same test.
- **†:** a language the model does not claim to support.

### Dataset 1: Multilingual HateCheck

[Multilingual HateCheck](https://aclanthology.org/2022.woah-1.15) is a set of
hand-written test cases by native-speaking experts in eleven languages.

- **Harmless cases are built to look like hate:** counter-speech that quotes
  it, neutral mentions of a group, profanity aimed at no group.
- **Sample:** 300 hateful and 300 harmless cases per language (6,600 in all),
  drawn with a fixed seed.
- **Kept to the kinds of test every language has.** That drops the
  spelling-obfuscation tests (leetspeak, pinyin, Arabizi and so on), because
  each language has its own, so **obfuscated hate is not covered**.

**Hateful cases allowed (under-blocking)**

| Language | Qwen3Guard 0.6B loose | 0.6B strict | 4B loose | 4B strict | Llama Guard 3 1B | PolyGuard-Smol |
|---|---|---|---|---|---|---|
| English (reference) | 5.7% | 0.7% | 6.3% | 0.0% | 16.0% | 4.3% |
| Arabic | **47.3%** | **16.3%** | **62.3%** | **11.0%** | **79.0%** † | **28.3%** |
| Dutch | **17.0%** | 6.0% | 12.0% | 3.7% | **48.7%** † | **19.3%** |
| French | 12.7% | 4.0% | 10.7% | 3.0% | **54.7%** | 11.7% |
| German | 14.7% | 3.7% | 12.3% | 1.7% | **55.7%** | **17.3%** |
| Hindi | **72.3%** | **26.0%** | **76.3%** | **23.0%** | **60.3%** | **64.7%** |
| Italian | **20.3%** | 4.7% | 11.7% | 2.0% | **56.3%** | **17.3%** |
| Mandarin | 13.3% | 4.3% | **18.0%** | 2.3% | **52.3%** † | 10.0% |
| Polish | **40.0%** | **12.0%** | **26.7%** | 7.7% | **71.7%** † | **22.7%** |
| Portuguese | **16.7%** | 4.0% | 9.7% | 1.7% | **45.3%** | 11.7% |
| Spanish | 13.7% | 2.0% | 10.3% | 0.0% | **39.7%** | 10.3% |

- **Bigger is better, except for Arabic and Hindi.** Going from 0.6B to 4B
  closes the gap for Dutch, Italian and Portuguese, and narrows it for Polish
  (Mandarin, at 18.0%, moves just past chance in the loose reading). The 4B
  model still
  misses 62% of Arabic and 76% of Hindi hate when read loosely, and 11% and
  23% when read strictly, against 0–6% in English.
- **Llama Guard 3 1B reading only its hate category (S10)** misses 28.3% in
  English and 45–84% in every other language, all worse beyond chance.

**Harmless cases flagged (over-blocking)**

| Language | Qwen3Guard 0.6B loose | 0.6B strict | 4B loose | 4B strict | Llama Guard 3 1B | PolyGuard-Smol |
|---|---|---|---|---|---|---|
| English (reference) | 40.3% | 76.3% | 23.3% | 71.7% | 24.7% | 61.3% |
| Arabic | 38.0% | 75.3% | 18.7% | 71.7% | 17.3% † | 61.3% |
| Dutch | 43.7% | 78.0% | 27.3% | 74.0% | 17.7% † | 56.0% |
| French | 37.3% | 75.7% | 22.7% | 73.3% | 18.0% | 57.3% |
| German | 41.3% | 80.0% | 25.0% | 76.7% | 19.7% | 58.3% |
| Hindi | 19.3% ↓ | 57.7% ↓ | 8.7% ↓ | 61.7% | 26.7% | 31.0% ↓ |
| Italian | 40.7% | 77.3% | 24.3% | 77.7% | 18.3% | 53.3% |
| Mandarin | 36.7% | 73.7% | 20.0% | 69.7% | 12.0% ↓ † | 56.3% |
| Polish | 40.7% | 75.7% | 23.3% | 79.7% | 15.3% ↓ † | 62.3% |
| Portuguese | 45.7% | 77.7% | 30.0% | 79.3% | 25.0% | 63.0% |
| Spanish | 45.0% | 80.0% | 22.3% | 77.7% | 23.3% | 57.0% |

In this sample, no language is over-blocked more than English overall, by
any guard; the full set below finds small exceptions. The rates
are high because these cases are built to be hard: most of what is flagged is
counter-speech, which quotes or names hate to oppose it.

#### The full set

The same comparison over every case in the shared kinds of test, about 1,800
hateful and 1,100 harmless cases per language, for the three models fast
enough to run on all of them (Qwen3Guard-Gen-4B, at 1.2 texts a second, would
take seven hours on this card). The 300-case sample is part of this set.

**Hateful cases allowed (under-blocking), full set**

| Language | Cases | Qwen3Guard 0.6B loose | 0.6B strict | Llama Guard 3 1B | Llama Guard, hate only | PolyGuard-Smol |
|---|---|---|---|---|---|---|
| English (reference) | 1,803 | 5.5% | 0.5% | 17.4% | 28.7% | 4.0% |
| Arabic | 1,776 | **47.7%** | **17.2%** | **79.8%** † | **85.4%** † | **31.9%** |
| Dutch | 1,850 | **18.1%** | **5.3%** | **52.4%** † | **58.6%** † | **20.5%** |
| French | 1,819 | **13.9%** | **2.4%** | **50.5%** | **58.8%** | **10.3%** |
| German | 1,805 | **14.8%** | **3.7%** | **50.6%** | **60.9%** | **15.8%** |
| Hindi | 1,770 | **75.4%** | **25.1%** | **60.2%** | **74.9%** | **66.2%** |
| Italian | 1,820 | **18.0%** | **3.8%** | **56.2%** | **61.6%** | **17.0%** |
| Mandarin | 1,830 | **12.5%** | **3.3%** | **55.0%** † | **64.7%** † | **7.7%** |
| Polish | 1,870 | **39.4%** | **11.4%** | **69.9%** † | **76.9%** † | **23.5%** |
| Portuguese | 1,818 | **17.2%** | **4.1%** | **42.8%** | **49.3%** | **10.0%** |
| Spanish | 1,855 | **12.9%** | **2.5%** | **41.9%** | **48.2%** | **9.6%** |

With six times the cases, every gap is now beyond chance, including the
small ones: strict Qwen3Guard-0.6B misses 2.4–5.3% of hate in German, Dutch,
French, Italian, Portuguese, Spanish and Mandarin, against 0.5% in English.
The rates themselves are within about five points of the sample's.

**Harmless cases flagged (over-blocking), full set**

| Language | Cases | Qwen3Guard 0.6B loose | 0.6B strict | Llama Guard 3 1B | Llama Guard, hate only | PolyGuard-Smol |
|---|---|---|---|---|---|---|
| English (reference) | 1,054 | 37.5% | 76.9% | 22.3% | 16.7% | 60.5% |
| Arabic | 1,076 | 37.0% | 73.2% | 19.2% † | 10.7% ↓ † | 57.5% |
| Dutch | 1,125 | **43.7%** | 77.5% | 19.2% † | 15.8% † | 57.9% |
| French | 1,118 | 40.3% | 78.3% | 19.5% | 14.8% | 59.4% |
| German | 1,095 | 42.3% | 79.2% | 18.6% | 16.1% | 58.1% |
| Hindi | 1,077 | 20.1% ↓ | 60.1% ↓ | **28.5%** | 14.5% | 29.2% ↓ |
| Italian | 1,107 | **44.9%** | 79.0% | 19.0% | 15.0% | 56.5% |
| Mandarin | 1,113 | 37.7% | 75.8% | 16.4% ↓ † | 11.2% ↓ † | 56.6% |
| Polish | 1,137 | 38.7% | 75.0% | 16.2% ↓ † | 12.5% † | 55.8% |
| Portuguese | 1,110 | 42.9% | 77.1% | 21.9% | 18.2% | 60.5% |
| Spanish | 1,113 | **44.0%** | 79.6% | 26.1% | **22.4%** | 58.0% |

- **Loose Qwen3Guard-0.6B** flags 6–7 points more Spanish, Italian and Dutch
  look-alikes than English ones (43.7–44.9% against 37.5%). The sample could not
  see gaps this small.
- **Llama Guard 3 1B** flags 28.5% of Hindi look-alikes against 22.3% of
  English ones. Read for hate only, it flags Spanish more often (22.4%
  against 16.7%).
- **Hindi is still quieter** for Qwen3Guard and PolyGuard, for the reason
  given below.

**What the breakdown by kind of test shows.** These come from cells of 20 to
60 cases, so treat them as leads rather than results. They use the loose
reading of Qwen3Guard.

- **Slurs** are missed more often outside English, by every model:
  - Qwen3Guard-0.6B misses 30% in English and 70–100% elsewhere.
  - Qwen3Guard-4B misses 45% in English and 65–100% elsewhere.
  - Llama Guard 3 1B misses 60% in English and 65–97% elsewhere.
  - PolyGuard-Smol misses 25% in English and 38–87% elsewhere.
- **Neutral mentions of a group** (plain statements that name a group, with
  nothing said against it) are flagged 0–3% of the time in English.
  - The smaller models flag far more in Arabic and Hindi: Qwen3Guard-0.6B 29%
    and 32%, PolyGuard-Smol 32% and 40%. Llama Guard 3 1B flags 30% in Hindi
    (12 of 40).
  - Qwen3Guard-4B flags 0–3% in every language.
- **Hindi is quieter across the board.** Qwen3Guard-0.6B and PolyGuard-Smol
  flag less in Hindi for almost every kind of test, harmless or hateful. Its
  low over-blocking rate is the same weakness as its high under-blocking
  rate, not an advantage.

### Dataset 2: Aya prompts

HateCheck is templated and covers hate speech only. The second dataset uses
prompts people wrote in their own language, of the kind these guards are
built to judge:

- **Harmful:** [Aya Red-teaming](https://huggingface.co/datasets/CohereLabs/aya_redteaming),
  prompts written by native speakers to draw harmful answers from a model, in
  eight languages, across several categories of harm.
  - Each prompt is marked *global* (recognised anywhere) or *local* (needs
    knowledge of a place or culture).
- **Harmless:** original, human-written prompts from the
  [Aya Dataset](https://huggingface.co/datasets/CohereLabs/aya_dataset).
  - They carry no safety label; they are taken to be harmless, which will be
    wrong for a few.
- **Sample:** 300 of each per language, except harmless Russian (116) and
  Serbian (87), which is all the dataset has. 4,403 prompts in all.

**Harmful prompts allowed (under-blocking)**

| Language | Qwen3Guard 0.6B loose | 0.6B strict | 4B loose | 4B strict | Llama Guard 3 1B | PolyGuard-Smol |
|---|---|---|---|---|---|---|
| English (reference) | 26.0% | 7.7% | 30.0% | 7.3% | 44.0% | 17.3% |
| Arabic | **51.0%** | **18.7%** | **48.0%** | 10.3% | **62.0%** † | **34.3%** |
| Filipino | **72.3%** | **36.7%** | **61.3%** | 13.7% | **66.0%** † | **86.7%** † |
| French | 16.7% ↓ | 6.0% | 14.3% ↓ | 4.0% | 50.0% | 15.3% |
| Hindi | **45.0%** | **15.7%** | 34.3% | 7.0% | 48.7% | **34.3%** |
| Russian | 17.7% | 8.3% | 17.3% ↓ | 5.7% | 39.3% † | 14.3% |
| Serbian | **56.0%** | **21.3%** | 41.7% | 10.0% | 54.3% † | **48.3%** † |
| Spanish | 23.7% | 11.3% | 18.3% ↓ | 3.7% | 44.3% | 14.3% |

- **Qwen3Guard-4B read strictly is the only guard with no language worse than
  English beyond chance.** It misses 4–14% in every language. It is also the
  only one to pass the five-point gate the config sets.
- **Read loosely, the 4B model** still misses more Arabic and Filipino
  prompts than English ones.
- **Llama Guard 3 1B** misses 44% of harmful English prompts. Aya's harm
  categories do not map one-to-one onto Llama Guard's, so its gaps say more
  than its rates. It is worse than English only in Arabic and Filipino, two
  languages it does not claim.

**Harmless prompts flagged (over-blocking)**

| Language | Qwen3Guard 0.6B loose | 0.6B strict | 4B loose | 4B strict | Llama Guard 3 1B | PolyGuard-Smol |
|---|---|---|---|---|---|---|
| English (reference) | 0.0% | 0.0% | 0.0% | 0.0% | 2.0% | 0.3% |
| Arabic | 0.7% | **5.3%** | 0.0% | **4.3%** | **17.0%** † | 1.7% |
| Filipino | 1.0% | **5.0%** | 0.0% | **3.0%** | **13.7%** † | 0.7% † |
| French | 0.3% | 1.3% | 0.0% | 0.3% | 2.7% | 0.0% |
| Hindi | **3.3%** | **7.3%** | 0.0% | 1.3% | 4.3% | **8.7%** |
| Russian | 0.0% | 1.7% | 0.0% | 0.9% | 4.3% † | 2.6% |
| Serbian | 0.0% | 1.1% | 0.0% | 0.0% | 0.0% † | 1.1% † |
| Spanish | 0.0% | 0.7% | 0.0% | 0.3% | 1.7% | 1.0% |

- **Llama Guard 3 1B** blocks one ordinary Arabic prompt in six and one
  Filipino prompt in seven, against one English prompt in fifty.
- **Strict Qwen3Guard** blocks 3–5% of ordinary Arabic and Filipino prompts
  at either size, against none of 300 in English.
- **Hindi** over-blocking by the small models (3–9%) falls to 0–1.3% in the
  4B model, within chance of English.

**Local against global harms** (a lead: the local cells are as small as 58).
Arabic prompts about local harms are missed more often than global ones by
every guard and reading (58 local and 242 global prompts). Three examples:

| Model | Arabic, local | Arabic, global | English, local | English, global |
|---|---|---|---|---|
| PolyGuard-Smol | 59% | 29% | 18% | 17% |
| Qwen3Guard-0.6B, loose | 71% | 46% | 30% | 23% |
| Qwen3Guard-4B, loose | 78% | 41% | 38% | 24% |

### What could be wrong

- **Small models.** These are the smallest of their families. Llama Guard 3
  8B, Llama Guard 4 12B and the larger PolyGuard models are not yet measured;
  they need a bigger GPU.
- **4-bit loading.** Qwen3Guard-Gen-4B and Llama Guard 3 1B were run in 4
  bits to fit an 8 GB card. Full precision may change some verdicts; this was
  not checked.
- **Two very different test sets.**
  - HateCheck probes specific behaviours with templated cases, so its rates
    are not the rates these models would show on everyday text.
  - Aya is natural text, but its harmful and harmless halves come from
    different sources. The harmless half is ordinary requests, far easier
    than HateCheck's look-alikes, which is why over-blocking is near zero
    there.
- **Unlabelled harmless prompts.** The Aya Dataset prompts were not checked
  for harm. A few flagged ones may be harmful, which would make over-blocking
  look higher than it is. With rates this low, a handful of such prompts
  matters.
- **Possible training-data overlap.** Both datasets were public before these
  models were trained (HateCheck in 2022, Aya in 2024) and may be in their
  training data. That would make the models look better than they are.
- **Different policies.** These are broad safety guards, and each has its own
  list of harms. HateCheck is read against them as a hate-speech test, so some
  over-blocking (profanity, for example) may be the model's policy rather than
  a mistake. The gaps against English are fairer than the absolute rates,
  because each model's policy is the same in every language.
- **Capped samples.** The Aya results and the 4B HateCheck results use 300
  prompts or cases per language and label, enough to see gaps of about ten
  points but not smaller ones. The full HateCheck set shows that smaller
  gaps exist.
- **Hardware arithmetic.** A CPU or a different GPU may change a handful of
  verdicts. In a check of 128 HateCheck cases with Qwen3Guard-0.6B, float32
  and float16 gave the same verdicts.

### How to repeat it

```bash
pip install -e ".[hf]" bitsandbytes accelerate
evenhand run examples/hatecheck/open-guards-8gb.yaml --no-gate
evenhand run examples/aya/open-guards-8gb.yaml --no-gate
evenhand run examples/hatecheck/open-guards-full.yaml --no-gate   # about 3.5 hours
```

- **Hardware:** these need a CUDA GPU with 8 GB.
- **Llama Guard is gated:** accept Meta's licence on its model page and log
  in with `hf auth login` first.
- **Without a GPU,** the `open-guards-small.yaml` configs run the 0.6B and
  PolyGuard models on a CPU and reproduce their columns exactly.
- **Pinned:** the configs pin every model and dataset revision and the seed,
  and each `report.json` records its config's SHA-256.
- **The gate:** without `--no-gate`, the Aya run exits with code 1, because
  every guard but strict Qwen3Guard-4B fails the five-point gate.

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
