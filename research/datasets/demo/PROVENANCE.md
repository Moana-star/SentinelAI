# Provenance record — synthetic demonstration sample

| Field | Value |
|---|---|
| Dataset name | SentinelAI Synthetic Network-Flow Demonstration Sample |
| Classification | Synthetic / software demonstration only |
| Publisher | SentinelAI project demonstration asset |
| Source benchmark | None |
| Generation | Deterministic programmatic construction; no external traffic records |
| Records | 180 |
| Features | 18 numeric flow-style features |
| Target | `Label` |
| Classes | BENIGN (60), DoS (40), DDoS (40), PortScan (40) |
| Personal or real network data | None intentionally included |
| Licence / usage | Project demonstration asset; not a substitute for third-party benchmark terms |
| SHA-256 | Calculate locally before any transfer or archival; do not assume a checksum from this document |

## Important limitations

This sample is not CICIDS2017, not UNSW-NB15, and not a statistically representative simulation of either dataset. Feature values are generated from simple class-specific ranges to exercise application paths. This can create artificial class separability and unrealistic distributions.

Permitted use:
- UI previews and screenshots clearly marked synthetic
- CSV parsing and schema-validation smoke tests
- Demonstrating label selection and upload mechanics
- Verifying that the application can create a dataset record and pass a small file through non-research workflow checks

Not permitted:
- Reporting accuracy, precision, recall, F1, false-positive rate or benchmark rankings as research findings
- Claiming real-world detection capability or generalisation
- Combining the sample with official benchmark files
- Describing it as downloaded, collected or derived from CICIDS2017 or UNSW-NB15

For research, obtain the official datasets directly from their publishers and preserve their original archives, licences/terms, checksums, version identifiers and download dates.
