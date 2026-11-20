# 02. Operations Agent with Cloud Tools

## Practice prompt

Build an operations assistant that investigates alerts and can restart a
service, change capacity, or open an incident ticket.

## Design requirements and interviewer signals

- Treat model output and alert content as untrusted requests, not authority.
- Separate diagnosis from execution; require approvals for high-impact actions.
- Show idempotency, a bounded loop, auditability, and a kill switch.

## Worked interview answer

I would classify actions: reading metrics is low risk, opening a ticket is
moderate, and restarting or scaling production is high impact. The contract
states which classes are automated, which require an on-call approval, and each
tool's service/environment scope.

**Control flow.** An alert creates a durable run with incident ID and immutable
input snapshot. The agent may use read-only tools through a broker. It returns
a plan and structured proposed actions; an independent policy service checks
the human actor, incident assignment, service ownership, change window, and
blast radius. Only that service issues a short-lived single-use execution
token. The executor revalidates the request, adds an idempotency key, executes,
and stores the result before the agent narrates success.

Tool schemas reject malformed arguments. OpenAI Function Calling documents
JSON-schema tool interfaces and strict schema adherence, but schema adherence
does not replace application authorization or validation
([source](https://developers.openai.com/api/docs/guides/function-calling)).
Text from logs/runbooks can inform a plan but cannot expand tool scope or alter
policy.

**Operations and trade-offs.** Runs have step and tool-call budgets, per-tool
timeouts, circuit breakers, and retry classes. After an uncertain timeout the
agent queries execution status by idempotency key, never repeats a restart
blindly. Audit every proposal and execution with actor, policy result, tool
version, and before/after state. Restrict access to traces because tool
arguments/results are potentially sensitive telemetry under
[OpenTelemetry's GenAI conventions](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/).
Launch in read-only shadow mode, then ticketing, then narrowly reversible
actions. Approval costs time but bounds blast radius.

## Realistic follow-ups

- How do you prevent an action loop after partial tool failure?
- What changes for multiple cloud accounts?
- Who can activate the kill switch, and what does it disable?
- How do you reconstruct a harmful action weeks later?

## Sources and why they apply

- [OpenAI Function Calling](https://developers.openai.com/api/docs/guides/function-calling): structured tool arguments.
- [OpenTelemetry GenAI semantic conventions](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/): tool telemetry and privacy.
- [NIST Generative AI Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf): risk and human-oversight framing.
