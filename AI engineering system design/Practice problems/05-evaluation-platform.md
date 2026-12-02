# 05. LLM Evaluation Platform

## Practice prompt

Teams ship prompts, retrieval settings, and models frequently. Build a platform
that decides whether a proposed change is safe to release.

## Candidate answer and score sheet

See the [candidate's answer, system-design diagram, and feedback](05-evaluation-platform-interview-feedback.md).

## Design requirements and interviewer signals

- Evaluate critical slices and cost/latency/safety, not one aggregate score.
- Make datasets, configurations, grader versions, and artifacts reproducible.
- Treat the platform as a release gate; product teams own thresholds and risk.

## Worked interview answer

The unit of comparison is an immutable evaluation run. A team registers a
dataset version containing inputs, expected properties, sensitivity labels, and
slice tags; it also registers the candidate model, prompt, tool schema,
retrieval/index version, settings, and graders. Workers execute the matrix and
store per-case artifacts and aggregates.

Deterministic assertions check JSON, tool calls, citations, and policy rules.
Model-assisted graders handle relevance or style but are calibrated against a
human-reviewed sample; high-impact ambiguities go to people. OpenAI Evals
shows the relevant primitives: test-data schema, graders, run outcomes, and
token usage ([source](https://developers.openai.com/api/docs/guides/evals)).

A candidate must meet thresholds for overall quality, critical slices,
refusal/abstention behavior, p95 latency, and successful-task cost. The system
emits a signed decision artifact for a canary, which still watches production
because offline data is incomplete. Separate held-out cases from prompt authors
to limit overfitting. Google’s Rules of ML supports keeping production ML
simple and monitored ([source](https://developers.google.com/machine-learning/guides/rules-of-ml/));
start with a small trusted gate rather than a score marketplace.

## Realistic follow-ups

- How do you evaluate an open-ended research response?
- How do you calibrate a model grader?
- Which regression blocks release despite an improved average?
- How do you prevent benchmark gaming?

## Sources and why they apply

- [OpenAI Evals](https://developers.openai.com/api/docs/guides/evals): datasets, graders, and run output.
- [Google Rules of ML](https://developers.google.com/machine-learning/guides/rules-of-ml/): simple, monitored production ML.
