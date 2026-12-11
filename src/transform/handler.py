# rodrigo9541 · 2026-07-06
# Diario de bordo: o handler da Lambda. So cola: le o arquivo que caiu no S3,
# chama a logica pura do core.py, e escreve os bons numa pasta e os rejeitados
# noutra. Toda a inteligencia ta no core (e testada); aqui e so entrada/saida.
"""AWS Lambda entry point. Triggered by S3 PUT on the landing prefix.

Reads the JSON-lines object, runs transform.core.process, and writes two objects:
curated/ (enriched, valid) and rejected/ (bad rows + reasons) back to S3.
"""

from __future__ import annotations

import json
import os
import urllib.parse

import boto3

from transform.core import process

s3 = boto3.client("s3")
CURATED_BUCKET = os.environ.get("CURATED_BUCKET", "etl-curated")


def _read_jsonl(bucket: str, key: str) -> list[dict]:
    body = s3.get_object(Bucket=bucket, Key=key)["Body"].read().decode("utf-8")
    return [json.loads(line) for line in body.splitlines() if line.strip()]


def _write_jsonl(bucket: str, key: str, rows: list[dict]) -> None:
    if not rows:
        return
    payload = "\n".join(json.dumps(r) for r in rows)
    s3.put_object(Bucket=bucket, Key=key, Body=payload.encode("utf-8"))


def lambda_handler(event: dict, _context=None) -> dict:
    rec = event["Records"][0]["s3"]
    bucket = rec["bucket"]["name"]
    key = urllib.parse.unquote_plus(rec["object"]["key"])

    valid, rejected = process(_read_jsonl(bucket, key))

    name = key.split("/")[-1]
    _write_jsonl(CURATED_BUCKET, f"curated/{name}", valid)
    _write_jsonl(CURATED_BUCKET, f"rejected/{name}", rejected)

    return {"valid": len(valid), "rejected": len(rejected), "source": f"{bucket}/{key}"}
