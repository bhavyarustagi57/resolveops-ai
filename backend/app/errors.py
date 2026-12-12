from dataclasses import dataclass


@dataclass(slots=True)
class AppError(Exception):
    code: str
    message: str
    status_code: int


def case_not_found() -> AppError:
    return AppError("CASE_NOT_FOUND", "Case was not found", 404)
