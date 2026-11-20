# Primary Sources for AI System-Design Practice

These first-party documents ground the concrete design decisions in the
practice modules. They describe platform or standard behavior; they do not
prescribe one universal architecture.

| Area and supported decision | Primary source | Why it applies |
|---|---|---|
| Retrieve documents with semantic and keyword search; tune result count against answer quality, latency, and token use | [OpenAI File Search](https://developers.openai.com/api/docs/guides/tools-file-search) | Supports the document-assistant and AI-search discussions of retrieval configuration and `top_k` tradeoffs. |
| Define tool interfaces with JSON Schema; strict schemas constrain arguments but do not replace application authorization | [OpenAI Function Calling](https://developers.openai.com/api/docs/guides/function-calling) | Grounds agent-tool interface decisions. The application must still authenticate, authorize, validate, and execute the request. |
| Compare changes with versioned test data and graders; inspect per-run results and token use | [OpenAI Evals](https://developers.openai.com/api/docs/guides/evals) | Supports the evaluation-platform, copilot, and release-gate modules. |
| Reuse a repeated prompt prefix to reduce latency and input-token cost when a provider supports prompt caching | [OpenAI Prompt Caching](https://developers.openai.com/api/docs/guides/prompt-caching) | Supports cost-aware AI search without assuming that caching makes mutable or personalized answers safe to reuse. |
| Dynamically batch compatible inference requests; queue delay trades latency budget for larger batches | [NVIDIA Triton: Batcher](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html) | Grounds the real-time inference-serving discussion. |
| Scale replicas from observed metrics and configured targets | [Kubernetes Horizontal Pod Autoscaler v2](https://kubernetes.io/docs/reference/kubernetes-api/autoscaling/horizontal-pod-autoscaler-v2/) | Supports capacity and autoscaling choices for stateless serving paths. |
| Trace model, retrieval, and tool work while treating messages, queries, arguments, and results as potentially sensitive telemetry | [OpenTelemetry GenAI semantic conventions](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/) | Grounds observability and customer-data handling in the assistant, copilot, and agent modules. |
| Perform progressive updates, inspect rollout status, and roll back a deployment revision | [Kubernetes Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) | Supports staged release and rollback mechanics; product safety gates remain an application decision. |
| Manage generative-AI risks such as confabulation, data privacy, harmful content, and human-AI configuration | [NIST Generative AI Profile (AI 600-1)](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf) | Supports the safety-layer and incident-response framing. |
| Treat data pipelines, feature definitions, and model behavior as production software with explicit monitoring and simple first implementations | [Google: Rules of ML](https://developers.google.com/machine-learning/guides/rules-of-ml/) | Supports the feedback/data-flywheel module's emphasis on event quality, versioning, and monitoring. |

## Module map

| Module | Most relevant sources |
|---|---|
| 01 Document assistant | File Search; Evals; OpenTelemetry |
| 02 Operations agent | Function Calling; OpenTelemetry; NIST |
| 03 Real-time inference | Triton; HPA; Kubernetes Deployments |
| 04 Support copilot | Evals; OpenTelemetry; NIST |
| 05 Evaluation platform | Evals; Rules of ML |
| 06 Feedback/data flywheel | Rules of ML; Kubernetes Deployments |
| 07 Safety layer | NIST; Function Calling; OpenTelemetry |
| 08 Cost-aware AI search | Prompt Caching; File Search; Triton |
| 09 AI observability | OpenTelemetry; Evals |
| 10 Rollout and incident response | Kubernetes Deployments; Evals; NIST |
