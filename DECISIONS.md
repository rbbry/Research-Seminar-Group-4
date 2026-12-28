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
| Training scenarios: 500 | Confirmed 28 Dec 2026. Overfits less than 100, little extra time (`results/search_effort.csv`). |
| Budget Γ: 2, 5, 10 | Confirmed 28 Dec 2026. Low, medium and high protection for 30 activities. |

## Open: proposed defaults for the full experiment

| Item | Proposal | Reason |
|---|---|---|
| Number of instances | 48 | One per J30 parameter setting, so all settings count equally. |
| Deadline margin | 10% (used in the pilot) | Default in `CLAUDE.md`; at high variability it is very tight, so ask the supervisor. |

## To discuss with the supervisor

- **Robust optimisation often returns the deterministic schedule.** In a check on 48 instances at medium
  and high variability (1,500 schedules per search), this happened in 32 to 42 instances, depending on
  level and Γ. In about half of these cases a lower bound proves that no schedule has a better worst
  case. All approaches plan with nominal durations, so robust optimisation can only change the order of
  activities, not add buffers.
- **The 10% deadline is tight.** At medium and high variability most scenarios are late with every
  approach (`results/search_effort.csv`).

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
| Search: genetic algorithm over activity lists, the same for SAA and Γ; only the score differs | Two approaches with different searches could not be compared fairly. |
| Both searches start from the deterministic schedule | The result can never be worse than it on the approach's own objective. |
| Tie-breakers: SAA expected tardiness, then planned makespan; Γ planned makespan | The brief fixes them for SAA; for Γ the shorter plan is the natural choice. |
| The search has its own seed stream | Its random moves are independent of all scenarios. |
| Pilot instances: `j301_1`, `j3013_1`, `j3025_1`, `j3037_1`, `j3048_1` | Spread over the 48 parameter settings. |
| Wilcoxon tests: SAA and every Γ against deterministic, SAA against every Γ; Holm correction within each metric and level | Several tests at once would otherwise produce chance findings. |
| Mean start-time deviation is averaged over the 30 real activities | The dummies are not activities. |
| Computation time of SAA and Γ is the search only | Both also need the deterministic schedule first; add its time for the total. |
