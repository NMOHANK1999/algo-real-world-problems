# 10. AI Feature Rollout and Incident Response

## Practice prompt

A newly deployed model is more helpful on average, but a small slice of users
sees unsafe or incorrect responses. Design the release and response system.

## Design requirements and interviewer signals

- Register each release artifact and evaluate important slices before broad use.
- Stage rollout, define rollback thresholds in advance, and retain a known-good
  fallback.
- Separate a provider outage, system bug, and expected model variance in triage.

## Worked interview answer

I would package a release as a signed manifest: model, prompt, policy, tool
schema, retrieval/index, evaluation-dataset/grader versions, owner, risk tier,
and prior known-good configuration. A release cannot proceed until its offline
gate passes quality, safety, latency, cost, and critical-slice thresholds. The
evaluation design uses explicit test data and graders, as described by
[OpenAI Evals](https://developers.openai.com/api/docs/guides/evals).

**Release path.** First run shadow traffic when feasible, then a small canary
for eligible users, then staged percentage/region/tenant expansion. The control
plane exposes a feature flag and immediate kill switch by configuration and
keeps the prior version deployable. Kubernetes Deployments documents progressive
updates, rollout status, and revision rollback
([source](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/));
the product layer adds AI-specific quality and safety gates.

**Detection and incident flow.** During canary, monitor task success,
abstention/refusal, critical-slice quality proxies, safety reports, tool errors,
p95/p99, and successful-task cost versus the baseline. A threshold breach
automatically freezes expansion and pages the owning team; severe safety impact
activates the kill switch and restores the prior configuration. The incident
record preserves release manifest, affected slice, trace IDs, and restricted
evidence. NIST’s Generative AI Profile is relevant because it frames risks such
as confabulation, harmful content, privacy, and human-AI configuration
([source](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf)).

After mitigation, determine whether the issue is a deterministic bug, external
dependency failure, or model variance; add verified failures to the evaluation
set before re-release. The trade-off is rollout speed versus detection power;
higher-risk changes get slower, more segmented exposure.

## Realistic follow-ups

- When should you halt service rather than roll back?
- How do you handle a third-party model outage?
- What belongs in a post-incident artifact?
- How do you distinguish a systematic regression from normal variance?

## Sources and why they apply

- [Kubernetes Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/): rollout and rollback mechanics.
- [OpenAI Evals](https://developers.openai.com/api/docs/guides/evals): versioned evaluation gates.
- [NIST Generative AI Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf): AI risk and incident framing.
