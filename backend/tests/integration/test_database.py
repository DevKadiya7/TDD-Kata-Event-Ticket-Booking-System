import pytest
from sqlalchemy.exc import IntegrityError

from tests.support import require_production_module


def test_user_is_persisted(db_session):
    model_module = require_production_module("app.models.user")
    user = model_module.User(
        name="Dev",
        email="persist@example.com",
        hashed_password="$2b$12$test",
        role=model_module.Role.USER,
    )
    db_session.add(user)
    db_session.commit()

    persisted = db_session.query(model_module.User).filter_by(
        email="persist@example.com"
    ).one()

    assert persisted.id is not None
    assert persisted.created_at is not None


def test_email_uniqueness_is_enforced(db_session):
    model_module = require_production_module("app.models.user")
    user_model = model_module.User
    db_session.add(
        user_model(
            name="One",
            email="unique@example.com",
            hashed_password="$2b$12$test",
            role=model_module.Role.USER,
        )
    )
    db_session.commit()
    db_session.add(
        user_model(
            name="Two",
            email="unique@example.com",
            hashed_password="$2b$12$test",
            role=model_module.Role.USER,
        )
    )

    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_role_defaults_to_user(db_session):
    model_module = require_production_module("app.models.user")
    user = model_module.User(
        name="Dev",
        email="default@example.com",
        hashed_password="$2b$12$test",
    )
    db_session.add(user)
    db_session.commit()

    assert user.role == model_module.Role.USER


def test_transaction_is_rolled_back(db_session):
    model_module = require_production_module("app.models.user")
    user_model = model_module.User
    db_session.add(
        user_model(
            name="One",
            email="rollback@example.com",
            hashed_password="$2b$12$test",
            role=model_module.Role.USER,
        )
    )
    db_session.flush()
    db_session.rollback()

    assert db_session.query(user_model).filter_by(
        email="rollback@example.com"
    ).count() == 0


def test_database_cleanup_between_tests(db_session):
    model_module = require_production_module("app.models.user")

    assert db_session.query(model_module.User).count() == 0
