class DuplicateEmailError(ValueError):
    """Raised when an account already exists for a normalized email address."""


class InvalidCredentialsError(ValueError):
    """Raised for any login failure without disclosing which credential was invalid."""


class EventNotFoundError(LookupError):
    """Raised when a booking references an event that does not exist."""


class EventAlreadyStartedError(ValueError):
    """Raised when a booking references an event that has already started."""


class InsufficientSeatsError(ValueError):
    """Raised when an event does not have enough seats for a booking."""
