# Security policy

The initial release is intended for local, trusted researchers running synthetic data. It has no public HTTP service or multi-tenant authentication.

- The Meta key is provided only through MODEL_API_KEY, never checked in.
- Model calls target the fixed documented Meta endpoint; no arbitrary provider URLs.
- Generated outputs are never executed. No filesystem, shell, browsing or transaction tools are granted to the model.
- SQLite writes are parameterized. HTML report values are escaped.
- Trust is synthetic metadata; do not equate it with verified real-world provenance.
- Logical request limits are not billing limits. SDK retries may increase actual requests.
- The database contains answer text and local reviewer names. Protect, back up and delete it according to local requirements.
- A local operator can alter the database. Approval records are not tamper-proof.
- Review dependency updates and deployment settings before operational use.

Report vulnerabilities privately through the repository's available security reporting mechanism, or contact the maintainer without disclosing secrets in a public issue.
