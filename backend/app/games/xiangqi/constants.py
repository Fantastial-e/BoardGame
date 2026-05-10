from typing import Final

EMPTY: Final[None] = None

RED: Final[str] = "red"
BLACK: Final[str] = "black"

GENERAL: Final[str] = "general"
ADVISOR: Final[str] = "advisor"
ELEPHANT: Final[str] = "elephant"
HORSE: Final[str] = "horse"
CHARIOT: Final[str] = "chariot"
CANNON: Final[str] = "cannon"
SOLDIER: Final[str] = "soldier"

PIECE_VALUES: Final[dict[str, int]] = {
    GENERAL: 10_000,
    CHARIOT: 900,
    CANNON: 450,
    HORSE: 400,
    ELEPHANT: 220,
    ADVISOR: 220,
    SOLDIER: 120,
}

BOARD_WIDTH: Final[int] = 9
BOARD_HEIGHT: Final[int] = 10


def opponent(side: str) -> str:
    if side == RED:
        return BLACK
    if side == BLACK:
        return RED
    raise ValueError("未知阵营")


def make_piece(side: str, kind: str) -> str:
    return f"{side}_{kind}"


def piece_side(piece: str) -> str:
    return piece.split("_", 1)[0]


def piece_kind(piece: str) -> str:
    return piece.split("_", 1)[1]
