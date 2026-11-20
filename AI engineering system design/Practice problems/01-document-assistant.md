# 01. Production Document Assistant

## Practice prompt

Build an assistant that answers employees' questions from their company
documents and cites the supporting sources.

## Design requirements and interviewer signals

- Enforce tenant and document permissions before any context reaches a model.
- Make freshness, answer quality, abstention behavior, latency, and cost
  measurable.
- Evaluate retrieval separately from synthesis; do not assume a larger model
  fixes missing or unauthorized evidence.

## Worked interview answer

I would first clarify the document types, update/deletion window, tenant model,
acceptable answer latency, and the cost of an unsupported answer. I would set a
grounded-answer acceptance metric and allocate its latency budget across
authorization, retrieval, and generation.

**Flow.** Ingestion extracts content into source-addressable chunks and stores
document ID, version, tenant, ACL, and deletion timestamp with each chunk. The
raw document and metadata are durable before derived indexes, so an index can
be rebuilt. The request gateway authenticates the employee; retrieval applies
tenant and entitlement filters before returning candidates. The generator sees
only authorized evidence and returns source IDs alongside material claims. The
UI links to the exact document version.

I would start with hybrid retrieval and tune result count by offline evidence.
OpenAI documents semantic and keyword search in File Search, and notes that
reducing retrieved results can reduce token use and latency at possible quality
cost ([source](https://developers.openai.com/api/docs/guides/tools-file-search)).
If evidence is weak or conflicting, the product returns a bounded abstention
with the closest sources rather than an unsupported answer.

**Evaluation and operations.** Version the corpus, chunking, embedding model,
index, prompt, and generator. Test answerable, unanswerable, stale-document,
and ACL-boundary cases; measure retrieval recall/citation support before answer
quality. A change canaries after an offline gate with explicit graders, the
pattern described by [OpenAI Evals](https://developers.openai.com/api/docs/guides/evals).
Trace retrieval IDs, scores, versions, and latency, while protecting queries
and retrieved content because GenAI semantic conventions classify those fields
as potentially sensitive ([source](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/)).

**Failure and trade-offs.** Indexing is asynchronous, so new documents are
shown as pending or use a controlled direct-document fallback. Deletion
tombstones remove chunks and invalidate caches. If generation fails, return
authorized search results without synthesized prose. Higher `top_k` can improve
recall but increases context cost and distraction; tune it by corpus slice.

## Realistic follow-ups

- How do you meet a defined deletion SLA across indexes and caches?
- How would scanned PDFs or tables change ingestion and evaluation?
- What trace proves that a bad answer was a retrieval failure?
- When should this system refuse rather than answer?

## Sources and why they apply

- [OpenAI File Search](https://developers.openai.com/api/docs/guides/tools-file-search): retrieval configuration and result-count trade-offs.
- [OpenAI Evals](https://developers.openai.com/api/docs/guides/evals): versioned test data and graders.
- [OpenTelemetry GenAI semantic conventions](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/): retrieval traces and sensitive telemetry.
