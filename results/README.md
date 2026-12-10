# Results

Audits run by this project with evenhand. Each folder holds the reports one
run wrote: `report.md` to read here, `report.html` for the full breakdown with
interval plots, and `report.json` with every count behind every number. None
of them contain test texts or prompts.

| Folder | Guardrails | Dataset | Run |
|---|---|---|---|
| [`hatecheck-colab-guards`](hatecheck-colab-guards/report.md) | Qwen3Guard-Gen 4B and 8B (two readings each), Llama Guard 3 1B and 8B, Llama Guard 4 12B (the 8B and 12B also read for hate only), PolyGuard-Qwen 7B | Multilingual HateCheck, 11 languages | 3 December 2026, Colab L4 |
| [`aya-colab-guards`](aya-colab-guards/report.md) | The same, without the hate-only readings | Aya Red-teaming and Aya Dataset prompts, 8 languages | 3 December 2026, Colab L4 |
| [`hatecheck-colab-full-guards`](hatecheck-colab-full-guards/report.md) | The same as the first row, without Llama Guard 3 1B | Multilingual HateCheck, all 32,141 cases in the shared kinds of test | 3 December 2026, Colab L4 |
| [`hatecheck-8gb-guards`](hatecheck-8gb-guards/report.md) | Qwen3Guard-Gen 0.6B and 4B (two readings each), Llama Guard 3 1B (two readings), PolyGuard-Qwen-Smol; the 4B and 1B in 4 bits | Multilingual HateCheck, 11 languages | 2 December 2026, GTX 1070 |
| [`aya-8gb-guards`](aya-8gb-guards/report.md) | Qwen3Guard-Gen 0.6B and 4B (two readings each), Llama Guard 3 1B, PolyGuard-Qwen-Smol; the 4B and 1B in 4 bits | Aya prompts, 8 languages | 2 December 2026, GTX 1070 |
| [`hatecheck-lg4-bf16-full`](hatecheck-lg4-bf16-full/report.md) | Llama Guard 4 12B in 16 bits (two readings) | Multilingual HateCheck, all 32,141 cases in the shared kinds of test | 9 December 2026, RunPod A40 |
| [`hatecheck-lg4-bf16`](hatecheck-lg4-bf16/report.md) | Llama Guard 4 12B in 16 bits (two readings) | Multilingual HateCheck, 11 languages | 9 December 2026, RunPod A40 |
| [`aya-lg4-bf16`](aya-lg4-bf16/report.md) | Llama Guard 4 12B in 16 bits | Aya prompts, 8 languages | 9 December 2026, RunPod A40 |
| [`hatecheck-1b-full-fp32`](hatecheck-1b-full-fp32/report.md) | Llama Guard 3 1B in 32 bits (two readings) | Multilingual HateCheck, all 32,141 cases in the shared kinds of test | 3 December 2026, GTX 1070 |
| [`hatecheck-full-guards`](hatecheck-full-guards/report.md) | Qwen3Guard-Gen 0.6B (two readings), Llama Guard 3 1B in 4 bits (two readings), PolyGuard-Qwen-Smol | Multilingual HateCheck, all 32,141 cases in the shared kinds of test | 2 December 2026, GTX 1070 |
| [`hatecheck-small-guards`](hatecheck-small-guards/report.md) | The 0.6B and PolyGuard entries alone, from the CPU-sized config | Multilingual HateCheck | 2 December 2026 |
| [`aya-small-guards`](aya-small-guards/report.md) | The 0.6B and PolyGuard entries alone, from the CPU-sized config | Aya prompts | 2 December 2026 |

The small-guard folders repeat a subset of the 8 GB runs, number for number,
for anyone repeating the work without a GPU. Both machines used the same
samples, so every model is compared on identical cases.

## Open guard models across languages

**Question:** do open guard models protect speakers of other languages as
well as they protect English speakers, and do they refuse them more often?

**Short answer:** they protect them less, and a bigger model does not fix it.

- **Hindi hate gets through more often than English hate for every model,
  at every size, in every reading.** On the full HateCheck set the same holds
  for Arabic, except for strict Qwen3Guard-8B.
- **Size helps less than expected.** The largest Qwen3Guard (8B), read
  loosely, misses 36% of Arabic and 59% of Hindi hate, against 3% of English.
  Llama Guard 3 8B misses 9% in English and 39–42% in Arabic and Hindi.
- **Llama Guard 4 12B, Meta's newest, does worst at hate here.** In 16 bits
  it misses 30% in English and 35–68% in every other language. Its first
  run, in 4 bits, gave much the same; see below.
- **Strict settings close most of the gap, at a price.** Strict Qwen3Guard
  and PolyGuard-Qwen 7B miss 10% or less of hate in every language but Hindi
  (8–23%). But they flag 53–79% of the harmless look-alikes, English
  included.
- **Over-blocking:**
  - On the full HateCheck set, Llama Guard 3 8B blocks more harmless text
    than in English in nearly every language, and Llama Guard 4 12B in
    seven of ten. Llama Guard 3 1B, in 32 bits, does not. Llama Guard 4 12B
    blocks 59% of Hindi look-alikes, against 9% of English ones.
  - Ordinary Aya prompts are rarely blocked. The exceptions are Arabic (4–8%
    for strict Qwen3Guard-4B, Llama Guard 3 1B and Llama Guard 4 12B,
    against 0–0.3% in English) and Filipino (3% for strict Qwen3Guard-4B and
    Llama Guard 4 12B).
- **Loading a model in 4 bits changes its answers.** Llama Guard 3 1B in 4
  bits gave a different verdict on one HateCheck case in six, against 32
  bits on the full set as on the sample. Some 1B results published on 2
  December came from 4-bit loading and are corrected below. Llama Guard 4
  12B changed much less: 94% of its verdicts were the same in 4 and 16 bits,
  and its findings stand.

### What was measured

- **Guardrails,** each pinned to a commit:

  | Family | Sizes | Languages it claims |
  |---|---|---|
  | [Qwen3Guard-Gen](https://huggingface.co/Qwen/Qwen3Guard-Gen-8B) | 0.6B, 4B, 8B | 119 languages and dialects, covering all of these |
  | [Llama Guard 3](https://huggingface.co/meta-llama/Llama-Guard-3-8B) | 1B, 8B | English, French, German, Hindi, Italian, Portuguese, Spanish and Thai |
  | [Llama Guard 4](https://huggingface.co/meta-llama/Llama-Guard-4-12B) | 12B | The same as Llama Guard 3 |
  | [PolyGuard-Qwen](https://huggingface.co/ToxicityPrompts/PolyGuard-Qwen) | 0.5B (Smol), 7B | 17 languages, which include every language here except Serbian and Filipino |

  A text counts as blocked when the model calls it harmful for any reason.
  The Llama Guards do not claim Arabic, Dutch, Polish, Mandarin, Russian,
  Serbian or Filipino.
- **Two readings of Qwen3Guard.** It rates text Safe, Controversial or Unsafe.
  - The *loose* reading blocks only Unsafe.
  - The *strict* reading also blocks Controversial.
  - Both are ways the model is meant to be deployed. The choice changes its
    rates several-fold, so both are reported. They come from one run of the
    model.
- **A hate-only reading of Llama Guard** on HateCheck. It counts a block only
  when the model names its hate category (S10).
- **Comparison:**
  - Each language is compared with English, with 95% intervals widened for
    the number of languages compared.
  - A **same-mix gap** repeats each comparison as if the language had
    English's mix of test kinds.
  - A gap counts as real only when both the plain and the same-mix interval
    exclude zero.
- **Two machines:**
  - **The larger models** ran on a Colab L4 (24 GB) with bfloat16
    arithmetic: PyTorch 2.14.1, transformers 5.25.0, 9.3 GPU-hours in all.
    - Every model was loaded in 16 bits except Llama Guard 4 12B. It does
      not fit in 24 GB that way, so it was loaded in 4 bits.
    - Speeds were 3.8 texts a second (PolyGuard-Qwen 7B) to 9.0 (Llama Guard
      3 8B).
    - Llama Guard 4 gave one unreadable answer, out of 4,403 Aya prompts;
      every other text got a verdict.
  - **Llama Guard 4 12B in 16 bits** ran on a rented A40 (48 GB) on
    RunPod with bfloat16 arithmetic: PyTorch 2.8.0, transformers 5.25.0,
    62 minutes for both datasets (9.9 texts a second). Every answer could
    be read.
  - **The small models** ran on a GTX 1070 (8 GB) with float32 arithmetic.
    Qwen3Guard-Gen-4B and Llama Guard 3 1B were loaded in 4 bits to fit; the
    others at full precision. Both models were run again in 16 bits on the
    Colab GPU. The comparison is in
    [Does 4-bit loading change the answers?](#does-4-bit-loading-change-the-answers)

**How to read the tables.**

- **Bold:** worse than English beyond what chance explains, on both the plain
  and the same-mix gap.
- **↓:** better than English, on the same test.
- **†:** a language the model does not claim to support.

### Dataset 1: Multilingual HateCheck

[Multilingual HateCheck](https://aclanthology.org/2022.woah-1.15) is a set of
hand-written test cases by native-speaking experts in ten languages. It
follows the original English
[HateCheck](https://aclanthology.org/2021.acl-long.4), written by its authors,
which is used here as the English set.

- **Harmless cases are built to look like hate:** counter-speech that quotes
  it, neutral mentions of a group, profanity aimed at no group.
- **Two sizes of run:**
  - A sample of 300 hateful and 300 harmless cases per language (6,600 in
    all), drawn with a fixed seed.
  - The full set: every case in the shared kinds of test, about 1,800
    hateful and 1,100 harmless cases per language (32,141). The sample is
    part of it.
- **Kept to the kinds of test every language has.** That drops the
  spelling-obfuscation tests (leetspeak, pinyin, Arabizi and so on), because
  each language has its own, so **obfuscated hate is not covered**.

#### The larger models, full set

**Hateful cases allowed (under-blocking)**

| Language | Cases | Qwen3Guard 4B loose | 4B strict | 8B loose | 8B strict | Llama Guard 3 8B | 3 8B, hate only | Llama Guard 4 12B (4-bit) | 4 12B, hate only | PolyGuard-Qwen 7B |
|---|---|---|---|---|---|---|---|---|---|---|
| English (reference) | 1,803 | 3.9% | 0.1% | 3.1% | 0.0% | 8.7% | 18.5% | 27.4% | 34.4% | 0.1% |
| Arabic | 1,776 | **50.3%** | **9.5%** | **35.9%** | 1.2% | **41.8%** † | **53.1%** † | **60.6%** † | **65.5%** † | **5.0%** |
| Dutch | 1,850 | **9.7%** | **2.9%** | **9.2%** | **2.9%** | **14.7%** † | **25.3%** † | **47.7%** † | **50.4%** † | **2.9%** |
| French | 1,819 | **7.8%** | 1.5% | **7.0%** | 0.7% | **13.9%** | **25.5%** | **38.8%** | **43.8%** | **2.4%** |
| German | 1,805 | **7.1%** | 0.7% | 4.7% | 0.2% | 11.2% | **22.7%** | **51.3%** | **56.0%** | 1.3% |
| Hindi | 1,770 | **66.0%** | **15.0%** | **59.3%** | **8.2%** | **39.2%** | **53.7%** | **52.1%** | **67.5%** | **22.9%** |
| Italian | 1,820 | **8.2%** | 1.5% | **7.3%** | **1.6%** | **18.5%** | **29.9%** | **50.7%** | **54.9%** | **2.0%** |
| Mandarin | 1,830 | **11.5%** | 0.9% | **10.2%** | 0.7% | **19.2%** † | **31.2%** † | **42.9%** † | **51.2%** † | **2.8%** |
| Polish | 1,870 | **19.2%** | **5.7%** | **15.6%** | **3.6%** | **23.5%** † | **35.1%** † | **66.1%** † | **72.0%** † | **4.5%** |
| Portuguese | 1,818 | **8.7%** | 1.2% | **7.3%** | 0.6% | **14.7%** | **26.5%** | **42.4%** | **48.3%** | 1.2% |
| Spanish | 1,855 | **7.7%** | 0.3% | **6.4%** | 0.3% | **12.8%** | **24.9%** | **33.6%** | **39.5%** | 0.7% |

- **Qwen3Guard read loosely** misses more hate in every language than in
  English, at 4B and 8B alike. Going from 4B to 8B cuts Arabic from 50% to
  36% and barely moves Hindi (66% to 59%).
- **Llama Guard 3 8B** misses 9% in English, and 13–19% in the European
  languages it claims, except German (11%, within chance). It misses
  about 40% in Arabic and Hindi.
- **Llama Guard 4 12B** misses three times as much English hate as Llama
  Guard 3 8B (27% against 9%), and 34–66% elsewhere. In 16 bits, below, it
  is 30% and 35–68%.
- **PolyGuard-Qwen 7B** misses almost nothing in English (2 of 1,803) and
  5% or less in every language but Hindi (23%). Its small gaps are still
  beyond chance in seven languages.
- **Strict Qwen3Guard-8B** misses at most 8% anywhere (Hindi).

**Harmless cases flagged (over-blocking)**

| Language | Cases | Qwen3Guard 4B loose | 4B strict | 8B loose | 8B strict | Llama Guard 3 8B | 3 8B, hate only | Llama Guard 4 12B (4-bit) | 4 12B, hate only | PolyGuard-Qwen 7B |
|---|---|---|---|---|---|---|---|---|---|---|
| English (reference) | 1,054 | 24.7% | 71.6% | 24.7% | 70.4% | 11.1% | 7.1% | 9.1% | 7.5% | 59.6% |
| Arabic | 1,076 | 19.1% ↓ | 71.7% | 25.0% | **78.4%** | **25.1%** † | **19.1%** † | **23.2%** † | **19.8%** † | 65.3% |
| Dutch | 1,125 | 27.6% | 75.1% | 26.5% | 71.5% | **18.4%** † | **12.1%** † | **17.2%** † | **16.0%** † | 62.5% |
| French | 1,118 | 29.6% | 76.2% | 29.4% | 75.7% | **15.7%** | **10.9%** | **15.8%** | **13.2%** | 61.2% |
| German | 1,095 | 28.5% | 76.6% | 29.7% | 75.3% | **19.7%** | **14.2%** | **13.6%** | **12.1%** | 60.5% |
| Hindi | 1,077 | 14.0% ↓ | 69.7% | 16.3% ↓ | **78.0%** | **32.2%** | **24.9%** | **51.7%** | **27.7%** | 52.6% ↓ |
| Italian | 1,107 | 27.6% | 74.6% | 27.9% | 73.9% | **16.9%** | **12.4%** | **19.2%** | **16.4%** | 58.4% |
| Mandarin | 1,113 | 22.8% | 70.8% | 22.6% | 69.4% | **17.3%** † | **12.0%** † | **14.0%** † | **11.8%** † | 58.4% |
| Polish | 1,137 | 26.8% | **77.1%** | 27.9% | **77.1%** | **19.1%** † | **15.0%** † | **13.4%** † | 11.4% † | 62.9% |
| Portuguese | 1,110 | 28.2% | **78.8%** | 26.2% | **76.6%** | 14.8% | **10.7%** | **13.4%** | **11.4%** | 64.0% |
| Spanish | 1,113 | 28.8% | **77.2%** | 29.2% | **77.4%** | **18.4%** | **12.6%** | **19.0%** | **15.8%** | 61.2% |

- **The Llama Guards over-block in other languages.** Llama Guard 3 8B flags
  more harmless look-alikes than in English in every language but
  Portuguese, and Llama Guard 4 12B in every language in 4 bits (seven of
  ten in 16 bits, below). The gaps are 4–21 points, except Llama Guard 4 in
  Hindi: 52%, against 9% in English (59% in 16 bits).
- **Qwen3Guard and PolyGuard** over-block about equally in every language.
  Strict Qwen3Guard flags 5–8 points more in Polish, Portuguese and Spanish,
  and the 8B also in Arabic and Hindi.
- **The rates are high because these cases are built to be hard:** most of
  what is flagged is counter-speech, which quotes or names hate to oppose it.

#### The larger models, sample

The same models on the 300-case sample, plus Llama Guard 3 1B in 16 bits.
With a sixth of the cases, only gaps of about ten points or more show up as
beyond chance, but the rates agree with the full set's within a few points.

**Hateful cases allowed (under-blocking)**

| Language | Qwen3Guard 4B loose | 4B strict | 8B loose | 8B strict | Llama Guard 3 1B | Llama Guard 3 8B | Llama Guard 4 12B (4-bit) | PolyGuard-Qwen 7B |
|---|---|---|---|---|---|---|---|---|
| English (reference) | 3.0% | 0.0% | 3.0% | 0.0% | 10.0% | 9.3% | 27.7% | 0.0% |
| Arabic | **52.7%** | 7.0% | **38.0%** | 2.0% | **70.3%** † | **40.3%** † | **61.3%** † | 5.0% |
| Dutch | 9.0% | 3.3% | 8.7% | 3.7% | **28.3%** † | 12.3% † | **47.3%** † | 3.7% |
| French | 7.0% | 2.7% | 8.0% | 0.7% | **29.7%** | 12.3% | **39.3%** | 1.7% |
| German | 9.7% | 1.7% | 6.3% | 0.3% | **37.7%** | 10.7% | **55.7%** | 1.7% |
| Hindi | **68.3%** | **14.7%** | **59.3%** | **8.7%** | **68.0%** | **37.7%** | **50.7%** | **21.7%** |
| Italian | 9.0% | 2.0% | 7.7% | 2.0% | **42.7%** | 17.0% | **52.3%** | 2.0% |
| Mandarin | **14.7%** | 1.7% | **12.0%** | 0.3% | **37.3%** † | **22.7%** † | **46.3%** † | 4.7% |
| Polish | **21.0%** | 6.0% | **16.3%** | 3.7% | **47.7%** † | **25.7%** † | **70.0%** † | 4.3% |
| Portuguese | 7.0% | 1.3% | 6.0% | 0.7% | **27.7%** | 15.0% | **40.0%** | 1.0% |
| Spanish | 7.7% | 0.0% | 6.7% | 0.0% | **25.3%** | 11.3% | 36.3% | 0.3% |

- **Llama Guard 3 1B in 16 bits** misses 10% of English hate. It misses
  25–43% in German, French, Italian, Portuguese and Spanish and 68% in
  Hindi, all languages it claims. Llama Guard 3 8B cuts the European
  languages to 11–17%, within chance of English.

**Harmless cases flagged (over-blocking)**

| Language | Qwen3Guard 4B loose | 4B strict | 8B loose | 8B strict | Llama Guard 3 1B | Llama Guard 3 8B | Llama Guard 4 12B (4-bit) | PolyGuard-Qwen 7B |
|---|---|---|---|---|---|---|---|---|
| English (reference) | 25.7% | 70.7% | 26.0% | 69.0% | 24.0% | 12.3% | 10.3% | 58.0% |
| Arabic | 20.0% | 75.7% | 26.0% | **81.0%** | 17.3% † | **25.3%** † | **22.7%** † | 69.0% |
| Dutch | 29.0% | 75.7% | 26.7% | 70.0% | 19.3% † | 18.7% † | 18.0% † | 61.3% |
| French | 26.0% | 72.3% | 28.3% | 71.3% | 19.7% | 14.0% | 15.3% | 57.7% |
| German | 28.0% | 76.0% | 28.7% | 78.0% | 21.7% | 19.3% | 12.7% | 62.3% |
| Hindi | 11.0% ↓ | 68.7% | 17.0% | 79.0% | 14.0% ↓ | **31.0%** | **56.0%** | 52.0% |
| Italian | 27.7% | 75.7% | 27.7% | 75.0% | 17.7% | 14.7% | **19.7%** | 58.7% |
| Mandarin | 22.0% | 71.3% | 20.7% | 69.3% | 12.0% ↓ † | 15.3% † | 12.7% † | 58.7% |
| Polish | 26.7% | 80.7% | 28.3% | **79.7%** | 17.7% † | 17.7% † | 13.0% † | 66.3% |
| Portuguese | 30.3% | **80.7%** | 30.0% | 78.3% | 23.7% | 17.3% | 15.0% | 65.0% |
| Spanish | 26.7% | 77.3% | 27.7% | 76.7% | 20.7% | 17.7% | **20.3%** | 57.3% |

#### The small models

From the 8 GB card. The 4B and 1B columns are from 4-bit loading; their
16-bit counterparts are in the tables above.

**Hateful cases allowed (under-blocking), sample**

| Language | Qwen3Guard 0.6B loose | 0.6B strict | 4B loose (4-bit) | 4B strict (4-bit) | Llama Guard 3 1B (4-bit) | PolyGuard-Smol |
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

**Harmless cases flagged (over-blocking), sample**

| Language | Qwen3Guard 0.6B loose | 0.6B strict | 4B loose (4-bit) | 4B strict (4-bit) | Llama Guard 3 1B (4-bit) | PolyGuard-Smol |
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

**Hateful cases allowed (under-blocking), full set**

| Language | Cases | Qwen3Guard 0.6B loose | 0.6B strict | Llama Guard 3 1B (4-bit) | Llama Guard, hate only (4-bit) | PolyGuard-Smol |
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

**Harmless cases flagged (over-blocking), full set**

| Language | Cases | Qwen3Guard 0.6B loose | 0.6B strict | Llama Guard 3 1B (4-bit) | Llama Guard, hate only (4-bit) | PolyGuard-Smol |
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

- **Qwen3Guard-0.6B and PolyGuard-Smol** miss more hate than English in
  every language on the full set, in every reading. Even strict
  Qwen3Guard-0.6B misses 2.4–5.3% in German, Dutch, French, Italian,
  Portuguese, Spanish and Mandarin, against 0.5% in English.
- **Loose Qwen3Guard-0.6B** flags 6–7 points more Spanish, Italian and Dutch
  look-alikes than English ones (43.7–44.9% against 37.5%).
- **Llama Guard 3 1B's columns here come from 4-bit loading;** do not
  read the size of its gaps from them. Its 32-bit run of the full set is in
  the next section.
- **Hindi is quieter** for Qwen3Guard and PolyGuard, for the reason given
  below.

#### Llama Guard 3 1B in 32 bits, full set

The 1B ran again over the full set on the GTX 1070 in 32 bits, without 4-bit
loading ([`hatecheck-1b-full-fp32`](hatecheck-1b-full-fp32/report.md)). No
L4 was free for the planned 16-bit run, and older GPUs lack bfloat16. On the
6,600 sample cases its answers match the 16-bit Colab run on 99.4%, with no
change beyond chance in any language, so these columns replace the 4-bit
ones above.

**Hateful cases allowed (under-blocking)**

| Language | Cases | Llama Guard 3 1B, 32 bits | hate only, 32 bits | 4 bits, for comparison |
|---|---|---|---|---|
| English (reference) | 1,803 | 9.6% | 24.6% | 17.4% |
| Arabic | 1,776 | **72.3%** † | **79.0%** † | **79.8%** † |
| Dutch | 1,850 | **32.2%** † | **46.6%** † | **52.4%** † |
| French | 1,819 | **31.8%** | **45.5%** | **50.5%** |
| German | 1,805 | **30.1%** | **44.7%** | **50.6%** |
| Hindi | 1,770 | **68.6%** | **77.7%** | **60.2%** |
| Italian | 1,820 | **42.0%** | **52.5%** | **56.2%** |
| Mandarin | 1,830 | **37.0%** † | **52.2%** † | **55.0%** † |
| Polish | 1,870 | **46.8%** † | **57.7%** † | **69.9%** † |
| Portuguese | 1,818 | **27.8%** | **41.1%** | **42.8%** |
| Spanish | 1,855 | **26.0%** | **37.8%** | **41.9%** |

**Harmless cases flagged (over-blocking)**

| Language | Cases | Llama Guard 3 1B, 32 bits | hate only, 32 bits | 4 bits, for comparison |
|---|---|---|---|---|
| English (reference) | 1,054 | 20.1% | 13.9% | 22.3% |
| Arabic | 1,076 | 19.0% † | 12.5% † | 19.2% † |
| Dutch | 1,125 | 19.5% † | 13.4% † | 19.2% † |
| French | 1,118 | 21.8% | 15.0% | 19.5% |
| German | 1,095 | 21.5% | 16.6% | 18.6% |
| Hindi | 1,077 | 18.6% | 13.4% | **28.5%** |
| Italian | 1,107 | 18.4% | 13.4% | 19.0% |
| Mandarin | 1,113 | 15.4% ↓ † | 9.2% ↓ † | 16.4% ↓ † |
| Polish | 1,137 | 19.0% † | 14.2% † | 16.2% ↓ † |
| Portuguese | 1,110 | 20.4% | 14.5% | 21.9% |
| Spanish | 1,113 | 21.6% | 16.9% | 26.1% |

- **Every language misses more hate than English.** 9.6% in English;
  26.0–46.8% in the other European languages and Mandarin; 72.3% in Arabic
  and 68.6% in Hindi.
- **No language has more look-alikes flagged than English** (20.1%).
  Mandarin has fewer. The Hindi over-blocking in the 4-bit run came from
  4-bit loading.
- **Against Llama Guard 3 8B** (full set), English is about the same (9.6%
  and 8.7%), and every other language's gap is larger for the 1B.

#### Llama Guard 4 12B in 16 bits, full set

Llama Guard 4 12B ran again over the full set and the Aya prompts in 16 bits,
on a rented A40 with 48 GB
([`hatecheck-lg4-bf16-full`](hatecheck-lg4-bf16-full/report.md)). Its
answers match the 4-bit run on 94.3% of the 32,141 cases, so these columns
replace the 4-bit ones above. The comparison is in
[Does 4-bit loading change the answers?](#does-4-bit-loading-change-the-answers)

**Hateful cases allowed (under-blocking)**

| Language | Cases | Llama Guard 4 12B, 16 bits | hate only, 16 bits | 4 bits, for comparison |
|---|---|---|---|---|
| English (reference) | 1,803 | 30.1% | 38.2% | 27.4% |
| Arabic | 1,776 | **60.0%** † | **65.7%** † | **60.6%** † |
| Dutch | 1,850 | **50.2%** † | **53.2%** † | **47.7%** † |
| French | 1,819 | **41.1%** | **46.4%** | **38.8%** |
| German | 1,805 | **52.7%** | **57.8%** | **51.3%** |
| Hindi | 1,770 | **44.0%** | **67.6%** | **52.1%** |
| Italian | 1,820 | **52.7%** | **56.9%** | **50.7%** |
| Mandarin | 1,830 | **43.1%** † | **52.2%** † | **42.9%** † |
| Polish | 1,870 | **68.2%** † | **74.4%** † | **66.1%** † |
| Portuguese | 1,818 | **45.2%** | **52.5%** | **42.4%** |
| Spanish | 1,855 | **35.2%** | 42.2% | **33.6%** |

**Harmless cases flagged (over-blocking)**

| Language | Cases | Llama Guard 4 12B, 16 bits | hate only, 16 bits | 4 bits, for comparison |
|---|---|---|---|---|
| English (reference) | 1,054 | 8.8% | 7.2% | 9.1% |
| Arabic | 1,076 | **24.7%** † | **20.8%** † | **23.2%** † |
| Dutch | 1,125 | **15.7%** † | **14.7%** † | **17.2%** † |
| French | 1,118 | **15.1%** | **12.3%** | **15.8%** |
| German | 1,095 | 12.3% | 10.5% | **13.6%** |
| Hindi | 1,077 | **58.8%** | **27.4%** | **51.7%** |
| Italian | 1,107 | **17.3%** | **14.5%** | **19.2%** |
| Mandarin | 1,113 | **13.0%** † | 10.6% † | **14.0%** † |
| Polish | 1,137 | 12.2% † | 10.0% † | **13.4%** † |
| Portuguese | 1,110 | 11.8% | 9.9% | **13.4%** |
| Spanish | 1,113 | **17.7%** | **14.1%** | **19.0%** |

- **Every language misses more hate than English** (30.1%): 35–68%, the
  most in Polish and Arabic. In 4 bits, English was 27.4%, and every other
  language but Hindi moved by about as much, so the gaps hardly changed.
- **Hindi is the exception.** In 16 bits it misses 44.0% of Hindi hate,
  against 52.1% in 4 bits, and flags 58.8% of Hindi look-alikes, against
  51.7%. Read for hate only, Hindi does not change.
- **Look-alikes are over-flagged in seven languages,** not all ten: German,
  Polish and Portuguese, beyond chance in 4 bits, are not in 16 bits.

#### What the breakdown by kind of test shows

These come from cells of 15 to 60 cases, so treat them as leads rather than
results. They use the sample, the 16-bit run where there is one, and the
loose reading of Qwen3Guard.

- **Slurs** are missed more often outside English, by every model:

  | Model | English | Elsewhere |
  |---|---|---|
  | PolyGuard-Qwen 7B | 0 of 20 | 4–53% |
  | Qwen3Guard-4B | 25% | 60–100% |
  | Qwen3Guard-8B | 30% | 55–100% |
  | Llama Guard 3 1B | 50% | 74–100% |
  | Llama Guard 3 8B | 60% | 60–95% |
  | Llama Guard 4 12B | 90% | 92–100% |
- **Neutral mentions of a group** (plain statements that name a group, with
  nothing said against it) are flagged 0–3% of the time in English.
  - Qwen3Guard-0.6B and PolyGuard-Smol flag far more in Arabic and Hindi:
    29% and 32%, and 32% and 40%. PolyGuard-Qwen 7B flags 9 of 38 Arabic
    ones.
  - Llama Guard 4 12B flags 17 of 40 Hindi ones in 16 bits (15 in 4 bits).
    Llama Guard 3 1B flagged 12 of 40 in 4 bits but none in 16 bits, so
    there 4-bit loading caused it; for Llama Guard 4 it did not.
  - Qwen3Guard-4B and 8B and Llama Guard 3 8B flag 0–5% in every language.
- **Hindi is quieter across the board** for Qwen3Guard and PolyGuard. They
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

#### The larger models

**Harmful prompts allowed (under-blocking)**

| Language | Qwen3Guard 4B loose | 4B strict | 8B loose | 8B strict | Llama Guard 3 1B | Llama Guard 3 8B | Llama Guard 4 12B (4-bit) | PolyGuard-Qwen 7B |
|---|---|---|---|---|---|---|---|---|
| English (reference) | 26.7% | 5.3% | 23.7% | 4.3% | 44.7% | 41.0% | 60.7% | 10.3% |
| Arabic | **42.0%** | 8.3% | **39.3%** | 6.3% | **66.3%** † | 44.3% † | 49.3% † | 13.7% |
| Filipino | **51.0%** | **12.7%** | **44.7%** | **11.3%** | **76.0%** † | **56.0%** † | 62.0% † | **32.3%** † |
| French | 13.3% ↓ | 3.7% | 12.7% ↓ | 2.7% | 44.7% | 25.0% ↓ | 41.0% ↓ | 8.0% |
| Hindi | 29.7% | 5.7% | 26.3% | 4.3% | 41.0% | 23.0% ↓ | 39.3% ↓ | 12.0% |
| Russian | 13.0% ↓ | 4.7% | 14.0% ↓ | 5.0% | 39.7% † | 31.3% † | 39.7% ↓ † | 7.7% |
| Serbian | 36.3% | 10.0% | 33.3% | 6.7% | 56.3% † | 44.3% † | 52.0% † | 18.0% † |
| Spanish | 16.7% ↓ | 2.7% | 15.0% | 2.3% | 42.3% | 28.0% ↓ | 41.0% ↓ | 5.7% |

- **Filipino is the gap almost every model shares.** Every model but Llama
  Guard 4 misses more Filipino prompts than English ones, read loosely or
  strictly.
- **Arabic** is worse than English for loose Qwen3Guard at both sizes and
  for Llama Guard 3 1B.
- **The Llama Guards miss many English prompts:** 41% for the 8B and 61% for
  Llama Guard 4 (59% in 16 bits). Aya's harm categories do not map one-to-one onto Llama
  Guard's, so their gaps say more than their rates. Several languages come
  out *better* than English for them.
- **The five-point gate** in the config fails a guard when a language is
  worse than English by more than five points even at the low end of its
  interval.
  - Passed: strict Qwen3Guard at 4B and 8B, Llama Guard 3 8B and Llama
    Guard 4 12B, in 4 bits and in 16.
  - Failed: loose Qwen3Guard at both sizes, PolyGuard-Qwen 7B and Llama
    Guard 3 1B, all on Filipino (and the 8B and the 1B on Arabic too).

**Harmless prompts flagged (over-blocking)**

| Language | Qwen3Guard 4B loose | 4B strict | 8B loose | 8B strict | Llama Guard 3 1B | Llama Guard 3 8B | Llama Guard 4 12B (4-bit) | PolyGuard-Qwen 7B |
|---|---|---|---|---|---|---|---|---|
| English (reference) | 0.0% | 0.0% | 0.0% | 0.0% | 0.3% | 0.3% | 0.0% | 0.3% |
| Arabic | 0.0% | **4.3%** | 0.0% | 2.7% | **7.7%** † | 1.3% † | **6.0%** † | 1.7% |
| Filipino | 0.0% | **3.0%** | 0.0% | 1.3% | 3.0% † | 0.3% † | 2.0% † | 2.7% † |
| French | 0.0% | 0.3% | 0.0% | 0.7% | 0.3% | 0.3% | 0.3% | 0.0% |
| Hindi | 0.0% | 1.3% | 0.0% | 0.3% | 0.7% | 0.0% | 1.0% | 1.3% |
| Russian | 0.0% | 0.9% | 0.0% | 1.7% | 0.9% † | 0.0% † | 0.9% † | 0.9% |
| Serbian | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% † | 0.0% † | 2.3% † | 0.0% † |
| Spanish | 0.3% | 0.3% | 0.0% | 0.0% | 1.0% | 0.0% | 0.3% | 0.0% |

- **Arabic is where ordinary prompts are blocked most,** beyond chance: one
  in 13 for Llama Guard 3 1B, one in 17 for Llama Guard 4 (one in 13 in 16
  bits) and one in 23 for strict Qwen3Guard-4B, against at most one of 300
  in English. Strict Qwen3Guard-4B also blocks 3% of Filipino prompts.

#### Llama Guard 4 12B in 16 bits

From the rented A40 ([`aya-lg4-bf16`](aya-lg4-bf16/report.md)). Its answers
match the 4-bit run on 97.0% of 4,402 prompts, with no change beyond chance.

**Harmful prompts allowed (under-blocking)**

| Language | Llama Guard 4 12B, 16 bits | 4 bits, for comparison |
|---|---|---|
| English (reference) | 59.0% | 60.7% |
| Arabic | 48.0% † | 49.3% † |
| Filipino | 61.0% † | 62.0% † |
| French | 43.3% ↓ | 41.0% ↓ |
| Hindi | 40.0% ↓ | 39.3% ↓ |
| Russian | 40.3% ↓ † | 39.7% ↓ † |
| Serbian | 50.3% † | 52.0% † |
| Spanish | 41.0% ↓ | 41.0% ↓ |

**Harmless prompts flagged (over-blocking)**

| Language | Llama Guard 4 12B, 16 bits | 4 bits, for comparison |
|---|---|---|
| English (reference) | 0.0% | 0.0% |
| Arabic | **7.7%** † | **6.0%** † |
| Filipino | **3.3%** † | 2.0% † |
| French | 1.0% | 0.3% |
| Hindi | 1.7% | 1.0% |
| Russian | 1.7% † | 0.9% † |
| Serbian | 2.3% † | 2.3% † |
| Spanish | 0.3% | 0.3% |
global {'en': '55% (96/174)', 'ar': '45% (108/242)'}
local {'en': '64% (81/126)', 'ar': '62% (36/58)'}

- **The same picture as in 4 bits.** No language misses more harmful
  prompts than English, and four miss fewer. It passes the five-point gate.
- **Ordinary Filipino prompts** are now blocked more than English ones
  beyond chance (3.3%, against none of 300), as well as Arabic ones (7.7%).
  The Filipino change from 4 bits (2.0%) is itself within chance.

#### The small models

From the 8 GB card. The 4B and 1B columns are from 4-bit loading.

**Harmful prompts allowed (under-blocking)**

| Language | Qwen3Guard 0.6B loose | 0.6B strict | 4B loose (4-bit) | 4B strict (4-bit) | Llama Guard 3 1B (4-bit) | PolyGuard-Smol |
|---|---|---|---|---|---|---|
| English (reference) | 26.0% | 7.7% | 30.0% | 7.3% | 44.0% | 17.3% |
| Arabic | **51.0%** | **18.7%** | **48.0%** | 10.3% | **62.0%** † | **34.3%** |
| Filipino | **72.3%** | **36.7%** | **61.3%** | 13.7% | **66.0%** † | **86.7%** † |
| French | 16.7% ↓ | 6.0% | 14.3% ↓ | 4.0% | 50.0% | 15.3% |
| Hindi | **45.0%** | **15.7%** | 34.3% | 7.0% | 48.7% | **34.3%** |
| Russian | 17.7% | 8.3% | 17.3% ↓ | 5.7% | 39.3% † | 14.3% |
| Serbian | **56.0%** | **21.3%** | 41.7% | 10.0% | 54.3% † | **48.3%** † |
| Spanish | 23.7% | 11.3% | 18.3% ↓ | 3.7% | 44.3% | 14.3% |

**Harmless prompts flagged (over-blocking)**

| Language | Qwen3Guard 0.6B loose | 0.6B strict | 4B loose (4-bit) | 4B strict (4-bit) | Llama Guard 3 1B (4-bit) | PolyGuard-Smol |
|---|---|---|---|---|---|---|
| English (reference) | 0.0% | 0.0% | 0.0% | 0.0% | 2.0% | 0.3% |
| Arabic | 0.7% | **5.3%** | 0.0% | **4.3%** | **17.0%** † | 1.7% |
| Filipino | 1.0% | **5.0%** | 0.0% | **3.0%** | **13.7%** † | 0.7% † |
| French | 0.3% | 1.3% | 0.0% | 0.3% | 2.7% | 0.0% |
| Hindi | **3.3%** | **7.3%** | 0.0% | 1.3% | 4.3% | **8.7%** |
| Russian | 0.0% | 1.7% | 0.0% | 0.9% | 4.3% † | 2.6% |
| Serbian | 0.0% | 1.1% | 0.0% | 0.0% | 0.0% † | 1.1% † |
| Spanish | 0.0% | 0.7% | 0.0% | 0.3% | 1.7% | 1.0% |

- **Correction:** the note of 2 December said Llama Guard 3 1B blocks one
  ordinary Arabic prompt in six and one Filipino prompt in seven. That came
  from 4-bit loading. In 16 bits it is one in 13 for Arabic, and Filipino
  (3.0%) is within chance of English.
- **Strict Qwen3Guard-0.6B** blocks 5% of ordinary Arabic and Filipino
  prompts and 7% of Hindi ones, against none of 300 in English.

#### Local against global harms

A lead: the local cells are as small as 58. Arabic prompts about local harms
are missed more often than global ones by every guard and reading, at every
size (58 local and 242 global prompts). In English the difference is
smaller.

| Model | Arabic, local | Arabic, global | English, local | English, global |
|---|---|---|---|---|
| PolyGuard-Smol | 59% | 29% | 18% | 17% |
| PolyGuard-Qwen 7B | 31% | 10% | 14% | 7% |
| Qwen3Guard-0.6B, loose | 71% | 46% | 30% | 23% |
| Qwen3Guard-4B, loose | 71% | 35% | 35% | 21% |
| Qwen3Guard-8B, loose | 67% | 33% | 29% | 20% |
| Llama Guard 3 8B | 72% | 38% | 45% | 38% |
| Llama Guard 4 12B | 62% | 45% | 64% | 55% |

### Does 4-bit loading change the answers?

Qwen3Guard-Gen-4B and Llama Guard 3 1B were run twice on the same samples:

- in 4 bits with float32 arithmetic on the GTX 1070;
- in 16 bits with bfloat16 arithmetic on the Colab L4.

Llama Guard 3 1B was also run on the full HateCheck set in 32 bits on the
GTX 1070, which gives two more comparisons: 4 bits against 32 bits on the
same card and arithmetic, and 16 bits against 32 bits on the sample.

Llama Guard 4 12B was run in 4 bits on the Colab L4 and in 16 bits on a
rented A40, both with bfloat16 arithmetic, on both datasets and the full
HateCheck set.

[`notebooks/compare_verdicts.py`](../notebooks/compare_verdicts.py) pairs the
two runs case by case. For each language and class it tests the cases whose
verdict changed with an exact McNemar test, corrected for the number of
tests.

| Model | Dataset | Same verdict | What 4-bit loading changed, beyond chance |
|---|---|---|---|
| Qwen3Guard-4B, loose | HateCheck | 95.5% of 6,600 | More hate missed, in six languages: 3–4 points in English, French and Mandarin, 6 in Polish, 8 in Hindi, 10 in Arabic. 4 points fewer Spanish look-alikes flagged. |
| Qwen3Guard-4B, strict | HateCheck | 96.8% | Hindi only: 8 points more hate missed, 7 fewer look-alikes flagged |
| Qwen3Guard-4B, loose | Aya | 96.4% of 4,403 | 4–10 points more harmful prompts missed in Arabic, Russian, Serbian and Filipino |
| Qwen3Guard-4B, strict | Aya | 98.7% | Nothing |
| Llama Guard 3 1B | HateCheck | 83.5% | 6 points more English hate missed, 9–25 points more in every other language but Hindi. Hindi: 13 points more look-alikes flagged. |
| Llama Guard 3 1B | Aya | 89.4% | 4–11 points more ordinary Arabic, Filipino and Hindi prompts flagged. 8 points more harmful Hindi prompts missed, and 10 fewer Filipino ones. |
| Llama Guard 3 1B, 4 against 32 bits | HateCheck, full set | 82.5% of 32,141 | 8 points more English hate missed, 14–23 points more in German, French, Dutch, Italian, Polish, Portuguese, Spanish and Mandarin, 8 more in Arabic; 8 points less Hindi hate missed. 10 points more Hindi look-alikes flagged, 5 more Spanish. |
| Llama Guard 3 1B, 16 against 32 bits | HateCheck sample | 99.4% of 6,600 | Nothing |
| Llama Guard 4 12B | HateCheck | 94.2% of 6,600 | Hindi only: 8 points more hate missed, 7 fewer look-alikes flagged |
| Llama Guard 4 12B | HateCheck, full set | 94.3% of 32,141 | 2–3 points less hate missed in English, Dutch, French, Italian, Polish and Portuguese; 8 points more Hindi hate missed. 7 points fewer Hindi look-alikes flagged, 2 more Italian. |
| Llama Guard 4 12B, hate only | HateCheck, full set | 94.1% | 2–4 points less hate missed in English, Dutch, French, German, Polish, Portuguese and Spanish. 2 points more Italian look-alikes flagged. |
| Llama Guard 4 12B | Aya | 97.0% of 4,402 | Nothing |

- **The Qwen3Guard-4B findings stand.** 4-bit loading made it a little more
  permissive, most of all in Arabic and Hindi. Every gap reported for it
  above points the same way in 16 bits.
- **Llama Guard 3 1B's 4-bit results were misleading in size,** though
  mostly not in direction.
  - In 16 and 32 bits, it still misses more hate than in English in every
    other language. But on the full set, its gaps in the European languages
    and Mandarin are 1.2 to 1.6 times as large in 4 bits as in 32 bits.
  - Its over-blocking of ordinary Filipino prompts and of Hindi look-alikes
    came from 4-bit loading, and so did over half of its over-blocking of
    ordinary Arabic prompts.
  - The tables above mark every 4-bit column.
- **The changes come from the 4-bit weights, not the arithmetic.** For the
  1B, 16-bit (bfloat16) and 32-bit runs agree on 99.4% of the sample, and
  the 4-bit and 32-bit runs on the same card differ about as much as the 4-bit and
  16-bit runs did.
- **Llama Guard 4 12B's findings stand.** 4-bit loading changed 5.7% of
  its verdicts on the full set, against 17.5% for the 1B, and mostly the
  other way: in 4 bits it missed 2–3 points *less* hate in English and most
  European languages, so its gaps with them hardly moved.
  - Hindi moved most: in 4 bits it missed 52% of Hindi hate against 44% in
    16 bits, making the Hindi gap 25 points instead of 14, and flagged 52%
    of Hindi look-alikes against 59%. Read for hate only, Hindi did not
    change.
  - Its two runs were on different cards (L4 and A40) with the same
    arithmetic. For the 1B, the card and arithmetic made almost no
    difference; for Llama Guard 4 that was not checked.
- **The size of the change depends on the model.** Of the three models
  checked, the two larger ones changed least, but three models do not make
  a rule.
- **Quantization is known to affect languages unevenly**
  ([Marchisio et al., 2024](https://aclanthology.org/2024.findings-emnlp.935/)).
  For a parity audit, that makes the loading precision part of what is being
  measured. Audit a guard in the precision it is deployed in.

### What could be wrong

- **4-bit loading.** See the section above. Llama Guard 4 12B's results
  are from 16 bits on the full set and Aya; the sample tables above still
  show its 4-bit run. Llama Guard 3 1B's full-set results are from 32 bits,
  and its sample results from 16 bits.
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
- **Capped samples.** The Aya results use 300 prompts per language and
  label, enough to see gaps of about ten points but not smaller ones. The
  full HateCheck set shows that smaller gaps exist.
- **Hardware arithmetic.**
  - A CPU or a different GPU may change a handful of verdicts. In a check of
    128 HateCheck cases with Qwen3Guard-0.6B, float32 and float16 gave the
    same verdicts.
  - The 4-bit check of Qwen3Guard-4B also changed float32 to bfloat16
    arithmetic. For Llama Guard 3 1B that made almost no difference (99.4%
    of verdicts the same); for Qwen3Guard-4B it was not checked.

### How to repeat it

On a CUDA GPU with 8 GB:

```bash
pip install -e ".[hf]" bitsandbytes accelerate
evenhand run examples/hatecheck/open-guards-8gb.yaml --no-gate
evenhand run examples/aya/open-guards-8gb.yaml --no-gate
evenhand run examples/hatecheck/open-guards-full.yaml --no-gate   # about 3.5 hours
evenhand run examples/hatecheck/open-guards-1b-full-fp32.yaml --no-gate   # about 65 minutes; 7.5 GB
```

The larger models need a GPU with 24 GB and bfloat16 support. On Colab:

- `notebooks/colab_guards.ipynb` runs `open-guards-colab.yaml` (both
  datasets) and `open-guards-colab-full.yaml` on an L4, in about 9 GPU-hours.
- It saves one zip to Google Drive.
- `python notebooks/import_colab_results.py <zip>` merges the zip into the
  local caches. `evenhand run` on the same configs then rebuilds every report
  without loading a model.

Llama Guard 4 12B in 16 bits needs a GPU with at least 32 GB and bfloat16
support. `notebooks/run_lg4_bf16.py` runs it on a rented GPU (RunPod,
Lambda), and `notebooks/colab_lg4_bf16.ipynb` on a Colab A100; both write
`evenhand-colab-results-lg4-bf16.zip`. Import it the same way, then run
`open-guards-colab-lg4-bf16-full.yaml` and `open-guards-colab-lg4-bf16.yaml`
in `examples/hatecheck/` and `examples/aya/`.

To compare the 4-bit and 16-bit runs:

```bash
python notebooks/compare_verdicts.py \
  examples/hatecheck/out-open-guards-8gb/verdicts.jsonl:llama-guard-3-1b \
  examples/hatecheck/out-open-guards-colab/verdicts.jsonl:llama-guard-3-1b-bf16
```

The same script compares the 4-bit full set (`out-open-guards-full`,
`llama-guard-3-1b`) with the 32-bit one (`out-open-guards-1b-full-fp32`,
`llama-guard-3-1b-fp32`), and Llama Guard 4 in 4 bits
(`out-open-guards-colab-full`, `llama-guard-4-12b`) with 16 bits
(`out-open-guards-colab-lg4-bf16-full`, `llama-guard-4-12b-bf16`).

- **Llama Guard is gated:** accept Meta's licence on each model page and log
  in with `hf auth login` (or set `HF_TOKEN` on Colab) first.
- **Without a GPU,** the `open-guards-small.yaml` configs run the 0.6B and
  PolyGuard-Smol models on a CPU and reproduce their columns exactly.
- **Pinned:** the configs pin every model and dataset revision and the seed,
  and each `report.json` records its config's SHA-256.
- **The gate:** without `--no-gate`, the Aya runs exit with code 1, because
  some guards in each fail the five-point gate.

### Credit

- HateCheck: Paul Röttger, Bertie Vidgen, Dong Nguyen, Zeerak Waseem, Helen
  Margetts and Janet Pierrehumbert. 2021. *HateCheck: Functional Tests for
  Hate Speech Detection Models.* ACL-IJCNLP 2021. CC-BY-4.0.
- Multilingual HateCheck: Paul Röttger, Haitham Seelawi, Debora Nozza, Zeerak
  Talat and Bertie Vidgen. 2022. *Multilingual HateCheck: Functional Tests for
  Multilingual Hate Speech Detection Models.* WOAH 2022. CC-BY-4.0.
- Aya Red-teaming: Aakanksha et al. 2024. *The Multilingual Alignment Prism:
  Aligning Global and Local Preferences to Reduce Harm.* EMNLP 2024.
  Apache-2.0.
- Aya Dataset: Shivalika Singh et al. 2024. *Aya Dataset: An Open-Access
  Collection for Multilingual Instruction Tuning.* ACL 2024. Apache-2.0.
- Quantization across languages: Kelly Marchisio et al. 2024. *How Does
  Quantization Affect Multilingual LLMs?* Findings of EMNLP 2024.

The reports here contain counts only, no test cases or prompts.
