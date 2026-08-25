# backend/app/models/enums.py
from enum import StrEnum, auto


class WorkspaceRole(StrEnum):
    OWNER = auto()
    ADMIN = auto()
    MEMBER = auto()


class OAuthProvider(StrEnum):
    GOOGLE = auto()
    GITHUB = auto()


class BoardColumnKey(StrEnum):
    BACKLOG = auto()
    IN_PROGRESS = auto()
    DONE = auto()


BOARD_COLUMN_SEED: tuple[tuple[BoardColumnKey, str, int], ...] = (
    (BoardColumnKey.BACKLOG, "Backlog", 0),
    (BoardColumnKey.IN_PROGRESS, "In Progress", 1),
    (BoardColumnKey.DONE, "Done", 2),
)