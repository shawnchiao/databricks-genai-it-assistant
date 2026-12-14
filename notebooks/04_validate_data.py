# Databricks notebook source
# MAGIC %md
# MAGIC # 04 — Data validation / Lakeflow task 2
# MAGIC Configure the job `it_assistant_pipeline` with `process_data` (03) followed by `validate_data` (04).

# COMMAND ----------

tickets_count = spark.table("it_assistant.demo.tickets").count()
documents_count = spark.table("it_assistant.demo.documents").count()

assert tickets_count == 5, f"Expected 5 tickets, got {tickets_count}"
assert documents_count > 0, "No document chunks found"
print(f"Validation passed: {tickets_count} tickets, {documents_count} document chunks")
