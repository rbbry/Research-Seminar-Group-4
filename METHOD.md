# Method

A plain description of the three approaches, the simulator and the evaluation, as a basis for the
method chapter. Reasons for individual choices are in [DECISIONS.md](DECISIONS.md). Please check every
reference against the original paper before citing it.

## 1. Problem

A project consists of activities with nominal durations d_j. Precedence relations say which activities
must be finished before others start. Every activity needs units of renewable resources while it runs,
and each resource has a fixed capacity. Activities cannot be interrupted. This is the
resource-constrained project scheduling problem (RCPSP).

Only the durations are uncertain. Before the project starts, one **baseline schedule** is built (a
proactive strategy). It consists of planned start times and a resource flow (section 3). Three
approaches build it in different ways and are then evaluated under identical conditions.

**Data.** PSPLIB J30 (Kolisch & Sprecher, 1997): 30 activities, 4 renewable resources, 48 parameter
settings with 10 instances each.

**Uncertainty.** Three variability levels (Ballestín, 2007), all with mean d:

| Level | Distribution | Standard deviation |
|---|---|---|
| low | U(d − √d, d + √d) | √d / √3 |
| medium | U(0, 2d) | d / √3 |
| high | Exp(d) | d |

Durations of different activities are independent. A **scenario** is one set of durations for the whole
project.

## 2. Building schedules

**Deterministic optimisation** ignores uncertainty and finds the shortest schedule for nominal
durations:

- minimise the start of the dummy end activity,
- every activity starts after all its predecessors have finished,
- at any time, the running activities need no more than the capacity of each resource.

It is solved with the constraint programming solver CP-SAT (OR-Tools). As a check, all 480 J30
makespans equal the published optima; 479 were proven optimal within 60 seconds each.

**Deadline.** The makespan of the deterministic optimisation plus 10%, the same for all approaches.

**Shared search for the other two approaches.** Both use the same genetic algorithm. Only the score
differs.

1. A solution is an *activity list*, an order in which every activity comes after its predecessors.
2. The *serial schedule generation scheme* turns the list into a schedule: one activity after the other
   gets its earliest feasible start time, with nominal durations.
3. The search starts with the deterministic schedule and 39 random lists.
4. New lists combine two existing ones (two-point crossover; Hartmann, 1998), then some neighbours are
   swapped and one activity is moved. Precedence always stays intact.
5. The 40 best different schedules survive. After 5,000 schedules the best one ever found is returned.

The search is a heuristic: it does not prove that its result is optimal. On small projects it found the
best of all possible schedules, and on J30 four times the effort brought practically no improvement.

**Stochastic optimisation (SAA)** maximises the on-time probability. The true probability is unknown, so
sample average approximation (Kleywegt et al., 2002) uses the share of 500 *training scenarios* that meet the deadline. Every
candidate schedule is executed in all of them. Ties are broken by expected tardiness, then by planned
makespan.

**Adjustable robust optimisation (budget Γ)** minimises the worst-case makespan (Bertsimas & Sim, 2004; Bruni
et al., 2017; Bold & Goerigk, 2021). Adjustable means that the order of activities and the resource flow are
fixed before the project starts, while the actual start times adjust to the durations. The railway rule does
not change the worst case, because durations only get longer in it. In the worst case, at most Γ activities take their nominal duration plus an upper deviation, all others take
their nominal duration. Γ = 0 is the nominal case; a larger Γ gives more protection.

- Upper deviations: √d at low and d at medium variability, the true maxima. Exp(d) has no maximum, so
  its 90% quantile is used, a deviation of about 1.3d.
- For a fixed baseline schedule, the worst case is computed exactly. Let F(j, g) be the latest finish of
  activity j if at most g activities up to and including j deviate, and S(j, g) its start:

      S(j, g) = max( planned start of j,  largest F(i, g) over all predecessors i )
      F(j, g) = max( S(j, g) + d_j,  S(j, g − 1) + d_j + deviation_j )

  Predecessors include resource-flow predecessors. The worst-case makespan is F(end, Γ).

## 3. Executing a baseline schedule

**Resource flow.** When durations change, activities that share a resource could overlap and exceed its
capacity. The resource flow prevents this. It records which activity passes how many resource units to
which later one, and the receiver waits for all its givers. Units are taken first from activities that
come before the receiver anyway, then from the one that finishes first.

**Railway execution rule** (Lamas & Demeulemeester, 2016). No activity starts before its planned start:

    actual start = max( planned start,  latest finish of all predecessors
                                         and resource-flow predecessors )

**Example.** Four workers; A (3 days, 2 workers), B (4, 2), C (2, 2), D (7, 1), E (3, 3), F (2, 2), with
A→B→E→F and C→D→F. The planned makespan is 12.

| Duration of B | Makespan | Why |
|---|---|---|
| 2 days | 12 | E is planned for day 7 and does not start earlier |
| 4 days | 12 | as planned |
| 6 days | 14 | E and F start 2 days late |

## 4. Evaluation

Every baseline schedule is executed in the same 1,000 *test scenarios*. They come from a separate stream
of random numbers and are created only after the schedule is final, so no approach can see them. The
search settings were checked on a third set, the *validation scenarios*.

| Category | Metric | Meaning |
|---|---|---|
| Efficiency | Planned makespan | Makespan of the baseline schedule with nominal durations |
| Efficiency | Expected makespan | Average makespan over the test scenarios |
| Reliability | On-time probability | Share of test scenarios that meet the deadline |
| Reliability | Expected tardiness | Average time by which the deadline is missed, 0 if it is met |
| Risk protection | 90th percentile makespan | 90% of the test scenarios finish by then |
| Schedule stability (secondary) | Mean start-time deviation | Average delay of an activity against its planned start |
| Computational effort (secondary) | Computation time | For SAA and adjustable robust optimisation the search only, without the deterministic optimisation before it |

**Statistical test.** The approaches are compared on the same instances with the two-sided Wilcoxon
signed-rank test. Instances without a difference are left out of the test and their number is
reported. The Holm correction accounts for the number of comparisons within each metric and level. All metrics except
the computation time are tested.

## 5. Limits

- SAA and adjustable robust optimisation can only improve the makespan through another order of activities or
  another resource flow. Planned makespans therefore differ little, and robust optimisation often returns
  the deterministic schedule. Buffers would not change this: under the railway rule, a later planned
  start never makes the project end earlier. They would only make start times more stable.
- SAA is optimised for the 10% deadline only. The curve for other deadlines shows how that one schedule
  performs, not the best schedule for each deadline.
- Several resource flows fit the same schedule. One fixed rule is used, not the best flow.
- Several schedules have the optimal makespan. The deterministic result is the one CP-SAT finds with a
  fixed seed; another one could be more or less reliable.
- The variability levels follow Ballestín (2007) and use three different distributions. They differ in shape
  as well as in spread, so a difference between levels is not the effect of the spread alone.
- Durations are independent. In real projects, causes like bad weather delay several activities at once.
