# Databricks notebook source
# MAGIC %md
# MAGIC # 03 — PySpark ETL
# MAGIC CSV: trim and insert new tickets only. PDFs: extract and chunk by 40 words. This notebook can also be run as the first Lakeflow Job task.

# COMMAND ----------

# MAGIC %pip install pypdf

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

from pyspark.sql import functions as F

path = "/Volumes/it_assistant/demo/raw_files"

tickets_df = (
    spark.read.option("header", True).csv(f"{path}/tickets.csv")
    .select(
        F.col("ticket_id").cast("int").alias("ticket_id"),
        F.trim(F.col("issue")).alias("issue"),
        F.trim(F.col("status")).alias("status"),
    )
)
display(tickets_df)
tickets_df.createOrReplaceTempView("incoming_tickets")

# COMMAND ----------

# MAGIC %sql
# MAGIC MERGE INTO it_assistant.demo.tickets AS target
# MAGIC USING incoming_tickets AS source
# MAGIC ON target.ticket_id = source.ticket_id
# MAGIC WHEN NOT MATCHED THEN INSERT (ticket_id, issue, status)
# MAGIC VALUES (source.ticket_id, source.issue, source.status);

# COMMAND ----------

from pypdf import PdfReader

pdf_files = [
    "vpn_setup_guide.pdf",
    "password_reset_guide.pdf",
    "it_support_policy.pdf",
]
rows = []
for filename in pdf_files:
    reader = PdfReader(f"{path}/{filename}")
    text = " ".join(page.extract_text() or "" for page in reader.pages)
    words = text.split()
    for i in range(0, len(words), 40):
        chunk = " ".join(words[i:i + 40])
        rows.append((f"{filename}_{i // 40}", filename, chunk))

documents_df = spark.createDataFrame(rows, ["chunk_id", "source", "content"])
display(documents_df)

# COMMAND ----------

# Full refresh of the tiny synthetic document corpus.
documents_df.write.mode("overwrite").saveAsTable("it_assistant.demo.documents")

# COMMAND ----------

# MAGIC %sql
# MAGIC SHOW TBLPROPERTIES it_assistant.demo.documents;

# COMMAND ----------

# MAGIC %md
# MAGIC Verify `delta.enableChangeDataFeed` remains true before creating the triggered-sync vector index.
