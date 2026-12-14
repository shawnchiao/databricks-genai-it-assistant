# Databricks notebook source
# MAGIC %md
# MAGIC # 05 — Mosaic AI Vector Search and RAG
# MAGIC Create `it_assistant_search` and `it_assistant.demo.documents_index` in the UI first (see docs/setup.md).

# COMMAND ----------

display(spark.table("it_assistant.demo.documents"))

# COMMAND ----------

# MAGIC %pip install databricks-ai-search databricks-openai

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

from databricks.ai_search.client import AISearchClient

client = AISearchClient()
index = client.get_index(
    endpoint_name="it_assistant_search",
    index_name="it_assistant.demo.documents_index",
)
results = index.similarity_search(
    query_text="How can I access company systems remotely?",
    columns=["chunk_id", "source", "content"],
    num_results=3,
)
print(results)

# COMMAND ----------

import pandas as pd

search_df = pd.DataFrame(
    results["result"]["data_array"],
    columns=[c["name"] for c in results["manifest"]["columns"]],
)
display(search_df)

# COMMAND ----------

from databricks.sdk import WorkspaceClient

llm = WorkspaceClient().serving_endpoints.get_open_ai_client()
# Use a chat endpoint that is enabled for your workspace.
MODEL = "databricks-meta-llama-3-1-8b-instruct"
response = llm.chat.completions.create(
    model=MODEL,
    messages=[{"role": "user", "content": "What is a VPN?"}],
    max_tokens=300,
)
print(response.choices[0].message.content)

# COMMAND ----------

def ask_rag(question):
    results = index.similarity_search(
        query_text=question,
        columns=["source", "content"],
        num_results=3,
    )
    column_names = [c["name"] for c in results["manifest"]["columns"]]
    rows = [dict(zip(column_names, row)) for row in results["result"]["data_array"]]
    context = "\n\n".join(
        f"Source: {row['source']}\nContent: {row['content']}" for row in rows
    )
    response = llm.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": (
                "You are an IT support assistant. Answer only using the provided context. "
                "Cite the source file names. If the answer is not in the context, say you do not know."
            )},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
        ],
        max_tokens=300,
    )
    return response.choices[0].message.content

# COMMAND ----------

for question in [
    "How do I connect to the company VPN?",
    "I forgot my password. What should I do?",
    "What is the CEO's salary?",
]:
    print(question, "\n", ask_rag(question), "\n")
