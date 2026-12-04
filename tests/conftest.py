import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline import etl, generate_data, warehouse  # noqa: E402

SMALL_PAIRS = 1500


@pytest.fixture(scope="session")
def data_dir(tmp_path_factory):
    d = tmp_path_factory.mktemp("bi360_data")
    generate_data.generate(d, n_pairs=SMALL_PAIRS)
    return d


@pytest.fixture(scope="session")
def raw(data_dir):
    return etl.extract(etl.DataPaths(data_dir))


@pytest.fixture(scope="session")
def model(data_dir):
    return etl.run(data_dir)


@pytest.fixture(scope="session")
def warehouse_db(data_dir, model):
    return warehouse.build(data_dir, model)
