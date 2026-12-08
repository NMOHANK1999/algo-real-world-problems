# Feedback Data Flywheel: Mock Interview Answer and Score Sheet

This is a study record of the mock interview. “Proposed independently” means
the candidate raised the point before interviewer prompting. “Developed in
discussion” means the interviewer introduced or materially guided the point.
The recommended design is a synthesis for the next interview, not a claim that
the candidate stated every part of it.

## Candidate system-design diagram

![Candidate's feedback-data-flywheel diagram](06-feedback-data-flywheel-assets/feedback-data-flywheel-interview-diagram.png)

The screenshot preserves the candidate's diagram. Only browser and draw.io
application chrome were removed for publication. It is evidence of the
candidate's thinking, not the recommended architecture below.

## Scope used in the interview

The product is a news/article recommendation feed that records feedback and
uses it to improve future recommendations. The interviewer supplied these
working assumptions:

- One million daily users and about 100 impressions per user per day: roughly
  100 million impression events per day before counting clicks, scrolls, hides,
  and ratings.
- Peak ingestion is five times the average. That is roughly 5.8 thousand
  impressions per second before action events; actual provisioned throughput
  needs event-size and retry assumptions.
- Events should be available for analysis within five minutes at p95.
- The initial training cadence is daily batch retraining.

The user estimated the conversation took about 30 minutes; this was not
independently measured. These are interview assumptions, not product
requirements that have been validated with stakeholders.

## What the candidate proposed independently

- Clarifying questions about inputs, latency, scale, outputs, cost, and the
  feedback signals. That was a good way to avoid designing a generic ML
  system before knowing the operating targets.
- Separate user, article, and feedback data stores, plus user and article
  profile aggregates.
- Durable storage and a rule-based feedback score: thumbs up/down, dwell time,
  a non-click/rejection signal, and abandonment were assigned positive or
  negative contributions.
- A learned *post-interaction* feedback-scoring model using article and user
  context plus behavior signals, with historical thumbs as training labels.
  The candidate explicitly corrected an initial misunderstanding: this was not
  a model that predicts a thumb before the user has interacted.
- Frequent-rater bias: users who rate often should not automatically dominate
  training. The candidate proposed weighting samples using user profiles.
- Pseudo-labeling very obvious unrated interactions from the rule-based system.
- A held-out set of explicit thumbs for offline evaluation, with precision,
  recall, accuracy, and F1 named as metrics.
- Live metrics: click-through rate, average reading time, and the proportion
  of recommended articles read above their mean reading time.

## Ideas developed in the discussion

- The interviewer introduced the recommendation scenario, scale and freshness
  targets, and prompted the distinction between a queue and a load balancer.
  A load balancer routes synchronous requests; it does not provide durable,
  replayable, burst-absorbing ingestion.
- The interviewer called out that implicit behavior is weak evidence. A click,
  long dwell, or no click may reflect placement, headline, article length,
  background-tab behavior, or no exposure—not just preference.
- The interviewer emphasized that explicit ratings are sparse and selected:
  people who choose to rate are not a random sample. A thumb is an observed
  preference label, not unqualified ground truth for every user and context.
- Pseudo-labels should be isolated and weighted less than explicit ratings;
  the candidate's rule score should not be allowed to manufacture a large
  self-confirming training set.
- Offline comparisons should include a baseline and use held-out data. The
  interviewer reinforced separating training data from evaluation data.

## Recommended end-to-end design for next time

Open with the lifecycle: **serve and log an exposure, join later outcomes,
build a mature point-in-time dataset, train and validate against a baseline,
then roll out with a rollback path.** Daily batch training does not remove the
need for near-real-time ingestion; the five-minute p95 target applies to data
availability and operational visibility.

```text
feed request -> candidate generation / ranker -> rendered, viewable impression
                                                    |
                              versioned exposure event (durable log)
                                                    |
actions: click, dwell, hide, thumb, abandon -------+--> validate/dedupe
                                                           |
                      privacy/deletion policy -> raw event lake + metadata snapshots
                                                           |
                       point-in-time join, label-maturity window, dataset snapshot
                                                           |
                       daily train --> offline gate vs baseline --> model registry
                                                           |                       |
                                      monitors, lineage, feature checks       shadow/canary
                                                                                     |
                                                                           ranker + rollback
```

### 1. Make the exposure event the join anchor

The most important event is not the click; it is the **impression**. Generate
an `impression_id` when the feed shows an article, and record at least:

- pseudonymous user or device subject, session ID, request ID, article ID, and
  event time;
- whether the item was merely returned or actually viewable, its position and
  surface, and the candidate set/ranker and model versions;
- feature-schema version and either a permitted feature snapshot or a pointer
  to reproducible point-in-time features; and
- event ID, consent/retention class, and client/server timestamps.

Every action should carry `impression_id` plus an action event ID. This makes
clicks, dwell, hides, and ratings attributable to a specific exposure rather
than ambiguously joining only on `(user, article, time)`. It also lets the
system distinguish “not clicked after being shown” from “never shown.” If
impressions can be re-ranked or duplicated in a session, the request and
position are especially important.

Use a lightweight ingestion endpoint behind a load balancer, but write the
events to a durable, partitioned log. Client and server retries need stable
event IDs and idempotent deduplication. Consumers validate the event contract,
quarantine malformed data with a reason, and write immutable raw data before
derived aggregates. Partitioning by an appropriate high-cardinality key and
autoscaling consumers absorb the roughly five-times-average burst. The daily
trainer can read a lakehouse snapshot; it is not the ingestion system.

### 2. Separate signal collection from label policy

Collect raw facts first: viewability, click, active reading time, scroll,
hide, explicit thumb, report, and session boundaries. Define signal semantics
before assigning a number. For example, reading time should be capped and
normalized by article length and active foreground time; a long idle tab is
not strong satisfaction evidence. A no-click label is only interpretable after
a viewable impression and an agreed attribution window.

Keep three categories distinct:

1. **Explicit thumbs:** high-value observed preference labels, but sparse and
   selection-biased. Preserve their provenance and use them as the cleanest
   evaluation cohort rather than declaring them universal truth.
2. **Implicit behavior:** useful, noisy outcomes. Use it for product analysis
   and, if validated, as a separate target or a carefully weighted input.
3. **Rule-based scores and pseudo-labels:** versioned heuristic outputs. They
   can bootstrap exploration, triage, or a low-weight auxiliary target, but
   must never be mixed invisibly with explicit labels.

The rule system should be measured against explicit ratings before producing
pseudo-labels. Store its version and confidence. Limit pseudo-label volume,
give it a lower loss weight, and report metrics with and without it. Never add
pseudo-labels to the explicit-thumb holdout; otherwise the rule can appear to
validate itself.

The candidate's learned model was described as post-interaction feedback
scoring. That is reasonable for analysis or feedback triage, but it cannot be
the pre-exposure ranker if it consumes click/dwell/abandonment features: those
do not exist at ranking time. A ranking model predicts expected satisfaction
using only features available before the exposure. Log the serving feature
values or use point-in-time snapshots so later aggregates cannot leak future
behavior into training.

### 3. Build a mature, reproducible daily training snapshot

For each daily run, freeze an immutable dataset manifest containing raw event
partitions, join logic, label rules and versions, attribution and label-delay
windows, user/article metadata versions, feature code/schema, exclusions,
sampling/weighting policy, and the time split. Join outcomes to impressions by
`impression_id`, not a best-effort timestamp match.

Explicit ratings can arrive hours or weeks after exposure. Define a maturity
window, for example: train only on impressions old enough for the agreed
rating window, and let later feedback enter a later snapshot. Do not silently
rewrite a previous model's dataset. Track missing-label rate and the full
delay distribution; an absence of a thumb is missing feedback, not a negative
label.

The interaction log is generated by an older ranking policy, so it is
exposure-biased. Add a small, controlled exploration allocation and log the
selection propensity when feasible. Importance weighting can help only where
policies have support and propensities are reliable; it is not a magic repair
for items never shown. Weighting frequent raters alone does not solve position,
popularity, or selection bias, though per-user caps or weights can prevent a
small group from dominating.

### 4. Evaluate the question the model actually answers

Keep explicit ratings from users, articles, and time periods out of training
according to the question being tested. A time-based holdout is usually the
minimum for a changing news feed; add user and article leakage checks where
the use case needs generalization. Compare the candidate with the currently
deployed baseline using the same snapshot and slices.

For a thresholded post-interaction feedback classifier, precision, recall,
F1, calibration, and a confusion matrix are more informative than accuracy
alone when labels are imbalanced. For ranking, report ranking metrics such as
NDCG or recall at a fixed K alongside outcomes on explicit-rating cohorts.
Neither proves causal product impact because the logs reflect past exposure
decisions. Offline evaluation is a release gate, not a launch verdict.

Run a randomized online experiment after the offline gate. Predefine the
primary success metric, guardrails, minimum sample size/duration, and rollback
conditions. CTR and average reading time are useful proxies but can reward
clickbait or passive tabs. Pair them with negative feedback, hides/reports,
return or retention measures where appropriate, and normalized active reading
time. “Share above mean reading time” is unstable when the mean moves and is
not a sufficient primary metric by itself.

### 5. Operate the loop as a production system

Register every trained model with its dataset manifest, label policy, code,
feature definition, offline result, baseline comparison, and approval. Run the
candidate in shadow mode or a small canary before increasing traffic. Retain
the current model and a deterministic fallback so an alert can immediately
roll back serving.

Monitor more than CTR:

- ingest lag, duplicate rate, schema violations, late-event rate, and
  impression-to-action join completeness;
- label coverage, delay, explicit-versus-pseudo-label mix, sample weights, and
  data/feature/prediction drift by important user and article slices;
- training freshness, failures, dataset/model/feature lineage, and
  training-serving feature skew;
- online quality proxies, hides/reports, latency, availability, exploration
  allocation, and model-version exposure.

Apply consent, minimization, access control, retention, and deletion policy
to raw events, aggregates, feature stores, training snapshots, and derived
datasets. A deletion request needs a documented propagation path and an
explicit policy for already-released model artifacts; “delete from one user
table” is not enough.

## Honest assessment

**Provisional overall rating: 5.5/10.** This is an estimate from a short mock
interview, not a hiring decision. The candidate showed promising product and
ML intuition, but the answer did not yet arrive as a complete data lifecycle
or a crisp recommendation-system architecture without guidance.

### Design strengths

- The clarifying questions covered most of the right axes: data, latency,
  throughput, outputs, cost, and signals.
- Separating user, article, and feedback data and maintaining profile
  aggregates were sensible starting instincts.
- The candidate did not conflate thumbs with the post-interaction score after
  the interviewer misunderstood it; correcting that distinction was important.
- Identifying frequent-rater bias independently was a strong signal. Many
  early designs treat all observed feedback as equally representative.
- The held-out explicit-thumb set and the named offline metrics established a
  legitimate validation instinct.
- The proposed live metrics connected the model to product behavior rather
  than stopping at a training score.

### Interviewing strengths

- Questions came before detailed design, which is a professional and efficient
  interview habit.
- The candidate adapted and clarified rather than defending an ambiguous
  model description.
- The candidate could move between simple rules and a learned model, showing
  pragmatic awareness that a baseline is useful.

### Gaps to close

These are mostly **not raised before prompting**, not claims that the
candidate could not answer them.

1. **Lead with exposure logging and join keys.** The diagram had user, article,
   and feedback stores but no stable impression ID, viewability definition,
   action-to-impression join, or versioned ranker context. Without that, “no
   click,” delayed thumbs, and attribution remain ambiguous.
2. **Distinguish a load balancer from durable ingestion.** The stated fivefold
   peak and five-minute p95 freshness require a durable event log, consumer
   lag monitoring, idempotency, and replay. Daily batch retraining is not an
   answer to peak ingestion.
3. **Treat missing and delayed labels explicitly.** The answer used thumbs as
   training data but did not specify label-maturity windows, late updates,
   missingness, or immutable snapshot boundaries.
4. **Do not let pseudo-labels leak or self-confirm.** A rule-based score can
   be helpful, but using it broadly as a label risks amplifying the existing
   heuristic and polluting the evaluation set. Its confidence, version, and
   smaller weight must be explicit.
5. **Separate post-event scoring from pre-event ranking.** Behavioral features
   are valid after an interaction, but using them to rank an item before an
   interaction is temporal leakage. State which model serves which decision.
6. **Make evaluation causal enough for a recommender.** Precision/recall/F1 on
   held-out thumbs are useful classifier measures, but logged ranking data is
   biased. An offline gate needs a baseline and slices; an online randomized
   experiment establishes product impact.
7. **Name operating controls.** No clear lineage/registry, canary, rollback,
   schema and feature checks, privacy/deletion path, or training-serving skew
   prevention was raised. These are central to an ML data flywheel.
8. **Make reading time defensible.** Raw dwell and “above mean reading time”
   can reward long, idle, or clickbait content. Normalize and pair it with
   satisfaction and negative-feedback guardrails.

## Highest-value practice plan

1. Practice a two-minute opening: “I will log viewable impressions and actions
   with a common ID, make the data queryable within five minutes, build a
   mature daily snapshot, validate against the baseline, and canary with
   rollback.” Draw those five stages before individual stores.
2. Drill the event contract out loud. Be able to name `impression_id`, request
   ID, user/session, article, position, event time, ranker/model and feature
   versions, consent, and action event IDs without looking at notes.
3. Work through one late-label example: an impression occurs Monday, a thumb
   arrives ten days later, and a daily snapshot has already trained. Explain
   the attribution window and why it enters a later dataset version.
4. Build a toy recommendation dataset and calculate: a time split, one
   explicit-label metric, NDCG@K, an exposure-bias example, and a simple
   randomized A/B comparison. The goal is to understand why offline wins do
   not automatically mean causal online wins.
5. Learn the standard candidate-generation, scoring, and re-ranking vocabulary
   and say where this feedback pipeline connects to each stage. Keep the first
   production model simple; improve the data and measurement loop before a
   more complex neural network.
6. End future answers with named rollout controls: baseline, offline threshold,
   canary size, product guardrails, alert owner, and rollback condition. The
   numbers can be assumptions, but say they need stakeholder agreement.

## Questions to ask in the next interview

- What does an impression mean here: returned by the API, rendered, or actually
  viewable? What is the attribution window for a no-click?
- Which action is the product optimizing—short-term engagement, long-term
  satisfaction, diversity/freshness, subscription retention, or a mix?
- Which events are client-side versus server-side, and what delivery,
  duplication, and privacy guarantees are realistic?
- How late can explicit ratings arrive, and should a label be considered
  missing, negative, or simply not mature at each point in time?
- Is the proposed learned model post-interaction feedback scoring, pre-event
  ranking, or both? Which features are available at each decision time?
- What exploration traffic and propensity logging are acceptable to reduce
  exposure bias?
- What is the deployed baseline, which user/article slices are critical, and
  which offline or online regression blocks rollout?
- What deletion, retention, and consent obligations apply to event logs,
  feature stores, training snapshots, and model artifacts?

## Sources and why they apply

- [Google's Rules of ML](https://developers.google.com/machine-learning/guides/rules-of-ml/): supports logging serving features, monitoring training-serving skew, versioning production ML inputs, and treating data freshness as an operational requirement.
- [Google's recommendation-system overview](https://developers.google.com/machine-learning/recommendation/overview/types): explains the candidate-generation, scoring, and re-ranking stages that the feedback loop must support.
- [Google's production ML monitoring guide](https://developers.google.com/machine-learning/crash-course/production-ml-systems/monitoring): supports data-schema checks, slice monitoring, versioned metrics, and gradual rollout when live labels are incomplete.
