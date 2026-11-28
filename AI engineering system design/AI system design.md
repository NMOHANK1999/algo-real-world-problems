# AI System Design

For math-first interview preparation on experiments, ablations, and causal
inference, see the [Experimental design and statistics guide](Experimental%20design%20and%20statistics%20interview%20guide.md).

This folder is a production-AI system-design practice set for roles at
Databricks, OpenAI, Snowflake, Cohere, and similar teams. It does not assume a
company's internal stack or interview format. Use the preparation guide below
to establish an answer shape, then work through the standalone modules.

## Recommended order

1. Read the [preparation framework](#a-practical-answer-structure) and
   [answer rubric](#answer-rubric).
2. Practice the modules in this order; early modules establish retrieval,
   tools, and serving before the cross-cutting operating concerns.
3. Review the linked primary sources before using a claim in an interview.

| # | Practice module | Main sources |
|---|---|---|
| 01 | [Document assistant](Practice%20problems/01-document-assistant.md) | [File Search](Research/primary-sources.md#primary-sources-for-ai-system-design-practice), [Evals](Research/primary-sources.md#module-map), [OpenTelemetry](Research/primary-sources.md#module-map) |
| 02 | [Operations agent](Practice%20problems/02-operations-agent.md) | [Function Calling](Research/primary-sources.md#primary-sources-for-ai-system-design-practice), [OpenTelemetry](Research/primary-sources.md#module-map), [NIST](Research/primary-sources.md#module-map) |
| 03 | [Real-time inference](Practice%20problems/03-real-time-inference.md) | [Triton](Research/primary-sources.md#primary-sources-for-ai-system-design-practice), [HPA](Research/primary-sources.md#primary-sources-for-ai-system-design-practice), [Deployments](Research/primary-sources.md#module-map) |
| 04 | [Support copilot](Practice%20problems/04-support-copilot.md) | [Evals](Research/primary-sources.md#primary-sources-for-ai-system-design-practice), [OpenTelemetry](Research/primary-sources.md#module-map), [NIST](Research/primary-sources.md#module-map) |
| 05 | [LLM evaluation platform](Practice%20problems/05-evaluation-platform.md) | [Evals](Research/primary-sources.md#primary-sources-for-ai-system-design-practice), [Rules of ML](Research/primary-sources.md#primary-sources-for-ai-system-design-practice) |
| 06 | [Feedback and data flywheel](Practice%20problems/06-feedback-data-flywheel.md) | [Rules of ML](Research/primary-sources.md#primary-sources-for-ai-system-design-practice), [Deployments](Research/primary-sources.md#module-map) |
| 07 | [Generative-AI safety layer](Practice%20problems/07-safety-layer.md) | [NIST](Research/primary-sources.md#primary-sources-for-ai-system-design-practice), [Function Calling](Research/primary-sources.md#primary-sources-for-ai-system-design-practice), [OpenTelemetry](Research/primary-sources.md#module-map) |
| 08 | [Cost-aware AI search](Practice%20problems/08-cost-aware-ai-search.md) | [Prompt Caching](Research/primary-sources.md#primary-sources-for-ai-system-design-practice), [File Search](Research/primary-sources.md#primary-sources-for-ai-system-design-practice), [Triton](Research/primary-sources.md#primary-sources-for-ai-system-design-practice) |
| 09 | [AI observability](Practice%20problems/09-ai-observability.md) | [OpenTelemetry](Research/primary-sources.md#primary-sources-for-ai-system-design-practice), [Evals](Research/primary-sources.md#primary-sources-for-ai-system-design-practice) |
| 10 | [Rollout and incident response](Practice%20problems/10-rollout-incident-response.md) | [Deployments](Research/primary-sources.md#primary-sources-for-ai-system-design-practice), [Evals](Research/primary-sources.md#primary-sources-for-ai-system-design-practice), [NIST](Research/primary-sources.md#primary-sources-for-ai-system-design-practice) |

The [research notes](Research/primary-sources.md) provide a direct claim-to-source
map. The [original source notes](Research/original-source-notes.md) are retained
for attribution from the first version of this guide.

System design interviews for AI engineering test more than an API call to a
model. A strong answer makes quality measurable, gives untrusted model output
a safe path to action, and explains how the system stays within its latency,
reliability, and cost budgets.

The prompts below are deliberately provider-neutral. Before naming a model,
vector database, feature store, or serving framework, establish the product
need and the constraints that justify it.

## A practical answer structure

Use this sequence for a 45-minute interview. State assumptions out loud and
change them if the interviewer supplies different constraints.

1. **Clarify the product.** Identify the user, high-value outcome, supported
   tasks, harm from a wrong answer or action, data sensitivity, and whether a
   human must approve an outcome.
2. **Set measurable requirements.** Name a quality metric, a latency target
   (including p95 or p99), availability, throughput, freshness, and a cost
   budget. Separate hard requirements from goals.
3. **Draw the critical path.** Show client, gateway, authentication and
   policy checks, orchestration, retrieval or feature lookup, model serving,
   tools, and response. Mark synchronous dependencies and durable stores.
4. **Design the AI loop.** Explain corpus or training-data ingestion,
   versioning, offline evaluation, controlled rollout, online feedback, and
   rollback. Do not treat raw user feedback as a training label.
5. **Close safety and reliability gaps.** Specify what is untrusted, what
   validation and authorization occur before an action, failure fallbacks, and
   the signals that page an operator or stop a rollout.
6. **Finish with tradeoffs.** Name the first bottleneck, what you would defer,
   and how quality, latency, reliability, and cost change if traffic grows.

### Whiteboard checklist

- Inputs and data classifications: public, customer-private, regulated, or
  sensitive.
- Versioned artifacts: model, prompt or policy, embedding model, index,
  corpus, tool schema, and evaluation set.
- Quality: task success, groundedness or correctness, retrieval relevance,
  and a slice for important users or failure modes.
- Operations: request, retrieval, model, and tool traces; errors; queue time;
  token or compute use; and cost per successful task.
- Controls: identity, tenant isolation, least-privilege tools, rate limits,
  content handling, audit trail, and a kill switch.

## Practice problems

For each prompt, start from the answer structure above. The requirements are
the design areas an interviewer should hear, not a fixed implementation.

### 1. Design a production document assistant

**Prompt:** Build an assistant that answers employees' questions from their
company documents and cites the supporting sources.

**Interviewer expects:** A retrieval-augmented generation (RAG) path with
tenant-aware authorization, document ingestion and indexing, citations, and
an abstention path when evidence is weak.

**Key requirements:** Preserve source and access-control metadata through
chunking and indexing; retrieve with both relevance and permission filters;
budget latency across retrieval and generation; evaluate retrieval separately
from answer quality; show sources to users; and make corpus/index versions
rollbackable.

**Likely follow-ups:** How do you handle deleted or freshly updated documents?
How do you reduce hallucinations? What changes for multiple languages, tables,
or ten million documents? How do you detect a retrieval-quality regression?

### 2. Design an agent that can change cloud resources

**Prompt:** Build an operations assistant that investigates alerts and can
restart a service, change capacity, or open an incident ticket.

**Interviewer expects:** A clear boundary between model planning and
deterministic execution. The model may propose a tool call; it must not gain
authority merely by producing one.

**Key requirements:** Give each tool a narrow schema; authenticate the caller;
authorize every action against identity and scope; validate arguments;
require approval for high-impact operations; use idempotency keys; record an
auditable action trail; and time out or compensate long-running work.

**Likely follow-ups:** How do you defend against prompt injection in logs and
runbooks? How do you prevent an action loop? Which actions can be automatic?
What happens when a tool succeeds but the agent loses its response?

### 3. Serve a real-time ranking or prediction model

**Prompt:** Design inference for a model that ranks candidates in an
interactive product with a tight tail-latency target.

**Interviewer expects:** An online feature path, model-serving fleet, request
queueing and admission control, graceful degradation, and a plan for keeping
training and serving features compatible.

**Key requirements:** Version feature definitions and models; protect against
feature freshness or skew failures; choose batching only where it fits the
latency budget; autoscale on a useful load signal; cache safely; use a smaller
model or heuristic fallback; and monitor latency, saturation, prediction
distribution, and business outcomes.

**Likely follow-ups:** How do you deploy a new model safely? What is the
fallback when the feature store is slow? How would you debug a p99 regression?
When is GPU capacity economically justified?

### 4. Design a customer-support copilot with human handoff

**Prompt:** Help support agents summarize cases, draft responses, and propose
next actions without exposing one customer's data to another.

**Interviewer expects:** Human-in-the-loop workflow design, tenant isolation,
redaction policy, trustworthy provenance, and an evaluation that measures
agent productivity without silently optimizing for risky automation.

**Key requirements:** Separate internal and customer-visible data; constrain
the context to the authorized case; redact or minimize sensitive content in
logs; let agents edit and reject drafts; measure acceptance, correction, and
escalation rates; and sample outputs for quality review.

**Likely follow-ups:** What feedback is safe to use for improvement? How do
you handle conflicting knowledge-base articles? How do you audit a bad reply?
How do you launch this by queue or customer tier?

### 5. Design an evaluation platform for LLM applications

**Prompt:** Teams ship prompts, retrieval settings, and models frequently.
Build a platform that decides whether a proposed change is safe to release.

**Interviewer expects:** Versioned datasets, task-specific graders, repeatable
experiments, slice analysis, and a deployment gate; not a single aggregate
score.

**Key requirements:** Store immutable evaluation cases with provenance;
version prompts, models, corpus/index, and grader; combine deterministic,
model-assisted, and human review where appropriate; report latency and cost
beside quality; prevent benchmark leakage; and use canary/shadow traffic with
explicit rollback thresholds.

**Likely follow-ups:** How would you evaluate an open-ended answer? How do you
calibrate a model grader? What is the difference between offline and online
success? How do you keep the evaluation set representative?

### 6. Design a feedback and data flywheel for an ML product

**Prompt:** A recommendation product collects impressions, clicks, hides, and
occasional explicit ratings. Design the feedback pipeline and retraining loop.

**Interviewer expects:** Event quality, delayed-label handling, selection-bias
awareness, lineage, privacy retention, and safe experimentation.

**Key requirements:** Define event contracts and idempotent ingestion; record
exposure as well as action; preserve timestamps and model/version context;
distinguish implicit signals from adjudicated labels; define retention and
deletion flows; validate data before training; and compare candidate models
with offline and online experiments.

**Likely follow-ups:** How do you avoid learning only from previously shown
items? What if labels arrive weeks later? How do you delete a user's data?
Which drift signals cause retraining or rollback?

### 7. Design a safety layer for a generative AI product

**Prompt:** Build a creative-writing assistant for a broad consumer audience
that must resist misuse while remaining useful.

**Interviewer expects:** A risk-based policy, layered mitigations, an appeal or
review route, adversarial testing, and measurement of both harmful leakage and
unnecessary refusals.

**Key requirements:** Classify requests and outputs against policy; constrain
available data and tools; test jailbreaks and indirect prompt injection;
provide a safe alternative or refusal; rate-limit abuse; minimize retained
content; let human reviewers handle uncertain high-impact cases; and maintain
incident response and rollback paths.

**Likely follow-ups:** What belongs in a model guardrail versus an application
control? How do you protect minors? How do you measure false positives? What
do you log during a safety incident?

### 8. Design an AI search service under a fixed cost envelope

**Prompt:** Build semantic search with answer generation for a product whose
usage may spike tenfold, but the monthly inference budget is fixed.

**Interviewer expects:** An explicit request-cost model and prioritization,
not an assumption that every request receives the largest model and maximum
context.

**Key requirements:** Measure cost per successful task; cache retrieval and
safe response artifacts; route simple requests to cheaper paths; cap context
and tool iterations; set queue/admission policy; batch compatible work;
protect premium or critical traffic; and make quality degradation visible.

**Likely follow-ups:** Which cache keys are safe? How do you make routing
quality-aware? What happens when the provider is throttled? How would you
divide a 2-second end-to-end budget?

### 9. Design observability for an AI workflow

**Prompt:** An agentic workflow intermittently produces poor answers and
occasionally calls the wrong tool. Design debugging and production
observability.

**Interviewer expects:** Correlated traces and version identifiers across the
workflow, privacy-aware telemetry, quality sampling, and actionable alerts.

**Key requirements:** Propagate a request and trace ID through retrieval,
model, and tool calls; capture versions, latency, error category, retrieval
scores, tool decisions, and cost; restrict or redact content-bearing
telemetry; retain audit records at an appropriate access level; and alert on
quality proxies as well as availability.

**Likely follow-ups:** How do you investigate a single user report? Which
signals reveal prompt or corpus drift? How do you sample traces safely? What
is the difference between a metric, log, trace, and audit record here?

### 10. Design an AI feature rollout and incident response plan

**Prompt:** A newly deployed model is more helpful on average, but a small
slice of users sees unsafe or incorrect responses. Design the release and
response system.

**Interviewer expects:** Release isolation, segment-level evaluation,
feature flags, rollback, clear ownership, and a feedback path that can be
investigated without exposing unnecessary customer data.

**Key requirements:** Register every release artifact; gate on representative
slices; use shadow, canary, or staged rollout where feasible; set quality and
safety rollback criteria before launch; preserve the prior known-good version;
use a kill switch; triage incidents by impact; and feed verified failures into
evaluation cases.

**Likely follow-ups:** When would you halt rather than roll back? How do you
handle a third-party model outage? What is your post-incident artifact? How
do you distinguish a system bug from expected model variance?

## Answer rubric

Score each dimension from 0 to 2. A strong answer is balanced; an impressive
diagram without a quality or safety plan is incomplete.

| Dimension | 0 — Missing | 1 — Adequate | 2 — Strong |
|---|---|---|---|
| Product framing | Starts with components | Names user and task | Defines value, risk, and explicit non-goals |
| Requirements | Vague scale claims | States a few targets | Separates quality, latency, reliability, cost, and safety metrics |
| Architecture | Names fashionable services | Draws a plausible flow | Identifies trust boundaries, state, and failure domains |
| AI quality | Assumes the model works | Mentions testing | Has versioned offline/online evaluation and slice analysis |
| Data and feedback | Treats logs as labels | Collects feedback | Preserves provenance, bias controls, privacy, and validation |
| Safety and security | Mentions a filter | Adds authentication | Enforces authorization, validation, auditability, and human controls |
| Operations | Mentions monitoring | Tracks errors and latency | Covers telemetry, degradation, capacity, rollout, and rollback |
| Tradeoffs | Gives one design | Notes a tradeoff | Quantifies or explains a decision against the stated constraints |

## Primary references

- [OpenAI: File search](https://developers.openai.com/api/docs/guides/tools-file-search) — retrieval configuration and its quality, latency, and token-use tradeoffs.
- [OpenAI: Function calling](https://developers.openai.com/api/docs/guides/function-calling) — JSON-schema tool interfaces and strict schema adherence.
- [OpenAI: Evals](https://developers.openai.com/api/docs/guides/evals) — versioned test data, graders, and evaluation results.
- [NVIDIA Triton Inference Server: batchers](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html) — dynamic batching and queue-delay configuration.
- [Kubernetes: Horizontal Pod Autoscaler v2](https://kubernetes.io/docs/reference/kubernetes-api/autoscaling/horizontal-pod-autoscaler-v2/) — metric-driven replica calculation.
- [OpenTelemetry: GenAI semantic conventions](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/) — traces for model, retrieval, and tool activity, including potentially sensitive attributes.

The accompanying [primary-source research notes](Research/primary-sources.md)
capture the direct evidence behind the concrete implementation claims above.
