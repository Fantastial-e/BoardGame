import time

from app.games.go.ai import GoAI
from app.games.go.candidates import GoCandidateGenerator
from app.games.go.constants import BLACK, WHITE
from app.games.go.mcts import GoMCTS
from app.games.go.rules import GoRules, create_board


def test_ai_immediately_captures_stone_in_atari() -> None:
    board = create_board(9)
    board[1][1] = WHITE
    board[0][1] = BLACK
    board[1][0] = BLACK
    board[1][2] = BLACK

    result = GoAI(9, seed=1).choose_move(board, BLACK, level="normal")

    assert result.move == (1, 2)
    assert "提" in result.summary


def test_ai_rescues_own_large_group_in_atari() -> None:
    board = create_board(9)
    board[1][1] = WHITE
    board[2][1] = WHITE
    for x, y in [(0, 1), (1, 0), (2, 1), (0, 2), (2, 2)]:
        board[y][x] = BLACK

    result = GoAI(9, seed=1).choose_move(board, WHITE, level="normal")

    assert result.move == (1, 3)
    assert "救" in result.summary


def test_ai_avoids_obvious_self_atari_when_better_moves_exist() -> None:
    board = create_board(9)
    for x, y in [(0, 1), (1, 0), (2, 1)]:
        board[y][x] = WHITE
    board[5][5] = BLACK
    board[5][6] = WHITE

    result = GoAI(9, seed=2).choose_move(board, BLACK, level="normal")

    assert result.move != (1, 1)


def test_ai_connects_two_friendly_groups() -> None:
    board = create_board(9)
    board[2][1] = WHITE
    board[2][3] = WHITE
    board[1][2] = BLACK
    board[3][2] = BLACK

    result = GoAI(9, seed=3).choose_move(board, WHITE, level="normal")

    assert result.move == (2, 2)
    assert "连接" in result.summary


def test_ai_cuts_two_enemy_groups() -> None:
    board = create_board(9)
    board[1][2] = WHITE
    board[3][2] = WHITE
    board[2][1] = BLACK
    board[2][3] = BLACK

    result = GoAI(9, seed=4).choose_move(board, BLACK, level="normal")

    assert result.move == (2, 2)
    assert "切断" in result.summary or "连接" in result.summary


def test_ai_plays_reasonable_19x19_opening_point() -> None:
    board = create_board(19)
    expected = set(GoCandidateGenerator(19).generate(board, BLACK, limit=13))

    result = GoAI(19, seed=5).choose_move(board, BLACK, level="hard")

    assert result.move in expected


def test_hard_ai_returns_legal_move_within_time_budget() -> None:
    board = create_board(9)
    board[4][4] = BLACK
    start = time.monotonic()

    result = GoAI(9, seed=6).choose_move(board, WHITE, level="hard")

    elapsed = time.monotonic() - start
    assert elapsed < 1.2
    assert result.move is None or GoRules(9).is_legal_move(board, result.move[0], result.move[1], WHITE)


def test_mcts_is_stable_with_fixed_seed_and_node_budget() -> None:
    board = create_board(9)
    board[4][4] = BLACK
    candidates = GoCandidateGenerator(9).generate(board, WHITE, limit=10)

    first = GoMCTS(9, seed=7).search(board, WHITE, candidates, time_limit_seconds=5, max_nodes=24)
    second = GoMCTS(9, seed=7).search(board, WHITE, candidates, time_limit_seconds=5, max_nodes=24)

    assert first is not None
    assert second is not None
    assert first.move == second.move
