import pytest

from app.games.go.ai import GoAI
from app.games.go.constants import BLACK, EMPTY, WHITE
from app.games.go.rules import GoRuleError, GoRules, board_hash, create_board


def test_empty_point_can_place_stone() -> None:
    board = create_board(9)
    result = GoRules(9).play_move(board, 4, 4, BLACK)

    assert result.board[4][4] == BLACK
    assert result.captured == []


def test_existing_stone_point_cannot_be_used_again() -> None:
    board = create_board(9)
    board[4][4] = BLACK

    with pytest.raises(GoRuleError):
        GoRules(9).play_move(board, 4, 4, WHITE)


def test_single_stone_without_liberties_is_captured() -> None:
    board = create_board(9)
    board[1][1] = WHITE
    board[0][1] = BLACK
    board[1][0] = BLACK
    board[1][2] = BLACK

    result = GoRules(9).play_move(board, 1, 2, BLACK)

    assert result.board[1][1] == EMPTY
    assert result.captured == [(1, 1)]


def test_connected_group_without_liberties_is_captured_together() -> None:
    board = create_board(9)
    board[1][1] = WHITE
    board[1][2] = WHITE
    for x, y in [(0, 1), (1, 0), (2, 0), (3, 1), (2, 2)]:
        board[y][x] = BLACK

    result = GoRules(9).play_move(board, 1, 2, BLACK)

    assert set(result.captured) == {(1, 1), (2, 1)}
    assert result.board[1][1] == EMPTY
    assert result.board[1][2] == EMPTY


def test_group_with_liberties_is_not_captured() -> None:
    board = create_board(9)
    board[1][1] = WHITE
    board[0][1] = BLACK
    board[1][0] = BLACK

    result = GoRules(9).play_move(board, 2, 1, BLACK)

    assert result.board[1][1] == WHITE
    assert result.captured == []


def test_suicide_move_is_illegal() -> None:
    board = create_board(9)
    for x, y in [(1, 0), (0, 1), (2, 1), (1, 2)]:
        board[y][x] = WHITE

    with pytest.raises(GoRuleError):
        GoRules(9).play_move(board, 1, 1, BLACK)


def test_self_capture_shape_is_legal_when_it_captures_enemy_stones() -> None:
    rules = GoRules(9)
    board = create_ko_start_board()
    after_black = rules.play_move(board, 1, 2, BLACK)

    result = rules.play_move(after_black.board, 1, 1, WHITE)

    assert result.board[2][1] == EMPTY
    assert result.board[1][1] == WHITE
    assert result.captured == [(1, 2)]


def test_simple_ko_cannot_immediately_restore_previous_position() -> None:
    rules = GoRules(9)
    board = create_ko_start_board()
    previous_hash = board_hash(board)
    after_black = rules.play_move(board, 1, 2, BLACK)

    with pytest.raises(GoRuleError):
        rules.play_move(after_black.board, 1, 1, WHITE, ko_banned_hash=previous_hash)


def test_ai_returns_legal_move_or_pass() -> None:
    board = create_board(9)
    rules = GoRules(9)

    result = GoAI(9).choose_move(board, WHITE, level="hard")

    assert result.move is None or rules.is_legal_move(board, result.move[0], result.move[1], WHITE)


def create_ko_start_board() -> list[list[int]]:
    board = create_board(9)
    board[1][1] = WHITE
    for x, y in [(1, 0), (0, 1), (2, 1)]:
        board[y][x] = BLACK
    for x, y in [(0, 2), (2, 2), (1, 3)]:
        board[y][x] = WHITE
    return board
