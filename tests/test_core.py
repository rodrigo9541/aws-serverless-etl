# rodrigo9541 · 2026-07-04
# Diario de bordo: teste rapidinho, Python puro, sem Java, sem AWS. Roda em menos
# de um segundo. Mando um lote com um registro bom, um sem id, um com valor
# negativo e um com moeda maluca. Se a divisao bater, ta valendo.
from transform.core import process, validate


def test_validate_flags_each_problem():
    assert validate({"txn_id": "t1", "amount": "10", "currency": "USD", "ts": "2024-06-01"}) == []
    assert "missing_txn_id" in validate({"amount": "10", "currency": "USD", "ts": "x"})
    assert "bad_amount" in validate({"txn_id": "t", "amount": "-5", "currency": "USD", "ts": "x"})
    assert "bad_currency" in validate({"txn_id": "t", "amount": "5", "currency": "XYZ", "ts": "x"})


def test_process_splits_and_converts():
    batch = [
        {"txn_id": "t1", "amount": "100", "currency": "brl", "ts": "2024-06-01T10:00:00Z"},
        {"txn_id": "t2", "amount": "50", "currency": "USD", "ts": "2024-06-01T11:00:00Z"},
        {"amount": "9", "currency": "USD", "ts": "2024-06-01"},          # no txn_id
        {"txn_id": "t4", "amount": "abc", "currency": "USD", "ts": "x"},  # bad amount
    ]
    valid, rejected = process(batch)

    assert len(valid) == 2
    by_id = {r["txn_id"]: r for r in valid}
    assert by_id["t1"]["currency"] == "BRL"             # lowercased -> upper
    assert by_id["t1"]["amount_usd"] == 19.0            # 100 BRL * 0.19
    assert by_id["t2"]["amount_usd"] == 50.0

    assert len(rejected) == 2
    reasons = {tuple(r["errors"]) for r in rejected}
    assert ("missing_txn_id",) in reasons
    assert ("bad_amount",) in reasons
