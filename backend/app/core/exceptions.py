class DuplicateEmailError(ValueError):
    """Raised when an account already exists for a normalized email address."""


class InvalidCredentialsError(ValueError):
    """Raised for any login failure without disclosing which credential was invalid."""
