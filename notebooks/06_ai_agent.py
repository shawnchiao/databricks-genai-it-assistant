# Databricks notebook source
# MAGIC %md
# MAGIC # 06 — Custom Agent
# MAGIC Notebook implementation: a SQL wrapper and a Vector Search tool. The deployable version replaces these with native integrations in `src/agent.py`.

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE FUNCTION it_assistant.demo.get_ticket(
# MAGIC     p_ticket_id INT COMMENT 'The IT support ticket ID'
# MAGIC )
# MAGIC RETURNS STRING
# MAGIC COMMENT 'Look up an IT support ticket by its ID'
# MAGIC RETURN
# MAGIC     SELECT MAX(concat(issue, ' | Status: ', status))
# MAGIC     FROM it_assistant.demo.tickets
# MAGIC     WHERE ticket_id = p_ticket_id;

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT it_assistant.demo.get_ticket(1001);

# COMMAND ----------

# MAGIC %pip install databricks-ai-search databricks-langchain "langchain==1.2.10" "langgraph==1.0.10" "langgraph-prebuilt==1.0.8"

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

from langchain_core.tools import tool

@tool
def get_ticket(ticket_id: int) -> str:
    """Look up an IT support ticket by its ID."""
    result = spark.sql(
        "SELECT it_assistant.demo.get_ticket(:ticket_id) AS result",
        args={"ticket_id": ticket_id},
    ).first()
    return result["result"] or "Ticket not found"

# COMMAND ----------

print(get_ticket.invoke({"ticket_id": 1001}))

# COMMAND ----------

from databricks.ai_search.client import AISearchClient

client = AISearchClient()
index = client.get_index(
    endpoint_name="it_assistant_search",
    index_name="it_assistant.demo.documents_index",
)

# COMMAND ----------

import json

@tool
def search_documents(question: str) -> str:
    """Search internal IT guides, policies and troubleshooting documents."""
    results = index.similarity_search(
        query_text=question,
        columns=["source", "content"],
        num_results=3,
    )
    return json.dumps(results["result"]["data_array"], ensure_ascii=False)

# COMMAND ----------

print(search_documents.invoke({"question": "How do I connect to VPN?"}))

# COMMAND ----------

from databricks_langchain import ChatDatabricks
from langchain.agents import create_agent

MODEL = "databricks-gpt-oss-20b"
model = ChatDatabricks(endpoint=MODEL)
agent = create_agent(
    model=model,
    tools=[get_ticket, search_documents],
    system_prompt=(
        "You are an IT support assistant. "
        "Use get_ticket for ticket enquiries. "
        "Use search_documents for internal IT procedures. "
        "Cite source filenames when using documents. "
        "Do not invent information."
    ),
)

# COMMAND ----------

for question in [
    "What is the status of ticket 1001?",
    "How do I reset my password?",
    "What is ticket 1001 about, and how can I troubleshoot the issue?",
]:
    result = agent.invoke({"messages": [{"role": "user", "content": question}]})
    print(result["messages"][-1].content)

for message in result["messages"]:
    message.pretty_print()

# COMMAND ----------

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import convert_to_openai_messages

class InspectLLMInput(BaseCallbackHandler):
    def __init__(self):
        self.round = 0

    def on_chat_model_start(self, serialized, messages, **kwargs):
        self.round += 1
        print(f"LLM REQUEST — ROUND {self.round}")
        for batch in messages:
            print(json.dumps(convert_to_openai_messages(batch), indent=2,
                             ensure_ascii=False, default=str))

result = agent.invoke(
    {"messages": [{"role": "user", "content":
        "What is ticket 1001 about, and how can I troubleshoot the issue?"}]},
    config={"callbacks": [InspectLLMInput()]},
)

# COMMAND ----------

# MAGIC %md
# MAGIC Continue with the MLflow evaluation cells in notebook 07 in the same session, or copy them below this notebook. See setup.md for the standalone initialization option.
