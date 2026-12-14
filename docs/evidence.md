# Execution evidence

Six original workspace screenshots supplied on 12 December 2026 are included, plus one detail cropped from the trace. All are genuine screenshots; browser chrome and personal/workspace identifiers were removed or masked for public sharing. No result or duration was altered.

| File | Evidence |
| --- | --- |
| [01_unity_catalog.png](screenshots/01_unity_catalog.png) | Catalog, tables, volume, SQL function, model and inference payload table |
| [03_vector_search.png](screenshots/03_vector_search.png) | Online Delta Sync index, triggered sync, six indexed rows |
| [04_agent_trace.png](screenshots/04_agent_trace.png) | Successful 22.47 s agent trace with three model calls and two tool calls |
| [05_mlflow_evaluation.png](screenshots/05_mlflow_evaluation.png) | V2 evaluation, three traces, 100% Correctness, zero errors |
| [06_model_serving.png](screenshots/06_model_serving.png) | Ready endpoint, Agent (Responses), registered model version 1 |
| [07_api_response.png](screenshots/07_api_response.png) | Successful deployed-agent API request and answer, 23 s cell duration |
| [08_ticket_latency.png](screenshots/08_ticket_latency.png) | Cropped span tree from 04; 19.24 s ticket lookup |

The screenshot numbering preserves the original evidence checklist. `02_pipeline_success.png` is intentionally absent: the original Lakeflow Job was no longer visible when screenshots were collected. The repository documents the two-task setup but does not provide screenshot evidence of its execution. Both prompt variants' aggregate evaluation scores were reported in the original notebook conversation; only the V2 Correctness result is directly visible in the supplied evaluation screenshot.

The consolidated code has not been rerun end to end. The images demonstrate the original workspace execution, not a fresh run of this repository.
