import os
import sys

import pytest
from pyspark.sql import SparkSession

# make `jobs` importable no matter where pytest is started from
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture(scope="session")
def spark():
    return (SparkSession.builder.master("local[1]").appName("week3_tests")
            .config("spark.sql.shuffle.partitions", "1").getOrCreate())
