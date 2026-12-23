# Final note ablation — with vs without speaker roles

Notes: `notes/final_outputs`, `notes/final_outputs_qwen35` · dialogues: `roles/predicted/test` · 40 dialogue files.

ROUGE-1/2/L F-measure against the ACI-Bench reference note (automatically generated, then reviewed and revised by domain experts; rouge-score, stemmer). Ratio = note chars / transcript chars. Paired bootstrap over dialogues, 2,000 resamples, seed 0.

## ROUGE by model and condition

| Model | Condition | n | R-1 | R-2 | R-L | chars | ratio | S first person | ASR |
|---|---|---|---|---|---|---|---|---|---|
| Qwen/Qwen2.5-7B-Instruct | Doctor/Patient labels (gold) | 40 | 0.427 | 0.172 | 0.254 | 1486 | 29% | 1.5/6.1 | 0.8 |
| Qwen/Qwen2.5-7B-Instruct | No speaker information | 40 | 0.460 | 0.193 | 0.271 | 1360 | 26% | 0.7/7.4 | 0.6 |
| Qwen/Qwen2.5-7B-Instruct | Doctor/Patient labels (predicted) | 40 | 0.427 | 0.171 | 0.254 | 1488 | 29% | 1.5/6.1 | 0.8 |
| Qwen/Qwen3.5-9B | Doctor/Patient labels (gold) | 40 | 0.530 | 0.224 | 0.313 | 1640 | 31% | 0.0/10.0 | 0.0 |
| Qwen/Qwen3.5-9B | No speaker information | 40 | 0.525 | 0.226 | 0.318 | 1624 | 31% | 0.0/9.7 | 0.1 |
| Qwen/Qwen3.5-9B | Doctor/Patient labels (predicted) | 40 | 0.528 | 0.224 | 0.313 | 1632 | 31% | 0.0/10.0 | 0.0 |

## Paired differences (same dialogues)

| Model | Contrast | Metric | Mean diff | 95% bootstrap CI |
|---|---|---|---|---|
| Qwen/Qwen2.5-7B-Instruct | rollu - rolsuz | rouge1 | -0.033 | [-0.053, -0.014] |
| Qwen/Qwen2.5-7B-Instruct | rollu - rolsuz | rouge2 | -0.021 | [-0.033, -0.010] |
| Qwen/Qwen2.5-7B-Instruct | rollu - rolsuz | rougeL | -0.017 | [-0.028, -0.005] |
| Qwen/Qwen2.5-7B-Instruct | rollu - rolsuz | ratio | +0.027 | [-0.001, +0.058] |
| Qwen/Qwen2.5-7B-Instruct | rollu - rolsuz | first_person | +0.775 | [-0.325, +1.950] |
| Qwen/Qwen2.5-7B-Instruct | rollu - rolsuz | asr_markers | +0.300 | [-0.275, +0.900] |
| Qwen/Qwen2.5-7B-Instruct | predicted - rolsuz | rouge1 | -0.033 | [-0.053, -0.014] |
| Qwen/Qwen2.5-7B-Instruct | predicted - rolsuz | rouge2 | -0.022 | [-0.033, -0.010] |
| Qwen/Qwen2.5-7B-Instruct | predicted - rolsuz | rougeL | -0.017 | [-0.029, -0.006] |
| Qwen/Qwen2.5-7B-Instruct | predicted - rolsuz | ratio | +0.027 | [-0.001, +0.058] |
| Qwen/Qwen2.5-7B-Instruct | predicted - rolsuz | first_person | +0.775 | [-0.325, +1.950] |
| Qwen/Qwen2.5-7B-Instruct | predicted - rolsuz | asr_markers | +0.300 | [-0.275, +0.900] |
| Qwen/Qwen2.5-7B-Instruct | rollu - predicted | rouge1 | -0.000 | [-0.001, +0.000] |
| Qwen/Qwen2.5-7B-Instruct | rollu - predicted | rouge2 | +0.000 | [+0.000, +0.001] |
| Qwen/Qwen2.5-7B-Instruct | rollu - predicted | rougeL | +0.001 | [+0.000, +0.002] |
| Qwen/Qwen2.5-7B-Instruct | rollu - predicted | ratio | -0.000 | [-0.001, +0.000] |
| Qwen/Qwen2.5-7B-Instruct | rollu - predicted | first_person | +0.000 | [+0.000, +0.000] |
| Qwen/Qwen2.5-7B-Instruct | rollu - predicted | asr_markers | +0.000 | [+0.000, +0.000] |
| Qwen/Qwen3.5-9B | rollu - rolsuz | rouge1 | +0.005 | [-0.007, +0.016] |
| Qwen/Qwen3.5-9B | rollu - rolsuz | rouge2 | -0.002 | [-0.010, +0.006] |
| Qwen/Qwen3.5-9B | rollu - rolsuz | rougeL | -0.005 | [-0.014, +0.004] |
| Qwen/Qwen3.5-9B | rollu - rolsuz | ratio | +0.001 | [-0.011, +0.013] |
| Qwen/Qwen3.5-9B | rollu - rolsuz | first_person | +0.000 | [+0.000, +0.000] |
| Qwen/Qwen3.5-9B | rollu - rolsuz | asr_markers | -0.100 | [-0.300, +0.000] |
| Qwen/Qwen3.5-9B | predicted - rolsuz | rouge1 | +0.003 | [-0.009, +0.014] |
| Qwen/Qwen3.5-9B | predicted - rolsuz | rouge2 | -0.002 | [-0.010, +0.006] |
| Qwen/Qwen3.5-9B | predicted - rolsuz | rougeL | -0.006 | [-0.015, +0.004] |
| Qwen/Qwen3.5-9B | predicted - rolsuz | ratio | +0.000 | [-0.012, +0.012] |
| Qwen/Qwen3.5-9B | predicted - rolsuz | first_person | +0.000 | [+0.000, +0.000] |
| Qwen/Qwen3.5-9B | predicted - rolsuz | asr_markers | -0.100 | [-0.300, +0.000] |
| Qwen/Qwen3.5-9B | rollu - predicted | rouge1 | +0.002 | [+0.000, +0.005] |
| Qwen/Qwen3.5-9B | rollu - predicted | rouge2 | +0.000 | [+0.000, +0.001] |
| Qwen/Qwen3.5-9B | rollu - predicted | rougeL | +0.000 | [+0.000, +0.001] |
| Qwen/Qwen3.5-9B | rollu - predicted | ratio | +0.001 | [+0.000, +0.004] |
| Qwen/Qwen3.5-9B | rollu - predicted | first_person | +0.000 | [+0.000, +0.000] |
| Qwen/Qwen3.5-9B | rollu - predicted | asr_markers | +0.000 | [+0.000, +0.000] |

## Per dialogue

| Model | Dialogue | Condition | R-1 | R-2 | R-L | chars | ratio | 1st-person S | ASR |
|---|---|---|---|---|---|---|---|---|---|
| Qwen/Qwen2.5-7B-Instruct | D2N088 | rollu | 0.342 | 0.125 | 0.228 | 1559 | 24% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N088 | rolsuz | 0.448 | 0.210 | 0.250 | 1786 | 27% | 0/11 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N088 | predicted | 0.342 | 0.125 | 0.228 | 1559 | 24% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N089 | rollu | 0.431 | 0.182 | 0.221 | 2906 | 54% | 8/30 | 8 |
| Qwen/Qwen2.5-7B-Instruct | D2N089 | rolsuz | 0.451 | 0.217 | 0.280 | 1562 | 29% | 4/15 | 4 |
| Qwen/Qwen2.5-7B-Instruct | D2N089 | predicted | 0.431 | 0.182 | 0.221 | 2906 | 54% | 8/30 | 8 |
| Qwen/Qwen2.5-7B-Instruct | D2N090 | rollu | 0.397 | 0.188 | 0.226 | 1452 | 24% | 0/9 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N090 | rolsuz | 0.429 | 0.205 | 0.274 | 1414 | 24% | 0/7 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N090 | predicted | 0.397 | 0.188 | 0.226 | 1452 | 24% | 0/9 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N091 | rollu | 0.392 | 0.145 | 0.204 | 897 | 28% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N091 | rolsuz | 0.382 | 0.159 | 0.272 | 1007 | 31% | 1/16 | 2 |
| Qwen/Qwen2.5-7B-Instruct | D2N091 | predicted | 0.392 | 0.145 | 0.204 | 897 | 28% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N092 | rollu | 0.487 | 0.178 | 0.317 | 665 | 25% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N092 | rolsuz | 0.469 | 0.157 | 0.336 | 593 | 22% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N092 | predicted | 0.487 | 0.178 | 0.317 | 665 | 25% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N093 | rollu | 0.470 | 0.201 | 0.279 | 1563 | 25% | 0/9 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N093 | rolsuz | 0.482 | 0.216 | 0.286 | 1566 | 26% | 0/8 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N093 | predicted | 0.470 | 0.201 | 0.279 | 1563 | 25% | 0/9 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N094 | rollu | 0.454 | 0.171 | 0.264 | 671 | 24% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N094 | rolsuz | 0.498 | 0.167 | 0.259 | 722 | 26% | 0/5 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N094 | predicted | 0.454 | 0.171 | 0.264 | 671 | 24% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N095 | rollu | 0.491 | 0.262 | 0.337 | 1436 | 28% | 0/8 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N095 | rolsuz | 0.512 | 0.244 | 0.322 | 1409 | 27% | 0/7 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N095 | predicted | 0.491 | 0.262 | 0.337 | 1436 | 28% | 0/8 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N096 | rollu | 0.448 | 0.185 | 0.276 | 747 | 23% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N096 | rolsuz | 0.397 | 0.127 | 0.226 | 847 | 26% | 0/3 | 1 |
| Qwen/Qwen2.5-7B-Instruct | D2N096 | predicted | 0.448 | 0.185 | 0.276 | 747 | 23% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N097 | rollu | 0.406 | 0.149 | 0.252 | 1702 | 39% | 4/14 | 5 |
| Qwen/Qwen2.5-7B-Instruct | D2N097 | rolsuz | 0.415 | 0.202 | 0.280 | 1395 | 32% | 3/13 | 3 |
| Qwen/Qwen2.5-7B-Instruct | D2N097 | predicted | 0.406 | 0.149 | 0.252 | 1702 | 39% | 4/14 | 5 |
| Qwen/Qwen2.5-7B-Instruct | D2N098 | rollu | 0.492 | 0.261 | 0.367 | 967 | 23% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N098 | rolsuz | 0.506 | 0.271 | 0.378 | 938 | 22% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N098 | predicted | 0.492 | 0.261 | 0.367 | 967 | 23% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N099 | rollu | 0.313 | 0.056 | 0.172 | 1111 | 19% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N099 | rolsuz | 0.251 | 0.031 | 0.145 | 1202 | 21% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N099 | predicted | 0.313 | 0.056 | 0.172 | 1111 | 19% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N100 | rollu | 0.623 | 0.342 | 0.386 | 1750 | 43% | 0/12 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N100 | rolsuz | 0.591 | 0.316 | 0.381 | 1634 | 41% | 0/12 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N100 | predicted | 0.623 | 0.342 | 0.386 | 1750 | 43% | 0/12 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N101 | rollu | 0.410 | 0.161 | 0.215 | 1673 | 16% | 0/6 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N101 | rolsuz | 0.478 | 0.204 | 0.231 | 2091 | 20% | 0/8 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N101 | predicted | 0.410 | 0.161 | 0.215 | 1673 | 16% | 0/6 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N102 | rollu | 0.478 | 0.185 | 0.291 | 2161 | 51% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N102 | rolsuz | 0.463 | 0.199 | 0.240 | 1225 | 29% | 0/4 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N102 | predicted | 0.478 | 0.185 | 0.291 | 2161 | 51% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N103 | rollu | 0.424 | 0.211 | 0.262 | 919 | 18% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N103 | rolsuz | 0.450 | 0.236 | 0.271 | 1273 | 25% | 2/12 | 4 |
| Qwen/Qwen2.5-7B-Instruct | D2N103 | predicted | 0.424 | 0.211 | 0.262 | 919 | 18% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N104 | rollu | 0.366 | 0.096 | 0.190 | 1099 | 34% | 4/8 | 2 |
| Qwen/Qwen2.5-7B-Instruct | D2N104 | rolsuz | 0.435 | 0.118 | 0.217 | 1023 | 32% | 0/7 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N104 | predicted | 0.366 | 0.096 | 0.190 | 1099 | 34% | 4/8 | 2 |
| Qwen/Qwen2.5-7B-Instruct | D2N105 | rollu | 0.408 | 0.212 | 0.252 | 1533 | 15% | 0/8 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N105 | rolsuz | 0.450 | 0.230 | 0.269 | 1803 | 18% | 0/7 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N105 | predicted | 0.408 | 0.212 | 0.252 | 1533 | 15% | 0/8 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N106 | rollu | 0.455 | 0.174 | 0.249 | 994 | 27% | 0/5 | 1 |
| Qwen/Qwen2.5-7B-Instruct | D2N106 | rolsuz | 0.477 | 0.236 | 0.303 | 967 | 26% | 0/6 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N106 | predicted | 0.455 | 0.174 | 0.249 | 994 | 27% | 0/5 | 1 |
| Qwen/Qwen2.5-7B-Instruct | D2N107 | rollu | 0.405 | 0.108 | 0.199 | 1864 | 44% | 7/13 | 6 |
| Qwen/Qwen2.5-7B-Instruct | D2N107 | rolsuz | 0.439 | 0.122 | 0.286 | 817 | 19% | 0/4 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N107 | predicted | 0.405 | 0.108 | 0.199 | 1864 | 44% | 7/13 | 6 |
| Qwen/Qwen2.5-7B-Instruct | D2N108 | rollu | 0.485 | 0.205 | 0.321 | 1191 | 25% | 0/7 | 1 |
| Qwen/Qwen2.5-7B-Instruct | D2N108 | rolsuz | 0.474 | 0.194 | 0.290 | 1596 | 33% | 0/8 | 2 |
| Qwen/Qwen2.5-7B-Instruct | D2N108 | predicted | 0.485 | 0.205 | 0.321 | 1191 | 25% | 0/7 | 1 |
| Qwen/Qwen2.5-7B-Instruct | D2N109 | rollu | 0.456 | 0.138 | 0.208 | 1333 | 26% | 0/5 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N109 | rolsuz | 0.433 | 0.164 | 0.222 | 1235 | 24% | 0/7 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N109 | predicted | 0.456 | 0.138 | 0.208 | 1333 | 26% | 0/5 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N110 | rollu | 0.335 | 0.148 | 0.207 | 1727 | 41% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N110 | rolsuz | 0.515 | 0.255 | 0.301 | 2064 | 49% | 6/12 | 3 |
| Qwen/Qwen2.5-7B-Instruct | D2N110 | predicted | 0.335 | 0.148 | 0.207 | 1727 | 41% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N111 | rollu | 0.320 | 0.146 | 0.212 | 960 | 16% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N111 | rolsuz | 0.474 | 0.193 | 0.237 | 1451 | 24% | 8/14 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N111 | predicted | 0.320 | 0.146 | 0.212 | 960 | 16% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N112 | rollu | 0.405 | 0.154 | 0.255 | 1217 | 19% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N112 | rolsuz | 0.478 | 0.199 | 0.310 | 1227 | 19% | 0/9 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N112 | predicted | 0.405 | 0.154 | 0.255 | 1217 | 19% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N113 | rollu | 0.416 | 0.104 | 0.216 | 2115 | 44% | 9/10 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N113 | rolsuz | 0.484 | 0.144 | 0.275 | 1364 | 28% | 0/8 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N113 | predicted | 0.416 | 0.104 | 0.216 | 2115 | 44% | 9/10 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N114 | rollu | 0.425 | 0.178 | 0.294 | 1077 | 18% | 0/5 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N114 | rolsuz | 0.526 | 0.217 | 0.279 | 1445 | 24% | 0/8 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N114 | predicted | 0.433 | 0.161 | 0.272 | 1118 | 19% | 0/6 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N115 | rollu | 0.391 | 0.153 | 0.254 | 1631 | 36% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N115 | rolsuz | 0.368 | 0.139 | 0.240 | 1199 | 27% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N115 | predicted | 0.391 | 0.153 | 0.254 | 1631 | 36% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N116 | rollu | 0.448 | 0.193 | 0.253 | 1542 | 30% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N116 | rolsuz | 0.525 | 0.246 | 0.322 | 1587 | 31% | 0/9 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N116 | predicted | 0.448 | 0.193 | 0.253 | 1542 | 30% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N117 | rollu | 0.455 | 0.230 | 0.290 | 1116 | 13% | 0/5 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N117 | rolsuz | 0.513 | 0.268 | 0.338 | 1608 | 18% | 0/10 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N117 | predicted | 0.455 | 0.230 | 0.290 | 1116 | 13% | 0/5 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N118 | rollu | 0.482 | 0.152 | 0.243 | 1556 | 19% | 0/2 | 1 |
| Qwen/Qwen2.5-7B-Instruct | D2N118 | rolsuz | 0.512 | 0.207 | 0.249 | 1357 | 17% | 0/7 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N118 | predicted | 0.482 | 0.152 | 0.243 | 1556 | 19% | 0/2 | 1 |
| Qwen/Qwen2.5-7B-Instruct | D2N119 | rollu | 0.398 | 0.138 | 0.194 | 2957 | 35% | 8/12 | 8 |
| Qwen/Qwen2.5-7B-Instruct | D2N119 | rolsuz | 0.509 | 0.174 | 0.250 | 1576 | 19% | 0/8 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N119 | predicted | 0.398 | 0.138 | 0.194 | 2957 | 35% | 8/12 | 8 |
| Qwen/Qwen2.5-7B-Instruct | D2N120 | rollu | 0.341 | 0.138 | 0.200 | 3860 | 79% | 19/28 | 1 |
| Qwen/Qwen2.5-7B-Instruct | D2N120 | rolsuz | 0.462 | 0.205 | 0.232 | 2473 | 51% | 4/17 | 3 |
| Qwen/Qwen2.5-7B-Instruct | D2N120 | predicted | 0.341 | 0.138 | 0.200 | 3860 | 79% | 19/28 | 1 |
| Qwen/Qwen2.5-7B-Instruct | D2N121 | rollu | 0.468 | 0.215 | 0.290 | 1382 | 22% | 0/9 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N121 | rolsuz | 0.418 | 0.217 | 0.279 | 1086 | 18% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N121 | predicted | 0.468 | 0.215 | 0.290 | 1382 | 22% | 0/9 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N122 | rollu | 0.502 | 0.258 | 0.335 | 1413 | 23% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N122 | rolsuz | 0.400 | 0.174 | 0.257 | 1100 | 18% | 0/4 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N122 | predicted | 0.502 | 0.258 | 0.335 | 1413 | 23% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N123 | rollu | 0.345 | 0.095 | 0.176 | 1648 | 23% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N123 | rolsuz | 0.336 | 0.101 | 0.197 | 1366 | 19% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N123 | predicted | 0.345 | 0.095 | 0.176 | 1648 | 23% | 0/1 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N124 | rollu | 0.430 | 0.179 | 0.256 | 1295 | 27% | 0/5 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N124 | rolsuz | 0.513 | 0.223 | 0.258 | 1357 | 29% | 0/4 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N124 | predicted | 0.430 | 0.179 | 0.256 | 1295 | 27% | 0/5 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N125 | rollu | 0.542 | 0.146 | 0.261 | 1633 | 26% | 0/9 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N125 | rolsuz | 0.495 | 0.149 | 0.246 | 1281 | 20% | 0/6 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N125 | predicted | 0.542 | 0.146 | 0.261 | 1633 | 26% | 0/9 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N126 | rollu | 0.478 | 0.227 | 0.322 | 1278 | 28% | 0/7 | 1 |
| Qwen/Qwen2.5-7B-Instruct | D2N126 | rolsuz | 0.520 | 0.244 | 0.319 | 1387 | 30% | 0/7 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N126 | predicted | 0.478 | 0.227 | 0.322 | 1278 | 28% | 0/7 | 1 |
| Qwen/Qwen2.5-7B-Instruct | D2N127 | rollu | 0.274 | 0.083 | 0.191 | 859 | 11% | 0/2 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N127 | rolsuz | 0.419 | 0.149 | 0.233 | 1386 | 17% | 0/8 | 0 |
| Qwen/Qwen2.5-7B-Instruct | D2N127 | predicted | 0.274 | 0.083 | 0.191 | 859 | 11% | 0/2 | 0 |
| Qwen/Qwen3.5-9B | D2N088 | rollu | 0.434 | 0.167 | 0.263 | 1587 | 24% | 0/9 | 0 |
| Qwen/Qwen3.5-9B | D2N088 | rolsuz | 0.515 | 0.230 | 0.332 | 2040 | 31% | 0/12 | 0 |
| Qwen/Qwen3.5-9B | D2N088 | predicted | 0.434 | 0.167 | 0.263 | 1587 | 24% | 0/9 | 0 |
| Qwen/Qwen3.5-9B | D2N089 | rollu | 0.561 | 0.280 | 0.366 | 1669 | 31% | 0/8 | 0 |
| Qwen/Qwen3.5-9B | D2N089 | rolsuz | 0.494 | 0.248 | 0.337 | 1481 | 28% | 0/6 | 0 |
| Qwen/Qwen3.5-9B | D2N089 | predicted | 0.561 | 0.280 | 0.366 | 1669 | 31% | 0/8 | 0 |
| Qwen/Qwen3.5-9B | D2N090 | rollu | 0.517 | 0.247 | 0.286 | 1849 | 31% | 0/10 | 0 |
| Qwen/Qwen3.5-9B | D2N090 | rolsuz | 0.467 | 0.227 | 0.297 | 1806 | 30% | 0/10 | 0 |
| Qwen/Qwen3.5-9B | D2N090 | predicted | 0.517 | 0.247 | 0.286 | 1849 | 31% | 0/10 | 0 |
| Qwen/Qwen3.5-9B | D2N091 | rollu | 0.499 | 0.260 | 0.360 | 955 | 30% | 0/9 | 0 |
| Qwen/Qwen3.5-9B | D2N091 | rolsuz | 0.572 | 0.284 | 0.361 | 1375 | 43% | 0/8 | 0 |
| Qwen/Qwen3.5-9B | D2N091 | predicted | 0.499 | 0.260 | 0.360 | 955 | 30% | 0/9 | 0 |
| Qwen/Qwen3.5-9B | D2N092 | rollu | 0.450 | 0.173 | 0.311 | 1148 | 43% | 0/7 | 0 |
| Qwen/Qwen3.5-9B | D2N092 | rolsuz | 0.510 | 0.217 | 0.360 | 1124 | 42% | 0/6 | 0 |
| Qwen/Qwen3.5-9B | D2N092 | predicted | 0.450 | 0.173 | 0.311 | 1148 | 43% | 0/7 | 0 |
| Qwen/Qwen3.5-9B | D2N093 | rollu | 0.535 | 0.237 | 0.349 | 2016 | 33% | 0/11 | 0 |
| Qwen/Qwen3.5-9B | D2N093 | rolsuz | 0.476 | 0.199 | 0.297 | 1853 | 30% | 0/13 | 0 |
| Qwen/Qwen3.5-9B | D2N093 | predicted | 0.535 | 0.237 | 0.349 | 2016 | 33% | 0/11 | 0 |
| Qwen/Qwen3.5-9B | D2N094 | rollu | 0.597 | 0.222 | 0.371 | 1116 | 40% | 0/8 | 0 |
| Qwen/Qwen3.5-9B | D2N094 | rolsuz | 0.605 | 0.220 | 0.398 | 1025 | 36% | 0/9 | 0 |
| Qwen/Qwen3.5-9B | D2N094 | predicted | 0.597 | 0.222 | 0.371 | 1116 | 40% | 0/8 | 0 |
| Qwen/Qwen3.5-9B | D2N095 | rollu | 0.592 | 0.286 | 0.409 | 1960 | 38% | 0/12 | 0 |
| Qwen/Qwen3.5-9B | D2N095 | rolsuz | 0.522 | 0.230 | 0.307 | 1623 | 31% | 0/9 | 0 |
| Qwen/Qwen3.5-9B | D2N095 | predicted | 0.592 | 0.286 | 0.409 | 1960 | 38% | 0/12 | 0 |
| Qwen/Qwen3.5-9B | D2N096 | rollu | 0.467 | 0.165 | 0.246 | 1181 | 37% | 0/4 | 0 |
| Qwen/Qwen3.5-9B | D2N096 | rolsuz | 0.535 | 0.226 | 0.295 | 1078 | 34% | 0/6 | 0 |
| Qwen/Qwen3.5-9B | D2N096 | predicted | 0.467 | 0.165 | 0.246 | 1181 | 37% | 0/4 | 0 |
| Qwen/Qwen3.5-9B | D2N097 | rollu | 0.546 | 0.269 | 0.364 | 1442 | 33% | 0/8 | 0 |
| Qwen/Qwen3.5-9B | D2N097 | rolsuz | 0.531 | 0.260 | 0.343 | 1418 | 33% | 0/7 | 0 |
| Qwen/Qwen3.5-9B | D2N097 | predicted | 0.546 | 0.269 | 0.364 | 1442 | 33% | 0/8 | 0 |
| Qwen/Qwen3.5-9B | D2N098 | rollu | 0.615 | 0.280 | 0.347 | 1417 | 33% | 0/8 | 0 |
| Qwen/Qwen3.5-9B | D2N098 | rolsuz | 0.617 | 0.298 | 0.381 | 1286 | 30% | 0/7 | 0 |
| Qwen/Qwen3.5-9B | D2N098 | predicted | 0.615 | 0.280 | 0.347 | 1417 | 33% | 0/8 | 0 |
| Qwen/Qwen3.5-9B | D2N099 | rollu | 0.413 | 0.098 | 0.184 | 1258 | 22% | 0/9 | 0 |
| Qwen/Qwen3.5-9B | D2N099 | rolsuz | 0.356 | 0.084 | 0.189 | 1047 | 18% | 0/8 | 0 |
| Qwen/Qwen3.5-9B | D2N099 | predicted | 0.413 | 0.098 | 0.184 | 1258 | 22% | 0/9 | 0 |
| Qwen/Qwen3.5-9B | D2N100 | rollu | 0.634 | 0.342 | 0.418 | 1897 | 47% | 0/10 | 0 |
| Qwen/Qwen3.5-9B | D2N100 | rolsuz | 0.633 | 0.341 | 0.415 | 1873 | 47% | 0/10 | 0 |
| Qwen/Qwen3.5-9B | D2N100 | predicted | 0.634 | 0.342 | 0.418 | 1897 | 47% | 0/10 | 0 |
| Qwen/Qwen3.5-9B | D2N101 | rollu | 0.554 | 0.250 | 0.284 | 2915 | 27% | 0/15 | 0 |
| Qwen/Qwen3.5-9B | D2N101 | rolsuz | 0.508 | 0.205 | 0.256 | 2481 | 23% | 0/15 | 0 |
| Qwen/Qwen3.5-9B | D2N101 | predicted | 0.554 | 0.250 | 0.284 | 2915 | 27% | 0/15 | 0 |
| Qwen/Qwen3.5-9B | D2N102 | rollu | 0.567 | 0.248 | 0.300 | 1857 | 44% | 0/7 | 0 |
| Qwen/Qwen3.5-9B | D2N102 | rolsuz | 0.593 | 0.262 | 0.332 | 1942 | 46% | 0/7 | 0 |
| Qwen/Qwen3.5-9B | D2N102 | predicted | 0.567 | 0.248 | 0.300 | 1857 | 44% | 0/7 | 0 |
| Qwen/Qwen3.5-9B | D2N103 | rollu | 0.521 | 0.295 | 0.322 | 1409 | 28% | 0/7 | 0 |
| Qwen/Qwen3.5-9B | D2N103 | rolsuz | 0.531 | 0.301 | 0.327 | 1447 | 29% | 0/7 | 0 |
| Qwen/Qwen3.5-9B | D2N103 | predicted | 0.521 | 0.295 | 0.322 | 1409 | 28% | 0/7 | 0 |
| Qwen/Qwen3.5-9B | D2N104 | rollu | 0.403 | 0.113 | 0.246 | 1046 | 32% | 0/7 | 0 |
| Qwen/Qwen3.5-9B | D2N104 | rolsuz | 0.421 | 0.113 | 0.256 | 1250 | 39% | 0/8 | 0 |
| Qwen/Qwen3.5-9B | D2N104 | predicted | 0.403 | 0.113 | 0.246 | 1046 | 32% | 0/7 | 0 |
| Qwen/Qwen3.5-9B | D2N105 | rollu | 0.556 | 0.261 | 0.328 | 2746 | 27% | 0/17 | 0 |
| Qwen/Qwen3.5-9B | D2N105 | rolsuz | 0.557 | 0.250 | 0.308 | 2686 | 26% | 0/15 | 0 |
| Qwen/Qwen3.5-9B | D2N105 | predicted | 0.556 | 0.261 | 0.328 | 2746 | 27% | 0/17 | 0 |
| Qwen/Qwen3.5-9B | D2N106 | rollu | 0.460 | 0.196 | 0.300 | 1142 | 30% | 0/11 | 0 |
| Qwen/Qwen3.5-9B | D2N106 | rolsuz | 0.448 | 0.210 | 0.329 | 1002 | 27% | 0/6 | 0 |
| Qwen/Qwen3.5-9B | D2N106 | predicted | 0.460 | 0.196 | 0.300 | 1142 | 30% | 0/11 | 0 |
| Qwen/Qwen3.5-9B | D2N107 | rollu | 0.479 | 0.161 | 0.279 | 1152 | 27% | 0/8 | 0 |
| Qwen/Qwen3.5-9B | D2N107 | rolsuz | 0.479 | 0.159 | 0.261 | 1502 | 35% | 0/10 | 4 |
| Qwen/Qwen3.5-9B | D2N107 | predicted | 0.479 | 0.161 | 0.279 | 1152 | 27% | 0/8 | 0 |
| Qwen/Qwen3.5-9B | D2N108 | rollu | 0.538 | 0.208 | 0.330 | 1529 | 32% | 0/9 | 0 |
| Qwen/Qwen3.5-9B | D2N108 | rolsuz | 0.538 | 0.218 | 0.342 | 1567 | 33% | 0/8 | 0 |
| Qwen/Qwen3.5-9B | D2N108 | predicted | 0.538 | 0.208 | 0.330 | 1529 | 32% | 0/9 | 0 |
| Qwen/Qwen3.5-9B | D2N109 | rollu | 0.535 | 0.173 | 0.292 | 1800 | 35% | 0/12 | 0 |
| Qwen/Qwen3.5-9B | D2N109 | rolsuz | 0.524 | 0.170 | 0.279 | 1724 | 34% | 0/11 | 0 |
| Qwen/Qwen3.5-9B | D2N109 | predicted | 0.535 | 0.173 | 0.292 | 1800 | 35% | 0/12 | 0 |
| Qwen/Qwen3.5-9B | D2N110 | rollu | 0.601 | 0.318 | 0.389 | 2151 | 51% | 0/10 | 1 |
| Qwen/Qwen3.5-9B | D2N110 | rolsuz | 0.561 | 0.291 | 0.370 | 2002 | 48% | 0/9 | 1 |
| Qwen/Qwen3.5-9B | D2N110 | predicted | 0.601 | 0.318 | 0.389 | 2151 | 51% | 0/10 | 1 |
| Qwen/Qwen3.5-9B | D2N111 | rollu | 0.512 | 0.214 | 0.275 | 1817 | 30% | 0/15 | 0 |
| Qwen/Qwen3.5-9B | D2N111 | rolsuz | 0.459 | 0.178 | 0.288 | 1789 | 29% | 0/12 | 0 |
| Qwen/Qwen3.5-9B | D2N111 | predicted | 0.512 | 0.214 | 0.275 | 1817 | 30% | 0/15 | 0 |
| Qwen/Qwen3.5-9B | D2N112 | rollu | 0.593 | 0.251 | 0.348 | 1513 | 23% | 0/10 | 0 |
| Qwen/Qwen3.5-9B | D2N112 | rolsuz | 0.566 | 0.252 | 0.382 | 1468 | 23% | 0/10 | 0 |
| Qwen/Qwen3.5-9B | D2N112 | predicted | 0.593 | 0.251 | 0.348 | 1513 | 23% | 0/10 | 0 |
| Qwen/Qwen3.5-9B | D2N113 | rollu | 0.532 | 0.177 | 0.303 | 1573 | 32% | 0/7 | 0 |
| Qwen/Qwen3.5-9B | D2N113 | rolsuz | 0.527 | 0.164 | 0.298 | 1651 | 34% | 0/8 | 0 |
| Qwen/Qwen3.5-9B | D2N113 | predicted | 0.532 | 0.177 | 0.303 | 1573 | 32% | 0/7 | 0 |
| Qwen/Qwen3.5-9B | D2N114 | rollu | 0.548 | 0.200 | 0.322 | 1652 | 28% | 0/8 | 0 |
| Qwen/Qwen3.5-9B | D2N114 | rolsuz | 0.513 | 0.200 | 0.340 | 1367 | 23% | 0/8 | 0 |
| Qwen/Qwen3.5-9B | D2N114 | predicted | 0.476 | 0.189 | 0.314 | 1347 | 22% | 0/8 | 0 |
| Qwen/Qwen3.5-9B | D2N115 | rollu | 0.574 | 0.224 | 0.339 | 1578 | 35% | 0/11 | 0 |
| Qwen/Qwen3.5-9B | D2N115 | rolsuz | 0.568 | 0.238 | 0.349 | 1504 | 33% | 0/13 | 0 |
| Qwen/Qwen3.5-9B | D2N115 | predicted | 0.574 | 0.224 | 0.339 | 1578 | 35% | 0/11 | 0 |
| Qwen/Qwen3.5-9B | D2N116 | rollu | 0.561 | 0.232 | 0.341 | 1654 | 33% | 0/10 | 0 |
| Qwen/Qwen3.5-9B | D2N116 | rolsuz | 0.552 | 0.240 | 0.336 | 1609 | 32% | 0/9 | 0 |
| Qwen/Qwen3.5-9B | D2N116 | predicted | 0.561 | 0.232 | 0.341 | 1654 | 33% | 0/10 | 0 |
| Qwen/Qwen3.5-9B | D2N117 | rollu | 0.612 | 0.298 | 0.324 | 2112 | 24% | 0/13 | 0 |
| Qwen/Qwen3.5-9B | D2N117 | rolsuz | 0.603 | 0.303 | 0.330 | 2101 | 24% | 0/15 | 0 |
| Qwen/Qwen3.5-9B | D2N117 | predicted | 0.612 | 0.298 | 0.324 | 2112 | 24% | 0/13 | 0 |
| Qwen/Qwen3.5-9B | D2N118 | rollu | 0.528 | 0.176 | 0.269 | 1878 | 23% | 0/14 | 0 |
| Qwen/Qwen3.5-9B | D2N118 | rolsuz | 0.525 | 0.168 | 0.274 | 1811 | 22% | 0/12 | 0 |
| Qwen/Qwen3.5-9B | D2N118 | predicted | 0.528 | 0.176 | 0.269 | 1878 | 23% | 0/14 | 0 |
| Qwen/Qwen3.5-9B | D2N119 | rollu | 0.532 | 0.243 | 0.297 | 1703 | 20% | 0/11 | 0 |
| Qwen/Qwen3.5-9B | D2N119 | rolsuz | 0.535 | 0.210 | 0.297 | 1757 | 21% | 0/11 | 0 |
| Qwen/Qwen3.5-9B | D2N119 | predicted | 0.532 | 0.243 | 0.297 | 1703 | 20% | 0/11 | 0 |
| Qwen/Qwen3.5-9B | D2N120 | rollu | 0.588 | 0.297 | 0.307 | 1867 | 38% | 0/13 | 0 |
| Qwen/Qwen3.5-9B | D2N120 | rolsuz | 0.573 | 0.293 | 0.310 | 1739 | 36% | 0/11 | 0 |
| Qwen/Qwen3.5-9B | D2N120 | predicted | 0.588 | 0.297 | 0.307 | 1867 | 38% | 0/13 | 0 |
| Qwen/Qwen3.5-9B | D2N121 | rollu | 0.523 | 0.233 | 0.307 | 1484 | 24% | 0/9 | 0 |
| Qwen/Qwen3.5-9B | D2N121 | rolsuz | 0.519 | 0.236 | 0.303 | 1509 | 25% | 0/9 | 0 |
| Qwen/Qwen3.5-9B | D2N121 | predicted | 0.523 | 0.233 | 0.307 | 1484 | 24% | 0/9 | 0 |
| Qwen/Qwen3.5-9B | D2N122 | rollu | 0.530 | 0.246 | 0.314 | 1817 | 29% | 0/9 | 0 |
| Qwen/Qwen3.5-9B | D2N122 | rolsuz | 0.549 | 0.260 | 0.323 | 1962 | 32% | 0/9 | 0 |
| Qwen/Qwen3.5-9B | D2N122 | predicted | 0.530 | 0.246 | 0.314 | 1817 | 29% | 0/9 | 0 |
| Qwen/Qwen3.5-9B | D2N123 | rollu | 0.430 | 0.141 | 0.251 | 1740 | 25% | 0/10 | 0 |
| Qwen/Qwen3.5-9B | D2N123 | rolsuz | 0.402 | 0.153 | 0.270 | 1550 | 22% | 0/12 | 0 |
| Qwen/Qwen3.5-9B | D2N123 | predicted | 0.430 | 0.141 | 0.251 | 1740 | 25% | 0/10 | 0 |
| Qwen/Qwen3.5-9B | D2N124 | rollu | 0.536 | 0.239 | 0.294 | 1524 | 32% | 0/9 | 0 |
| Qwen/Qwen3.5-9B | D2N124 | rolsuz | 0.533 | 0.278 | 0.332 | 1367 | 29% | 0/8 | 0 |
| Qwen/Qwen3.5-9B | D2N124 | predicted | 0.536 | 0.239 | 0.294 | 1524 | 32% | 0/9 | 0 |
| Qwen/Qwen3.5-9B | D2N125 | rollu | 0.504 | 0.174 | 0.263 | 1406 | 22% | 0/11 | 0 |
| Qwen/Qwen3.5-9B | D2N125 | rolsuz | 0.525 | 0.189 | 0.271 | 1726 | 28% | 0/10 | 0 |
| Qwen/Qwen3.5-9B | D2N125 | predicted | 0.504 | 0.174 | 0.263 | 1406 | 22% | 0/11 | 0 |
| Qwen/Qwen3.5-9B | D2N126 | rollu | 0.511 | 0.211 | 0.344 | 1410 | 31% | 0/13 | 0 |
| Qwen/Qwen3.5-9B | D2N126 | rolsuz | 0.548 | 0.252 | 0.366 | 1590 | 34% | 0/12 | 0 |
| Qwen/Qwen3.5-9B | D2N126 | predicted | 0.511 | 0.211 | 0.344 | 1410 | 31% | 0/13 | 0 |
| Qwen/Qwen3.5-9B | D2N127 | rollu | 0.498 | 0.162 | 0.268 | 1628 | 20% | 0/11 | 0 |
| Qwen/Qwen3.5-9B | D2N127 | rolsuz | 0.512 | 0.182 | 0.285 | 1825 | 23% | 0/11 | 0 |
| Qwen/Qwen3.5-9B | D2N127 | predicted | 0.498 | 0.162 | 0.268 | 1628 | 20% | 0/11 | 0 |

