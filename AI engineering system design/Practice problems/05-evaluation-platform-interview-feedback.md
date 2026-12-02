# Evaluation Platform: Mock Interview Answer and Score Sheet

This is a study record of the mock interview. “Proposed independently” means
the candidate raised the point before interviewer prompting. “Developed in
discussion” means the interviewer introduced or materially guided the point.
The recommended design is a synthesis for the next interview, not a claim that
the candidate stated every part of it.

## Candidate system-design diagram

![Candidate's evaluation-platform diagram](05-evaluation-platform-assets/evaluation-platform-interview-diagram.png)

The screenshot preserves the candidate's diagram. Only browser and draw.io
application chrome were removed for publication.

## Scope used in the interview

The platform evaluates task-specific LLM applications for many teams. A team
submits an application through an API with its model, system prompt, tool
definitions, and related settings. An evaluation runs that application over a
dataset; each case has its corresponding rubric. Runs range from hundreds to
tens of thousands of cases. Teams need asynchronous execution, per-team
metrics and thresholds, shared role-based access, and held-out data that is
not exposed broadly.

## What the candidate proposed independently

- Admin and user roles, a UI for current and historical results, and dataset
  permission controls.
- An API submission carrying the AI system's model, system prompt, and tool
  definitions.
- A front tier, initially described as a load balancer and several servers;
  it was later clarified that the front component should be a scheduler.
- Configurable latency limits and retries, with three retries as a default.
- Accuracy, precision, recall, F1, configurable LLM judges, and code-defined
  reward models.
- A scheduler queue and per-case results, with an evaluation invoking the AI
  system against a dataset and persisting scores.
- Held-out samples to limit leakage. Non-admins should see scores rather than
  held-out questions.
- Weighting especially important cases.
- Ground truth as an evaluation input, followed by the useful clarification
  that valid alternative phrasings need not be literal matches: a rubric or
  judge can check semantic facts and contradictions.
- Production monitoring for p50/p95 latency, average turn time, tool failures,
  and historical results in the UI.

## Ideas developed in the discussion

- Give workers temporary claims that expire so stuck work can be reclaimed.
- Persist a result before acknowledging queue work, and enforce uniqueness per
  `(run, case)` result. A worker may still make a duplicate model call after a
  crash or lease expiry; correctness and cost both need to tolerate that.
- Do not calculate accuracy only over completed cases: that can hide failures.
- For critical cases, use mandatory checks and a threshold that blocks release,
  rather than relying only on a weighted aggregate.
- Version the dataset, model, prompt, retrieval configuration, and graders;
  store traces and use human-labeled samples to calibrate model graders.
- Use a two-stage approach: keep held-out evaluation separate and make passing
  it a promotion gate.
- Roll out gradually and retain a rollback path after the offline gate.

## Recommended end-to-end design for next time

Start by saying that the product is a **release gate**, not merely a dashboard.
A run compares a candidate configuration with an agreed baseline and yields a
versioned decision: pass, fail, or needs review.

```text
team API / UI
     |
identity, tenant RBAC, quotas
     |
run service -- pins immutable run manifest and writes one work item per case
     |                                      |
artifact/config store                         scheduler / queue
                                                  |
                                          leased worker fleet
                                                  |
                         application under test + model/tools/retrieval
                                                  |
             restricted per-case artifacts --> graders --> metrics / gate
                                                  |
                                  historical UI, audit log, release decision
```

### 1. Make the run reproducible enough to audit

Creating a run should snapshot a manifest, not just create a run ID. The
manifest includes dataset and case versions; candidate model/provider/version,
prompt, tool schemas, retrieval/index version, and decoding settings; grader
and rubric versions; executor environment; thresholds; tenant; and baseline.
Keep a content hash for each artifact and link the resulting traces and scores
to that manifest.

A run ID alone does not make a result reproducible. Hosted models can change
and may be nondeterministic, so record the model identifier, parameters, seed
when supported, request/response identifiers, and raw outputs under the right
access controls. This provides an audit trail and best-effort replay, not a
promise of bit-for-bit model reproduction.

### 2. Run cases reliably, without letting reliability distort quality

On submission, persist the run and its case work items before returning a
successful submission response. The scheduler dispatches work items; a worker
claims one atomically with a lease token and expiry. It renews the lease while
running. Results use a uniqueness constraint on `(run_id, case_id)` and are
saved before the queue message is acknowledged.

Retries should be limited to transient failures and recorded by attempt. A
check-then-write retry flow races: two workers can both observe no result and
run the same case. Leases and uniqueness protect the final stored result, but
they cannot always prevent duplicate external model calls after a crash or an
expired lease. Use a provider idempotency key when available, bound retries,
and report duplicate-call cost.

Report separate counts for correct, incorrect, timed out, infrastructure
failed, cancelled, and not started. The primary task-success denominator
should normally be all scheduled applicable cases, with any documented
exclusions shown separately. Completion rate and infrastructure availability
are companion metrics. Counting only successfully completed cases can make an
unreliable candidate look accurate.

### 3. Grade the right thing

Use deterministic checks first where possible: structured output, policy,
tool-call, or programmatic reward-model assertions. For open-ended outputs,
keep a versioned rubric that permits valid alternative wording and specifies
required semantic facts, prohibited contradictions, and abstention behavior.
An LLM judge can apply that rubric, but its version and prompt are part of the
run manifest and it needs calibration against a human-labeled sample. Escalate
ambiguous or high-impact cases to human review.

Exact ground truth is useful for deterministic tasks, but it should not be a
blanket requirement for every task. Rubrics, property checks, and comparison
against human-reviewed answers are better fits for tasks with multiple valid
answers.

### 4. Turn metrics into an explicit release decision

Show aggregates, distributions, and slices, but define the gate before running
the experiment. For example: the candidate must not regress more than an
agreed margin from the baseline on overall success; must pass every mandatory
critical check; must meet thresholds for each critical safety or customer
slice; and must stay inside p95 latency, task cost, and tool-failure limits.

Weights are useful for summaries and prioritization, but a weighted mean can
hide a severe failure. Critical cases and slices need hard pass/fail criteria.
The decision should name the baseline, thresholds, data version, grader
version, and exceptions approved by a responsible role. If cost and safety
matter, put concrete limits on them instead of leaving “better average score”
as the release rule.

### 5. Protect held-out material and operate the platform safely

Separate dataset-authoring permissions from held-out execution permissions.
The service and tightly scoped workers may read held-out inputs, while normal
team users receive only allowed scores and redacted summaries. Raw prompts,
tool traces, and outputs can themselves reveal held-out questions or answers,
so artifact access requires the same care as the cases. Audit access and
promotion actions.

Enforce per-tenant concurrency, quotas, rate limits, and budgets. If a task
executes submitted code or tools, run it in isolated, resource-limited
environments with restricted network and secret access. Monitor queue delay,
lease expiry, retry and duplicate-call rate, worker failures, per-tenant cost,
and grading disagreement, in addition to the candidate application's p50/p95
latency, average turn time, and tool failures.

After an offline pass, use a canary or gradual rollout with production
guardrails and a rollback trigger. Offline evaluation is necessary evidence,
not proof that a production rollout is safe.

## Honest assessment

**Provisional rating: 6/10.** The interview showed good product instincts and
adaptability, but the core architecture did not yet arrive as a crisp,
end-to-end story without prompting.

### Strengths

- The candidate scoped users, roles, permissions, current versus historical
  results, and the submission interface early. That is strong multi-tenant
  product thinking.
- Held-out data, non-admin score-only visibility, and the later promotion-gate
  idea were especially relevant. These are central defenses against benchmark
  leakage and gaming.
- Configurable timeouts/retries, a scheduler queue, and per-case persistence
  pointed in the right operational direction.
- The metric vocabulary was solid: accuracy, precision, recall, F1, LLM
  judges, reward models, latency, turn time, and tool failures all belong in
  the conversation.
- The clarification that semantic correctness can differ from an exact
  reference answer was a good correction to an overly narrow ground-truth
  framing.
- The candidate took feedback and improved the design during discussion rather
  than defending an initial sketch.

### Gaps to close

These are mostly **unaddressed before prompting**, not necessarily wrong
answers.

1. **Lead with the full lifecycle.** Start at submit/authenticate, pin a run
   manifest, enqueue per-case work, execute with leases, persist/grade,
   aggregate, apply a gate, then canary/monitor/rollback. The initial load
   balancer-and-servers diagram did not establish that lifecycle or ownership.
2. **State distributed-execution semantics proactively.** Checking persisted
   results before retry is not sufficient: it has a check-then-write race.
   Explain leases, atomic claims, save-before-ack, uniqueness, retry classes,
   and the remaining duplicate-call cost.
3. **Make reliability visible in the metrics.** Successful-cases-only accuracy
   is a real risk because failures disappear from the denominator. Report
   success, completion, timeouts, and infrastructure failures separately.
4. **Treat versioning as an immutable manifest.** A run ID labels work, but it
   does not capture the dataset, prompt, retrieval state, model behavior,
   rubric, judge, and executor. Also acknowledge model nondeterminism rather
   than promising perfect replay.
5. **Define slice-based release criteria.** Weighting critical examples is not
   enough. Identify mandatory cases and critical slices, compare to a baseline,
   and state explicit quality, cost, latency, and safety thresholds.
6. **Validate graders as a subsystem.** LLM judges and reward models need
   versioning, calibration against human labels, disagreement monitoring, and
   a path for ambiguous high-impact outcomes. This emerged only in discussion.
7. **Finish with production control.** Monitoring was independently raised,
   which is a strength. The missing next step was a concrete canary plan,
   release baseline, rollback trigger, and multi-tenant/resource limits.

## Highest-value practice plan

1. Practice a two-minute architecture opening using the lifecycle in the first
   gap above. Draw the run service, immutable manifest, queue, leased workers,
   artifact/grader store, metrics gate, and rollout controller before diving
   into individual metrics.
2. Drill one failure scenario until it is automatic: worker calls a model,
   crashes before save or acknowledgement, its lease expires, another worker
   retries. Explain why a unique result is still possible while duplicate cost
   may remain.
3. For every proposed aggregate, ask: “Which critical slice could this hide?”
   Add a mandatory-case gate and a baseline comparison.
4. Write one sample run manifest and one release policy with numerical quality,
   latency, cost, availability, and safety thresholds. The exact numbers can
   be assumptions; say they must be agreed with the product team.
5. Practice explaining when a deterministic assertion, a rubric, an LLM judge,
   or human review is appropriate—and how the judge is calibrated.
6. End each mock answer with: offline gate, canary size, production guardrails,
   and rollback condition.

## Questions to ask in the next interview

- What kind of tasks are being evaluated, and are their outputs deterministic,
  open-ended, or code-executing?
- What is the expected run volume, target completion time, and acceptable cost
  per run or per case?
- Which users may author datasets, view held-out cases, approve exceptions,
  and release a candidate?
- What is the current baseline, and which regressions are release-blocking?
- Which cases or slices are safety- or business-critical enough to require a
  mandatory pass?
- Can the provider accept idempotency keys, and what retry/duplicate-call cost
  is acceptable?
- Which artifacts must be retained for audit, and which traces contain
  restricted data?
- How will the team obtain human labels and measure agreement with a model
  grader?
- What production metric can reveal a failure that offline evaluation misses,
  and what exact signal triggers rollback?
