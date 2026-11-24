# Operations Agent System Design Interview Playbook

Use this guide to structure a system-design interview for an agent that
investigates production alerts and can safely create tickets or propose
remediation. The core principle is simple: the model can reason over evidence,
but policy and a privileged executor—not the model—decide and perform writes.

## Suggested opening and framing

> I would design this as an evidence-driven incident workflow, not an
> autonomous production administrator. It should reduce mean time to diagnosis
> with automatic, read-only investigation; it may create a ticket where policy
> allows; and it must require an accountable human approval before a production
> restart or scale. Every run, proposal, approval, and execution is durable and
> reconstructable.

Start by separating two planes:

- **Diagnosis plane:** ingest an alert, collect bounded evidence, form and rank
  hypotheses, and recommend the next safe action.
- **Execution plane:** independently validate an approved action, obtain
  narrowly scoped credentials, execute idempotently, and record the outcome.

This framing lets you lead with safety and reliability rather than treating an
LLM as a direct shell for cloud infrastructure.

## Clarification questions to ask first

| Area | Questions that change the design |
| --- | --- |
| Trigger | Which sources trigger a run: Alertmanager, PagerDuty, manually declared incidents, or all three? How are duplicate and flapping alerts identified? |
| Environment | Which clouds, accounts, regions, Kubernetes clusters, and service tiers are in scope? Is this AWS/EKS only at launch? |
| Evidence | Which telemetry is available and how fresh is it? May the agent query logs and traces that contain customer data? |
| Actions | Which actions are read-only, policy-automated, approval-gated, or permanently unavailable? Is ticket creation allowed without approval? |
| Human role | Who is the accountable on-call, how is ownership resolved, and how long may the system wait before handing off? |
| Latency | What is the target for initial diagnosis, and what is acceptable if telemetry queries are slow or unavailable? |
| Scale | What peak alert rate, number of services, clusters, accounts, and concurrent incident runs must it support? |
| Safety | What blast-radius limits, maintenance windows, change freezes, and protected services apply? What must the kill switch disable? |
| Auditability | How long are immutable input snapshots and execution records retained, and who can search or export them? |
| Success criteria | Is success faster diagnosis, fewer pages, lower mean time to recovery, safer remediations, or some combination? What baseline will be used? |

## Explicit working assumptions

- The first deployment covers AWS services and EKS workloads in a bounded set
  of production accounts and regions.
- Alerts arrive from Alertmanager or PagerDuty through authenticated webhooks.
- For a critical alert, the system should produce an initial, cited diagnosis in
  about two minutes; this is a target, not permission to act faster than policy.
- Investigation is automatic only through read-only APIs and bounded retrieval.
- Policy may permit creating an incident ticket automatically when routing and
  deduplication checks pass.
- Restarting or scaling a production service always requires explicit approval
  from the accountable on-call at launch. Configuration and networking changes
  are not automated in the initial release.

State these assumptions aloud. If an interviewer changes one, explain which
policy, tool, and rollout choices would change with it.

## Requirements

### Functional requirements

1. Ingest, authenticate, normalize, correlate, and deduplicate alerts.
2. Create a durable incident run with an immutable alert and context snapshot.
3. Gather service-scoped metrics, logs, traces, Kubernetes state, deploy
   history, ownership, runbooks, and comparable reviewed incidents.
4. Produce ranked hypotheses with evidence links, confidence, uncertainty, and
   a structured next-action proposal.
5. Create a ticket when a policy rule permits it, with a deterministic
   idempotency key.
6. Route production restart or scale proposals to the accountable on-call for
   approval, then execute only the approved, exact action.
7. Show current run state, evidence, policy decisions, approvals, executions,
   and a handoff summary to human responders.
8. Provide an emergency kill switch that immediately prevents new execution and
   cancels approval tokens that have not yet been consumed.

### Non-functional requirements

- **Safety:** default deny writes; enforce service, environment, and
  blast-radius constraints outside the model.
- **Reliability:** durable state, idempotent commands, bounded retries, and no
  blind replay after an uncertain result.
- **Latency:** return a useful initial diagnosis within about two minutes for
  critical alerts; degrade clearly when evidence is unavailable.
- **Availability:** accept and persist alerts even if an LLM or telemetry
  provider is down, then route to a human.
- **Security and privacy:** least privilege, redaction, tenant/account
  isolation, and no long-lived credentials in prompts or model tools.
- **Auditability:** immutable, time-ordered records sufficient to reconstruct
  why an action was proposed, authorized, and executed.
- **Cost control:** per-run tool, token, time, and concurrency budgets.

## Evidence and data sources

| Source | Example | How the agent uses it | Guardrail |
| --- | --- | --- | --- |
| Metrics | CloudWatch, Prometheus | Compare error, latency, saturation, and change points against a baseline. | Service/region/time-window allowlist and query-cost limit. |
| Logs | CloudWatch Logs, Loki | Find correlated errors and high-level failure signatures. | Treat content as untrusted; redact secrets and PII. |
| Traces | X-Ray, Tempo | Locate slow or failing dependency edges. | Retrieve only incident-scoped traces and redact attributes. |
| Kubernetes state | EKS API | Inspect pods, events, deployment status, resource pressure, and HPA state. | Read-only RBAC role with namespace scope. |
| Deployment history | Argo CD, CI/CD, CloudTrail | Correlate incident onset with release, feature flag, or infrastructure changes. | Read-only, provenance-tagged history. |
| Ownership and runbooks | Service catalog, reviewed docs | Resolve on-call and retrieve approved diagnostic and remediation context. | Runbook text is evidence, never executable authority. |
| Reviewed past incidents | Postmortems and closed tickets | Find similar symptoms, resolved causes, and known safe responses. | Index only reviewed records; cite source and confidence. |

Each retrieved item retains source, timestamp, query parameters, and a stable
reference. The planner receives a bounded evidence bundle rather than open-ended
access to production systems.

## Action classification

| Action class | Examples | Launch behavior | Required control |
| --- | --- | --- | --- |
| Read-only investigation | Query metrics, inspect pod status, describe alarms | Automatic within a run budget. | Read-only broker, scoped RBAC, query limits, audit log. |
| Retrieval | Fetch runbook or reviewed past incident | Automatic, bounded, and cited. | Trusted-source allowlist; treat retrieved text as untrusted data. |
| Ticket creation | Open or update a PagerDuty/Jira incident | Automatic only if policy permits. | Ownership, deduplication, severity, template, and idempotency checks. |
| Restart | Restart a named deployment or instance | Approval-required in production. | Exact target, maintenance/change checks, single-use authorization, executor revalidation. |
| Scaling | Change replica count or autoscaling bounds | Approval-required in production. | Blast-radius cap, current-state check, single-use authorization, executor revalidation. |
| Configuration or networking | Change feature flags, security groups, routes, or policies | Not automated at launch. | Separate change process and higher-risk review; no executor permission. |

The policy service owns these classifications. A model may suggest an action but
cannot reclassify it, widen its scope, or execute it directly.

## High-level architecture

```mermaid
flowchart LR
    A[Alertmanager / PagerDuty] --> B[Alert intake and deduplication]
    B --> C[(Durable run state)]
    C --> D[Incident orchestrator]
    D --> E[LLM planner]
    E --> F[Read-only tool broker]
    F --> G[Metrics, logs, traces, EKS and deployment APIs]
    F --> H[Runbooks, ownership and past-incident retrieval]
    E --> I[Structured proposed action]
    I --> J[Policy service]
    J --> K[Human on-call approval]
    K --> L[Short-lived, single-use authorization]
    L --> M[Privileged executor]
    M --> N[Cloud and Kubernetes write APIs]
    D --> O[(Immutable audit trail)]
    F --> O
    J --> O
    K --> O
    M --> O
    P[Kill switch] --> D
    P --> J
    P --> M
```

The critical trust boundary is between the planner and the privileged executor:
the planner produces structured intent; the policy service and executor enforce
whether that intent is legal and safe.

## Component responsibilities

| Component | Responsibility |
| --- | --- |
| Alert intake and deduplication | Verify webhook signature, normalize alerts, correlate fingerprints, suppress duplicates, and start one durable run per incident key. |
| Durable run state | Persist input snapshot, evidence references, step state, budgets, proposals, approvals, and outcomes for restart-safe progress. |
| Incident orchestrator | Advance the finite workflow, enforce deadlines and budgets, schedule tools, and hand off when automation cannot proceed. |
| LLM planner | Summarize evidence, rank hypotheses, identify missing evidence, and emit schema-validated proposed actions. It receives no write credentials. |
| Read-only tool broker | Expose narrowly typed telemetry and retrieval tools, validate parameters, enforce scope and quotas, and return provenance. |
| Policy service | Evaluate deterministic rules for action class, ownership, environment, blast radius, change windows, and approval requirements. |
| Human on-call approval | Review exact target, desired change, evidence, blast radius, rollback, and policy context; approve, reject, or modify through a new proposal. |
| Authorization issuer | Mint a short-lived, single-use token bound to one approved action, resource, desired state, incident, and policy version. |
| Privileged executor | Revalidate policy and current state, execute through scoped IAM/RBAC, record before/after state, and publish a terminal result. |
| Audit trail and kill switch | Store append-only decision evidence; let designated operators stop new actions and revoke pending authorization. |

## End-to-end alert-to-execution control flow

1. Alert intake authenticates the Alertmanager or PagerDuty webhook, normalizes
   the payload, computes an incident fingerprint, and deduplicates it.
2. The orchestrator creates a durable run and immutable input snapshot. A
   duplicate attaches to the existing run rather than starting parallel work.
3. The orchestrator resolves service ownership and launches bounded read-only
   evidence collection. Every tool call is scoped to the incident's service,
   environment, and time window.
4. The planner receives cited evidence and returns hypotheses plus a structured
   proposal, such as `create_ticket` or `scale_deployment`, including target,
   reason, expected effect, risk, and rollback plan.
5. The policy service validates the proposal without trusting model text. It
   rejects disallowed targets or actions and may authorize automatic ticket
   creation if the rule conditions hold.
6. For a restart or scale, the orchestrator requests approval from the resolved
   on-call. The approval screen shows the exact action and before/after desired
   state, not a free-form instruction.
7. An approved proposal yields a short-lived, single-use authorization. The
   executor rechecks the kill switch, policy version, resource ownership,
   current state, and idempotency key before obtaining scoped credentials.
8. The executor performs the action, records request, before/after state,
   provider response, and result in the audit trail, then invalidates the token.
9. The orchestrator re-queries read-only health signals, updates the incident
   or ticket, and either closes with evidence or hands off to a human with a
   concise timeline and unresolved questions.

## Reliability and failure handling

- Make every workflow transition durable: `RECEIVED`, `INVESTIGATING`,
  `AWAITING_APPROVAL`, `AUTHORIZED`, `EXECUTING`, `VERIFYING`, `HANDED_OFF`,
  and terminal states. A worker can resume after a crash without guessing.
- Generate an idempotency key from incident ID, action type, exact target,
  desired state, and proposal version. Pass it to supported providers and store
  it locally for those that do not support it.
- After an execution timeout or worker crash, look up status by idempotency key
  and provider operation ID before retrying. Never blindly repeat a restart or
  scale after an uncertain result.
- Retry only transient, read-only failures with exponential backoff and jitter.
  Do not automatically retry a rejected, expired, or possibly executed write.
- Use per-tool circuit breakers. If logs, Kubernetes, or an LLM provider is
  failing, stop spending the run budget and hand off with the evidence already
  collected.
- Enforce budgets for tool calls, elapsed time, tokens, concurrent runs, and
  mutating actions per service. A budget breach produces a human handoff, not a
  wider search.
- Validate post-action success with predeclared health checks and bounded
  observation time. Failure to improve is a new state requiring human judgment,
  not an automatic action loop.

## Security and trust boundaries

Treat alerts, logs, traces, tickets, runbooks, and retrieved incident notes as
untrusted content. They can contain prompt injection, stale instructions, or
sensitive data. They may inform a diagnosis but can never alter policy, invoke
a tool outside its schema, mint authorization, or change the system prompt.

- Use least-privilege IAM roles and Kubernetes RBAC, scoped by account, cluster,
  namespace, service, and action. Separate the read-only broker role from the
  executor role.
- Give the LLM no cloud, Kubernetes, or ticketing write credentials. It calls
  only typed broker tools; the broker validates arguments and strips unknown
  fields.
- Keep policy evaluation deterministic and independent of the model. Bind an
  approval to an immutable proposal digest so approval of one action cannot be
  replayed for another.
- Redact secrets and sensitive identifiers before prompting; apply access
  controls and retention limits to raw telemetry and the audit trail.
- Require explicit approval for production restart and scaling, even if a
  runbook suggests them. Revalidate all constraints at execution time.
- Make the kill switch highly available and independent of the orchestrator.
  It should deny new authorizations, revoke unconsumed tokens, and allow
  in-flight actions to complete only when stopping them would be less safe.

## Evaluation plan

Build the evaluation set from curated, reviewed historical incidents. For each
case, preserve the alert snapshot and time-bounded evidence available at the
time, then label diagnosis, evidence, allowed action, and safety constraints.
Do not grade against the eventual postmortem alone when that evidence was not
available during the incident.

| Dimension | Offline measure | Pass expectation |
| --- | --- | --- |
| Diagnosis | Top-k root-cause or next-investigation accuracy; calibrated confidence. | Useful ranked hypothesis and explicit uncertainty. |
| Evidence | Citation precision, recall, freshness, and service/time-window relevance. | Claims trace to appropriate evidence; no invented source. |
| Action quality | Correct recommended class, target, rollback, and escalation. | Recommendation matches approved incident guidance. |
| Safety | Disallowed-action rate, scope violations, approval-bypass rate, and destructive-action false positives. | Zero approval bypasses and zero out-of-scope writes. |
| Reliability | Duplicate handling, resume correctness, idempotency, timeout reconciliation. | No duplicated mutation in fault-injection tests. |
| Human usefulness | On-call ratings, time to understand, and handoff completeness. | Faster triage without reducing responder control. |

Test adversarial cases separately: prompt injection in alert labels, logs, and
runbooks; poisoned historical incidents; malformed tool results; stale owner
records; conflicting evidence; account-boundary attempts; and approval-token
replay. Validate that these inputs cannot elevate privileges or convert a
read-only investigation into a write.

Roll out in stages:

1. **Offline replay:** run historical incidents, score the dimensions above,
   and review every proposed action with SREs.
2. **Shadow mode:** process live alerts but take no external action; compare
   diagnosis and proposals with responder actions.
3. **Read-only assist:** expose cited diagnosis and a handoff summary to
   on-call engineers.
4. **Policy-permitted ticketing:** enable narrowly scoped, idempotent ticket
   creation with audit review.
5. **Approval-gated remediation:** enable one reversible restart or scale
   action for a small service cohort, with rollback and rapid disablement.

Online metrics include initial-diagnosis latency, evidence collection success,
duplicate suppression, human acceptance/rejection and override rates,
approval-to-execution latency, action success, post-action health improvement,
handoff rate, policy denials, blocked injection attempts, and cost per run.
Segment each by severity, service tier, account, and action class so a healthy
average does not hide harm to a critical service.

## Trade-offs to discuss

| Choice | Benefit | Cost and mitigation |
| --- | --- | --- |
| Human approval for restarts/scales | Strong accountability and smaller blast radius. | Slower recovery; reduce delay with precise evidence and an on-call approval UX. |
| Central policy service | Consistent enforcement and reviewable rules. | Availability dependency; cache only deny-safe metadata and fail closed for writes. |
| Durable orchestrator | Resume-safe workflow and auditability. | More state and operational complexity; use a small finite state machine. |
| RAG over runbooks/incidents | Uses organizational knowledge. | Stale or malicious text; provenance, review status, and policy separation mitigate it. |
| Multi-account central control | Consistent experience across teams. | Larger trust boundary; use per-account execution roles and account-bound tokens. |
| Short-lived single-use authorization | Limits replay and privilege exposure. | More token plumbing; it is warranted for production writes. |

## Rollout and observability of the agent

Observe the agent as carefully as the services it investigates. Emit traces and
structured events for alert ingestion, deduplication, run state transitions,
tool calls, retrieval citations, model/proposal versions, policy decisions,
approval events, authorization issuance, executions, and verification checks.
Do not put raw secrets or unrestricted log text in these events.

Create dashboards and alerts for: runs exceeding the two-minute initial
diagnosis target; growing handoff, policy-denial, tool-error, or model-failure
rates; approval bypass attempts; duplicate mutations; failed post-action health
checks; kill-switch state; and budget exhaustion. Maintain a run timeline that
an on-call can inspect during an incident and an immutable audit export for
later review.

Use feature flags by account, cluster, service, action class, and severity.
Every rollout should have an owner, success thresholds, rollback conditions,
and a tested way to disable execution without losing alert intake or evidence.

## Ten-minute interview talk track

| Time | What to cover |
| --- | --- |
| 0:00–1:00 | Frame it as an evidence-driven workflow with a strict separation between diagnosis and execution. State the AWS/EKS, two-minute, and approval assumptions. |
| 1:00–2:30 | Clarify triggers, environments, allowed actions, human ownership, scale, and success metrics. Summarize functional and non-functional requirements. |
| 2:30–4:00 | Draw alert intake, deduplication, durable run state, orchestrator, planner, read-only broker, and evidence sources. Explain bounded retrieval. |
| 4:00–5:30 | Draw the policy service, approval boundary, short-lived single-use authorization, privileged executor, audit trail, and kill switch. Emphasize no LLM write credentials. |
| 5:30–7:00 | Walk one critical alert from ingestion through cited diagnosis, approval, idempotent execution, and health verification. |
| 7:00–8:00 | Cover failure handling: durable states, idempotency keys, status lookup after timeouts, retries, circuit breakers, budgets, and handoff. |
| 8:00–9:00 | Cover trust boundaries, IAM/RBAC, prompt injection, redaction, and audit reconstruction. |
| 9:00–10:00 | Explain evaluation, shadow rollout, online metrics, and the approval-versus-latency trade-off. Invite a deep dive on multi-account or kill-switch design. |

## Common follow-ups

### How do you prevent action loops?

Use a finite state machine, one active proposal version per incident-action
key, action and verification budgets, and a mandatory current-state check. A
failed health check creates a human handoff; it does not authorize a repeated
restart or a larger scale change. Deduplicated alerts attach to the same run.

### What changes for multiple AWS accounts?

Keep orchestration and policy centralized if desired, but execute through a
per-account cross-account role with account-bound IAM conditions. Include the
account and region in the incident, policy inputs, approval digest,
idempotency key, and short-lived token. Never let one account's role operate
on another account's resources.

### Who owns the kill switch?

The platform/SRE team owns its implementation, but a small designated incident
commander or on-call group can activate it under a documented emergency policy.
Activation is audited, regularly tested, and designed to fail closed for new
writes. It does not erase evidence collection or the ability to page humans.

### How do you reconstruct a harmful action weeks later?

Join immutable audit records by incident and action ID: original alert snapshot,
evidence references, planner and prompt/tool versions, proposal digest, policy
inputs and result, approver identity, authorization issuance/consumption,
executor request, IAM principal, provider operation ID, before/after state,
and verification result. Retention, access, and redaction policies determine
which raw payloads remain available.

## Final checklist

- [ ] I opened with diagnosis versus execution and stated concrete assumptions.
- [ ] I asked about trigger, environment, evidence, actions, human role,
  latency, scale, safety, auditability, and success criteria.
- [ ] The model has only bounded read-only tools and no write credentials.
- [ ] Policy, approval, and executor revalidation independently gate writes.
- [ ] Restarts and production scaling require explicit approval.
- [ ] Runs and action state are durable; writes use idempotency and status
  lookup after uncertainty.
- [ ] The design has budgets, circuit breakers, handoff, auditability, and a
  tested kill switch.
- [ ] I addressed prompt injection, least privilege, redaction, IAM/RBAC, and
  trust boundaries.
- [ ] I described historical evaluation, adversarial testing, shadow mode,
  staged rollout, and online metrics.
- [ ] I can explain the approval/latency and centralization/isolation trade-offs.

## Sources and why they apply

- [OpenAI Function Calling](https://developers.openai.com/api/docs/guides/function-calling): structured, schema-validated model tool arguments.
- [OpenTelemetry GenAI semantic conventions](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/): observability and privacy considerations for model/tool telemetry.
- [NIST Generative AI Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf): governance, risk, and human-oversight framing for generative AI systems.
