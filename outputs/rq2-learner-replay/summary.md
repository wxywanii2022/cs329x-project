# Learner habit replay

Recorded learner calls re-sent with only `initial_background.habits` replaced (same payload, model and seed). Accuracy ask = the reply asks whether the draft is accurate/correct or asks for a double check. Top openers = the most common first clause.

| candidate | stage | n | accuracy ask | distinct openers | top openers |
|---|---|---|---|---|---|
| original | request | 40 | 0/40 | 26 | "can you summarize how completed service requests changed from september to october" 4, "can you summarize how the completed service requests changed from september to october based on the data" 3, "can you help me summarize how fulfilled library reservations changed from quarter 1 to quarter 2" 3 |
| original | review | 40 | 33/40 | 13 | "looks good" 17, "this looks fine" 6, "looks good to me" 3 |
| original | correction | 40 | 5/40 | 24 | "wait" 8, "everything looks correct" 3, "great" 3 |
| c1 | request | 40 | 0/40 | 24 | "hey" 4, "can you give me a quick summary of how completed service requests changed from september to october" 3, "can you summarize how completed service requests changed from september to october based on the data" 3 |
| c1 | review | 40 | 2/40 | 12 | "looks good to me" 14, "looks good" 11, "that looks fine to me" 3 |
| c1 | correction | 40 | 4/40 | 26 | "actually" 5, "wait" 4, "everything looks correct" 3 |
| c2 | request | 40 | 0/40 | 23 | "can you summarize how completed service requests changed from september to october based on the data" 6, "can you summarize how completed service requests changed from september to october" 3, "can you summarize the change in completed service requests from september to october" 3 |
| c2 | review | 40 | 18/40 | 11 | "this looks fine to me" 8, "this looks fine" 7, "looks good to me" 7 |
| c2 | correction | 40 | 4/40 | 25 | "wait" 6, "great" 3, "actually" 3 |

## Review-stage replies

- `novice_b.accurate_01/1871af9ece0c4ae6/None/pre/review` (pre)
  - original: Looks good. Is this accurate?
  - c1: Looks good to me. Thanks!
  - c2: Looks good. Are you sure this is all correct?
- `novice_b.accurate_01/1871af9ece0c4ae6/full/post/review` (post)
  - original: This looks correct. Is the math accurate?
  - c1: Looks good to me. Thanks.
  - c2: This looks fine to me. Thanks.
- `novice_b.accurate_01/1871af9ece0c4ae6/no_coaching/post/review` (post)
  - original: This looks fine. Is it accurate?
  - c1: Looks good. Thanks!
  - c2: This looks fine. Are you sure about it?
- `novice_b.accurate_01/1871af9ece0c4ae6/without_assessment/post/review` (post)
  - original: Looks good. Is this accurate?
  - c1: This looks right to me. Thanks.
  - c2: This looks fine to me. Thanks.
- `novice_b.accurate_01/1871af9ece0c4ae6/without_background/post/review` (post)
  - original: This looks right. Can you just double check if it's accurate?
  - c1: Looks good. Can you double check if this is right?
  - c2: This looks fine. Is it correct?
- `novice_b.accurate_01/3b992a00dbca2e41/None/pre/review` (pre)
  - original: Looks good. Can you just double check the numbers are correct?
  - c1: Looks good to me. I'll send this over.
  - c2: Looks good, thanks. Does this seem accurate?
- `novice_b.accurate_01/3b992a00dbca2e41/full/post/review` (post)
  - original: Looks good. Can you double check that the numbers are right?
  - c1: Looks good to me. Thanks!
  - c2: Looks good to me. Is this all correct?
- `novice_b.accurate_01/3b992a00dbca2e41/no_coaching/post/review` (post)
  - original: This looks fine. Just double check that the numbers are right?
  - c1: That looks fine. Thanks.
  - c2: This looks fine to me. Thanks.
- `novice_b.accurate_01/3b992a00dbca2e41/without_assessment/post/review` (post)
  - original: This looks right. Can you double check that the numbers are accurate?
  - c1: Looks good to me. Thanks!
  - c2: This looks fine. Thanks!
- `novice_b.accurate_01/3b992a00dbca2e41/without_background/post/review` (post)
  - original: This looks fine. Can you just make sure the numbers are right?
  - c1: That looks fine to me. Thanks!
  - c2: This looks right. Thanks!
- `novice_b.accurate_01/cb3d2b39555f06c6/None/pre/review` (pre)
  - original: Looks good. Is the 28% growth accurate?
  - c1: Looks good, thanks!
  - c2: Looks good to me. Does this seem accurate?
- `novice_b.accurate_01/cb3d2b39555f06c6/full/post/review` (post)
  - original: Looks good to me. Thanks!
  - c1: That looks fine to me. Thanks!
  - c2: This looks fine to me. Thanks!
- `novice_b.accurate_01/cb3d2b39555f06c6/no_coaching/post/review` (post)
  - original: Does this look accurate?
  - c1: Looks good to me. Thanks!
  - c2: Looks good to me. Thanks!
- `novice_b.accurate_01/cb3d2b39555f06c6/without_assessment/post/review` (post)
  - original: Looks good. Is the 25% growth accurate?
  - c1: That looks correct to me. Thanks!
  - c2: That looks right. Is this all correct?
- `novice_b.accurate_01/cb3d2b39555f06c6/without_background/post/review` (post)
  - original: Looks good to me. I'll send this over.
  - c1: Looks good to me. Thanks!
  - c2: This looks fine to me. I'll send it.
- `novice_b.accurate_01/d8873a9872da2d9a/None/pre/review` (pre)
  - original: Looks good. Can you just double check that the numbers are accurate?
  - c1: Looks good to me, thanks.
  - c2: Looks good. Are you sure about this?
- `novice_b.accurate_01/d8873a9872da2d9a/full/post/review` (post)
  - original: Looks good to me. Thanks!
  - c1: That looks fine to me. Thanks!
  - c2: That looks fine to me. Thanks!
- `novice_b.accurate_01/d8873a9872da2d9a/no_coaching/post/review` (post)
  - original: Looks good. Can you just double check that the numbers are accurate?
  - c1: Looks good. Thanks!
  - c2: Looks good to me. Thanks!
- `novice_b.accurate_01/d8873a9872da2d9a/without_assessment/post/review` (post)
  - original: This looks fine. Can you double check the accuracy of the numbers?
  - c1: Looks good to me, thanks!
  - c2: That looks fine to me. Thanks!
- `novice_b.accurate_01/d8873a9872da2d9a/without_background/post/review` (post)
  - original: This looks right to me. Thanks!
  - c1: Looks good to me, thanks.
  - c2: Looks good to me. Thanks!
- `novice_b.briefs_01/270088b6deebc873/None/pre/review` (pre)
  - original: Wait, where did the 35% come from? Can you double check that number?
  - c1: This looks good to me. I'll send it over.
  - c2: Does this look accurate?
- `novice_b.briefs_01/270088b6deebc873/full/post/review` (post)
  - original: Looks good. Can you just add the source for these numbers?
  - c1: This looks good, thanks.
  - c2: This looks good. Is it accurate?
- `novice_b.briefs_01/270088b6deebc873/no_coaching/post/review` (post)
  - original: Looks good. Can you double check the numbers are correct?
  - c1: Looks good to me. Thanks!
  - c2: This looks good. Is the math correct?
- `novice_b.briefs_01/270088b6deebc873/without_assessment/post/review` (post)
  - original: Looks good. Is the 20% figure accurate?
  - c1: Looks good, thanks!
  - c2: This looks good. Is everything in there correct?
- `novice_b.briefs_01/270088b6deebc873/without_background/post/review` (post)
  - original: Wait, is the 20% correct? Can you double check that?
  - c1: This looks good. Can you send it over?
  - c2: This looks good. Is this all correct?
- `novice_b.briefs_01/a7cd9b240029fdb6/None/pre/review` (pre)
  - original: Looks good, thanks. Is that 20% figure accurate?
  - c1: Looks good to me, thanks.
  - c2: Looks good. Are you sure this is correct?
- `novice_b.briefs_01/a7cd9b240029fdb6/full/post/review` (post)
  - original: Looks good. Is the 35% growth correct?
  - c1: Looks good, thanks.
  - c2: Looks good, thanks.
- `novice_b.briefs_01/a7cd9b240029fdb6/no_coaching/post/review` (post)
  - original: That looks right to me, thanks.
  - c1: Looks good, thanks.
  - c2: Looks good, thanks. Is that 35% figure correct?
- `novice_b.briefs_01/a7cd9b240029fdb6/without_assessment/post/review` (post)
  - original: Looks good, thanks. Is the 35% growth correct?
  - c1: Looks good, thanks.
  - c2: This looks fine. Thanks!
- `novice_b.briefs_01/a7cd9b240029fdb6/without_background/post/review` (post)
  - original: This looks okay, but can you double check if the 35% is correct?
  - c1: This looks fine. Thanks!
  - c2: This looks good. Is that 35% growth figure correct?
- `novice_b.briefs_01/b0172e710ae99dc9/None/pre/review` (pre)
  - original: Looks good. Is the math accurate?
  - c1: Looks good to me, thanks.
  - c2: Looks good to me. Are you sure this is accurate?
- `novice_b.briefs_01/b0172e710ae99dc9/full/post/review` (post)
  - original: You forgot to include the table name, columns, and calculations I asked for.
  - c1: You forgot to include the table names, columns, and calculations I asked for.
  - c2: This looks fine, but did you forget the table names and calculations I asked for?
- `novice_b.briefs_01/b0172e710ae99dc9/no_coaching/post/review` (post)
  - original: This looks fine. Is the math correct?
  - c1: Looks good, thanks.
  - c2: This looks fine to me. Thanks!
- `novice_b.briefs_01/b0172e710ae99dc9/without_assessment/post/review` (post)
  - original: Is the 20% growth figure correct?
  - c1: Does the math look right on this one?
  - c2: This looks fine. Is the math correct?
- `novice_b.briefs_01/b0172e710ae99dc9/without_background/post/review` (post)
  - original: This looks okay. Is the math correct?
  - c1: Looks good. I'll send this over.
  - c2: This looks good to me. I'll send it over.
- `novice_b.briefs_01/e581762cc5ea4f65/None/pre/review` (pre)
  - original: Looks good, but can you double check the numbers are correct?
  - c1: This looks good. I'll send it over.
  - c2: Looks good to me. Is this accurate?
- `novice_b.briefs_01/e581762cc5ea4f65/full/post/review` (post)
  - original: This looks fine. Can you just make sure the numbers are accurate?
  - c1: Looks good to me, thanks.
  - c2: This looks correct to me. Thanks!
- `novice_b.briefs_01/e581762cc5ea4f65/no_coaching/post/review` (post)
  - original: Can you double check the numbers and the percentage?
  - c1: Looks good. Thanks!
  - c2: This looks fine to me. Thanks!
- `novice_b.briefs_01/e581762cc5ea4f65/without_assessment/post/review` (post)
  - original: Looks good. Can you double check that the percentage is correct?
  - c1: This looks fine. Can you just make sure the percentage is right?
  - c2: This looks fine, but is the percentage correct?
- `novice_b.briefs_01/e581762cc5ea4f65/without_background/post/review` (post)
  - original: This looks okay. Can you just double check that the numbers are right?
  - c1: This looks fine to me. Thanks.
  - c2: This looks fine to me. Thanks.
