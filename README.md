# Databricks GenAI IT Assistant

I built and deployed an IT support agent on Azure Databricks. It combines a ticket lookup in Delta Lake with a search across IT guides, then answers with a source the reader can check. This proof of concept uses fictional tickets and guides.

**[Six-page walkthrough (PDF, 2 MB)](docs/it-assistant-walkthrough.pdf)** · [Architecture](#architecture) · [Execution evidence](#execution-evidence) · [Latency breakdown](#performance-investigation) · [Setup](docs/setup.md)

## One request, end to end

> What is ticket 1001 about, and how can I troubleshoot the issue?

1. A Unity Catalog function found the resolved VPN ticket. The agent used the issue description to search the guides with Mosaic AI Vector Search.
2. An independent notebook called the Model Serving endpoint and received the ticket status, troubleshooting steps and a reference to the VPN Setup Guide. [See the response](docs/screenshots/07_api_response.png).
3. The MLflow trace revealed where the time went. The ticket lookup alone took **19.24 of 22.47 seconds** in that run. The document search took 0.52 seconds.

The evaluation covered three cases, including a missing ticket. [View the results and limitations](#4-mlflow-evaluation).

## Architecture

```mermaid
flowchart TD
    CSV[Ticket CSV] --> ETL[PySpark / Lakeflow Jobs]
    PDF[PDF guides] --> ETL
    ETL --> T[(Delta tickets)]
    ETL --> D[(Delta documents / CDF)]
    T --> U[Unity Catalog SQL function]
    D --> V[Mosaic AI Vector Search index]
    C[API client] --> S[Model Serving endpoint]
    S --> A[MLflow ResponsesAgent / LangGraph agent]
    A <--> L[Foundation model endpoint]
    A <--> U
    A <--> V
    A -. traces .-> M[MLflow evaluation and tracing]
```

Unity Catalog governs the tables, volume, function, search index and registered agent model. The data pipeline has two dependent Lakeflow Job tasks. Model Serving has a separate deployment lifecycle. The [evidence notes](docs/evidence.md) explain which runs are documented.

## Implementation

| Area | Implementation |
| --- | --- |
| Data engineering | PySpark CSV cleanup, insert-only Delta MERGE, PDF extraction and fixed-size chunking |
| Governance | Unity Catalog managed tables, volume, SQL function and registered model |
| Workflow | Two dependent Lakeflow Job tasks: processing and validation (documented setup; job-run evidence unavailable) |
| Retrieval | Managed embeddings and Delta Sync vector index; standalone RAG baseline |
| Agent | LangChain / LangGraph; ticket and document tools; sequential tool use when needed |
| Evaluation | MLflow Correctness and RelevanceToQuery; comparison of two prompt variants |
| Deployment | Native UC function and retriever tools, MLflow ResponsesAgent, model registration and Model Serving |
| Observability | Agent traces, model/tool spans and API latency profiling |

## Execution evidence

The following screenshots were captured in the Azure Databricks workspace on 12 December 2026. Browser chrome and personal/workspace identifiers have been removed or masked; the relevant statuses, outputs and timings are unchanged.

### 1. Governed data and model assets

![Unity Catalog schema](docs/screenshots/01_unity_catalog.png)

Unity Catalog contains the ticket and document tables, raw-file volume, `get_ticket` SQL function, vector index and registered `it_agent` model. The deployment also created an inference payload table.

### 2. Document retrieval

![Online Delta Sync vector index](docs/screenshots/03_vector_search.png)

The `documents_index` AI Search index is Online, uses Delta Sync with triggered updates, and contains six indexed document chunks from `it_assistant.demo.documents`.

### 3. Agent execution and tool calling

![MLflow agent execution trace](docs/screenshots/04_agent_trace.png)

A successful deployed-agent trace shows three model calls, a ticket lookup and a subsequent document search. The ticket result identifies the VPN connection issue as resolved; the agent uses that information to construct the retrieval query.

### 4. MLflow evaluation

![MLflow evaluation run](docs/screenshots/05_mlflow_evaluation.png)

The V2 screenshot shows all three cases passing the Correctness check with zero errors. The original notebook reported these aggregate scores.

| Metric | V1 | V2 |
| --- | ---: | ---: |
| Correctness | 100% | 100% |
| Relevance to Query | 100% | 100% |

The three cases cover an existing ticket, a VPN procedure and a missing ticket. This small smoke test cannot establish production accuracy or distinguish between the prompts. The screenshot shows V2 Correctness. The other scores come from the original notebook output.

### 5. Model Serving deployment

![Ready custom agent endpoint](docs/screenshots/06_model_serving.png)

The `it-assistant-agent` endpoint is Ready, serving version 1 of `it_assistant.demo.it_agent` as an Agent (Responses), with 100% traffic assigned to that version.

### 6. End-to-end API invocation

![Successful deployed agent API invocation](docs/screenshots/07_api_response.png)

An independent notebook invokes the deployed endpoint via `DatabricksOpenAI`. The response identifies ticket 1001, reports its Resolved status and provides troubleshooting steps with a VPN Setup Guide source reference. The displayed notebook cell completed in 23 seconds.

## Performance investigation

![MLflow span breakdown showing ticket lookup latency](docs/screenshots/08_ticket_latency.png)

*Detail cropped from the original MLflow trace above.*

| Trace component | Observed duration |
| --- | ---: |
| Model call 1 | 1.07 s |
| Unity Catalog ticket lookup | 19.24 s |
| Model call 2 | 0.80 s |
| Document search | 0.52 s |
| Model call 3 | 0.83 s |
| Total trace | 22.47 s |

The ticket lookup accounted for approximately **85.6%** of the traced execution time. The model and document retrieval calls were comparatively fast in this request.

Remote function execution and serverless session startup are possible contributors. I have yet to isolate the cause. A follow-up investigation would compare repeated warm and cold calls and inspect available query execution timings. For latency-sensitive operational point lookups, PostgreSQL or Lakebase could be considered instead of querying Delta Lake directly.

The timings describe a single request. A latency benchmark would need repeated runs.

See [execution evidence notes](docs/evidence.md) for the evidence inventory and scope.

## Repository layout

```text
notebooks/     Databricks source notebooks, setup through API smoke test
src/agent.py   Deployable ResponsesAgent implementation
data/          Original fictional CSV and PDF input files
docs/          Setup instructions and execution evidence
requirements.txt  Dependency reference (not a verified lockfile)
```

## Reproduce

See [setup instructions](docs/setup.md). This project requires an Azure Databricks workspace, relevant permissions, compatible model endpoints and access to serverless compute. Import the notebooks as Databricks source notebooks; they are not standalone local Python scripts. Some resources are created through the workspace UI, so cloning the repository alone does not provision the application.

## Scope and limitations

- This is a learning PoC using synthetic data, not a production workload with real users.
- The repository was consolidated from the original walkthrough. Notebook layout and a few setup details were normalized for readability and repeatability; the consolidated repository has not been rerun end to end.
- Model availability, dependency resolution and cloud permissions vary by workspace. Adjust the endpoint names and package versions to match the environment.
- Legacy Knowledge Assistant was not available in the original workspace; it was not deployed. The project uses a code-first custom agent instead.
- Continuous production monitoring, CI/CD, load testing and infrastructure-as-code were not implemented.
- Single-row ticket lookup through Delta/remote SQL is a design trade-off; a transactional database may be more suitable for latency-sensitive operational queries.
