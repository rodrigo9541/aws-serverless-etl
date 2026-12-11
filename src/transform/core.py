# rodrigo9541 · 2026-07-02
# Diario de bordo: comecei esse serverless porque subir um cluster Spark pra
# processar uns poucos arquivos por hora era matar formiga com bazuca (e caro!).
# A logica toda mora aqui, em Python puro, sem AWS nenhuma. Assim testo em 0.1s.
"""Pure transform for the serverless ETL: validate + enrich raw transaction records.

No boto3, no Spark, no I/O - just dicts in, dicts out. The Lambda handler and the
Glue job both call this, and the tests hammer it directly. Fast and boring, on purpose.
"""

from __future__ import annotations

from datetime import datetime, timezone

VALID_CURRENCIES = {"USD", "BRL", "EUR", "MXN"}
FX_TO_USD = {"USD": 1.0, "BRL": 0.19, "EUR": 1.08, "MXN": 0.055}


def _parse_amount(raw: object) -> float | None:
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None
    return value if value >= 0 else None


def validate(record: dict) -> list[str]:
    """Return a list of reasons the record is bad. Empty list means it's good."""
    errors = []
    if not record.get("txn_id"):
        errors.append("missing_txn_id")
    if _parse_amount(record.get("amount")) is None:
        errors.append("bad_amount")
    if str(record.get("currency", "")).upper() not in VALID_CURRENCIES:
        errors.append("bad_currency")
    if not record.get("ts"):
        errors.append("missing_ts")
    return errors


def enrich(record: dict) -> dict:
    """Standardize a valid record and add amount_usd + an ingest timestamp."""
    currency = str(record["currency"]).upper()
    amount = float(record["amount"])
    return {
        "txn_id": str(record["txn_id"]).strip(),
        "amount": round(amount, 2),
        "currency": currency,
        "amount_usd": round(amount * FX_TO_USD[currency], 2),
        "ts": record["ts"],
        "_ingested_at": datetime.now(timezone.utc).isoformat(),
    }


def process(records: list[dict]) -> tuple[list[dict], list[dict]]:
    """Split a batch into (enriched_valid, rejected_with_reasons)."""
    valid, rejected = [], []
    for rec in records:
        errors = validate(rec)
        if errors:
            rejected.append({"record": rec, "errors": errors})
        else:
            valid.append(enrich(rec))
    return valid, rejected
