# Part 1 TDD RED Evidence

## Initial Test-First Run

- **Date:** 2026-12-12
- **Python:** 3.12.2
- **Command:** `python -m pytest -ra`
- **Exit status:** 2
- **Result:** 2 tests collected; 8 collection errors.

The initial collection errors were caused by tests importing production modules
at module load time and by the autouse database fixture importing the
not-yet-created application database and user model. This was a test harness
design issue, not evidence that the full suite had executed.

## Test-Only Collection Improvements

Application imports now happen inside test execution and missing planned
production modules are reported as assertion failures. PostgreSQL setup is
decoupled from production modules. Database-backed integration tests use a
function-scoped SQLAlchemy session connected to the dedicated local PostgreSQL
test database; the outer transaction is rolled back after every test. HTTP
tests inject that session through the application's `get_db` dependency when
the application becomes available. Authorization coverage mounts its ADMIN
probe on the application only during the test; no production ADMIN route is
added.

The service tests use PostgreSQL and are categorized as integration tests,
separate from the security unit tests.

## Updated RED Run

- **Date:** 2026-12-12
- **Python:** 3.12.2
- **Test database:** local PostgreSQL database `event_ticket_booking_test`
- **Command:**

```powershell
$env:TEST_DATABASE_URL='postgresql+psycopg://ticket_test:<redacted>@localhost:5432/event_ticket_booking_test'
$env:ENVIRONMENT='test'
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv312\Scripts\python.exe -m pytest -ra --tb=no -p no:cacheprovider
```

- **Exit status:** 1
- **Collected:** 59 tests
- **Failed:** 59
- **Errors:** 0
- **Skipped:** 0
- **Warnings:** 1 third-party Starlette/AnyIO deprecation warning

Actual pytest collection/progress output:

```text
collected 59 items

tests\integration\test_auth_api.py FFFFFFFFFFFFFFFF                      [ 27%]
tests\integration\test_auth_service.py FFFFF                             [ 35%]
tests\integration\test_auth_workflow.py FFF                              [ 40%]
tests\integration\test_authorization.py FFFF                             [ 47%]
tests\integration\test_database.py FFFFF                                 [ 55%]
tests\integration\test_migrations.py FF                                  [ 59%]
tests\integration\test_protected_routes.py FFFFF                         [ 67%]
tests\unit\test_jwt.py FFFFFFFFF                                         [ 83%]
tests\unit\test_password_security.py FFFFFFFFFF                          [100%]
```

Actual pytest summary:

```text
=========================== short test summary info ===========================
FAILED tests/integration/test_auth_api.py::test_health
FAILED tests/integration/test_auth_api.py::test_successful_registration
FAILED tests/integration/test_auth_api.py::test_duplicate_email_returns_conflict
FAILED tests/integration/test_auth_api.py::test_registration_validation_rejected[payload0]
FAILED tests/integration/test_auth_api.py::test_registration_validation_rejected[payload1]
FAILED tests/integration/test_auth_api.py::test_registration_validation_rejected[payload2]
FAILED tests/integration/test_auth_api.py::test_registration_validation_rejected[payload3]
FAILED tests/integration/test_auth_api.py::test_registration_validation_rejected[payload4]
FAILED tests/integration/test_auth_api.py::test_registration_cannot_escalate_to_admin
FAILED tests/integration/test_auth_api.py::test_successful_login
FAILED tests/integration/test_auth_api.py::test_login_failures_are_generic[payload0]
FAILED tests/integration/test_auth_api.py::test_login_failures_are_generic[payload1]
FAILED tests/integration/test_auth_api.py::test_login_validation_rejected[payload0]
FAILED tests/integration/test_auth_api.py::test_login_validation_rejected[payload1]
FAILED tests/integration/test_auth_api.py::test_login_validation_rejected[payload2]
FAILED tests/integration/test_auth_api.py::test_login_validation_rejected[payload3]
FAILED tests/integration/test_auth_service.py::test_registration_always_uses_user_role
FAILED tests/integration/test_auth_service.py::test_duplicate_email_is_rejected
FAILED tests/integration/test_auth_service.py::test_password_is_hashed_before_persistence
FAILED tests/integration/test_auth_service.py::test_login_rejects_unknown_email
FAILED tests/integration/test_auth_service.py::test_login_rejects_incorrect_password
FAILED tests/integration/test_auth_workflow.py::test_complete_register_login_me_workflow
FAILED tests/integration/test_auth_workflow.py::test_duplicate_registration_does_not_replace_existing_user
FAILED tests/integration/test_auth_workflow.py::test_login_password_is_not_returned
FAILED tests/integration/test_authorization.py::test_missing_authentication_returns_401
FAILED tests/integration/test_authorization.py::test_user_cannot_access_admin_test_route
FAILED tests/integration/test_authorization.py::test_admin_can_access_admin_test_route
FAILED tests/integration/test_authorization.py::test_frontend_role_field_cannot_change_authorization
FAILED tests/integration/test_database.py::test_user_is_persisted
FAILED tests/integration/test_database.py::test_email_uniqueness_is_enforced
FAILED tests/integration/test_database.py::test_role_defaults_to_user
FAILED tests/integration/test_database.py::test_transaction_is_rolled_back
FAILED tests/integration/test_database.py::test_database_cleanup_between_tests
FAILED tests/integration/test_migrations.py::test_migration_upgrade_creates_users_table
FAILED tests/integration/test_migrations.py::test_migration_downgrade_and_upgrade
FAILED tests/integration/test_protected_routes.py::test_protected_me_accepts_valid_token
FAILED tests/integration/test_protected_routes.py::test_missing_token_is_401
FAILED tests/integration/test_protected_routes.py::test_malformed_token_is_401
FAILED tests/integration/test_protected_routes.py::test_expired_token_is_401
FAILED tests/integration/test_protected_routes.py::test_deleted_user_token_is_401
FAILED tests/unit/test_jwt.py::test_valid_access_token_contains_subject_and_expiration
FAILED tests/unit/test_jwt.py::test_valid_token_decodes
FAILED tests/unit/test_jwt.py::test_expired_token_is_rejected
FAILED tests/unit/test_jwt.py::test_invalid_signature_is_rejected
FAILED tests/unit/test_jwt.py::test_malformed_token_is_rejected
FAILED tests/unit/test_jwt.py::test_required_claims_are_required[sub]
FAILED tests/unit/test_jwt.py::test_required_claims_are_required[exp]
FAILED tests/unit/test_jwt.py::test_unexpected_jwt_algorithm_is_rejected
FAILED tests/unit/test_jwt.py::test_password_is_not_in_jwt_payload
FAILED tests/unit/test_password_security.py::test_hash_password_returns_bcrypt_hash_and_not_plaintext
FAILED tests/unit/test_password_security.py::test_same_password_uses_salted_hashes
FAILED tests/unit/test_password_security.py::test_correct_password_verifies
FAILED tests/unit/test_password_security.py::test_incorrect_password_does_not_verify
FAILED tests/unit/test_password_security.py::test_password_policy_rejects_invalid_lengths[]
FAILED tests/unit/test_password_security.py::test_password_policy_rejects_invalid_lengths[short1A]
FAILED tests/unit/test_password_security.py::test_password_policy_rejects_invalid_lengths[aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa]
FAILED tests/unit/test_password_security.py::test_password_policy_accepts_bcrypt_compatible_passwords[aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa]
FAILED tests/unit/test_password_security.py::test_password_policy_accepts_bcrypt_compatible_passwords[ValidPass123]
FAILED tests/unit/test_password_security.py::test_password_policy_accepts_bcrypt_compatible_passwords[Valid_Pass-123]
======================== 59 failed, 1 warning in 2.57s ========================
```

## Failure Reasons

- **16 authentication API cases:** `app.main` is not implemented.
- **5 service cases:** `app.services.auth_service` is not implemented.
- **3 workflow cases:** `app.main` is not implemented.
- **4 authorization cases:** the production application, role model, and authorization dependency are not implemented.
- **5 database cases:** `app.models.user` is not implemented.
- **2 migration cases:** `backend/alembic.ini` and migration configuration have not been implemented.
- **5 protected-route cases:** the application, security module, and/or user model are not implemented.
- **9 JWT cases and 10 password cases:** `app.core.security` is not implemented.

All integration tests reached the test body after the isolated PostgreSQL
connection check. There are no remaining collection errors. Failures are
intentional RED results for missing Part 1 production functionality; no
authentication behavior has been implemented.
