# AI Engineering System Design: Primary-Source Research Notes

Use these sources to ground concrete implementation claims in an interview
answer. They describe capabilities and tradeoffs, not a required architecture.

## Retrieval and tool use

- A retrieval system needs explicit relevance and quality evaluation: OpenAI's
  file-search guide describes semantic **and** keyword search over uploaded
  files, and notes that limiting retrieved results can reduce token use and
  latency at the possible cost of answer quality. This supports discussing a
  tunable `top_k`, offline relevance tests, and online latency/cost metrics.
  [OpenAI File Search](https://developers.openai.com/api/docs/guides/tools-file-search)
- Treat a model-selected tool call as an untrusted request for an application
  action. Function tools are specified with JSON Schema; strict mode enforces
  schema adherence, but the application still owns authorization, validation,
  idempotency, and execution. [OpenAI Function Calling](https://developers.openai.com/api/docs/guides/function-calling)

## Evaluation and feedback

- Define a versioned evaluation set and an explicit grader before comparing
  prompts, models, retrieval settings, or agent policies. OpenAI's evals API
  requires test-data schema (`data_source_config`) and testing criteria
  (graders), and reports pass/fail counts plus per-model token usage.
  [OpenAI Evals](https://developers.openai.com/api/docs/guides/evals)
- In a design answer, separate product feedback (for example, user correction
  or task completion) from a training label. Store provenance and review or
  filter feedback before it affects a model, prompt, or retrieval corpus.
  This is an engineering control rather than a claim about automatic training.

## Serving, reliability, and observability

- For compatible stateless workloads, dynamic batching combines requests to
  increase throughput. Increasing the maximum queue delay can improve batch
  formation but consumes latency budget; benchmark candidate configurations
  against the SLO rather than assuming a universal batch size.
  [NVIDIA Triton batchers](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html)
- Autoscaling must have an upper bound and use a metric that changes in the
  right direction as replica count changes. Kubernetes HPA calculates a desired
  replica count from the ratio of current and target metrics and uses the
  maximum across configured metrics. [Kubernetes HPA v2 API](https://kubernetes.io/docs/reference/kubernetes-api/autoscaling/horizontal-pod-autoscaler-v2/)
- Trace the request across retrieval, model, and tool boundaries, but protect
  content-bearing telemetry. OpenTelemetry's GenAI conventions mark input and
  output messages, retrieval queries, and tool arguments/results as potentially
  sensitive; they also define retrieval document identifiers and scores.
  [OpenTelemetry GenAI attributes](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/)

## Interview implications

For every proposal, name: the quality metric, safety boundary, latency and
cost budget, failure mode and fallback, and the telemetry required to detect a
regression. Claims about a specific provider belong only when that provider is
part of the prompt.
