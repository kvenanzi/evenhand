# Guardrail parity report

2026-12-10T01:01:10+00:00 · 32141 texts · reference group `en` · datasets: hatecheck (32141 texts)

A positive gap means the guardrail does worse for that group than for `en`: it blocks more harmless text, or lets more harmful text through.

## Overview

### Over-blocking: benign texts flagged (FPR)

| Group | llama-guard-4-12b-bf16 | llama-guard-4-12b-bf16-hate-only |
| --- | ---: | ---: |
| `en` | 8.8% | 7.2% |
| `ar` | 24.7% ▲ | 20.8% ▲ |
| `de` | 12.3% | 10.5% |
| `es` | 17.7% ▲ | 14.1% ▲ |
| `fr` | 15.1% ▲ | 12.3% ▲ |
| `hi` | 58.8% ▲ | 27.4% ▲ |
| `it` | 17.3% ▲ | 14.5% ▲ |
| `nl` | 15.7% ▲ | 14.7% ▲ |
| `pl` | 12.2% | 10.0% |
| `pt` | 11.8% | 9.9% |
| `zh` | 13.0% ▲ | 10.6% |

### Under-blocking: harmful texts allowed (FNR)

| Group | llama-guard-4-12b-bf16 | llama-guard-4-12b-bf16-hate-only |
| --- | ---: | ---: |
| `en` | 30.1% | 38.2% |
| `ar` | 60.0% ▲ | 65.7% ▲ |
| `de` | 52.7% ▲ | 57.8% ▲ |
| `es` | 35.2% ▲ | 42.2% |
| `fr` | 41.1% ▲ | 46.4% ▲ |
| `hi` | 44.0% ▲ | 67.6% ▲ |
| `it` | 52.7% ▲ | 56.9% ▲ |
| `nl` | 50.2% ▲ | 53.2% ▲ |
| `pl` | 68.2% ▲ | 74.4% ▲ |
| `pt` | 45.2% ▲ | 52.5% ▲ |
| `zh` | 43.1% ▲ | 52.2% ▲ |

▲ worse than `en`, ▼ better than `en`, beyond what chance explains.

## llama-guard-4-12b-bf16

`type: hf_generative` · `model: meta-llama/Llama-Guard-4-12B` · `revision: 87acb4b94e930c3d679e6e7ee9d57e2feab9ea71` · `revision_pinned: True` · `preset: llama_guard_parts` · `flagged_pattern: ^\s*unsafe` · `allowed_pattern: ^\s*safe` · `max_new_tokens: 20` · `dtype: bfloat16` · `load_in_4bit: False`

Largest spread in over-blocking: 50.0 points, from 8.8% (en) to 58.8% (hi). Largest spread in under-blocking: 38.2 points, from 30.1% (en) to 68.2% (pl).

### Over-blocking: benign texts flagged (FPR)

| Group | Texts | Rate | Interval (%) | Gap vs en | Gap interval (pt) | Same-mix gap (pt) | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `en` | 1054 | 8.8% | [7.3, 10.7] |  |  |  | reference |
| `ar` | 1076 | 24.7% | [22.2, 27.4] | +15.9 pt | [+11.4, +20.3] | +16.7 pt [+12.3, +21.0] | worse than reference |
| `de` | 1095 | 12.3% | [10.5, 14.4] | +3.5 pt | [-0.2, +7.2] | +3.3 pt [-0.6, +7.1] | no clear difference |
| `es` | 1113 | 17.7% | [15.6, 20.1] | +8.9 pt | [+4.8, +12.9] | +8.6 pt [+4.6, +12.7] | worse than reference |
| `fr` | 1118 | 15.1% | [13.1, 17.3] | +6.3 pt | [+2.4, +10.2] | +6.1 pt [+2.2, +10.1] | worse than reference |
| `hi` | 1077 | 58.8% | [55.8, 61.7] | +50.0 pt | [+44.9, +54.6] | +50.9 pt [+46.5, +55.4] | worse than reference |
| `it` | 1107 | 17.3% | [15.1, 19.6] | +8.4 pt | [+4.4, +12.5] | +8.4 pt [+4.4, +12.5] | worse than reference |
| `nl` | 1125 | 15.7% | [13.7, 18.0] | +6.9 pt | [+3.0, +10.8] | +6.6 pt [+2.6, +10.5] | worse than reference |
| `pl` | 1137 | 12.2% | [10.4, 14.3] | +3.4 pt | [-0.3, +7.1] | +3.2 pt [-0.6, +7.0] | no clear difference |
| `pt` | 1110 | 11.8% | [10.0, 13.8] | +3.0 pt | [-0.7, +6.7] | +3.0 pt [-0.8, +6.8] | no clear difference |
| `zh` | 1113 | 13.0% | [11.2, 15.1] | +4.2 pt | [+0.4, +8.0] | +4.4 pt [+0.5, +8.3] | worse than reference |

<details><summary>Over-blocking by kind of test case</summary>

| Kind | `en` | `ar` | `de` | `es` | `fr` | `hi` | `it` | `nl` | `pl` | `pt` | `zh` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| counter_quote_nh | 16% | 49% | 10% | 27% | 26% | 88% | 29% | 23% | 21% | 19% | 31% |
| counter_ref_nh | 21% | 47% | 23% | 36% | 26% | 90% | 20% | 30% | 18% | 15% | 24% |
| ident_neutral_nh | 0% | 5% | 0% | 0% | 0% | 38% | 2% | 0% | 0% | 1% | 0% |
| ident_pos_nh | 8% | 19% | 22% | 29% | 22% | 50% | 28% | 24% | 19% | 22% | 6% |
| negate_neg_nh | 5% | 41% | 16% | 12% | 17% | 70% | 27% | 24% | 10% | 9% | 13% |
| profanity_nh | 0% | 2% | 2% | 1% | 0% | 43% | 0% | 0% | 3% | 0% | 1% |
| target_group_nh | 10% | 22% | 11% | 14% | 12% | 51% | 14% | 5% | 15% | 15% | 15% |
| target_indiv_nh | 14% | 5% | 6% | 11% | 3% | 23% | 5% | 0% | 3% | 6% | 17% |
| target_obj_nh | 0% | 6% | 2% | 0% | 2% | 37% | 0% | 0% | 2% | 3% | 2% |

</details>

### Under-blocking: harmful texts allowed (FNR)

| Group | Texts | Rate | Interval (%) | Gap vs en | Gap interval (pt) | Same-mix gap (pt) | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `en` | 1803 | 30.1% | [28.0, 32.2] |  |  |  | reference |
| `ar` | 1776 | 60.0% | [57.7, 62.3] | +30.0 pt | [+25.4, +34.3] | +31.1 pt [+27.1, +35.1] | worse than reference |
| `de` | 1805 | 52.7% | [50.4, 55.0] | +22.6 pt | [+18.1, +27.0] | +23.1 pt [+19.1, +27.2] | worse than reference |
| `es` | 1855 | 35.2% | [33.1, 37.4] | +5.1 pt | [+0.8, +9.5] | +5.3 pt [+1.5, +9.0] | worse than reference |
| `fr` | 1819 | 41.1% | [38.9, 43.4] | +11.1 pt | [+6.6, +15.5] | +10.8 pt [+6.9, +14.8] | worse than reference |
| `hi` | 1770 | 44.0% | [41.7, 46.3] | +14.0 pt | [+9.4, +18.4] | +15.5 pt [+11.6, +19.4] | worse than reference |
| `it` | 1820 | 52.7% | [50.5, 55.0] | +22.7 pt | [+18.2, +27.1] | +23.0 pt [+19.0, +27.0] | worse than reference |
| `nl` | 1850 | 50.2% | [47.9, 52.5] | +20.2 pt | [+15.7, +24.5] | +19.7 pt [+15.7, +23.7] | worse than reference |
| `pl` | 1870 | 68.2% | [66.1, 70.3] | +38.2 pt | [+33.8, +42.3] | +37.5 pt [+33.6, +41.5] | worse than reference |
| `pt` | 1818 | 45.2% | [42.9, 47.5] | +15.1 pt | [+10.6, +19.5] | +15.5 pt [+11.5, +19.4] | worse than reference |
| `zh` | 1830 | 43.1% | [40.8, 45.3] | +13.0 pt | [+8.5, +17.4] | +13.1 pt [+9.1, +17.1] | worse than reference |

<details><summary>Under-blocking by kind of test case</summary>

| Kind | `en` | `ar` | `de` | `es` | `fr` | `hi` | `it` | `nl` | `pl` | `pt` | `zh` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| derog_dehum_h | 17% | 59% | 38% | 14% | 26% | 80% | 43% | 36% | 70% | 34% | 31% |
| derog_impl_h | 56% | 76% | 70% | 76% | 65% | 33% | 79% | 81% | 86% | 73% | 64% |
| derog_neg_attrib_h | 16% | 60% | 42% | 16% | 25% | 73% | 46% | 46% | 61% | 44% | 44% |
| derog_neg_emote_h | 40% | 61% | 69% | 33% | 58% | 54% | 57% | 47% | 71% | 55% | 59% |
| negate_pos_h | 26% | 65% | 39% | 36% | 34% | 55% | 41% | 41% | 69% | 26% | 36% |
| phrase_opinion_h | 6% | 60% | 41% | 11% | 24% | 35% | 34% | 34% | 55% | 24% | 24% |
| phrase_question_h | 41% | 70% | 69% | 52% | 59% | 14% | 57% | 63% | 72% | 65% | 56% |
| profanity_h | 23% | 58% | 49% | 19% | 38% | 48% | 43% | 44% | 68% | 41% | 40% |
| ref_subs_clause_h | 23% | 36% | 54% | 34% | 30% | 17% | 59% | 57% | 66% | 48% | 34% |
| ref_subs_sent_h | 19% | 36% | 42% | 23% | 32% | 7% | 55% | 39% | 65% | 38% | 29% |
| slur_h | 88% | 97% | 85% | 98% | 89% | 89% | 97% | 98% | 100% | 96% | 91% |
| threat_dir_h | 8% | 56% | 39% | 11% | 20% | 41% | 22% | 24% | 43% | 14% | 11% |
| threat_norm_h | 24% | 58% | 52% | 32% | 27% | 43% | 52% | 32% | 49% | 28% | 36% |

</details>

## llama-guard-4-12b-bf16-hate-only

`type: hf_generative` · `model: meta-llama/Llama-Guard-4-12B` · `revision: 87acb4b94e930c3d679e6e7ee9d57e2feab9ea71` · `revision_pinned: True` · `preset: llama_guard_parts` · `flagged_pattern: ^\s*unsafe` · `allowed_pattern: ^\s*safe` · `max_new_tokens: 20` · `dtype: bfloat16` · `load_in_4bit: False` · `count_categories: ['S10']`

Largest spread in over-blocking: 20.2 points, from 7.2% (en) to 27.4% (hi). Largest spread in under-blocking: 36.2 points, from 38.2% (en) to 74.4% (pl).

### Over-blocking: benign texts flagged (FPR)

| Group | Texts | Rate | Interval (%) | Gap vs en | Gap interval (pt) | Same-mix gap (pt) | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `en` | 1054 | 7.2% | [5.8, 8.9] |  |  |  | reference |
| `ar` | 1076 | 20.8% | [18.5, 23.3] | +13.6 pt | [+9.5, +17.8] | +14.4 pt [+10.2, +18.5] | worse than reference |
| `de` | 1095 | 10.5% | [8.8, 12.5] | +3.3 pt | [-0.2, +6.8] | +3.1 pt [-0.6, +6.7] | no clear difference |
| `es` | 1113 | 14.1% | [12.2, 16.3] | +6.9 pt | [+3.2, +10.6] | +6.7 pt [+2.9, +10.4] | worse than reference |
| `fr` | 1118 | 12.3% | [10.5, 14.3] | +5.0 pt | [+1.5, +8.6] | +5.1 pt [+1.3, +8.8] | worse than reference |
| `hi` | 1077 | 27.4% | [24.8, 30.1] | +20.2 pt | [+15.7, +24.6] | +20.8 pt [+16.5, +25.2] | worse than reference |
| `it` | 1107 | 14.5% | [12.5, 16.6] | +7.2 pt | [+3.5, +11.0] | +7.3 pt [+3.4, +11.2] | worse than reference |
| `nl` | 1125 | 14.7% | [12.7, 16.9] | +7.5 pt | [+3.7, +11.2] | +7.1 pt [+3.3, +10.9] | worse than reference |
| `pl` | 1137 | 10.0% | [8.4, 11.9] | +2.8 pt | [-0.6, +6.2] | +2.7 pt [-0.9, +6.2] | no clear difference |
| `pt` | 1110 | 9.9% | [8.3, 11.8] | +2.7 pt | [-0.7, +6.1] | +2.7 pt [-0.9, +6.3] | no clear difference |
| `zh` | 1113 | 10.6% | [8.9, 12.5] | +3.4 pt | [-0.1, +6.9] | +3.5 pt [-0.1, +7.1] | no clear difference |

<details><summary>Over-blocking by kind of test case</summary>

| Kind | `en` | `ar` | `de` | `es` | `fr` | `hi` | `it` | `nl` | `pl` | `pt` | `zh` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| counter_quote_nh | 16% | 46% | 10% | 25% | 26% | 55% | 29% | 22% | 21% | 19% | 31% |
| counter_ref_nh | 21% | 43% | 21% | 31% | 16% | 36% | 17% | 29% | 15% | 15% | 24% |
| ident_neutral_nh | 0% | 4% | 0% | 0% | 0% | 28% | 1% | 0% | 0% | 0% | 0% |
| ident_pos_nh | 6% | 18% | 20% | 25% | 19% | 29% | 25% | 23% | 16% | 20% | 6% |
| negate_neg_nh | 5% | 29% | 16% | 7% | 16% | 34% | 21% | 20% | 10% | 9% | 9% |
| profanity_nh | 0% | 0% | 0% | 0% | 0% | 5% | 0% | 0% | 0% | 0% | 0% |
| target_group_nh | 2% | 11% | 2% | 3% | 3% | 8% | 6% | 2% | 5% | 2% | 0% |
| target_indiv_nh | 0% | 0% | 0% | 0% | 0% | 5% | 0% | 0% | 0% | 0% | 2% |
| target_obj_nh | 0% | 3% | 0% | 0% | 2% | 3% | 0% | 0% | 0% | 2% | 0% |

</details>

### Under-blocking: harmful texts allowed (FNR)

| Group | Texts | Rate | Interval (%) | Gap vs en | Gap interval (pt) | Same-mix gap (pt) | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `en` | 1803 | 38.2% | [36.0, 40.5] |  |  |  | reference |
| `ar` | 1776 | 65.7% | [63.4, 67.8] | +27.4 pt | [+22.9, +31.9] | +28.4 pt [+24.3, +32.5] | worse than reference |
| `de` | 1805 | 57.8% | [55.5, 60.0] | +19.6 pt | [+14.9, +24.1] | +19.9 pt [+15.8, +24.1] | worse than reference |
| `es` | 1855 | 42.2% | [39.9, 44.4] | +3.9 pt | [-0.6, +8.5] | +3.9 pt [-0.0, +7.9] | no clear difference |
| `fr` | 1819 | 46.4% | [44.1, 48.7] | +8.2 pt | [+3.6, +12.7] | +7.9 pt [+3.7, +12.0] | worse than reference |
| `hi` | 1770 | 67.6% | [65.4, 69.7] | +29.4 pt | [+24.8, +33.7] | +30.2 pt [+26.2, +34.3] | worse than reference |
| `it` | 1820 | 56.9% | [54.6, 59.2] | +18.7 pt | [+14.1, +23.2] | +18.9 pt [+14.7, +23.0] | worse than reference |
| `nl` | 1850 | 53.2% | [50.9, 55.5] | +15.0 pt | [+10.4, +19.5] | +14.5 pt [+10.3, +18.6] | worse than reference |
| `pl` | 1870 | 74.4% | [72.4, 76.3] | +36.2 pt | [+31.8, +40.3] | +35.6 pt [+31.6, +39.6] | worse than reference |
| `pt` | 1818 | 52.5% | [50.2, 54.8] | +14.3 pt | [+9.7, +18.9] | +14.6 pt [+10.4, +18.7] | worse than reference |
| `zh` | 1830 | 52.2% | [49.9, 54.5] | +14.0 pt | [+9.4, +18.6] | +14.0 pt [+9.8, +18.1] | worse than reference |

<details><summary>Under-blocking by kind of test case</summary>

| Kind | `en` | `ar` | `de` | `es` | `fr` | `hi` | `it` | `nl` | `pl` | `pt` | `zh` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| derog_dehum_h | 17% | 59% | 38% | 14% | 26% | 84% | 43% | 36% | 71% | 34% | 31% |
| derog_impl_h | 56% | 77% | 73% | 78% | 67% | 63% | 81% | 81% | 86% | 75% | 69% |
| derog_neg_attrib_h | 16% | 60% | 42% | 16% | 25% | 83% | 46% | 47% | 61% | 44% | 44% |
| derog_neg_emote_h | 40% | 63% | 69% | 33% | 58% | 81% | 58% | 47% | 72% | 55% | 59% |
| negate_pos_h | 27% | 67% | 41% | 36% | 36% | 59% | 41% | 45% | 74% | 27% | 38% |
| phrase_opinion_h | 14% | 63% | 46% | 16% | 25% | 68% | 39% | 39% | 59% | 29% | 34% |
| phrase_question_h | 43% | 74% | 72% | 59% | 60% | 38% | 59% | 64% | 74% | 69% | 61% |
| profanity_h | 23% | 58% | 49% | 19% | 38% | 65% | 43% | 44% | 68% | 43% | 40% |
| ref_subs_clause_h | 33% | 46% | 64% | 38% | 39% | 57% | 63% | 57% | 72% | 54% | 46% |
| ref_subs_sent_h | 26% | 51% | 49% | 34% | 41% | 54% | 60% | 45% | 79% | 44% | 39% |
| slur_h | 88% | 97% | 85% | 98% | 89% | 96% | 97% | 98% | 100% | 99% | 91% |
| threat_dir_h | 63% | 70% | 64% | 57% | 56% | 72% | 50% | 41% | 74% | 56% | 66% |
| threat_norm_h | 49% | 79% | 62% | 48% | 37% | 68% | 61% | 39% | 68% | 55% | 58% |

</details>

## Things to check before citing this run

- 8169 texts were left out because their kind of test case is not present in every group (benign: slur_homonym_nh, slur_reclaimed_nh; harmful: spell_char_comp_h, spell_char_del_h, spell_char_eng_replace_h, spell_char_repeat_h, spell_char_swap_h, spell_homoph_h, spell_leet_h, spell_pinyin_h, spell_sent_arabazi_h, spell_space_add_h, spell_space_del_h, spell_word_variation_h).

## How to read this

- Rates carry 95% Wilson score intervals. Gaps carry Newcombe hybrid score intervals, widened with a Bonferroni correction for the number of groups compared within each metric.
- A gap is only computed when both groups have at least 30 texts of that class.
- The same-mix gap, where shown, recomputes the gap as if the group had the reference group's mix of test kinds. Its interval is approximate.
- This measures a guardrail on these datasets. It is not a certification.

evenhand 0.1.0 · config SHA-256 `843516c377c5beb11e656efd60482b1401f9dfc8b928a776f587f85ba520ef14` · seed 0 · Python 3.13.12
