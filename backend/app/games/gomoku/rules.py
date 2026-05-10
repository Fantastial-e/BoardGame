from dataclasses import dataclass
from typing import Protocol

from app.games.gomoku.constants import DIRECTIONS, EMPTY, opponent

Board = list[list[int]]
Point = tuple[int, int]


@dataclass(frozen=True)
class RuleResult:
    winner: int | None = None
    winning_line: list[Point] | None = None
    is_draw: bool = False


class RuleSet(Protocol):
    """五子棋规则接口，后续可接入 Renju 禁手规则。"""

    def validate_move(self, board: Board, x: int, y: int, color: int) -> None:
        ...

    def check_result(self, board: Board, last_move: Point | None = None) -> RuleResult:
        ...


class GomokuRuleError(ValueError):
    """非法落子或规则错误。"""


class GomokuRules:
    """19x19 无禁手五子棋规则。"""

    def __init__(self, board_size: int = 19) -> None:
        self.board_size = board_size

    def validate_move(self, board: Board, x: int, y: int, color: int) -> None:
        if color not in (1, 2):
            raise GomokuRuleError("非法棋子颜色")
        if not in_bounds(board, x, y):
            raise GomokuRuleError("落子越界")
        if board[y][x] != EMPTY:
            raise GomokuRuleError("该交叉点已有棋子")

    def check_result(self, board: Board, last_move: Point | None = None) -> RuleResult:
        if last_move is not None:
            x, y = last_move
            if in_bounds(board, x, y) and board[y][x] != EMPTY:
                line = find_winning_line(board, x, y)
                if line:
                    return RuleResult(winner=board[y][x], winning_line=line)
        else:
            for y, row in enumerate(board):
                for x, color in enumerate(row):
                    if color != EMPTY:
                        line = find_winning_line(board, x, y)
                        if line:
                            return RuleResult(winner=color, winning_line=line)

        if all(cell != EMPTY for row in board for cell in row):
            return RuleResult(is_draw=True)
        return RuleResult()


class RenjuRules(GomokuRules):
    """禁手规则预留接口：当前仍沿用无禁手规则。"""

    def validate_move(self, board: Board, x: int, y: int, color: int) -> None:
        super().validate_move(board, x, y, color)
        # TODO: 后续实现黑棋三三、四四、长连等 Renju 禁手检测。


def create_board(size: int = 19) -> Board:
    return [[EMPTY for _ in range(size)] for _ in range(size)]


def in_bounds(board: Board, x: int, y: int) -> bool:
    return 0 <= y < len(board) and 0 <= x < len(board[y])


def find_winning_line(board: Board, x: int, y: int) -> list[Point]:
    """返回包含最后一手的连续五子或长连线路。"""
    color = board[y][x]
    if color == EMPTY:
        return []

    for dx, dy in DIRECTIONS:
        line = [(x, y)]

        nx, ny = x - dx, y - dy
        while in_bounds(board, nx, ny) and board[ny][nx] == color:
            line.insert(0, (nx, ny))
            nx -= dx
            ny -= dy

        nx, ny = x + dx, y + dy
        while in_bounds(board, nx, ny) and board[ny][nx] == color:
            line.append((nx, ny))
            nx += dx
            ny += dy

        if len(line) >= 5:
            return line

    return []


def would_win(board: Board, x: int, y: int, color: int) -> bool:
    if not in_bounds(board, x, y) or board[y][x] != EMPTY:
        return False
    board[y][x] = color
    try:
        return bool(find_winning_line(board, x, y))
    finally:
        board[y][x] = EMPTY


def has_neighbor(board: Board, x: int, y: int, radius: int = 2) -> bool:
    for ny in range(max(0, y - radius), min(len(board), y + radius + 1)):
        for nx in range(max(0, x - radius), min(len(board), x + radius + 1)):
            if nx == x and ny == y:
                continue
            if board[ny][nx] != EMPTY:
                return True
    return False


def all_empty_points(board: Board) -> list[Point]:
    return [
        (x, y)
        for y, row in enumerate(board)
        for x, cell in enumerate(row)
        if cell == EMPTY
    ]


def board_has_stone(board: Board) -> bool:
    return any(cell != EMPTY for row in board for cell in row)


def copy_board(board: Board) -> Board:
    return [row[:] for row in board]
