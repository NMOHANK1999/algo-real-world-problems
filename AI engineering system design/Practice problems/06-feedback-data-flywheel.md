# 06. ML Feedback and Data Flywheel

## Practice prompt

A recommendation product collects impressions, clicks, hides, and occasional
explicit ratings. Design the feedback pipeline and retraining loop.

## Design requirements and interviewer signals

- Record exposure as well as action so missing feedback is interpretable.
- Preserve data lineage, delayed-label behavior, privacy/deletion, and model
  context for every event.
- Distinguish product feedback from a trusted training label.

## Worked interview answer

I would define a versioned event contract before choosing storage: event ID,
user/pseudonymous subject, candidate ID, event time, exposure position,
request ID, model/ranker version, feature-schema version, and consent/retention
class. Clients and serving systems publish idempotently to a durable event log;
a validation job quarantines malformed or late events while preserving an audit
reason. The exposure log is critical: clicks alone cannot distinguish a bad
item from an item never shown.

**Data and training flow.** A privacy-aware identity service applies deletion
and retention policy to raw events and derived training sets. A batch pipeline
joins exposure, outcomes, and delayed explicit ratings using event time, then
builds immutable dataset snapshots. Label rules are explicit: an explicit
rating can have more weight than a click, and unreviewed complaints do not
automatically become a negative label. Each trained model records the dataset
snapshot, label logic, feature definitions, code, and evaluation results.

Google's Rules of ML advocates treating production ML data and monitoring as
production concerns ([source](https://developers.google.com/machine-learning/guides/rules-of-ml/)).
I would monitor schema violations, join success, delay distributions, exposure
mix, feature drift, and outcome slices. A candidate runs offline against a
time-split holdout, then a controlled online experiment. The serving fleet uses
the same registered feature contract and retains the old model for rollback.

**Trade-offs.** Faster retraining reacts to change but amplifies noisy or
biased feedback. I would start with periodic retraining, a review gate for
label/pipeline changes, and exploration traffic to reduce feedback-loop bias.

## Realistic follow-ups

- How do you reduce learning only from previously exposed items?
- What changes when ratings arrive weeks later?
- How do you delete a user from training snapshots?
- Which drift triggers rollback rather than retraining?

## Sources and why they apply

- [Google Rules of ML](https://developers.google.com/machine-learning/guides/rules-of-ml/): production data discipline and monitoring.
- [Kubernetes Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/): progressive serving rollout and rollback.
