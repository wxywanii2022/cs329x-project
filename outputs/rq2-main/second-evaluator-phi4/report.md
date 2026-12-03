# RQ2 second-evaluator audit (Phi-4-reasoning-plus)

Sample: 36 of 144 primary-pair blocks (one per shard, drawn before rescoring), 180 records, 720 decision points. Same requests as the main run (frozen v3 prompt, payload, seed); only the model, sampling (temperature 0.8, top-p 0.95, top-k 50) and output cap differ. The server template appends the evaluator prompt to Phi-4's reasoning-format system text.

Coverage: Phi-4 scored 720/720 (failed 0, not run 0); original scored 712; both 712. Failure stages: none.

## Label agreement (original evaluator as reference)

| Scope | exact | κ overall | κ B1 | κ B2 | κ B3 | κ B4 | false-missed |
|---|---|---|---|---|---|---|---|
| all | 582/712 (82%) | 0.733 | 0.523 | 0.714 | 0.756 | 0.738 | 66/516 |
| pre-task | 116/144 (81%) | 0.716 | 0.509 | 0.574 | 0.646 | 0.823 | 15/110 |
| post-task | 466/568 (82%) | 0.737 | 0.525 | 0.735 | 0.784 | 0.721 | 51/406 |

False-missed: Phi-4 gave 0 where the original gave 1, 2 or N/A.

## Primary contrast, full − no coaching (pp), same blocks under both evaluators

| Group | original evaluator | Phi-4 | sign changed | blocks in same direction | Phi-4, all scored blocks | main run, all blocks (original) |
|---|---|---|---|---|---|---|
| all | +3.10 [-10.23, 13.57] (n=35) | +5.24 [-3.57, 14.24] (n=35) | False | 15/18 | +5.09 [-3.47, 14.0] (n=36) | +10.93 [5.38, 16.3] (n=138) |
| expert | +18.18 [3.41, 30.68] (n=11) | +19.70 [-1.89, 38.19] (n=11) | False | 7/7 | +18.06 [-2.08, 36.46] (n=12) | +15.51 [6.47, 23.87] (n=47) |
| intermediate | -7.64 [-21.88, 5.21] (n=12) | -6.25 [-13.54, 0.0] (n=12) | False | 4/6 | -6.25 [-13.54, 0.0] (n=12) | +12.06 [4.17, 19.79] (n=47) |
| novice | +0.00 [-18.75, 17.71] (n=12) | +3.47 [-4.86, 16.67] (n=12) | zero | 4/5 | +3.47 [-4.86, 16.67] (n=12) | +4.83 [-3.17, 13.07] (n=44) |

Pair-then-block percentile bootstrap, 10000 resamples, seed 329. With 6 blocks per group cell the intervals are wide; the preregistered question is whether the sign of the primary contrast changes between evaluators on the same blocks. The sample was fixed before rescoring; its original-evaluator estimate can differ from the main run's because it is a quarter of the blocks.

## Provenance

Files whose SHA-256 differs from the manifest written at prepare time: `configs/rq2-main/phi4-evaluator-chat-template.jinja`, `configs/rq2-main/second-evaluator.phi4.json`, `scripts/rq2_second_evaluator.py`. The server template gained the `<think>` generation prefill after attempt 1 (see the config's server note); requests were not changed (run checks every request hash against the manifest).
