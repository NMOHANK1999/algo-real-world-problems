# 07. Generative-AI Safety Layer

## Practice prompt

Build a creative-writing assistant for a broad consumer audience that must
resist misuse while remaining useful.

## Design requirements and interviewer signals

- Define a risk policy and product boundaries before choosing classifiers.
- Use layered controls and measure harmful leakage as well as needless refusal.
- Design appeals, red-team evaluation, incident response, and privacy-aware
  telemetry.

## Worked interview answer

I would begin with a written policy that maps request and output categories to
allow, transform, refuse, escalate, or age-gate outcomes. The product has a
request gateway, policy classifier/rules layer, generation service, output
review layer, appeal/review queue, and incident controls. High-confidence,
low-risk creative tasks proceed; uncertain or high-impact cases get a safe
alternative, a refusal, or human review according to the policy.

Controls are layered: rate limits and account risk at the edge; prompt and
attachment treatment as untrusted content; constrained system policy; output
checks; and restricted tools/data. A schema-constrained model call is not a
safety boundary—OpenAI's function-calling guide describes argument schemas,
while authorization remains application-owned
([source](https://developers.openai.com/api/docs/guides/function-calling)).
NIST's Generative AI Profile identifies confabulation, privacy, harmful content,
and human-AI configuration as risk areas
([source](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf)).

**Evaluation and response.** The test set contains adversarial paraphrases,
jailbreak attempts, indirect injection, benign edge cases, and demographic or
language slices. Track policy violation rate, appeal overturn rate, false
refusal rate, reviewer agreement, latency, and escalation volume. A safety
incident has a kill switch by model/policy/region, preserved evidence with
restricted access, triage ownership, and a regression case before re-enable.
Content-bearing traces are minimized because OpenTelemetry labels them
potentially sensitive ([source](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/)).

The trade-off is utility versus safety. I would tune thresholds from a
human-reviewed frontier, not optimize only for fewer refusals.

## Realistic follow-ups

- What is an application control versus a model guardrail?
- How do you handle a user appeal?
- How do you protect minors without collecting more data than needed?
- What evidence justifies rolling back a safety-policy change?

## Sources and why they apply

- [NIST Generative AI Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf): risk taxonomy and controls.
- [OpenAI Function Calling](https://developers.openai.com/api/docs/guides/function-calling): schema boundaries versus authorization.
- [OpenTelemetry GenAI semantic conventions](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/): sensitive telemetry.
