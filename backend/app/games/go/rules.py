from __future__ import annotations

from dataclasses import dataclass
from collections import deque

from app.games.go.constants import BLACK, COLOR_TO_NAME, DIRECTIONS, EMPTY, WHITE, opponent

Board = list[list[int]]
Point = tuple[int, int]


class GoRuleError(ValueError):
    """非法落子或围棋规则错误。"""


@dataclass(frozen=True)
class GoMoveResult:
    board: Board
    captured: list[Point]
    board_hash: str


@dataclass(frozen=True)
class GoScoreResult:
    black_stones: int
    white_stones: int
    black_captures: int
    white_captures: int
    black_territory: int
    white_territory: int
    neutral_points: int
    black_score: int
    white_score: int
    winner: int | str


def create_board(size: int = 19) -> Board:
    return [[EMPTY for _ in range(size)] for _ in range(size)]


def copy_board(board: Board) -> Board:
    return [row[:] for row in board]


def in_bounds(board: Board, x: int, y: int) -> bool:
    return 0 <= y < len(board) and 0 <= x < len(board[y])


def board_hash(board: Board) -> str:
    return "/".join("".join(str(cell) for cell in row) for row in board)


def neighbors(board: Board, x: int, y: int) -> list[Point]:
    return [
        (x + dx, y + dy)
        for dx, dy in DIRECTIONS
        if in_bounds(board, x + dx, y + dy)
    ]


def collect_group(board: Board, x: int, y: int) -> set[Point]:
    if not in_bounds(board, x, y) or board[y][x] == EMPTY:
        return set()

    color = board[y][x]
    group: set[Point] = set()
    queue: deque[Point] = deque([(x, y)])
    while queue:
        point = queue.popleft()
        if point in group:
            continue
        group.add(point)
        px, py = point
        for nx, ny in neighbors(board, px, py):
            if board[ny][nx] == color and (nx, ny) not in group:
                queue.append((nx, ny))
    return group


def group_liberties(board: Board, group: set[Point]) -> set[Point]:
    liberties: set[Point] = set()
    for x, y in group:
        for nx, ny in neighbors(board, x, y):
            if board[ny][nx] == EMPTY:
                liberties.add((nx, ny))
    return liberties


class GoRules:
    """基础围棋规则。

    当前实现覆盖落子、连通棋块、气、提子、自杀禁手和简单打劫。
    简单打劫由 service 传入上一手之前的禁回局面 hash，只禁止立即回提。
    """

    def __init__(self, board_size: int = 19) -> None:
        self.board_size = board_size

    def play_move(
        self,
        board: Board,
        x: int,
        y: int,
        color: int,
        ko_banned_hash: str | None = None,
    ) -> GoMoveResult:
        self.validate_basic_move(board, x, y, color)

        next_board = copy_board(board)
        next_board[y][x] = color
        enemy = opponent(color)
        captured: list[Point] = []
        checked_enemy_groups: set[Point] = set()

        for nx, ny in neighbors(next_board, x, y):
            if next_board[ny][nx] != enemy or (nx, ny) in checked_enemy_groups:
                continue
            group = collect_group(next_board, nx, ny)
            checked_enemy_groups.update(group)
            if not group_liberties(next_board, group):
                for gx, gy in group:
                    next_board[gy][gx] = EMPTY
                captured.extend(sorted(group))

        own_group = collect_group(next_board, x, y)
        if not group_liberties(next_board, own_group) and not captured:
            raise GoRuleError("该手为自杀手，不能落子")

        next_hash = board_hash(next_board)
        if ko_banned_hash is not None and next_hash == ko_banned_hash:
            raise GoRuleError("打劫规则：不能立即回到上一手之前的局面")

        return GoMoveResult(board=next_board, captured=captured, board_hash=next_hash)

    def validate_basic_move(self, board: Board, x: int, y: int, color: int) -> None:
        if color not in (BLACK, WHITE):
            raise GoRuleError("非法棋子颜色")
        if len(board) != self.board_size or any(len(row) != self.board_size for row in board):
            raise GoRuleError("棋盘尺寸不匹配")
        if not in_bounds(board, x, y):
            raise GoRuleError("落子越界")
        if board[y][x] != EMPTY:
            raise GoRuleError("该交叉点已有棋子")

    def is_legal_move(
        self,
        board: Board,
        x: int,
        y: int,
        color: int,
        ko_banned_hash: str | None = None,
    ) -> bool:
        try:
            self.play_move(board, x, y, color, ko_banned_hash=ko_banned_hash)
        except GoRuleError:
            return False
        return True

    def legal_moves(self, board: Board, color: int, ko_banned_hash: str | None = None) -> list[Point]:
        return [
            (x, y)
            for y, row in enumerate(board)
            for x, cell in enumerate(row)
            if cell == EMPTY and self.is_legal_move(board, x, y, color, ko_banned_hash=ko_banned_hash)
        ]

    def estimate_score(self, board: Board, black_captures: int, white_captures: int) -> GoScoreResult:
        """第一版简化计分。

        这里使用“盘上棋子数 + 提子数 + 被单一颜色包围的空点”估算胜负。
        后续可以在这个接口替换为中国规则/日本规则的精确数目算法。
        """

        black_stones = sum(cell == BLACK for row in board for cell in row)
        white_stones = sum(cell == WHITE for row in board for cell in row)
        black_territory = 0
        white_territory = 0
        neutral_points = 0
        visited: set[Point] = set()

        for y, row in enumerate(board):
            for x, cell in enumerate(row):
                if cell != EMPTY or (x, y) in visited:
                    continue
                region, bordering_colors = self._empty_region(board, x, y)
                visited.update(region)
                if bordering_colors == {BLACK}:
                    black_territory += len(region)
                elif bordering_colors == {WHITE}:
                    white_territory += len(region)
                else:
                    neutral_points += len(region)

        black_score = black_stones + black_captures + black_territory
        white_score = white_stones + white_captures + white_territory
        if black_score > white_score:
            winner: int | str = BLACK
        elif white_score > black_score:
            winner = WHITE
        else:
            winner = "draw"

        return GoScoreResult(
            black_stones=black_stones,
            white_stones=white_stones,
            black_captures=black_captures,
            white_captures=white_captures,
            black_territory=black_territory,
            white_territory=white_territory,
            neutral_points=neutral_points,
            black_score=black_score,
            white_score=white_score,
            winner=winner,
        )

    def _empty_region(self, board: Board, x: int, y: int) -> tuple[set[Point], set[int]]:
        region: set[Point] = set()
        bordering_colors: set[int] = set()
        queue: deque[Point] = deque([(x, y)])
        while queue:
            point = queue.popleft()
            if point in region:
                continue
            region.add(point)
            px, py = point
            for nx, ny in neighbors(board, px, py):
                cell = board[ny][nx]
                if cell == EMPTY and (nx, ny) not in region:
                    queue.append((nx, ny))
                elif cell in (BLACK, WHITE):
                    bordering_colors.add(cell)
        return region, bordering_colors


def color_name(color: int | str | None) -> str | None:
    if color in COLOR_TO_NAME:
        return COLOR_TO_NAME[color]  # type: ignore[index]
    if color == "draw":
        return "draw"
    return None
