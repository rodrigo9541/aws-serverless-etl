# AWS Serverless ETL

![CI](https://github.com/rodrigo9541/aws-serverless-etl/actions/workflows/ci.yml/badge.svg)
![AWS Lambda](https://img.shields.io/badge/AWS-Lambda-FF9900?logo=awslambda&logoColor=white)
![Glue](https://img.shields.io/badge/AWS-Glue-8C4FFF?logo=amazonaws&logoColor=white)
![Athena](https://img.shields.io/badge/AWS-Athena-232F3E?logo=amazonaws&logoColor=white)
![Step Functions](https://img.shields.io/badge/AWS-Step%20Functions-FF4F8B?logo=amazonaws&logoColor=white)
![SAM](https://img.shields.io/badge/IaC-AWS%20SAM-232F3E?logo=amazonaws&logoColor=white)

A **fully serverless** ETL: files land in **S3**, a **Lambda** validates and enriches them into a curated bucket, **Athena** queries the result (with partition projection, no crawler needed for reads), and **Step Functions** orchestrates the flow with retries and failure alerts. When volume outgrows Lambda, the **same transform code** runs as an **AWS Glue** Spark job. Everything is deployed with **AWS SAM**.

## Architecture

```mermaid
flowchart LR
    src[Producers] -->|PUT landing/| s3in[(S3 landing)]
    s3in -->|ObjectCreated| sf[Step Functions]
    sf --> lam[Lambda<br/>transform.core]
    lam -->|curated/| s3out[(S3 curated)]
    lam -->|rejected/| s3out
    sf -->|on failure| sns[SNS alert]
    s3out --> athena[Athena<br/>partition projection]
    glue[Glue job<br/>same core at scale] --> s3out
```

## The one idea that makes it good

**The business logic lives in one pure-Python module** - `src/transform/core.py` (validate + enrich + FX-to-USD). Both the **Lambda** handler and the **Glue** job import it, so they can never disagree, and it's unit-tested directly with no AWS, no Spark and no Java. CI runs in seconds.

## What's here

| Layer | File | Notes |
|---|---|---|
| Core logic | `src/transform/core.py` | Pure validate/enrich/convert - the tested heart |
| Lambda | `src/transform/handler.py` | S3-triggered, reads JSONL, writes curated + rejected |
| Glue | `glue/glue_etl.py` | Batch Spark job reusing the same `core` functions |
| Query | `athena/create_tables.sql` | External table with **partition projection** |
| Orchestration | `statemachine/pipeline.asl.json` | Retries, catch -> SNS alert, then Glue crawler |
| Infra | `template.yaml` | AWS SAM: buckets, function, least-privilege policies, S3 trigger |
| Tests | `tests/test_core.py` | Pure-Python, sub-second: valid/invalid split + FX conversion |

## Run the tests / deploy

```bash
pip install -e ".[dev]"
pytest -q                       # fast: no Java, no AWS
sam build && sam deploy --guided
```
