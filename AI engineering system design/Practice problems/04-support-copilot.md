# 04. Customer-Support Copilot with Human Handoff

## Practice prompt

Help support agents summarize cases, draft responses, and propose next actions
without exposing one customer's data to another.

## Design requirements and interviewer signals

- Keep the support agent accountable for the final reply in the initial scope.
- Build context from authorized case data, with tenant isolation and redaction.
- Measure accepted, edited, rejected, and escalated drafts—not only speed.

## Worked interview answer

I would launch draft-only. The request begins with an authenticated support
agent and case ID; a context builder verifies tenant/case membership, retrieves
only permitted case history and approved knowledge, and applies a redaction
policy before generation. The case system remains the source of truth. The UI
labels generated text, sources each factual claim, and requires explicit agent
send. Missing or conflicting evidence becomes a request for verification.

The quality set includes cross-tenant attempts, inaccurate summaries,
sensitive-data leaks, and policy-sensitive cases. Sample accepted, materially
edited, rejected, and escalated drafts. Compare changes with versioned test
data and explicit graders, following the evaluation model in
[OpenAI Evals](https://developers.openai.com/api/docs/guides/evals); separately
track online resolution quality and correction time.

Trace IDs connect the case, retrieval, and generation, but raw transcripts and
outputs are access-controlled. OpenTelemetry calls content-bearing messages and
retrieved documents potentially sensitive
([source](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/)).
Degraded mode is normal case search/templates. More history may improve a
summary but raises exposure, latency, and token cost, so begin with a structured
recent-case summary plus attributable snippets.

## Realistic follow-ups

- Which feedback is safe to use for improvement?
- How do you identify a stale policy source?
- How would multilingual support change evaluation?
- When could one narrow workflow auto-send?

## Sources and why they apply

- [OpenAI Evals](https://developers.openai.com/api/docs/guides/evals): repeatable quality comparisons.
- [OpenTelemetry GenAI semantic conventions](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/): sensitive trace data.
- [NIST Generative AI Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf): privacy and human-AI risks.
