# 08. Cost-Aware AI Search

## Practice prompt

Build semantic search with answer generation for a product whose usage may spike
tenfold, but the monthly inference budget is fixed.

## Design requirements and interviewer signals

- Define a successful-task cost model before selecting caches or model routes.
- Protect latency-critical traffic during spikes and make degradation visible.
- Show how retrieval, context length, model routing, and queues affect cost and
  answer quality.

## Worked interview answer

I would start with a per-request ledger: retrieval cost, input/output tokens,
model time, tool calls, cache hit status, and whether the user completed the
task. This makes cost per successful task, not cost per request, the operating
metric. The flow is gateway → authorization → retrieval → route decision →
generation → cited answer, with a deadline and budget attached to the request.

**Cost controls.** Cache immutable retrieval results by corpus/index version
and permission scope. Reuse a response only when its query normalization,
tenant, authorization, freshness, and personalization constraints match; do
not treat a prompt-cache hit as permission to share a personalized answer.
OpenAI documents prompt caching as a way to reduce input-token cost and latency
for repeated prompt prefixes ([source](https://developers.openai.com/api/docs/guides/prompt-caching)).
Route simple/high-confidence requests to a cheaper path, cap retrieved context
and tool iterations, and reserve the expensive path for measured incremental
value. File Search documents result-count trade-offs among quality, latency, and
token use ([source](https://developers.openai.com/api/docs/guides/tools-file-search)).

**Burst behavior.** Admission control distinguishes interactive and background
traffic, with quota and queue budgets by tenant/product tier. Compatible
background work can batch; Triton's dynamic batching documentation makes clear
that queue delay trades latency for larger batches
([source](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html)).
When constrained, first reduce optional context or offer cited search results,
then shed low-priority traffic rather than silently degrade critical traffic.

**Evaluation.** Compare routes on answer support, completion, p95, cache-hit
rate, cost, and fairness across tenants. The trade-off is savings versus
quality; every routing rule needs a held-out quality check and a rollback path.

## Realistic follow-ups

- Which cache keys are safe for a tenant-specific answer?
- How do you prove the cheap route is good enough?
- What happens when the model provider throttles requests?
- How do you allocate a two-second end-to-end budget?

## Sources and why they apply

- [OpenAI Prompt Caching](https://developers.openai.com/api/docs/guides/prompt-caching): input-token and latency optimization.
- [OpenAI File Search](https://developers.openai.com/api/docs/guides/tools-file-search): retrieval-result trade-offs.
- [NVIDIA Triton Batcher](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html): batching versus queue delay.
