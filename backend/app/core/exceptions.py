# backend/app/core/exceptions.py
class DomainError(Exception):
    status_code: int = 400

    def __init__(self, detail: str) -> None:
        self.detail = detail
        super().__init__(detail)


class EmailAlreadyRegistered(DomainError):
    status_code = 409


class InvalidCredentials(DomainError):
    status_code = 401


class AccountHasNoPassword(DomainError):
    status_code = 401


class InvalidOrExpiredToken(DomainError):
    status_code = 400


class NotAuthenticated(DomainError):
    status_code = 401


class NotAMember(DomainError):
    status_code = 403


class InsufficientRole(DomainError):
    status_code = 403


class SlugConflict(DomainError):
    status_code = 409


class Forbidden(DomainError):
    status_code = 403


class NotFound(DomainError):
    status_code = 404