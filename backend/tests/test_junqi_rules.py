import pytest

from app.games.junqi.constants import (
    BLUE,
    BOMB,
    CAMPS,
    COMMANDER,
    COMPANY_COMMANDER,
    ENGINEER,
    FLAG,
    LANDMINE,
    RED,
    Piece,
)
from app.games.junqi.rules import JunqiAction, JunqiRuleError, JunqiRules, create_board, create_empty_board


def revealed(side: str, kind: str) -> Piece:
    return Piece(side=side, kind=kind, revealed=True)


def test_opening_board_has_50_hidden_pieces_outside_camps() -> None:
    board = create_board(seed=7)
    pieces = [(x, y, piece) for y, row in enumerate(board) for x, piece in enumerate(row) if piece is not None]

    assert len(pieces) == 50
    assert all(not piece.revealed for _, _, piece in pieces)
    assert all((x, y) not in CAMPS for x, y, _ in pieces)


def test_reveal_marks_piece_as_visible() -> None:
    board = create_board(seed=3)
    rules = JunqiRules()
    action = rules.generate_legal_actions(board, None)[0]

    applied = rules.apply_action(board, action, None)

    assert applied.piece is not None
    assert board[action.to_y][action.to_x].revealed is True  # type: ignore[index]


def test_unrevealed_piece_cannot_move_or_be_attacked() -> None:
    board = create_empty_board()
    rules = JunqiRules()
    board[1][0] = Piece(RED, COMPANY_COMMANDER, revealed=False)
    board[2][0] = revealed(BLUE, COMPANY_COMMANDER)

    with pytest.raises(JunqiRuleError):
        rules.validate_move(board, JunqiAction("move", 0, 1, 0, 2), RED)

    board[1][0] = revealed(RED, COMPANY_COMMANDER)
    board[2][0] = Piece(BLUE, COMPANY_COMMANDER, revealed=False)
    with pytest.raises(JunqiRuleError):
        rules.validate_attack(board, JunqiAction("attack", 0, 1, 0, 2), RED)


def test_flag_and_landmine_cannot_move() -> None:
    board = create_empty_board()
    rules = JunqiRules()
    board[1][0] = revealed(RED, FLAG)
    board[2][0] = revealed(RED, LANDMINE)

    with pytest.raises(JunqiRuleError):
        rules.validate_move(board, JunqiAction("move", 0, 1, 0, 0), RED)
    with pytest.raises(JunqiRuleError):
        rules.validate_move(board, JunqiAction("move", 0, 2, 0, 3), RED)


def test_road_allows_one_step_move() -> None:
    board = create_empty_board()
    rules = JunqiRules()
    board[1][2] = revealed(RED, COMPANY_COMMANDER)

    rules.validate_move(board, JunqiAction("move", 2, 1, 2, 2), RED)


def test_railway_allows_clear_straight_multi_step_and_rejects_blocked_path() -> None:
    board = create_empty_board()
    rules = JunqiRules()
    board[1][0] = revealed(RED, COMPANY_COMMANDER)

    rules.validate_move(board, JunqiAction("move", 0, 1, 0, 5), RED)

    board[3][0] = revealed(BLUE, COMPANY_COMMANDER)
    with pytest.raises(JunqiRuleError):
        rules.validate_move(board, JunqiAction("move", 0, 1, 0, 5), RED)


def test_only_engineer_can_turn_on_railway() -> None:
    board = create_empty_board()
    rules = JunqiRules()
    board[1][0] = revealed(RED, ENGINEER)

    rules.validate_move(board, JunqiAction("move", 0, 1, 4, 5), RED)

    board[1][0] = revealed(RED, COMPANY_COMMANDER)
    with pytest.raises(JunqiRuleError):
        rules.validate_move(board, JunqiAction("move", 0, 1, 4, 5), RED)


def test_bomb_trades_with_any_piece() -> None:
    board = create_empty_board()
    rules = JunqiRules()
    board[1][0] = revealed(RED, BOMB)
    board[2][0] = revealed(BLUE, COMMANDER)

    applied = rules.apply_action(board, JunqiAction("attack", 0, 1, 0, 2), RED)

    assert applied.captured is not None and applied.captured.kind == COMMANDER
    assert applied.extra_removed is not None and applied.extra_removed.kind == BOMB
    assert board[1][0] is None
    assert board[2][0] is None


def test_engineer_defuses_landmine_and_moves_into_target() -> None:
    board = create_empty_board()
    rules = JunqiRules()
    board[1][0] = revealed(RED, ENGINEER)
    board[2][0] = revealed(BLUE, LANDMINE)

    rules.apply_action(board, JunqiAction("attack", 0, 1, 0, 2), RED)

    assert board[1][0] is None
    assert board[2][0] is not None
    assert board[2][0].kind == ENGINEER


def test_ranked_combat_and_equal_rank_trade() -> None:
    board = create_empty_board()
    rules = JunqiRules()
    board[1][0] = revealed(RED, COMMANDER)
    board[2][0] = revealed(BLUE, COMPANY_COMMANDER)

    rules.apply_action(board, JunqiAction("attack", 0, 1, 0, 2), RED)
    assert board[2][0] is not None and board[2][0].side == RED

    board = create_empty_board()
    board[1][0] = revealed(RED, COMPANY_COMMANDER)
    board[2][0] = revealed(BLUE, COMPANY_COMMANDER)
    rules.apply_action(board, JunqiAction("attack", 0, 1, 0, 2), RED)
    assert board[1][0] is None
    assert board[2][0] is None


def test_flag_capture_requires_all_landmines_removed() -> None:
    board = create_empty_board()
    rules = JunqiRules()
    board[1][0] = revealed(RED, COMMANDER)
    board[2][0] = revealed(BLUE, FLAG)
    board[4][0] = revealed(BLUE, LANDMINE)

    with pytest.raises(JunqiRuleError):
        rules.validate_attack(board, JunqiAction("attack", 0, 1, 0, 2), RED)

    board[4][0] = None
    applied = rules.apply_action(board, JunqiAction("attack", 0, 1, 0, 2), RED)
    assert applied.winner_side == RED
