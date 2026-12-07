"""Spark's built-in approximate algorithms (batch over a DataFrame, not per update).

DataFrame.stat.freqItems       frequent-element (Misra-Gries style) summary; returns
                               candidate items WITHOUT counts. support = 1/counters.
DataFrame.stat.countMinSketch  Count-Min sketch of a column. It cannot list items,
                               so we re-rank the freqItems candidates with it.

These run as a distributed batch job (JVM start-up, shuffle, serialisation), so
compare them with the per-update algorithms only with that caveat. Wall time
here includes reading the parquet file.
"""
import os
import time

from .budget import MISRA_GRIES_ENTRY

DEFAULT_JAVA_HOME = r"C:\Program Files\Java\jdk-27.0.1.1"


def get_spark(master="local[*]", driver_memory="4g"):
    """Start (or reuse) a local Spark session using all cores."""
    # Spark needs a JDK. If JAVA_HOME is not set in this shell, use the default install path.
    if "JAVA_HOME" not in os.environ and os.path.isdir(DEFAULT_JAVA_HOME):
        os.environ["JAVA_HOME"] = DEFAULT_JAVA_HOME
        os.environ["PATH"] = os.path.join(DEFAULT_JAVA_HOME, "bin") + os.pathsep + os.environ["PATH"]
    from pyspark.sql import SparkSession
    spark = (SparkSession.builder.master(master).appName("t9")
             .config("spark.driver.memory", driver_memory)
             .config("spark.ui.enabled", "false").getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def spark_freq_items(df, column, budget_bytes):
    """Returns (candidate items, seconds). Counters = budget / 16 B, min support is 1e-4."""
    # freqItems keeps about 1/support counters, so turn the byte budget into a support
    # value using the same per-counter cost as Misra-Gries. Spark rejects support < 1e-4.
    k = max(budget_bytes // MISRA_GRIES_ENTRY, 1)
    support = max(1.0 / k, 1e-4)
    t0 = time.perf_counter()
    items = df.stat.freqItems([column], support).collect()[0][0]
    return list(items), time.perf_counter() - t0


def spark_count_min_rerank(df, column, candidates, depth=4, width=1024, seed=0):
    """Count-Min over the column; returns ([(item, estimate)] by estimate, seconds)."""
    # Spark takes (eps, confidence) instead of (width, depth); these give back the same
    # table size: width = 2/eps columns and depth = log2(1/(1-confidence)) rows.
    eps = 2.0 / width
    confidence = 1.0 - 2.0 ** -depth
    t0 = time.perf_counter()
    # The Python API lacks countMinSketch, so call the JVM DataFrameStatFunctions.
    cms = df._jdf.stat().countMinSketch(column, eps, confidence, seed)
    ranked = sorted(((c, int(cms.estimateCount(c))) for c in candidates),
                    key=lambda kv: kv[1], reverse=True)
    return ranked, time.perf_counter() - t0
