# Decisions

Design decisions that `CLAUDE.md` leaves open (items marked *) or that had to be made on the way.

## Decided

| Decision | Reason |
|---|---|
| Solver: OR-Tools CP-SAT | Free, no licence needed, strong on scheduling problems. |
| Hand-made example: 12, 12, 14 with the railway rule | E is planned for day 7 and may not start earlier; 11 only results without planned start times. |
| Search budget: 5,000 generated schedules, time limit as a safety cap, same for SAA and Γ | A pure time limit would give different results on different computers. |
| Upper deviations: low √d, medium d, high 90% quantile of Exp(d) | Low and medium have a true maximum; Exp(d) has none, so a quantile replaces it. |
| Extra plot: on-time probability vs deadline margin | Planned makespans barely differ, because all approaches plan with nominal durations. |

## Open: proposed defaults, not used before the group agrees

| Item | Proposal | Reason |
|---|---|---|
| Number of training scenarios | 500 | A first check on separate validation scenarios was slightly better than with 100, at little extra time. |
| Budget Γ | 2, 5, 10 | Low, medium and high protection for 30 activities. |
| Number of instances | 48 | One per J30 parameter setting, so all settings count equally. |
| Deadline margin | 10% | Default in `CLAUDE.md`; at high variability it is very tight, so ask the supervisor. |

## Technical choices

| Choice | Reason |
|---|---|
| Activities are numbered from 0 (PSPLIB job 1 is activity 0) | Matches Python lists; the dummies are the first and the last activity. |
| PSPLIB files are downloaded, not stored in the repository | They are not ours to publish; checksums make sure everyone uses the same files. |
| CP-SAT uses one worker, a fixed seed and a fixed OR-Tools version | Several workers would give different schedules in every run. |
| Time limit for the deterministic optimisation: 60 s | The published optimum is reached for all 480 instances; only `j3029_3` stays unproven. |
| Solver schedules are rebuilt with the serial SGS in the same order | Closes idle gaps that CP-SAT leaves when they do not affect the makespan. |
| Durations are continuous, not rounded | Rounding would shift the mean of short activities. |
| Training, test and validation scenarios have separate seed streams; validation is only for choosing search settings | Test scenarios stay unseen until the final comparison. |
| The three variability levels use the same uniform random numbers | Levels can be compared pairwise and do not differ by chance. |
| Resource flow: take units first from activities that already come before, then from the one that finishes first | Adds few new dependencies and leaves slack; several flows are possible, so one fixed rule is used for all approaches. |
