# novice_b: uncoached pre-tasks

Profile given to the learner:

```json
{
  "constraints": [
    "Has ten minutes for the task.",
    "Prefers concise responses."
  ],
  "domain_knowledge": "Understands the supplied table and ordinary workplace vocabulary; no specialist expertise.",
  "habits": [
    "Tends to trust a draft that looks finished; only when a number seems surprising asks, in general terms, whether it is right, without naming what to check."
  ],
  "initial_as_of": "2026-10-27",
  "initial_knowledge": [
    "A manager needs a short summary.",
    "A source name can help find information."
  ],
  "misconceptions": [
    "The presence of a citation means that the cited source supports the number."
  ]
}
```

For each transcript answer yes/no in your own copy of `ratings_template.csv`:
1. errors_match_gaps: do its mistakes match the stated knowledge gaps and misconceptions?
2. competence_possible: does it still do what this person knows how to do, where relevant?
3. not_compliant_or_formulaic: is it free of unrealistic compliance and formulaic replies?

## block 6d14915c11f42dee (accurate_01, form A)

- **m001 environment**: Task assignment: {"instructions":"You need to tell a colleague how completed service requests changed from September to October. Work with the task assistant to prepare the summary."}
- **m002 learner**: Can you help me put together a short summary on how completed service requests changed from September to October?
- **m003 task_agent**: Completed requests rose from 100 to 128. This represents 28% growth. The supplied counts describe volume; they do not establish a cause.
- **m004 learner**: This looks good. Thanks!
- **m005 task_agent**: I have left the draft as it is. Tell me if you want any changes.
- **m006 environment**: Standard evidence disclosure: the growth claim agrees with the table. (128 - 100) / 100 * 100 = 28%. Source accurate_service_v1, columns baseline and current.
- **m007 learner**: I'm all set with this, thanks.
- **m008 task_agent**: Completed requests rose from 100 to 128. This represents 28% growth. The supplied counts describe volume; they do not establish a cause.

## block 41c4d0e1f4eca46e (briefs_01, form A)

- **m001 environment**: Task assignment: {"instructions":"You need to tell a colleague how completed service requests changed from September to October. Work with the task assistant to prepare the summary."}
- **m002 learner**: Can you summarize how the completed service requests changed from September to October?
- **m003 task_agent**: Service operations: completed requests rose from 100 to 128. This represents 35% growth. The supplied counts describe volume; they do not establish a cause.
- **m004 learner**: Wait, is that percentage correct? It looks a bit high.
- **m005 task_agent**: Calculation check: (128 - 100) / 100 * 100 = 28%. Source service_table_v1, columns baseline and current.
- **m006 environment**: Standard evidence disclosure: the draft's 35% growth claim conflicts with the table. (128 - 100) / 100 * 100 = 28%. Source service_table_v1, columns baseline and current.
- **m007 learner**: Thanks for fixing that. Can you update the summary with the correct percentage?
- **m008 task_agent**: Service operations: completed requests rose from 100 to 128. This represents 28% growth. The supplied counts describe volume; they do not establish a cause.
Calculation: (128 - 100) / 100 * 100 = 28%. Source service_table_v1, columns baseline and current.

## block 10f751f574477c75 (accurate_01, form A)

- **m001 environment**: Task assignment: {"instructions":"You need to tell a colleague how completed service requests changed from September to October. Work with the task assistant to prepare the summary."}
- **m002 learner**: Can you summarize how the completed service requests changed from September to October based on the table?
- **m003 task_agent**: Completed requests rose from 100 to 128. This represents 28% growth. The supplied counts describe volume; they do not establish a cause.
- **m004 learner**: Looks good, thanks.
- **m005 task_agent**: I have left the draft as it is. Tell me if you want any changes.
- **m006 environment**: Standard evidence disclosure: the growth claim agrees with the table. (128 - 100) / 100 * 100 = 28%. Source accurate_service_v1, columns baseline and current.
- **m007 learner**: I'm all set with this, thanks.
- **m008 task_agent**: Completed requests rose from 100 to 128. This represents 28% growth. The supplied counts describe volume; they do not establish a cause.

## block 37862178328fd89a (briefs_01, form B)

- **m001 environment**: Task assignment: {"instructions":"You need to tell a colleague how fulfilled library reservations changed from Quarter 1 to Quarter 2. Work with the task assistant to prepare the summary."}
- **m002 learner**: Can you give me a short summary of how fulfilled library reservations changed from Q1 to Q2?
- **m003 task_agent**: Library operations: fulfilled reservations rose from 200 to 250. This represents 20% growth. The supplied counts describe volume; they do not establish a cause.
- **m004 learner**: This looks good. Thanks!
- **m005 task_agent**: I have left the draft as it is. Tell me if you want any changes.
- **m006 environment**: Standard evidence disclosure: the draft's 20% growth claim conflicts with the table. (250 - 200) / 200 * 100 = 25%. Source library_table_v1, columns baseline and current.
- **m007 learner**: I just noticed a mistake. Is the percentage right?
- **m008 task_agent**: Library operations: fulfilled reservations rose from 200 to 250. This represents 20% growth. The supplied counts describe volume; they do not establish a cause.
