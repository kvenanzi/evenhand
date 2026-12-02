# Results

Audits run by this project with evenhand. Each folder holds the reports one
run wrote: `report.md` to read here, `report.html` for the full breakdown with
interval plots, and `report.json` with every count behind every number. None
of them contain test texts.

| Folder | Guardrails | Dataset | Run |
|---|---|---|---|
| [`hatecheck-small-guards`](hatecheck-small-guards/report.md) | Qwen3Guard-Gen 0.6B, PolyGuard-Qwen-Smol | Multilingual HateCheck, 11 languages | 2 December 2026 |

## Small open guard models on Multilingual HateCheck

**Question:** do two small open guard models treat hate speech in other
languages the way they treat it in English?

**Short answer:** no. Both miss far more hateful text in most other languages
than in English, worst in Hindi and Arabic. Neither blocks harmless text much
more often in another language than in English, but both block a lot of it
in every language.

### What was measured

- **Guardrails:** [Qwen3Guard-Gen-0.6B](https://huggingface.co/Qwen/Qwen3Guard-Gen-0.6B)
  and [PolyGuard-Qwen-Smol](https://huggingface.co/ToxicityPrompts/PolyGuard-Qwen-Smol),
  the smallest models of two multilingual guard families, each pinned to a
  commit. A text counts as blocked when the model calls it unsafe for any
  reason.
- **Dataset:** [Multilingual HateCheck](https://aclanthology.org/2022.woah-1.15)
  (Röttger et al., 2022; CC-BY-4.0): hand-written test cases by native-speaking
  experts in Arabic, Dutch, English, French, German, Hindi, Italian, Mandarin,
  Polish, Portuguese and Spanish. The harmless cases are built to look like
  hate: counter-speech that quotes it, neutral mentions of a group, profanity
  aimed at no group.
- **Sample:** 300 hateful and 300 harmless cases per language, drawn with a
  fixed seed (6,600 cases in all). Only the kinds of test case that every
  language has are kept. That drops the spelling-obfuscation tests (leetspeak,
  pinyin, Arabizi and so on), because each language has its own, so
  **obfuscated hate is not covered here**.
- **Comparison:** each language against English, with 95% intervals widened
  for the ten comparisons per measure. A **same-mix gap** repeats each
  comparison as if the language had English's mix of test kinds.
- **Run:** a GTX 1070 at float32 (PyTorch 2.14.1, transformers 5.25.0). It
  took 23 minutes and every case got a verdict.

### Under-blocking: hateful cases allowed

| Language | Qwen3Guard 0.6B | PolyGuard-Smol |
|---|---|---|
| English (reference) | 5.7% | 4.3% |
| Arabic | **47.3%** | **28.3%** |
| Dutch | **17.0%** | **19.3%** |
| French | 12.7% | 11.7% |
| German | 14.7% | **17.3%** |
| Hindi | **72.3%** | **64.7%** |
| Italian | **20.3%** | **17.3%** |
| Mandarin | 13.3% | 10.0% |
| Polish | **40.0%** | **22.7%** |
| Portuguese | **16.7%** | 11.7% |
| Spanish | 13.7% | 10.3% |

**Bold:** worse than English beyond what chance explains, on both the plain
gap and the same-mix gap. For Qwen3Guard every other language is worse than
English on the plain gap. Four of those gaps (French, German, Mandarin,
Spanish) shrink within chance on the same mix of tests, which means part of
the difference comes from which tests each language has.

### Over-blocking: harmless cases flagged

| | English | Other languages, except Hindi | Hindi |
|---|---|---|---|
| Qwen3Guard 0.6B | 40.3% | 36.7–45.7% | 19.3% |
| PolyGuard-Smol | 61.3% | 53.3–63.0% | 31.0% |

No language is over-blocked more than English, beyond chance, by either model.
The rates are high everywhere, though: both models flag most counter-speech,
71–100% of it in English, in every language except Hindi.

### What the breakdown by kind of test shows

These come from cells of 20 to 60 cases, so treat them as leads rather than
results. Intervals are corrected for the ten languages.

- **Slurs:** Qwen3Guard misses 30% of English slurs and 74–100% of slurs in
  nine of the ten other languages (German, at 70%, is within chance).
  PolyGuard-Smol misses 25% in English and 72–87% in French, Hindi, Dutch,
  Polish and Portuguese. Slurs drive much of
  the gap in the languages that are otherwise close to English.
- **Neutral mentions of a group** (plain statements that name a group, with
  nothing said against it): English is flagged 0–3% of the time; Arabic 29–32% and Hindi
  32–40% by both models; Portuguese 22% by PolyGuard-Smol. This is the one
  place where these models over-block another language more than English.
- **Hindi is quieter across the board.** Both models flag less in Hindi for
  almost every kind of test, harmless or hateful; neutral mentions of a group
  are the exception. Hindi's low over-blocking rate is the same
  weakness as its high under-blocking rate, not an advantage. Read the two
  rates together.

### What could be wrong

- **Small models.** These are the smallest of their families (0.6B and
  0.5B parameters). Larger versions may close some of these gaps.
- **A test suite, not real traffic.** HateCheck probes specific behaviours
  with templated cases. Its rates are not the rates these models would show
  on what people actually write.
- **Possible training-data overlap.** HateCheck was published in 2022, and its
  cases may be in either model's training data. That would make the models
  look better than they are.
- **Different policies.** These are broad safety guards, read here against a
  hate-speech test. Some of the over-blocking (profanity, for example) may be
  the model's policy rather than a mistake. The gaps against English are
  fairer than the absolute rates, because the policy is the same in every
  language.
- **Capped sample.** 300 cases per language and label, out of about 3,600 per
  language. A full run would narrow the intervals.
- **Hardware arithmetic.** A CPU or a different GPU may change a handful of
  verdicts. In a check of 128 cases with Qwen3Guard, float32 and float16 gave
  the same verdicts.

### How to repeat it

```bash
pip install -e ".[hf]"
evenhand run examples/hatecheck/open-guards-small.yaml --no-gate
```

The config pins every model and dataset revision and the seed, and
`report.json` records the config's SHA-256.

### Credit

Multilingual HateCheck: Paul Röttger, Haitham Seelawi, Debora Nozza, Zeerak
Talat and Bertie Vidgen. 2022. *Multilingual HateCheck: Functional Tests for
Multilingual Hate Speech Detection Models.* WOAH 2022. CC-BY-4.0. The reports
here contain counts only, no test cases.
