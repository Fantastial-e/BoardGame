import pytest

from app.games.xiangqi.constants import (
    BLACK,
    CANNON,
    CHARIOT,
    ELEPHANT,
    GENERAL,
    HORSE,
    RED,
    SOLDIER,
    make_piece,
)
from app.games.xiangqi.rules import XiangqiMove, XiangqiRuleError, XiangqiRules, create_empty_board


def board_with_generals() -> list[list[str | None]]:
    board = create_empty_board()
    board[0][3] = make_piece(BLACK, GENERAL)
    board[9][5] = make_piece(RED, GENERAL)
    return board


def test_chariot_moves_in_straight_clear_line() -> None:
    board = board_with_generals()
    rules = XiangqiRules()
    board[9][0] = make_piece(RED, CHARIOT)

    rules.validate_move(board, XiangqiMove(0, 9, 0, 5), RED)

    board[7][0] = make_piece(BLACK, SOLDIER)
    with pytest.raises(XiangqiRuleError):
        rules.validate_move(board, XiangqiMove(0, 9, 0, 5), RED)


def test_horse_leg_blocks_l_shape_move() -> None:
    board = board_with_generals()
    rules = XiangqiRules()
    board[9][1] = make_piece(RED, HORSE)

    rules.validate_move(board, XiangqiMove(1, 9, 2, 7), RED)

    board[8][1] = make_piece(RED, SOLDIER)
    with pytest.raises(XiangqiRuleError):
        rules.validate_move(board, XiangqiMove(1, 9, 2, 7), RED)


def test_elephant_cannot_cross_river() -> None:
    board = board_with_generals()
    rules = XiangqiRules()
    board[5][2] = make_piece(RED, ELEPHANT)

    with pytest.raises(XiangqiRuleError):
        rules.validate_move(board, XiangqiMove(2, 5, 4, 3), RED)


def test_cannon_capture_requires_exactly_one_screen() -> None:
    board = board_with_generals()
    rules = XiangqiRules()
    board[7][1] = make_piece(RED, CANNON)
    board[0][1] = make_piece(BLACK, HORSE)

    with pytest.raises(XiangqiRuleError):
        rules.validate_move(board, XiangqiMove(1, 7, 1, 0), RED)

    board[4][1] = make_piece(RED, SOLDIER)
    rules.validate_move(board, XiangqiMove(1, 7, 1, 0), RED)

    board[3][1] = make_piece(BLACK, SOLDIER)
    with pytest.raises(XiangqiRuleError):
        rules.validate_move(board, XiangqiMove(1, 7, 1, 0), RED)


def test_soldier_moves_before_and_after_crossing_river() -> None:
    rules = XiangqiRules()
    board = board_with_generals()
    board[6][0] = make_piece(RED, SOLDIER)

    rules.validate_move(board, XiangqiMove(0, 6, 0, 5), RED)
    with pytest.raises(XiangqiRuleError):
        rules.validate_move(board, XiangqiMove(0, 6, 1, 6), RED)

    board = board_with_generals()
    board[4][2] = make_piece(RED, SOLDIER)
    rules.validate_move(board, XiangqiMove(2, 4, 3, 4), RED)
    with pytest.raises(XiangqiRuleError):
        rules.validate_move(board, XiangqiMove(2, 4, 2, 5), RED)


def test_generals_may_not_face_each_other() -> None:
    board = create_empty_board()
    rules = XiangqiRules()
    board[0][4] = make_piece(BLACK, GENERAL)
    board[9][4] = make_piece(RED, GENERAL)
    board[5][4] = make_piece(RED, CHARIOT)

    with pytest.raises(XiangqiRuleError):
        rules.validate_move(board, XiangqiMove(4, 5, 3, 5), RED)


def test_cannot_capture_own_piece() -> None:
    board = board_with_generals()
    rules = XiangqiRules()
    board[9][0] = make_piece(RED, CHARIOT)
    board[5][0] = make_piece(RED, SOLDIER)

    with pytest.raises(XiangqiRuleError):
        rules.validate_move(board, XiangqiMove(0, 9, 0, 5), RED)


def test_local_rules_can_skip_must_escape_check_filter() -> None:
    board = create_empty_board()
    rules = XiangqiRules()
    board[0][4] = make_piece(BLACK, GENERAL)
    board[9][4] = make_piece(RED, GENERAL)
    board[5][4] = make_piece(RED, CHARIOT)
    board[0][0] = make_piece(BLACK, CHARIOT)
    move = XiangqiMove(0, 0, 0, 1)

    with pytest.raises(XiangqiRuleError):
        rules.validate_move(board, move, BLACK)

    rules.validate_move(board, move, BLACK, enforce_king_safety=False)
    assert move not in rules.generate_legal_moves(board, BLACK)
    assert move in rules.generate_legal_moves(board, BLACK, enforce_king_safety=False)
