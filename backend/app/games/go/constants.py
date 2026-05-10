from typing import Final

EMPTY: Final[int] = 0
BLACK: Final[int] = 1
WHITE: Final[int] = 2

DEFAULT_BOARD_SIZE: Final[int] = 19
SUPPORTED_BOARD_SIZES: Final[tuple[int, ...]] = (9, 13, 19)

DIRECTIONS: Final[tuple[tuple[int, int], ...]] = (
    (1, 0),
    (-1, 0),
    (0, 1),
    (0, -1),
)

COLOR_TO_NAME: Final[dict[int, str]] = {
    BLACK: "black",
    WHITE: "white",
}

NAME_TO_COLOR: Final[dict[str, int]] = {
    "black": BLACK,
    "white": WHITE,
}


def opponent(color: int) -> int:
    if color == BLACK:
        return WHITE
    if color == WHITE:
        return BLACK
    raise ValueError("未知棋子颜色")
