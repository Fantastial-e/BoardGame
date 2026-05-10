from typing import Final

EMPTY: Final[int] = 0
BLACK: Final[int] = 1
WHITE: Final[int] = 2

DEFAULT_BOARD_SIZE: Final[int] = 19
DIRECTIONS: Final[tuple[tuple[int, int], ...]] = (
    (1, 0),
    (0, 1),
    (1, 1),
    (1, -1),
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
    return WHITE if color == BLACK else BLACK
