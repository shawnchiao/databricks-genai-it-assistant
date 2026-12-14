# Databricks notebook source
# MAGIC %md
# MAGIC # 09 — API smoke test and latency profiling
# MAGIC Independent client notebook; does not import the deployed agent code.

# COMMAND ----------

# MAGIC %pip install databricks-openai

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

from databricks_openai import DatabricksOpenAI
import time

client = DatabricksOpenAI()
question = "What is ticket 1001 about, and how can I troubleshoot the issue?"
start = time.perf_counter()
response = client.responses.create(
    model="it-assistant-agent",
    input=[{"role": "user", "content": question}],
)
print(response.output_text)
print(f"Client elapsed time: {time.perf_counter() - start:.2f}s")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Inspect the serving trace
# MAGIC Open the endpoint's associated MLflow experiment, find the matching request, and inspect the duration and input/output of each model and tool span. Compare the trace with the client timer; the instrumentation boundaries differ. Do not interpret the difference as network or cold-start time without further evidence.

# COMMAND ----------

# Optional: repeat the same request to investigate variability (incurs inference costs).
# for i in range(3):
#     start = time.perf_counter()
#     response = client.responses.create(model="it-assistant-agent",
#         input=[{"role": "user", "content": question}])
#     print(f"Request {i + 1}: {time.perf_counter() - start:.2f}s")
