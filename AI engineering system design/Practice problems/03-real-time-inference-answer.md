# Shopping Search Ranking: Interview Notes and Sample Answer

These notes capture the design discussed so far and identify decisions that
remain open. The [requirements](03-real-time-inference-requirements.md) record
the agreed scope. The sample answer is a possible design, not a ground truth.

## Design discussed

- The ranker receives a query and up to 200 product IDs with retrieval scores.
  It returns the top 20 products. Upstream retrieval handles candidate discovery,
  index freshness, and product permissions.
- A load balancer routes requests to ranking servers. The proposed baseline
  sorts candidates by retrieval score; this gives the personalized ranker a
  comparison for offline evaluation and an A/B test.
- The proposed ranker adjusts product scores using a user's purchase history
  and broad preferences where available. The exact scoring formula and handling
  of missing features remain to be designed. Embeddings were mentioned as a
  possible input, but their source and role were not established.
- An inventory service can look up multiple product IDs in one request. The
  proposed output contains product links, descriptions, and stock status, with
  in-stock products first and out-of-stock products at the bottom. The proposed
  behavior for missing inventory was to put the product last and label it out of
  stock; this can mislabel a product that is actually available. The source of
  product details and the behavior for stale inventory remain open.
- A possible later cache maps queries to historical product lists, either as a
  fallback or as additional candidates to deduplicate and rerank. Its deadline
  policy, personalization, freshness, permissions, and candidate limit need
  resolution before use.

## Evaluation discussed

- Offline: use historical queries, displayed products, positions, clicks, and
  purchases as relevance signals; compare the ranker with the baseline using
  NDCG at 20 on held-out sessions. Clicks are a proxy, not ground truth: exposure
  and position influence them. A small randomized exposure sample or human
  relevance judgments could help assess that bias.
- Live: consider conversion per search session, conversion per click, and the
  overlap between click and purchase sets. The primary metric, exact units,
  denominators, and purchase-attribution window are still to be decided.
- Compare the new ranker with the baseline in an A/B test. Define latency and
  availability guardrails before interpreting a quality improvement.

## Sample stronger answer

Start with the retrieval-score baseline: fetch inventory in a batch, order the
eligible candidates by retrieval score and the agreed stock policy, and return
up to 20. For personalization, fetch user features and inventory concurrently
under explicit deadlines, then score candidates using query, retrieval score,
and available user features. Use a default or baseline path when user features
are missing. Agree with the interviewer whether unknown stock may be returned
and how it is labeled; do not silently present unknown as known availability.

Allocate and measure the full 100 ms p99 budget across queueing, dependency
calls, scoring, and response construction. Load-test at the expected burst;
bound queueing and choose timeouts and fallback behavior before launch. Verify
that the inventory policy still holds on the fallback path. Cache only with
keys and checks appropriate to personalization, permissions, and freshness.

Evaluate ranking quality offline against the baseline, including relevant user
and query slices and a check for exposure bias. Run an A/B test with a clearly
defined primary business metric and latency, error, and stock-quality
guardrails. Monitor feature freshness, missing features, dependency latency,
queueing, and ranking outcomes; version feature definitions and the model, then
roll out gradually with a rollback path.

## Reusable parallelization checklist

1. Draw dependencies: identify what can start together and what must wait for
   another result.
2. Set a shared deadline and reserve time to combine and return results.
3. Bound each branch with timeouts, concurrency limits, and bounded queues and
   retries.
4. Design the join: decide which results are required, when to stop waiting,
   and what to do with missing, failed, or stale data.
5. Define valid fallbacks for each dependency; do not bypass required checks.
6. Account for the extra load from fan-out and cancel work that is no longer
   useful when possible.
7. Load-test the complete path under realistic bursts; measure tail latency,
   errors, timeouts, and fallback frequency.

For this ranker, fetch user features and inventory concurrently. Start scoring
when features arrive or time out, while inventory is still in flight. Missing
user features can use the retrieval-score baseline; the inventory fallback and
the treatment of unknown stock still need an agreed policy. All work, including
the join and response, must fit within the shared 100 ms p99 target.

## Remaining interview questions

- What is the latency budget and fallback for each dependency?
- What should happen if inventory is missing or stale for many candidates?
- How is a personalization score calculated and tested for new users?
- Which online metric is primary, and how are purchases attributed to search?
- How will you detect training-serving feature skew and position bias?
- When is a cached result safe, and how are permissions and stock rechecked?
- How do you scale, roll out, and roll back at burst traffic?
