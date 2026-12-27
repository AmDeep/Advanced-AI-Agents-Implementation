"""Deterministic CSV profiling, remediation, quarantine, and reconciliation."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any

REQUIRED_COLUMNS = ("invoice_id", "customer_id", "amount", "currency", "invoice_date", "status", "updated_at")
SUPPORTED_CURRENCIES = frozenset({"CAD", "USD", "EUR", "GBP", "JPY"})
VALID_STATUSES = frozenset({"paid", "pending", "overdue", "void"})
CENT = Decimal("0.01")


@dataclass(frozen=True)
class QuarantinedRow:
    source_row: int
    invoice_id: str
    reasons: tuple[str, ...]
    original: dict[str, str]


@dataclass(frozen=True)
class DataQualityResult:
    source_file: str
    rows_seen: int
    unique_invoices_seen: int
    duplicates_removed: int
    retained_rows: tuple[dict[str, str], ...]
    quarantined_rows: tuple[QuarantinedRow, ...]
    totals_by_currency: dict[str, str]
    profile: dict[str, Any]

    @property
    def passed(self) -> bool:
        """True when all input rows are accounted for and retained records are valid.

        Quarantine is an expected, auditable outcome; its mere presence is not a
        failed run. Consumers should inspect quarantine counts and reason codes.
        """
        invoice_ids = [row["invoice_id"] for row in self.retained_rows]
        retained_valid = all(
            all(row.get(field, "").strip() for field in REQUIRED_COLUMNS)
            and row["currency"] in SUPPORTED_CURRENCIES
            and row["status"] in VALID_STATUSES
            for row in self.retained_rows
        )
        quarantine_explained = all(bool(item.reasons) for item in self.quarantined_rows)
        return (
            len(invoice_ids) == len(set(invoice_ids))
            and retained_valid
            and quarantine_explained
            and len(self.retained_rows) + len(self.quarantined_rows) == self.rows_seen
        )


def _read_rows(path: str | Path) -> tuple[list[dict[str, str]], list[str]]:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(source)
    with source.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("CSV is missing a header row")
        headers = [str(item).strip() for item in reader.fieldnames]
        rows = [{str(key).strip(): (value or "") for key, value in row.items() if key is not None} for row in reader]
    return rows, headers


def _parse_updated_at(value: str) -> tuple[int, float]:
    """Return a chronological UTC rank; naive timestamps are treated as UTC.

    ISO strings are not safely sortable lexicographically when offsets differ, so
    duplicate resolution compares epoch timestamps instead. Invalid values rank
    below valid values and are subsequently quarantined by row validation.
    """
    normalized = value.strip()
    if not normalized:
        return (0, float("-inf"))
    try:
        parsed = datetime.fromisoformat(normalized.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return (1, parsed.astimezone(timezone.utc).timestamp())
    except (ValueError, OverflowError, OSError):
        return (0, float("-inf"))


def profile_csv(path: str | Path) -> dict[str, Any]:
    rows, headers = _read_rows(path)
    missing_columns = [column for column in REQUIRED_COLUMNS if column not in headers]
    missing_values = {
        column: sum(1 for row in rows if not row.get(column, "").strip())
        for column in headers
    }
    ids = [row.get("invoice_id", "").strip() for row in rows if row.get("invoice_id", "").strip()]
    counts: dict[str, int] = {}
    for item in ids:
        counts[item] = counts.get(item, 0) + 1
    duplicates = {key: value for key, value in sorted(counts.items()) if value > 1}
    currencies = sorted({row.get("currency", "").strip().upper() for row in rows if row.get("currency", "").strip()})
    return {
        "source_file": Path(path).name,
        "rows_seen": len(rows),
        "columns": headers,
        "missing_required_columns": missing_columns,
        "missing_values_by_column": missing_values,
        "duplicate_invoice_ids": duplicates,
        "duplicate_rows": sum(value - 1 for value in duplicates.values()),
        "currencies_seen": currencies,
        "unsupported_currencies": sorted(set(currencies) - SUPPORTED_CURRENCIES),
    }


def remediate_csv(path: str | Path) -> DataQualityResult:
    rows, headers = _read_rows(path)
    missing_columns = [column for column in REQUIRED_COLUMNS if column not in headers]
    if missing_columns:
        raise ValueError(f"CSV is missing required columns: {', '.join(missing_columns)}")

    # Keep the newest updated_at for each invoice ID; ties are resolved by source order.
    grouped: dict[str, list[tuple[int, dict[str, str]]]] = {}
    for source_row, row in enumerate(rows, start=2):
        invoice_id = row.get("invoice_id", "").strip()
        if invoice_id:
            grouped.setdefault(invoice_id, []).append((source_row, row))
        else:
            grouped.setdefault(f"__missing_invoice_id_row_{source_row}", []).append((source_row, row))

    retained_candidates: list[tuple[int, dict[str, str]]] = []
    duplicate_quarantine: list[QuarantinedRow] = []
    duplicates_removed = 0
    for invoice_id, candidates in grouped.items():
        ranked = sorted(candidates, key=lambda pair: (_parse_updated_at(pair[1].get("updated_at", "")), pair[0]))
        selected = ranked[-1]
        retained_candidates.append(selected)
        if len(ranked) > 1:
            for source_row, duplicate in ranked[:-1]:
                duplicates_removed += 1
                duplicate_quarantine.append(QuarantinedRow(
                    source_row, invoice_id,
                    (f"duplicate invoice_id; superseded by source row {selected[0]}",),
                    dict(duplicate),
                ))

    cleaned: list[dict[str, str]] = []
    quarantined = list(duplicate_quarantine)
    for source_row, original in sorted(retained_candidates, key=lambda pair: pair[0]):
        row = {key: value.strip() for key, value in original.items()}
        reasons: list[str] = []
        for field in ("invoice_id", "customer_id", "amount", "currency", "invoice_date", "status", "updated_at"):
            if not row.get(field, ""):
                reasons.append(f"missing required value: {field}")
        currency = row.get("currency", "").upper()
        row["currency"] = currency
        if currency and currency not in SUPPORTED_CURRENCIES:
            reasons.append(f"unsupported currency: {currency}")
        status = row.get("status", "").lower()
        row["status"] = status
        if status and status not in VALID_STATUSES:
            reasons.append(f"unsupported status: {status}")
        if row.get("amount"):
            try:
                amount = Decimal(row["amount"])
                if not amount.is_finite():
                    raise InvalidOperation
                if amount < 0:
                    reasons.append("amount must be non-negative")
                row["amount"] = str(amount.quantize(CENT, rounding=ROUND_HALF_UP))
            except (InvalidOperation, ValueError):
                reasons.append("amount must be a finite decimal number")
        if row.get("invoice_date"):
            try:
                date.fromisoformat(row["invoice_date"])
            except ValueError:
                reasons.append("invoice_date must use ISO YYYY-MM-DD format")
        if row.get("updated_at"):
            try:
                datetime.fromisoformat(row["updated_at"].replace("Z", "+00:00"))
            except ValueError:
                reasons.append("updated_at must be an ISO-8601 datetime")
        if reasons:
            quarantined.append(QuarantinedRow(source_row, row.get("invoice_id", ""), tuple(reasons), dict(original)))
        else:
            cleaned.append(row)

    cleaned.sort(key=lambda row: (row["invoice_date"], row["invoice_id"]))
    totals: dict[str, Decimal] = {}
    for row in cleaned:
        totals[row["currency"]] = totals.get(row["currency"], Decimal("0")) + Decimal(row["amount"])

    return DataQualityResult(
        source_file=Path(path).name,
        rows_seen=len(rows),
        unique_invoices_seen=len(grouped),
        duplicates_removed=duplicates_removed,
        retained_rows=tuple(cleaned),
        quarantined_rows=tuple(sorted(quarantined, key=lambda item: (item.source_row, item.invoice_id))),
        totals_by_currency={key: str(value.quantize(CENT, rounding=ROUND_HALF_UP)) for key, value in sorted(totals.items())},
        profile=profile_csv(path),
    )
