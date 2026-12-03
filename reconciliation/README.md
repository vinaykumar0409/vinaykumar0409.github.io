# Order reconciliation

I adapted two unchanged CSV files from [dbt Labs’ Jaffle Shop Classic](https://github.com/dbt-labs/jaffle-shop-classic/tree/fd7bfacae4f497ff044a6a0275268676bf1b64c3). The Apache 2.0 license is included in this directory. I added the SQL model, reconciliation script, and case study.

Run `python reconciliation/reconcile.py` from the repository root. Python's standard library is sufficient. The script constructs an in-memory SQLite database, validates the model, and prints the status breakdown.
