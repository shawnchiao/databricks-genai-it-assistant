# Databricks notebook source
# MAGIC %md
# MAGIC # 08 — Model Serving deployment
# MAGIC Run the native tools independently, package `src/agent.py`, register it in Unity Catalog, then deploy it. This creates billable cloud resources.

# COMMAND ----------

# MAGIC %pip install "mlflow[databricks]>=3.14.0" databricks-agents databricks-langchain databricks-openai "unitycatalog-langchain[databricks]" "langchain==1.2.10" "langgraph==1.0.10" "langgraph-prebuilt==1.0.8"

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

from databricks_langchain import UCFunctionToolkit, VectorSearchRetrieverTool
from unitycatalog.ai.core.databricks import DatabricksFunctionClient

uc_client = DatabricksFunctionClient()
toolkit = UCFunctionToolkit(function_names=["it_assistant.demo.get_ticket"], client=uc_client)
for tool in toolkit.tools:
    print(tool.name, tool.description, tool.args)
ticket_tool = toolkit.tools[0]
print(ticket_tool.invoke({"p_ticket_id": 1001}))

# COMMAND ----------

search_tool = VectorSearchRetrieverTool(
    index_name="it_assistant.demo.documents_index",
    tool_name="search_documents",
    tool_description="Search internal IT guides, policies and troubleshooting documents.",
    columns=["chunk_id", "source", "content"],
    num_results=3,
)
print(search_tool.invoke("How do I connect to VPN?"))

# COMMAND ----------

import mlflow
from pathlib import Path

mlflow.set_tracking_uri("databricks")
mlflow.set_registry_uri("databricks-uc")
mlflow.set_experiment("/Shared/it_assistant_experiment")
MODEL_NAME = "it_assistant.demo.it_agent"
ENDPOINT_NAME = "it-assistant-agent"
LLM_ENDPOINT = "databricks-gpt-oss-20b"
# If the inferred path does not match your Workspace, replace it with Copy Path from agent.py.
AGENT_PATH = str(Path.cwd().parent / "src" / "agent.py")
assert Path(AGENT_PATH).is_file(), f"Set AGENT_PATH to the workspace source file: {AGENT_PATH}"

# COMMAND ----------

import runpy
from mlflow.types.responses import ResponsesAgentRequest

agent_module = runpy.run_path(AGENT_PATH)
deployed_agent = agent_module["AGENT"]
input_example = {"input": [{"role": "user", "content": "What is ticket 1001 about?"}]}
response = deployed_agent.predict(ResponsesAgentRequest(**input_example))
print(response.model_dump_json(indent=2))

# COMMAND ----------

from mlflow.models.resources import (
    DatabricksServingEndpoint, DatabricksFunction,
    DatabricksVectorSearchIndex, DatabricksTable,
)
resources = [
    DatabricksServingEndpoint(endpoint_name=LLM_ENDPOINT),
    DatabricksFunction(function_name="it_assistant.demo.get_ticket"),
    DatabricksVectorSearchIndex(index_name="it_assistant.demo.documents_index"),
    DatabricksTable(table_name="it_assistant.demo.tickets"),
]
# If your serving configuration needs direct access to another embedding endpoint,
# declare that endpoint too, using its actual name.

# COMMAND ----------

from importlib.metadata import version

packages = ["mlflow", "databricks-langchain", "langchain", "langgraph", "langgraph-prebuilt"]
requirements = [f"{name}=={version(name)}" for name in packages]
requirements.append("unitycatalog-langchain[databricks]==" + version("unitycatalog-langchain"))

with mlflow.start_run(run_name="it_assistant_deployment"):
    logged_agent = mlflow.pyfunc.log_model(
        name="it_assistant_agent", python_model=AGENT_PATH,
        input_example=input_example, resources=resources,
        pip_requirements=requirements,
    )
print(logged_agent.model_uri)

# COMMAND ----------

registered_model = mlflow.register_model(model_uri=logged_agent.model_uri, name=MODEL_NAME)
print(registered_model.name, registered_model.version)

# COMMAND ----------

from databricks import agents

deployment = agents.deploy(
    model_name=MODEL_NAME,
    model_version=int(registered_model.version),
    endpoint_name=ENDPOINT_NAME,
    scale_to_zero_enabled=True,
)
print(deployment)

# COMMAND ----------

# MAGIC %md
# MAGIC In Serving, wait until `it-assistant-agent` is Ready before running notebook 09. See setup.md for resource cleanup.
