# 03. Real-Time Ranking or Prediction Serving

## Practice prompt

Design inference for a model that ranks candidates in an interactive product
with a tight tail-latency target.

## Design requirements and interviewer signals

- Start with ranking objective, candidate count, traffic shape, and p99 target.
- Preserve feature/model compatibility and make overload behavior explicit.
- Discuss batching, scaling, rollout, fallback, and business-quality metrics.

## Worked interview answer

The first serving path has a gateway, candidate source, online feature service,
ranker fleet, and response assembler. Each request carries a feature-schema
version; the model artifact includes the same preprocessing/version contract.
Candidate and feature fetch happen in parallel under a deadline. The ranker
validates features, scores, and returns IDs with the model version. Missing or
late features take a tested default path; a deadline miss returns a cached or
heuristic rank and records that fallback.

For compatible requests, dynamic batching can raise throughput, but queue delay
spends tail-latency budget. NVIDIA Triton documents both dynamic batching and
queue-delay configuration ([source](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html));
I would load-test batch sizes under bursts. Scale from queue/saturation with a
ceiling rather than CPU alone. Kubernetes HPA computes desired replicas from
observed and target metrics ([source](https://kubernetes.io/docs/reference/kubernetes-api/autoscaling/horizontal-pod-autoscaler-v2/)).

**Quality and release.** Offline metrics cover ranking quality, calibration,
and critical slices. Online metrics include task outcome, missing features,
p50/p95/p99, queue time, accelerator utilization, and cost per request. Shadow
a candidate, then canary it by slice with rollback to the previous model.
Kubernetes Deployments supports progressive updates and rollback operations
([source](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/)).
The central trade-off is model quality versus accelerator cost/headroom, plus
throughput versus tail latency from batching.

## Realistic follow-ups

- How do you detect training-serving feature skew?
- Which signals scale GPU workers during bursts?
- How do you release a model with a new feature schema?
- When is a cached ranking unsafe?

## Sources and why they apply

- [NVIDIA Triton Batcher](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html): batching and queue-delay behavior.
- [Kubernetes HPA v2](https://kubernetes.io/docs/reference/kubernetes-api/autoscaling/horizontal-pod-autoscaler-v2/): metric-driven scaling.
- [Kubernetes Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/): safe rollout and rollback.
