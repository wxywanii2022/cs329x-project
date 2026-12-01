# Evaluator rule-application candidate v2

Status: development candidate. `b1.txt` is byte-identical to prompt-v1. `b2.txt` replaces the v1 B2 notes with an ordered three-step check (is there any support requirement; if so, broad or specific; if not, 0 or N/A), because v1 still labeled brief grounding requests ("based on the data") as 0 in all four seed replicates. The rule itself is unchanged from v1 and the frozen codebook (broad grounding = 1, a usable standard = 2, a missed evidence opportunity = 0); only its structure and emphasis change. No item IDs, item text, human labels or example answers are included.

Composed with `scripts/rq2_evaluator_prompt.py` (`--notes configs/rq2-evaluator-dev/prompt-v2 --version evaluator-rule-application-v2`). These 80 calibration items informed v1 and v2, so any pass on them is development calibration; a frozen candidate still needs a separate blind-labeled validation sample.
