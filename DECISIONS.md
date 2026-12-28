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
| Full experiment: 48 instances, `j301_1` to `j3048_1` | Confirmed 28 Dec 2026. One per J30 parameter setting, so all settings count equally. |
| Deadline margin: 10% | Confirmed 28 Dec 2026 for the full run. Default in `CLAUDE.md`; the supervisor may still prefer another one. |

## To discuss with the supervisor

- **Adjustable robust optimisation often returns the deterministic schedule**, in 32 to 42 of 48 instances
  depending on level and Γ (`results/full/`). In an earlier check at medium and high variability
  (1,500 schedules per search), a lower bound proved for about half of these cases that no schedule has
  a better worst case. Only another order of activities or another resource flow can improve the
  makespan. Buffers cannot: under the railway rule, a later planned start never makes the project end
  earlier.
- **The 10% deadline is tight.** The on-time probability is about 70% at low, but only 17% to 20% at
  medium and 12% to 14% at high variability, whatever the approach.

## Differences from the midterm presentation

The approaches, the execution rule, the data and the metrics are as presented. These points differ, mostly
from proposals in the speaker notes.

| Midterm presentation | Implementation | Reason |
|---|---|---|
| Example on slide 6: 11 days if B is two days shorter | 12 days | Slide 6 lets activities start early; slide 17 (no early starts) rules it out. |
| Deadline rounded up to a whole day (notes) | Not rounded | Same margin for short and long projects. For the existing schedules, rounding would raise the on-time probability by 1 to 5 percentage points; SAA stays significantly ahead. |
| One distribution type with three widths (notes) | Three distributions | As in Ballestín (2007), cited on slide 17. |
| SAA tie-break: nominal makespan (notes) | Expected tardiness, then planned makespan | Set in the implementation brief; tardiness still separates schedules with equal on-time probability. |
| Common time limit, for example 20 minutes (notes) | 5,000 schedules each, 60 s safety cap | A count gives the same result on every computer; the cap was never reached. |
| Optimality gap where available | Deterministic only: all 48 proven optimal | The search for SAA and adjustable robust optimisation is a heuristic without a bound. |
| Slide 11 highlights simulation-based optimisation | Solved with a genetic algorithm | SAA approximates the objective, a metaheuristic searches for the schedule; slide 11 allows both. |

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
