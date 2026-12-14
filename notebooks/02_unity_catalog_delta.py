# Databricks notebook source
# MAGIC %md
# MAGIC # 02 — Unity Catalog and Delta Lake
# MAGIC Run once in a fresh catalog/schema. The initial inserts are idempotent for existing ticket IDs; the demonstration UPDATE deliberately sets ticket 1001 to Resolved.

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE CATALOG IF NOT EXISTS it_assistant;
# MAGIC CREATE SCHEMA IF NOT EXISTS it_assistant.demo;
# MAGIC CREATE VOLUME IF NOT EXISTS it_assistant.demo.raw_files;

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE TABLE IF NOT EXISTS it_assistant.demo.tickets (
# MAGIC     ticket_id INT,
# MAGIC     issue STRING,
# MAGIC     status STRING
# MAGIC ) USING DELTA;

# COMMAND ----------

# MAGIC %sql
# MAGIC MERGE INTO it_assistant.demo.tickets AS target
# MAGIC USING (SELECT * FROM VALUES
# MAGIC     (1001, 'VPN connection failed', 'Open'),
# MAGIC     (1002, 'Password reset', 'Resolved'),
# MAGIC     (1003, 'Email not working', 'In Progress')
# MAGIC     AS initial(ticket_id, issue, status)) AS source
# MAGIC ON target.ticket_id = source.ticket_id
# MAGIC WHEN NOT MATCHED THEN INSERT (ticket_id, issue, status)
# MAGIC VALUES (source.ticket_id, source.issue, source.status);

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT * FROM it_assistant.demo.tickets ORDER BY ticket_id;

# COMMAND ----------

# MAGIC %sql
# MAGIC UPDATE it_assistant.demo.tickets
# MAGIC SET status = 'Resolved'
# MAGIC WHERE ticket_id = 1001;

# COMMAND ----------

# MAGIC %sql
# MAGIC DESCRIBE HISTORY it_assistant.demo.tickets;

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE TABLE IF NOT EXISTS it_assistant.demo.documents (
# MAGIC     chunk_id STRING,
# MAGIC     source STRING,
# MAGIC     content STRING
# MAGIC ) USING DELTA
# MAGIC TBLPROPERTIES (delta.enableChangeDataFeed = true);

# COMMAND ----------

# MAGIC %md
# MAGIC Upload the four original synthetic files in `data/` to the `raw_files` volume before proceeding.
