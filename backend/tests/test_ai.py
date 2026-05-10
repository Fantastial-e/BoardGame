from app.games.gomoku.constants import BLACK, WHITE
from app.games.gomoku.expert_ai import ExpertAI
from app.games.gomoku.rules import create_board, would_win


def test_ai_takes_immediate_win() -> None:
    board = create_board(19)
    board[9][4] = BLACK
    for x in range(5, 9):
        board[9][x] = WHITE

    result = ExpertAI().choose_move(board, WHITE, time_limit_seconds=0.5, max_depth=1)

    assert result.move == (9, 9)
    assert would_win(board, result.move[0], result.move[1], WHITE)


def test_ai_blocks_player_immediate_win() -> None:
    board = create_board(19)
    board[9][4] = WHITE
    for x in range(5, 9):
        board[9][x] = BLACK

    result = ExpertAI().choose_move(board, WHITE, time_limit_seconds=0.5, max_depth=1)

    assert result.move == (9, 9)
