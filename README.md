# Vinay Kumar Kosgi

[Data engineering portfolio](https://vinaykumar0409.github.io/) with project walkthroughs, production experience, and a browser-based SQL workbench.

- [GitHub Event Analytics](https://vinaykumar0409.github.io/events/) explores the [original pipeline](https://github.com/vinaykumar0409/Github-events). The displayed counts come from its committed database at revision `18dd7ba`.
- [Order Ledger](https://vinaykumar0409.github.io/lab/) explores duplicate deliveries, late updates, and conflicting IDs in a synthetic order stream. The [Python loader, schema, fixtures, and tests](order-ledger/) reproduce the checkpoints.

Serve this directory with `python -m http.server 8000` to run the portfolio locally. The SQL workbench fetches its SQLite snapshots over HTTP and runs queries in a browser worker.

The workbench bundles [sql.js 1.13.0](https://github.com/sql-js/sql.js) under its [MIT license](lab/vendor/LICENSE). Typography uses [Manrope](https://github.com/sharanda/manrope) under the [SIL Open Font License](assets/manrope-LICENSE.txt).
