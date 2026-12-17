import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tests.fakes import crear_container_de_prueba  # noqa: E402


@pytest.fixture
def ctx():
    c, sql, mongo, redis = crear_container_de_prueba()
    return type("Ctx", (), {"c": c, "sql": sql, "mongo": mongo, "redis": redis})
