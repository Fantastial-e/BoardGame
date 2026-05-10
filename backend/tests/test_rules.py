import pytest

from app.games.gomoku.constants import BLACK, WHITE
from app.games.gomoku.rules import GomokuRuleError, GomokuRules, create_board


@pytest.mark.parametrize(
    ("points", "last_move"),
    [
        ([(4, 9), (5, 9), (6, 9), (7, 9), (8, 9)], (8, 9)),
        ([(9, 4), (9, 5), (9, 6), (9, 7), (9, 8)], (9, 8)),
        ([(4, 4), (5, 5), (6, 6), (7, 7), (8, 8)], (8, 8)),
        ([(8, 4), (7, 5), (6, 6), (5, 7), (4, 8)], (4, 8)),
    ],
)
def test_five_in_all_directions(points: list[tuple[int, int]], last_move: tuple[int, int]) -> None:
    board = create_board(19)
    rules = GomokuRules(19)
    for x, y in points:
        board[y][x] = BLACK

    result = rules.check_result(board, last_move=last_move)

    assert result.winner == BLACK
    assert set(result.winning_line or []) == set(points)


def test_overline_is_win() -> None:
    board = create_board(19)
    rules = GomokuRules(19)
    for x in range(3, 9):
        board[10][x] = WHITE

    result = rules.check_result(board, last_move=(8, 10))

    assert result.winner == WHITE
    assert len(result.winning_line or []) == 6


def test_illegal_moves_are_rejected() -> None:
    board = create_board(19)
    rules = GomokuRules(19)
    board[9][9] = BLACK

    with pytest.raises(GomokuRuleError):
        rules.validate_move(board, -1, 0, WHITE)
    with pytest.raises(GomokuRuleError):
        rules.validate_move(board, 19, 0, WHITE)
    with pytest.raises(GomokuRuleError):
        rules.validate_move(board, 9, 9, WHITE)
