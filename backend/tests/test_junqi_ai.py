import time
from collections import Counter

from app.games.junqi.ai import JunqiAI
from app.games.junqi.constants import BLUE, BOMB, COMMANDER, COMPANY_COMMANDER, ENGINEER, LANDMINE, RED, Piece
from app.games.junqi.rules import JunqiRules, create_empty_board


def revealed(side: str, kind: str) -> Piece:
    return Piece(side=side, kind=kind, revealed=True)


def test_ai_prefers_obvious_high_value_capture() -> None:
    board = create_empty_board()
    board[1][0] = revealed(BLUE, COMMANDER)
    board[2][0] = revealed(RED, COMPANY_COMMANDER)

    result = JunqiAI(seed=1).choose_action(board, BLUE, Counter(), time_limit_seconds=0.2)

    assert result.action.kind == "attack"
    assert (result.action.from_x, result.action.from_y, result.action.to_x, result.action.to_y) == (0, 1, 0, 2)


def test_ai_avoids_wasting_bomb_on_low_value_piece_when_it_can_move() -> None:
    board = create_empty_board()
    board[1][0] = revealed(BLUE, BOMB)
    board[2][0] = revealed(RED, ENGINEER)
    board[10][4] = revealed(RED, COMPANY_COMMANDER)

    result = JunqiAI(seed=2).choose_action(board, BLUE, Counter(), time_limit_seconds=0.2)

    assert not (
        result.action.kind == "attack"
        and (result.action.from_x, result.action.from_y, result.action.to_x, result.action.to_y) == (0, 1, 0, 2)
    )


def test_ai_uses_bomb_for_high_value_exchange() -> None:
    board = create_empty_board()
    board[1][0] = revealed(BLUE, BOMB)
    board[2][0] = revealed(RED, COMMANDER)

    result = JunqiAI(seed=3).choose_action(board, BLUE, Counter(), time_limit_seconds=0.2)

    assert result.action.kind == "attack"
    assert (result.action.to_x, result.action.to_y) == (0, 2)


def test_ai_values_engineer_defusing_landmine() -> None:
    board = create_empty_board()
    board[1][0] = revealed(BLUE, ENGINEER)
    board[2][0] = revealed(RED, LANDMINE)

    result = JunqiAI(seed=4).choose_action(board, BLUE, Counter(), time_limit_seconds=0.2)

    assert result.action.kind == "attack"
    assert (result.action.to_x, result.action.to_y) == (0, 2)


def test_ai_returns_legal_action_and_respects_time_limit() -> None:
    board = create_empty_board()
    board[1][0] = revealed(BLUE, COMMANDER)
    board[0][0] = Piece(RED, COMMANDER, revealed=False)
    board[0][1] = Piece(RED, COMPANY_COMMANDER, revealed=False)
    start = time.monotonic()

    result = JunqiAI(seed=5).choose_action(board, BLUE, Counter(), time_limit_seconds=0.2)
    elapsed = time.monotonic() - start

    JunqiRules().validate_action(board, result.action, BLUE)
    assert result.action.kind in {"reveal", "move", "attack"}
    assert elapsed < 1.0
