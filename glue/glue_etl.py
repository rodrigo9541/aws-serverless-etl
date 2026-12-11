# rodrigo9541 · 2026-07-10
# Diario de bordo: quando o volume cresce, a Lambda nao da conta e eu subo pro
# Glue. O pulo do gato: o Glue chama O MESMO core.py da Lambda (via --additional-python-modules).
# Zero logica duplicada, zero chance de os dois discordarem. Me poupou muita dor.
"""AWS Glue job: batch version of the same ETL, reusing transform.core.

Runs when daily volume outgrows the per-file Lambda. Same validation/enrichment,
just at scale with Spark.
"""

import sys

from awsglue.context import GlueContext  # provided by the Glue runtime
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext

from transform.core import enrich, validate


def main() -> None:
    args = getResolvedOptions(sys.argv, ["landing_path", "curated_path"])
    sc = SparkContext()
    glue = GlueContext(sc)
    spark = glue.spark_session

    raw = spark.read.json(args["landing_path"])

    def split(row):
        rec = row.asDict()
        return ("ok", enrich(rec)) if not validate(rec) else ("bad", rec)

    tagged = raw.rdd.map(split).cache()
    good = spark.createDataFrame(tagged.filter(lambda x: x[0] == "ok").map(lambda x: x[1]))
    good.write.mode("append").parquet(f"{args['curated_path']}/curated")


if __name__ == "__main__":
    main()
