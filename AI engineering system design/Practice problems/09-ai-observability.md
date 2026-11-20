# 09. AI Workflow Observability

## Practice prompt

An agentic workflow intermittently produces poor answers and occasionally calls
the wrong tool. Design debugging and production observability.

## Design requirements and interviewer signals

- Correlate retrieval, model, and tool work without broadly exposing content.
- Capture versions and decision metadata sufficient to reproduce a failure.
- Alert on quality proxies as well as availability, latency, and cost.

## Worked interview answer

Every request receives a trace ID and a durable run ID. The orchestrator
propagates them through retrieval, model calls, policy checks, and tool
execution. A trace records model/prompt/index/tool/policy versions; timings;
retrieval IDs and scores; tool proposal/approval/execution outcome; error class;
token/compute cost; and a content-access pointer rather than unrestricted raw
content. An audit record is immutable and access-controlled; it is not the
same thing as a debug log.

OpenTelemetry's GenAI semantic conventions define attributes for messages,
retrieval, tools, and model work, and mark messages, queries, arguments, and
results as potentially sensitive
([source](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/)).
I would use that vocabulary where possible, redact or tokenize content, and
gate sampled full traces behind incident access.

**Detection and diagnosis.** Metrics include success/abstention and approval
rates, citation support, retrieval-score distributions, wrong-tool attempts,
step count, p95/p99, queue time, errors, and successful-task cost. Alerts
compare a recent window to version and traffic baselines; user reports attach
the run ID so an investigator can replay with the same artifacts. New recurring
failures become versioned evaluation cases and regression gates, consistent with
the explicit-data-and-grader approach in
[OpenAI Evals](https://developers.openai.com/api/docs/guides/evals).

The trade-off is debuggability versus data exposure and telemetry cost. Sample
deep traces, retain aggregates longer, and never make sensitive trace access a
default support capability.

## Realistic follow-ups

- How do you investigate one user complaint safely?
- Which signals indicate corpus drift versus prompt drift?
- What distinguishes a metric, trace, log, and audit record here?
- How do you sample enough failures without retaining every conversation?

## Sources and why they apply

- [OpenTelemetry GenAI semantic conventions](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/): AI tracing vocabulary and privacy signals.
- [OpenAI Evals](https://developers.openai.com/api/docs/guides/evals): regression examples and graders.
