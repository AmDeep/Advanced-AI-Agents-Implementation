# Invoice Data Quality Run

Source: `invoices.csv`

## Reconciliation

- Rows observed: **14**
- Distinct invoice IDs before validation: **13**
- Superseded duplicates removed: **1**
- Clean records retained: **7**
- Rows quarantined (including superseded duplicates): **7**

## Totals by currency

| Currency | Total |
|---|---:|
| CAD | 1220.00 |
| EUR | 300.00 |
| JPY | 15000.00 |
| USD | 1450.00 |

## Remediation rules

1. Normalize surrounding whitespace and uppercase currency codes.
2. For duplicate invoice IDs, retain the latest valid ISO-8601 `updated_at`; ties prefer the later source row.
3. Quarantine rows with missing required values, unsupported currency/status, invalid amount, negative amount, or invalid dates.
4. Never silently discard a row: each superseded or invalid row is represented in `quarantine.csv`.

## Limitations

- This is a deterministic reference workflow, not an accounting system or financial audit opinion.
- Currency totals are reported separately; no foreign-exchange conversion is performed.
- Duplicate resolution is a declared business rule and must be approved for real customer data.
