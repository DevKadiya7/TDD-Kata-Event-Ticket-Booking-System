from importlib import import_module, util
from types import ModuleType

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session


def require_production_module(module_name: str) -> ModuleType:
    """Import an application module, reporting its planned absence as a test failure."""
    assert util.find_spec(module_name) is not None, (
        f"Production module {module_name!r} is not implemented yet"
    )
    return import_module(module_name)


def create_test_client(db_session: Session) -> TestClient:
    app_module = require_production_module("app.main")
    database_module = require_production_module("app.db.session")
    app = app_module.app

    def override_get_db():
        yield db_session

    app.dependency_overrides[database_module.get_db] = override_get_db
    return TestClient(app)
