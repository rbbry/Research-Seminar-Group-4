# G4 RCPSP under uncertainty: project memory

University of Vienna, 040182 SE Research Seminar (MA), 2026W. Lecturer and supervisor: Dr. Kanchan Joshi.
Group 4: Nina Bogunovic, Dominika Raibrova, Tarik Taye, Robin Schwenk.
Topic set by the lecturer: RCPSP with uncertainty. Seed paper: Chakrabortty, Sarker & Essam (2017).

## Deadlines
- Final presentation: Thu 21 Jan 2027, 13:15 (slides to Moodle by Wed 20 Jan, 23:59).
  Must include the mathematical model, solution approach and computational study (results).
- Final thesis: Thu 29 Jan 2027, 15:00.
- Peer review submission: Mon 18 Jan 2027, 23:59. Homework (separate): Thu 7 Jan 2027, 23:59.

## Research question (as in the midterm presentation, slide 15)
How do deterministic, stochastic and robust optimisation compare in terms of scheduling performance
across different levels of uncertainty, and what trade-offs arise?
- RQ1: How does activity-duration variability influence the relative scheduling performance of the three approaches?
- RQ2: What trade-offs arise between efficiency, reliability, risk protection and schedule stability across the three approaches?
Scheduling performance = efficiency (planned and expected makespan), reliability (on-time probability, expected tardiness),
risk protection (90th percentile makespan) and, as a secondary criterion, schedule stability (start-time deviations).
Computational effort (computation time) is reported separately as a secondary criterion.

## Scope
Single project, single mode, renewable resources, non-preemptive. Only activity durations are uncertain; all other data known.
Strategy: proactive (one baseline schedule built before the project starts).

## Terminology (use exactly these names everywhere: code, plots, paper)
- Deterministic optimisation: minimise makespan with nominal durations.
- Stochastic optimisation (SAA): maximise on-time probability over training scenarios. SAA = sample average approximation (Kleywegt et al., 2002). SAA is the solution method, not a separate approach.
- Adjustable robust optimisation (Γ): minimise worst-case makespan within the uncertainty budget Γ (Bertsimas & Sim, 2004;
  Bruni et al., 2017; Bold & Goerigk, 2021). Order and resource flow are fixed in advance, actual start times adjust.
  Short form after first use: "robust".
- Use "baseline schedule", "makespan", "on-time probability", "expected tardiness", "planned makespan",
  "expected makespan", "90th percentile makespan", "budget Γ", "test scenarios", "training scenarios".

## Experimental design (agreed defaults; items marked * still to confirm with the group or supervisor)
- Instances: PSPLIB J30 (Kolisch & Sprecher, 1997). Number of instances*: e.g. 30 to 60.
- Durations: 3 variability levels as in Ballestín (2007): low U(d - sqrt(d), d + sqrt(d)), medium U(0, 2d), high Exp(d).
- Budget Γ: several protection levels* (low, medium, high).
- Scenarios: training set size* (e.g. 100); 1,000 independent test scenarios (Ballestín & Leus, 2009).
- Execution rule ("railway", Lamas & Demeulemeester, 2016): no activity starts before its planned start;
  actual start = max(planned start, finish of all predecessors including resource-flow predecessors).
- Deadline*: makespan of the deterministic optimisation + 10%, the same for all approaches.
- Time limit per instance*: e.g. 20 min (as in Bruni et al., 2017); same limit for stochastic and adjustable robust optimisation.
- Metrics on test scenarios. Primary: on-time probability, expected tardiness, planned makespan.
  Additional: expected makespan, 90th percentile makespan. Secondary: start-time deviations, computation time.
- Fair comparison: every approach outputs a baseline schedule (planned start times + resource flow) and is evaluated
  with the same simulator, test scenarios, deadline and execution rule.

## Implementation plan
A. PSPLIB J30 parser + feasibility checks (precedence, resources). Validate deterministic makespans against the published J30 optima.
B. Deterministic optimisation: CP-SAT (OR-Tools) or time-indexed MILP (Gurobi)*.
C. Scenario generator with fixed seeds; training and test sets strictly separate.
D. Simulator: executes a baseline schedule on a scenario with the railway rule; returns the metrics.
E. Stochastic optimisation (SAA): search over activity lists (serial schedule generation scheme) scored by on-time probability on training scenarios via D.
F. Adjustable robust optimisation (Γ): same search, scored by worst-case makespan under budget Γ (longest path with at most Γ deviations on the fixed order); exact compact MILP (Bold & Goerigk, 2021) only if time allows*.
G. Experiment runner: all instances x variability levels x Γ values; results to CSV; tables, a reliability vs planned makespan plot, paired tests (e.g. Wilcoxon).

## Conventions
- Python 3, plain modules, small functions, type hints, pytest tests for parser, feasibility and simulator.
- Every random draw uses a recorded seed; results reproducible from config files.
- Never evaluate on training scenarios. Never let an approach see the test scenarios.
- Keep results and figures as files (CSV, PNG/PDF) so they can go into the paper and slides.
- Every group member must be able to explain the code they present; keep code readable and commented.

## Paper (seminar thesis) requirements
10 to 12 pages of text per person (about 40 to 48 pages in total, excluding bibliography and front matter);
11 to 12 pt, 1.5 line spacing, margins of at least 2 cm, justified; show who wrote which part.
Title page (title, names, student IDs, University of Vienna logo, research group, supervisor, submission date),
summary (1/3 to 1/2 page), table of contents. Structure: introduction, fundamentals (problem, literature review),
methods (model, solution approach), results (design, outcomes, discussion), conclusion. Formula editor for maths.

## Key literature
Ballestín (2007); Ballestín & Leus (2009); Bertsimas & Sim (2004); Bold & Goerigk (2021); Bruni et al. (2017);
Chakrabortty et al. (2017); Hartmann & Briskorn (2010); Hazır & Ulusoy (2020); Herroelen & Leus (2005);
Kleywegt et al. (2002); Kolisch & Sprecher (1997); Lamas & Demeulemeester (2016); Van de Vonder et al. (2008).
