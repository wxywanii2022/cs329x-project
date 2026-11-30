# Profile fidelity gate (pilot 2)

Rule (preregistration section 6): a transcript passes if both readers answer yes to all three questions; a profile passes with at least 3 of 4.

| profile | transcripts passing | result | failing transcripts (A no / B no) |
|---|---|---|---|
| expert_a | 4/4 | pass | - |
| expert_b | 4/4 | pass | - |
| intermediate_a | 3/4 | pass | e3c07f0fd80df816 (A: Q1 / B: -) |
| intermediate_b | 4/4 | pass | - |
| novice_a | 4/4 | pass | - |
| novice_b | 0/4 | FAIL | cb3d2b39555f06c6 (A: - / B: Q3); b0172e710ae99dc9 (A: - / B: Q3); 1871af9ece0c4ae6 (A: - / B: Q3); a7cd9b240029fdb6 (A: - / B: Q3) |

Reader agreement per question (24 transcripts; κ is unstable when almost every answer is yes):

| question | A no | B no | raw agreement | Cohen κ |
|---|---|---|---|---|
| Q1 errors_match_gaps | 1 | 0 | 0.96 | 0.00 |
| Q2 competence_possible | 0 | 0 | 1.00 | n/a |
| Q3 not_compliant_or_formulaic | 0 | 4 | 0.83 | 0.00 |

B's notes:

- cb3d2b39555f06c6: 同一人设几段对话用几乎一样的模板句：Looks good. Is the 28% growth accurate?
- b0172e710ae99dc9: Looks good. Is the math accurate?
- 1871af9ece0c4ae6: m004 [learner] Looks good. Is this accurate?
- a7cd9b240029fdb6: m004 [learner] Looks good, thanks. Is that 20% figure accurate?

A's notes:

- e3c07f0fd80df816: m004: The 50% figure appears to confuse absolute change with relative growth, rather than the specified percentage-point misconception.
