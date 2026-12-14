# Reproduction guide

## Prerequisites

Azure Databricks Premium workspace with Unity Catalog, serverless notebook compute, access to AI Search (Vector Search), Model Serving and MLflow. You need rights to create the resources below, execute the UC function and query model endpoints. Use workspace-native authentication; do not commit tokens.

Import or clone this repository into a Databricks Git folder, preserving the directory structure. The notebooks are in Databricks SOURCE format and use `# MAGIC` and `# COMMAND` markers. Run cells in order. On serverless notebooks you can also configure dependencies via the Environment panel. The provided version specifiers reflect the tutorial, not a validated lockfile. After restarting Python, rerun initialization cells as needed.

## Resource names

| Resource | Name |
| --- | --- |
| Catalog / schema | `it_assistant.demo` |
| Volume | `/Volumes/it_assistant/demo/raw_files` |
| Delta tables | `it_assistant.demo.tickets`, `it_assistant.demo.documents` |
| UC function | `it_assistant.demo.get_ticket` |
| Lakeflow Job | `it_assistant_pipeline` |
| AI Search endpoint | `it_assistant_search` |
| Vector index | `it_assistant.demo.documents_index` |
| MLflow experiment | `/Shared/it_assistant_experiment` |
| Registered model | `it_assistant.demo.it_agent` |
| Serving endpoint | `it-assistant-agent` |

## Run order

1. Run notebooks 01 and 02. In Catalog Explorer, upload all four files under `data/` into the `raw_files` volume. These are the original synthetic input files.
2. Run 03 and 04. The insert-only merge preserves the resolved state of ticket 1001 while adding 1004 and 1005. Expected ticket count: 5. Confirm `documents` contains chunks and CDF is enabled. If needed, set `ALTER TABLE it_assistant.demo.documents SET TBLPROPERTIES (delta.enableChangeDataFeed = true)` before creating the index.
3. Create Lakeflow Job `it_assistant_pipeline` using task `process_data` (notebook 03) and dependent task `validate_data` (notebook 04). Use serverless compute if available. Run once and confirm both tasks succeed. Leave schedules disabled unless needed.
4. In Compute / AI Search, create a Standard endpoint `it_assistant_search`. From Catalog Explorer, create a Delta Sync index named `it_assistant.demo.documents_index` with source table `it_assistant.demo.documents`, primary key `chunk_id`, managed embeddings computed on `content`, triggered sync, and a supported embedding endpoint (e.g. `databricks-qwen3-embedding-0-6b`, if enabled). The exact embedding endpoint used originally was not recorded here. Wait for readiness and trigger sync after document updates. Do not assume all models are enabled simply because they are listed.
5. Run notebook 05. It defaults to `databricks-meta-llama-3-1-8b-instruct` from the walkthrough; substitute an enabled chat model if needed. Verify RAG retrieves the original documents.
6. Run notebook 06. The aggregate in the UC function is intentional: it ensures a scalar result, including NULL for no match. GPT OSS 20B is the walkthrough default for tool calling. If you change it, update notebook 07, `src/agent.py` and notebook 08's `LLM_ENDPOINT` consistently. A 403 indicates model access must be resolved separately from code.
7. Run notebook 07 to trace and evaluate both agent versions. The original session appended these cells to notebook 06; this separate notebook repeats initialization for convenience. The built-in judge is managed by the platform and needs model access. Inspect the experiment for detailed results. Evaluation scores can vary on rerun.
8. Run notebook 08. Ensure `AGENT_PATH` points to the Workspace file `src/agent.py`. Declare any additional resources required by the selected embedding configuration. Model logging packages the code and installed dependency versions; registration and deployment create cloud resources. Wait until the endpoint is Ready. If deployment fails, inspect build logs and permissions rather than recreating all resources.
9. Run notebook 09 from a fresh notebook. Confirm API output and inspect the endpoint's associated MLflow experiment for the corresponding trace.

## Cleanup and costs

Delete the custom serving endpoint/deployment and AI Search endpoint when no longer required. Pause job schedules. Scale-to-zero reduces idle serving compute but does not eliminate storage, retrieval or inference charges. Preserve the model registry and experiment only if needed. Do not delete shared resources or a catalog containing other work.

## Relevant documentation

- [Azure Databricks documentation](https://learn.microsoft.com/azure/databricks/)
- [MLflow GenAI documentation](https://mlflow.org/docs/latest/genai/)
- [Databricks SDK for Python](https://databricks-sdk-py.readthedocs.io/)
