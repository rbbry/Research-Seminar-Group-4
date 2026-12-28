# Open decisions

The starred items from CLAUDE.md, with a recommendation for each. Provisional values are in
`config.toml`.

## 1. Deadline: +10% leaves little room at medium and high variability

Average on-time probability of the deterministic optimisation, and the ceiling that no schedule can
exceed (critical path and resource workload per scenario; the best reachable value may be lower).
48 instances, 1,000 test scenarios; from `scripts/deadline_sensitivity.py`.

| Deadline | Deterministic: low | medium | high | Ceiling: low | medium | high |
|---|---|---|---|---|---|---|
| +0% | 0.07 | 0.04 | 0.04 | 0.64 | 0.46 | 0.36 |
| +10% | 0.67 | 0.17 | 0.13 | 0.93 | 0.64 | 0.48 |
| +20% | 0.98 | 0.39 | 0.23 | 1.00 | 0.80 | 0.59 |
| +30% | 1.00 | 0.65 | 0.35 | 1.00 | 0.91 | 0.68 |
| +50% | 1.00 | 0.95 | 0.59 | 1.00 | 0.99 | 0.83 |
| +75% | 1.00 | 1.00 | 0.80 | 1.00 | 1.00 | 0.93 |
| +100% | 1.00 | 1.00 | 0.92 | 1.00 | 1.00 | 0.97 |

At +10%, more than a third of medium scenarios and about half of high scenarios cannot be
on time under any schedule.

**Recommendation:** keep +10% as the main setting if the supervisor wants it, and also report one or
two looser deadlines (e.g. +30% and +50%). This needs no change to the simulator, but SAA optimises
for a specific deadline and must be run again for each. Worth asking the supervisor.

## 2. Number of instances

**Recommendation:** 48, one per J30 parameter setting (`j301_1`, `j302_1`, ..., `j3048_1`). This covers
the whole design evenly and is easy to justify.

## 3. Time limit per instance

48 instances x 3 levels x 4 searches (SAA and three Γ values) = 576 searches.

| Limit | Total computing time | On 4 cores |
|---|---|---|
| 20 min | 192 h | 48 h |
| 60 s | 9.6 h | 2.4 h |

Scoring one activity list on 100 training scenarios takes about 0.6 ms, so 60 s allows very roughly
100,000 candidates. **Recommendation:** 60 s, plus a check on a few instances that a longer limit
does not change the results.

## 4. Robust optimisation: maximum deviation and Γ

The Γ model needs a maximum deviation per activity. Low and medium variability have one
(sqrt(d) and d). Exp(d) has no maximum, so one must be chosen. **Recommendation:** the 90% quantile
for high variability, i.e. a deviation of 1.3d. For Γ, try 2, 5 and 10 in the pilot run.

Also to settle: is the planned makespan of the robust approach the one with nominal durations or the
worst-case one? The railway rule makes this matter, because planned starts are never moved earlier.
**Recommendation:** nominal durations for all approaches, and report the worst case separately.

## 5. Solver

**Recommendation:** OR-Tools CP-SAT. It is free, needs no licence, and matches all 480 published J30
optima. E and F are searches over activity lists and do not need a solver.

## Choices made in the code

- **Resource flow:** several flows fit the same schedule and they behave differently when activities
  overrun. The code takes units first from activities that already precede, then from those finishing
  earliest. The same rule applies to all approaches.
- **Durations are continuous**, not rounded.
- **Variability levels share the same random draws**, so they can be compared pairwise.
- **Several schedules have the optimal makespan.** The deterministic result uses whichever one CP-SAT
  finds with the fixed seed. Another optimal schedule could be more or less reliable.
