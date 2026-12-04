# Vinay Kumar Kosgi · Data engineering

My [portfolio](https://vinaykumar0409.github.io/) covers production ELT at Accenture and four changes I made in public forks. Each note links the implementation and regression tests.

- [AWS SDK for pandas](engineering/partition-metadata/) — preserve key/value alignment for mixed S3 partition layouts.
- [Chispa](engineering/spark-quality/) — compare literal Spark column names alongside nested fields.
- [Astronomer Cosmos](engineering/manifest-selection/) — align explicit dbt manifest selectors with model-name and folder matching.
- [Meltano tap-github](engineering/connector-pagination/) — resolve package and next-page links during extraction.

The [verification workflow](.github/workflows/engineering.yml) checks out the exact fork commits, runs focused tests against the upstream implementation, restores each fix and reruns the tests.

I also keep [SQL reconciliation](reconciliation/) and [GitHub Events](events/) case studies here. Serve the site locally with `python -m http.server 8000`.

Manrope is distributed under the [SIL Open Font License](assets/manrope-LICENSE.txt). The archived SQL workbench bundles [sql.js](https://github.com/sql-js/sql.js) under its [MIT license](lab/vendor/LICENSE).
