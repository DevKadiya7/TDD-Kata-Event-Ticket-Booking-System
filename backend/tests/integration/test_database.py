from sqlalchemy.exc import IntegrityError

from app.models.user import Role, User


def test_user_is_persisted(db_session):
    user = User(name="Dev", email="persist@example.com", hashed_password="$2b$12$test", role=Role.USER)
    db_session.add(user)
    db_session.commit()

    persisted = db_session.query(User).filter(User.email == "persist@example.com").one()

    assert persisted.id is not None
    assert persisted.created_at is not None


def test_email_uniqueness_is_enforced(db_session):
    db_session.add(User(name="One", email="unique@example.com", hashed_password="$2b$12$test", role=Role.USER))
    db_session.commit()
    db_session.add(User(name="Two", email="unique@example.com", hashed_password="$2b$12$test", role=Role.USER))

    try:
        db_session.commit()
        raise AssertionError("Duplicate email must violate a database constraint")
    except IntegrityError:
        db_session.rollback()


def test_role_defaults_to_user(db_session):
    user = User(name="Dev", email="default@example.com", hashed_password="$2b$12$test")
    db_session.add(user)
    db_session.commit()

    assert user.role == Role.USER


def test_transaction_is_rolled_back(db_session):
    db_session.add(User(name="One", email="rollback@example.com", hashed_password="$2b$12$test", role=Role.USER))
    db_session.flush()
    db_session.rollback()

    assert db_session.query(User).filter(User.email == "rollback@example.com").count() == 0


def test_database_cleanup_between_tests(db_session):
    assert db_session.query(User).count() == 0
