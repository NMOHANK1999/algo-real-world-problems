# Experimental Design and Statistics for AI Agent Interviews

This is a math-first interview study guide for designing and interpreting
experiments, including offline agent ablations, evaluation research, and online
deployments. The public [Databricks Agent Flywheel role](https://www.databricks.com/company/careers/engineering---pipeline/sr-research-scientist---agent-flywheel-8940421002)
calls for experimental rigor and causal thinking across offline and online
experiments. This guide is preparation for that skill, not a claim about the
company's interview questions.

## Study order and expected depth

1. **Probability and estimation:** random variables, expectation, variance,
   conditioning, covariance, sampling distributions, standard errors.
2. **Causal and experimental design:** estimands, randomization, blocking,
   treatment assignment, confounding, and counterfactuals.
3. **Inference:** confidence intervals, tests, errors, power, and sample size.
4. **Design families:** paired ablations, factorial experiments, experiments
   with repeated observations, and randomized online trials.
5. **Agent evaluation:** stochastic runs, judge calibration, clustered tasks,
   benchmark selection, safety, cost, and latency.
6. **Advanced practice:** multiple testing, sequential monitoring, interference,
   observational studies, missing outcomes, and heterogeneous effects.

For each topic: derive the estimator, state assumptions, calculate an example,
and explain when the result is or is not a causal conclusion. Sections below
include exercises and solutions; calculate before reading the solutions.

## 1. The fundamental question: what effect are we estimating?

An **estimand** is the precise quantity we want. For a randomly selected task
from a specified population, let $`Y_i(1)`$ be the success outcome under an
agent with a runbook and $`Y_i(0)`$ without it. The average treatment effect is

$$
\tau = E[Y_i(1)-Y_i(0)].
$$

Specify the population, treatment and comparison, outcome, and time horizon.
For example: the change in first-attempt diagnosis success over production-like
incidents from a specified period, with the same model, tool budget, and
evidence availability. A fixed benchmark's average is not automatically the
average over future incidents. Generalization requires assumptions about how
tasks were sampled and how future tasks differ.

In an online trial only one potential outcome is normally observed per user.
Random assignment makes treatment and control comparable in expectation;
consistency, appropriate handling of interference, and nonzero assignment
probabilities matter for interpreting the estimate. A causal inference text
derives the potential-outcomes framework and randomized comparisons
([Hernán and Robins](https://miguelhernan.org/whatifbook)).

**Interview answer:** "My estimand is the change in successful tasks per user
over seven days among eligible users, under assignment to the new versus old
agent. I will randomize by user, analyze everyone assigned, and measure safety,
latency, and cost as guardrails."

## 2. Probability essentials

For outcome $`X`$, expectation $`E[X]`$ is the distribution's average;
$`Var(X)=E[(X-E[X])^2]`$. If independent samples have variance $`\sigma^2`$,
their mean has $`Var(\bar X)=\sigma^2/n`$, so its standard error scales as
$`1/\sqrt n`$. Doubling precision therefore usually requires about four times
as many independent observations, not twice as many.

For two random variables, $`Var(X-Y)=Var(X)+Var(Y)-2Cov(X,Y)`$. This is why
testing both agent versions on the same tasks can be more precise: hard tasks
often hurt both versions, making their outcomes positively correlated. Pairing
is not guaranteed to reduce variance if the covariance is negative.

For a Bernoulli success $`Y\in\{0,1\}`$, $`E[Y]=p`$ and
$`Var(Y)=p(1-p)`$. A sample success rate estimates $`p`$, but its uncertainty
depends on the independent sampling unit. Ten repeated runs on the same task
do not automatically constitute ten independent tasks.

**Exercise:** independent tasks have outcome variance 0.25. What is the
standard error of their mean at 100 and 400 tasks?

**Solution:** $`\sqrt{0.25/100}=0.05`$ and $`\sqrt{0.25/400}=0.025`$.

## 3. A paired offline ablation: worked calculation

Run A (baseline) and B (runbook added) on the same 200 independent sampled
incidents, using identical fixed evaluation criteria. The table below uses
first-run binary success; results are hypothetical.

| Outcome on incident | Count |
|---|---:|
| Both succeed | 100 |
| Only B succeeds | 40 |
| Only A succeeds | 20 |
| Both fail | 40 |

A succeeds on 120/200 = 60%; B succeeds on 140/200 = 70%. The paired estimated
lift is $`\hat\tau=(40-20)/200=0.10`$, or **10 percentage points**.

Define $`D_i=Y_{iB}-Y_{iA}`$, taking values $`-1,0,1`$. An approximate
standard error for the paired average is

$$
SE(\hat\tau)\approx\sqrt{\frac{(b+c)/n-\hat\tau^2}{n}}
=\sqrt{\frac{0.30-0.10^2}{200}}\approx0.0381.
$$

The approximate 95% normal interval is $`0.10\pm1.96(0.0381)`$, or
**2.5 to 17.5 percentage points**. This approximation assumes independent,
representative task pairs and enough data; a small-sample or clustered design
needs appropriate alternatives. A 95% confidence procedure has 95% coverage
over repeated samples under its assumptions; it is not a 95% probability that
this fixed interval contains a fixed true parameter.

For the null of equal paired success probabilities, McNemar's test uses the
discordant pairs. Here the uncorrected statistic is
$`(b-c)^2/(b+c)=400/60\approx6.67`$, compared to a chi-square distribution
with one degree of freedom under a large-sample approximation. With few
discordant pairs use an exact binomial version. This test and the difference
in paired proportions are described in [Penn State's paired categorical data
notes](https://online.stat.psu.edu/stat504/Lesson11). The test asks about the
null; it does not measure business importance or establish representativeness.

**Interpretation:** The measured lift is 10 points on this incident sample;
the interval quantifies sampling uncertainty under the stated assumptions. It
does not prove the same benefit in all future production incidents. Measure
tool calls, cost, latency, and unsafe actions as well as success.

## 4. Confidence intervals, tests, and decisions

- A **standard error** is the estimated variability of an estimator under a
  specified sampling or assignment process; it is not the standard deviation
  of individual outcomes.
- A **p-value** is the probability, under the null model and test assumptions,
  of results at least as incompatible with the null as those observed. It is
  not the probability that the null is true.
- **Type I error** is rejecting a true null; **power** is the probability of
  rejecting under a specified alternative. Low power can hide meaningful effects.
- **Practical significance** asks whether an effect is large enough to matter.
  Predefine a minimum meaningful effect, cost and safety constraints, and a
  decision rule. An interval crossing zero is inconclusive, not proof of no
  effect; a narrow interval within an equivalence margin supports a different
  conclusion than merely failing to reject zero.

For a simple independent two-arm trial with equal allocation, a rough normal
approximation for required users **per arm**, using baseline $`p_0`$, alternative
$`p_1`$, two-sided significance $`\alpha`$, and power $`1-\beta`$, is:

$$
n\approx\frac{\left[z_{1-\alpha/2}\sqrt{2\bar p(1-\bar p)}+
z_{1-\beta}\sqrt{p_0(1-p_0)+p_1(1-p_1)}\right]^2}{(p_1-p_0)^2},
\quad \bar p=(p_0+p_1)/2.
$$

This is an approximation for independent Bernoulli outcomes and fixed sample
size, not a paired, clustered, sequential, or repeated-measures formula.
Account for those designs, actual eligibility, missingness, and traffic when
planning. Check the calculation with an appropriate power tool or simulation.

**Exercise:** Why can a statistically significant 0.1-point improvement be
unacceptable? **Answer:** It might be too small to justify increased cost,
latency, or risk; statistical significance does not establish material value.

## 5. Design families beyond A/B tests

### Randomized blocks and paired experiments

Group similar tasks by repository, task family, difficulty, or customer; compare
conditions within blocks and randomize order when order can affect outcomes.
Blocking controls measurable nuisance variation and randomization addresses
remaining assignment bias ([NIST randomized block designs](https://www.itl.nist.gov/div898/handbook/pri/section3/pri332.htm)).
Do not leak shared mutable state between runs. Use clean snapshots; record tool
and model versions, timing, and seeds, noting that a seed may not guarantee
identical provider behavior.

### Factorial design and interaction

To study runbook retrieval $`R\in\{0,1\}`$ and a verifier $`V\in\{0,1\}`$,
evaluate all four combinations. Let $`\mu_{rv}`$ denote expected success.
The interaction is

$$
I=(\mu_{11}-\mu_{01})-(\mu_{10}-\mu_{00}).
$$

If $`\mu_{00}=0.40`$, $`\mu_{10}=0.50`$, $`\mu_{01}=0.45`$, and
$`\mu_{11}=0.70`$, the runbook effect is 0.10 without the verifier and 0.25
with it; the interaction is **0.15**. A one-factor-at-a-time ablation could miss
this dependency. Randomize execution order, replicate, and budget for the
additional combinations; avoid inferring an interaction without uncertainty.
See [NIST's design selection overview](https://www.itl.nist.gov/div898/handbook/pri/section3/pri33.htm).

### Repeated and clustered data

Many tasks from one customer or repository, or multiple stochastic runs per
task, are correlated. Define the target population and independent unit first.
Use task-level paired differences for a task-population estimand, or cluster
bootstrap/cluster-robust methods at the assignment or sampling level when
appropriate. Repeated runs estimate run-level stochasticity but do not create
new independent customers. With few clusters, standard approximations can be
unreliable. Report task variation and run variation separately; see research
on [variance in ML benchmarks](https://arxiv.org/abs/2103.03098).

### Observational and quasi-experimental comparisons

When randomization is not feasible, define the causal graph and identify
confounders before analysis. Pre/post comparisons can be biased by seasonality,
concurrent releases, and changing user mix. Matching, regression adjustment,
difference-in-differences, or instrumental variables each need specific
identification assumptions; none automatically makes an effect causal. Where
possible, use a randomized experiment to validate the observational result.

## 6. Online experiments and operational pitfalls

Randomize at the level that prevents contamination: user, organization, or
other unit. Define eligibility, assignment, exposure, analysis unit, duration,
primary metric, guardrails, and an intention-to-treat analysis in advance.
Check assignment imbalance, instrumentation, and missing data. Shared caches,
agents helping the same team, or resource contention can cause interference
between arms. Cluster randomization can mitigate some interference but often
reduces effective sample size.

Repeatedly checking a conventional fixed-horizon p-value and stopping when it
crosses 0.05 can inflate false positives. Either commit to the planned horizon
or use a prespecified valid sequential method with its own boundaries and
assumptions. Monitoring safety continuously is different from treating every
look as an unadjusted efficacy test. Separate launch decisions, guardrail
actions, and inferential claims.

When testing many prompts, slices, metrics, or models, false discoveries and
winner's curse become more likely. Predeclare primary comparisons, correct for
multiple testing when applicable, and confirm selected winners on fresh data.
NIST discusses how multiple comparisons affect confidence guarantees
([source](https://www.itl.nist.gov/div898/handbook/prc/section4/prc47.htm)).

## 7. Agent-specific measurement

- **Task success:** define an executable verifier or expert rubric, including
  partial credit only when specified in advance. Passing visible tests alone
  may not establish that a patch is correct.
- **LLM judge calibration:** compare against independent expert labels using a
  held-out, representative, stratified sample; report a confusion matrix,
  precision/recall by class, disagreement and uncertainty. Do not treat the
  judge as ground truth, and check drift and model preference bias.
- **Safety and cost:** measure out-of-scope actions, approval bypass, latency,
  token/tool spend, and human effort alongside success. Rare catastrophic
  events require targeted testing and enough exposure to bound their rate.
- **Data lineage:** record task source, environment, model and prompt versions,
  tool outputs, labels, and sampling weights. Preserve an untouched holdout;
  monitor contamination and production distribution shift.
- **Stochasticity:** distinguish variation across tasks, runs, graders, and
  environments. Predefine how repeated runs aggregate into task success.

## 8. Interview practice: solve before reading the answer

### Question 1: Is a verifier actually helping?

You add a verifier and success rises from 60% to 70%. Design an offline
experiment. What must you measure and how would you interpret uncertainty?

**Answer outline:** Define the task population and success. Compare both
versions on identical clean task snapshots; randomize execution order, version
everything, retain paired outcomes, and predeclare a primary success metric and
cost/latency/safety guardrails. Use paired task-level inference, including
McNemar for binary paired outcomes where appropriate, and report an interval
for lift. Check heterogeneity and repeat stochastic runs without treating them
as independent tasks. Verify the judge against humans and test a fresh holdout.

### Question 2: Isolate the effect of two changes

Retrieval and a verifier ship together. How do you identify each effect?

**Answer outline:** Run a randomized 2-by-2 factorial: neither, each alone,
and both. Estimate main effects and interaction, paired/blocked by task where
possible. The interaction shows whether their combined effect differs from the
sum of individual effects. Budget for all cells and report uncertainty.

### Question 3: Online benefit disappears

Offline success improves by 10 points, but online task completion is flat.
What do you investigate before reverting?

**Answer outline:** Verify assignment, logging, exposure, and metric definitions;
compare task distributions, user mix, duration, and environment with offline
data; inspect latency/cost, user behavior, interference, and slices. Estimate
uncertainty rather than calling a noisy flat result proof of no effect. If a
safety guardrail fails, follow the predeclared stop rule while investigating.

### Question 4: No detected safety violations

You observe zero violations in 100 independent, representative trials. Is the
violation rate zero?

**Answer outline:** No. Under independent Bernoulli trials a one-sided exact
95% upper bound solves $`(1-p)^{100}=0.05`$, giving about **2.95%**. This
does not cover unseen threat classes or nonrepresentative trials. Targeted
adversarial evaluation and stronger preventive controls remain necessary.

### Question 5: A judge favors the new agent

**Answer outline:** Blind and randomize presentation; collect expert labels,
measure agreement and class-specific errors, calibrate on a separate sample,
and assess held-out judge performance by task slice. Compare the candidate using
verified outcomes and human review; judge agreement is not ground truth.

## 9. A repeatable experiment brief

Before running an experiment, write down:

1. Decision, population, causal estimand, and minimum meaningful effect.
2. Conditions, randomization/blocks, sampling unit, and contamination risks.
3. Primary metric, exact verifier, safety and cost guardrails, and missing data.
4. Sample-size or simulation assumptions, planned duration, and stopping rule.
5. Analysis method, confidence interval, multiple-comparison plan, and slices.
6. Reproducibility: environment, dataset, model, prompt, tool, and judge versions.
7. Decision thresholds, owners, rollback, and a confirmatory holdout.

Afterward report the estimate, interval, sample and cluster counts, exclusions,
deviations, negative results, limitations, and the decision. Say what the
experiment supports—and what it cannot establish.

## Primary learning references

### Watch and work through

1. **Probability foundations:** [Harvard Stat 110](https://stat110.hsites.harvard.edu/) provides lecture videos, readings, and problem-solving resources. Start with conditioning, random variables, expectation, variance, and the central limit theorem. For a shorter entry point, watch [MIT's lecture on independence and conditioning](https://www.youtube.com/watch?v=DxpSDeG7lL4).
2. **Inference:** [MIT OpenCourseWare: confidence intervals, hypothesis testing, and power](https://www.youtube.com/watch?v=uHUOwZmfUzY) covers the inference concepts in Section 4. After watching, derive the paired standard error in Section 3.
3. **Experimental design:** Read [NIST on randomized blocks](https://www.itl.nist.gov/div898/handbook/pri/section3/pri332.htm) and [design selection](https://www.itl.nist.gov/div898/handbook/pri/section3/pri33.htm), then work through the factorial interaction in Section 5.
4. **Causal inference:** Read selected chapters of [*Causal Inference: What If*](https://miguelhernan.org/whatifbook) on potential outcomes, randomization, and confounding. The [Harvard CAUSALab panel](https://www.youtube.com/watch?v=_okks1Ph4IQ) is an optional advanced discussion of evidence without randomized experiments.
5. **Paired outcomes and agent benchmarks:** Work through [Penn State's McNemar treatment](https://online.stat.psu.edu/stat504/Lesson11), then read [*Accounting for Variance in Machine Learning Benchmarks*](https://arxiv.org/abs/2103.03098). Reproduce the calculation in Section 3 and consider which sources of variation your benchmark captures.

These are full courses and technical references; choose the sections needed
for each topic rather than assuming every video must be completed before practice.

- [Hernán and Robins, *Causal Inference: What If*](https://miguelhernan.org/whatifbook): potential outcomes, target trials, confounding, and causal assumptions.
- [NIST Engineering Statistics Handbook: design selection](https://www.itl.nist.gov/div898/handbook/pri/section3/pri33.htm): experimental design choices.
- [NIST: randomized block designs](https://www.itl.nist.gov/div898/handbook/pri/section3/pri332.htm): blocking and randomization.
- [Penn State STAT 504: paired categorical data](https://online.stat.psu.edu/stat504/Lesson11): paired proportions, McNemar inference, and intervals.
- [NIST: multiple comparisons](https://www.itl.nist.gov/div898/handbook/prc/section4/prc47.htm): simultaneous inference and preselected comparisons.
- [Bouthillier et al., *Accounting for Variance in Machine Learning Benchmarks*](https://arxiv.org/abs/2103.03098): sources of benchmark variation and experimental replication.
