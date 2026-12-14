# Databricks notebook source
# MAGIC %md
# MAGIC # 07 — MLflow tracing, evaluation and experiment tracking
# MAGIC This was originally performed in notebook 06. For a standalone run, install the dependencies below and initialize the same tools/model. UC function and vector index must already exist.

# COMMAND ----------

# MAGIC %pip install "mlflow[databricks]>=3.14.0" databricks-ai-search databricks-langchain "langchain==1.2.10" "langgraph==1.0.10" "langgraph-prebuilt==1.0.8"

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

import json
import mlflow
from langchain_core.tools import tool
from langchain.agents import create_agent
from databricks_langchain import ChatDatabricks
from databricks.ai_search.client import AISearchClient

index = AISearchClient().get_index(
    endpoint_name="it_assistant_search",
    index_name="it_assistant.demo.documents_index",
)

@tool
def get_ticket(ticket_id: int) -> str:
    """Look up an IT support ticket by its ID."""
    result = spark.sql(
        "SELECT it_assistant.demo.get_ticket(:ticket_id) AS result",
        args={"ticket_id": ticket_id},
    ).first()
    return result["result"] or "Ticket not found"

@tool
def search_documents(question: str) -> str:
    """Search internal IT guides, policies and troubleshooting documents."""
    results = index.similarity_search(query_text=question,
        columns=["source", "content"], num_results=3)
    return json.dumps(results["result"]["data_array"], ensure_ascii=False)

model = ChatDatabricks(endpoint="databricks-gpt-oss-20b")
agent = create_agent(model=model, tools=[get_ticket, search_documents],
    system_prompt=("You are an IT support assistant. Use get_ticket for ticket enquiries. "
                   "Use search_documents for internal IT procedures. "
                   "Cite source filenames when using documents. Do not invent information."))

# COMMAND ----------

mlflow.set_tracking_uri("databricks")
mlflow.set_experiment("/Shared/it_assistant_experiment")
mlflow.langchain.autolog()

result = agent.invoke({"messages": [{"role": "user", "content":
    "What is ticket 1001 about, and how can I troubleshoot the issue?"}]})
print(result["messages"][-1].content)

# COMMAND ----------

eval_data = [
    {
        "inputs": {"question": "What is the status of ticket 1001?"},
        "expectations": {"expected_facts": [
            "The ticket is about a VPN connection failure.",
            "The ticket status is Resolved.",
        ]},
    },
    {
        "inputs": {"question": "How do I connect to the company VPN?"},
        "expectations": {"expected_facts": [
            "Use GlobalProtect.", "Sign in with the company account.", "Approve the MFA request.",
        ]},
    },
    {
        "inputs": {"question": "What is the status of ticket 9999?"},
        "expectations": {"expected_facts": ["Ticket 9999 was not found."]},
    },
]

# COMMAND ----------

def predict(question):
    result = agent.invoke({"messages": [{"role": "user", "content": question}]})
    return result["messages"][-1].content

from mlflow.genai.scorers import Correctness, RelevanceToQuery

with mlflow.start_run(run_name="agent_v1"):
    mlflow.log_param("agent_version", "v1")
    eval_results = mlflow.genai.evaluate(
        data=eval_data, predict_fn=predict,
        scorers=[Correctness(), RelevanceToQuery()],
    )
print(eval_results.metrics)

# COMMAND ----------

prompt_v2 = """
You are an IT support assistant.
Always use get_ticket for ticket enquiries.
Always search documents for internal IT procedures.
Never invent ticket information.
If a ticket does not exist, explicitly say it was not found.
Keep answers concise and cite document sources.
"""
agent_v2 = create_agent(model=model, tools=[get_ticket, search_documents],
                        system_prompt=prompt_v2)

def predict_v2(question):
    result = agent_v2.invoke({"messages": [{"role": "user", "content": question}]})
    return result["messages"][-1].content

with mlflow.start_run(run_name="agent_v2"):
    mlflow.log_param("agent_version", "v2")
    mlflow.log_param("system_prompt", prompt_v2)
    eval_results_v2 = mlflow.genai.evaluate(
        data=eval_data, predict_fn=predict_v2,
        scorers=[Correctness(), RelevanceToQuery()],
    )

# COMMAND ----------

import pandas as pd

display(pd.DataFrame([
    {"version": "V1", **eval_results.metrics},
    {"version": "V2", **eval_results_v2.metrics},
]))

# COMMAND ----------

# MAGIC %md
# MAGIC Inspect evaluation runs, individual assessments and traces in the MLflow UI. Continuous monitoring was discussed, not activated in this PoC.
