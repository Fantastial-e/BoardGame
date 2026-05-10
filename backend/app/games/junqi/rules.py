from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import random

from app.games.junqi.constants import (
    BLUE,
    BOARD_HEIGHT,
    BOARD_WIDTH,
    BOMB,
    CAMPS,
    ENGINEER,
    FLAG,
    HEADQUARTERS,
    LANDMINE,
    PIECE_LABELS,
    RANK_VALUES,
    RED,
    Piece,
    initial_piece_pool,
    is_movable_kind,
    is_ranked_kind,
    opponent_side,
    point_label,
)

Board = list[list[Piece | None]]
Point = tuple[int, int]
Edge = frozenset[Point]
ActionKind = str


@dataclass(frozen=True)
class JunqiAction:
    kind: ActionKind
    from_x: int | None = None
    from_y: int | None = None
    to_x: int | None = None
    to_y: int | None = None


@dataclass(frozen=True)
class CombatResult:
    attacker_removed: bool
    defender_removed: bool
    attacker_moves: bool
    winner_side: str | None = None
    note: str = ""


@dataclass(frozen=True)
class AppliedAction:
    action: JunqiAction
    piece: Piece | None
    captured: Piece | None
    extra_removed: Piece | None = None
    winner_side: str | None = None
    note: str = ""


class JunqiRuleError(ValueError):
    """非法翻棋军棋动作或棋局状态。"""


def in_bounds(x: int, y: int) -> bool:
    return 0 <= x < BOARD_WIDTH and 0 <= y < BOARD_HEIGHT


def create_empty_board() -> Board:
    return [[None for _ in range(BOARD_WIDTH)] for _ in range(BOARD_HEIGHT)]


def copy_board(board: Board) -> Board:
    return [[piece.copy() if piece else None for piece in row] for row in board]


def create_board(seed: int | None = None) -> Board:
    rng = random.Random(seed)
    pieces = initial_piece_pool(RED) + initial_piece_pool(BLUE)
    positions = [(x, y) for y in range(BOARD_HEIGHT) for x in range(BOARD_WIDTH) if (x, y) not in CAMPS]
    if len(pieces) != len(positions):
        raise RuntimeError("军棋棋子数量必须等于非行营可摆放点数量")
    rng.shuffle(pieces)
    board = create_empty_board()
    for (x, y), piece in zip(positions, pieces, strict=True):
        board[y][x] = piece
    return board


def cell_type(x: int, y: int) -> str:
    if (x, y) in CAMPS:
        return "camp"
    if (x, y) in HEADQUARTERS:
        return "headquarters"
    return "station"


def _edge(a: Point, b: Point) -> Edge:
    return frozenset((a, b))


def _add_segment_edges(edges: set[Edge], start: Point, end: Point) -> None:
    sx, sy = start
    ex, ey = end
    dx = 0 if ex == sx else (1 if ex > sx else -1)
    dy = 0 if ey == sy else (1 if ey > sy else -1)
    x, y = sx, sy
    while (x, y) != (ex, ey):
        nx, ny = x + dx, y + dy
        edges.add(_edge((x, y), (nx, ny)))
        x, y = nx, ny


def _build_road_edges() -> frozenset[Edge]:
    edges: set[Edge] = set()
    for y in range(BOARD_HEIGHT):
        for x in range(BOARD_WIDTH - 1):
            edges.add(_edge((x, y), (x + 1, y)))

    for x in range(BOARD_WIDTH):
        for y in range(BOARD_HEIGHT - 1):
            if y == 5 and x not in {0, 2, 4}:
                continue
            edges.add(_edge((x, y), (x, y + 1)))

    # 行营斜线。网上棋盘图通常把这些长斜线画过行营点；
    # 这里拆成相邻点边，保证行棋仍按一步一步经过交点校验。
    diagonal_segments = [
        ((0, 1), (4, 5)),
        ((0, 5), (4, 1)),
        ((0, 3), (2, 1)),
        ((0, 3), (2, 5)),
        ((2, 1), (4, 3)),
        ((2, 5), (4, 3)),
        ((0, 6), (4, 10)),
        ((0, 10), (4, 6)),
        ((0, 8), (2, 6)),
        ((0, 8), (2, 10)),
        ((2, 6), (4, 8)),
        ((2, 10), (4, 8)),
    ]
    for start, end in diagonal_segments:
        _add_segment_edges(edges, start, end)
    return frozenset(edges)


def _build_rail_edges() -> frozenset[Edge]:
    edges: set[Edge] = set()
    for y in (1, 5, 6, 10):
        for x in range(BOARD_WIDTH - 1):
            edges.add(_edge((x, y), (x + 1, y)))
    for x in (0, 4):
        for y in range(1, 10):
            edges.add(_edge((x, y), (x, y + 1)))
    return frozenset(edges)


ROAD_EDGES = _build_road_edges()
RAIL_EDGES = _build_rail_edges()
ROUTE_EDGES = frozenset(set(ROAD_EDGES) | set(RAIL_EDGES))


def route_neighbors(point: Point) -> list[Point]:
    result: list[Point] = []
    for edge in ROUTE_EDGES:
        if point not in edge:
            continue
        a, b = tuple(edge)
        result.append(b if a == point else a)
    return result


def rail_neighbors(point: Point) -> list[Point]:
    result: list[Point] = []
    for edge in RAIL_EDGES:
        if point not in edge:
            continue
        a, b = tuple(edge)
        result.append(b if a == point else a)
    return result


class JunqiRules:
    """翻棋军棋规则引擎。

    阵营确定由服务层处理：本项目采用“先手第一次翻出的棋子颜色即为先手阵营”。
    常见翻棋军棋还有“连续翻同色定阵营”“首翻归对方”等变体，此处选用最适合
    本地双人与人机首版稳定运行的单翻定阵营规则。
    """

    def validate_action(
        self,
        board: Board,
        action: JunqiAction,
        side: str | None,
        *,
        enforce_flag_mines: bool = True,
    ) -> None:
        if action.kind == "reveal":
            self.validate_reveal(board, action)
            return
        if side is None:
            raise JunqiRuleError("阵营尚未确定，只能先翻棋")
        if action.kind == "move":
            self.validate_move(board, action, side)
            return
        if action.kind == "attack":
            self.validate_attack(board, action, side, enforce_flag_mines=enforce_flag_mines)
            return
        raise JunqiRuleError("未知动作类型")

    def validate_reveal(self, board: Board, action: JunqiAction) -> None:
        x, y = self._require_to(action)
        piece = board[y][x]
        if piece is None:
            raise JunqiRuleError("该位置没有可翻开的棋子")
        if piece.revealed:
            raise JunqiRuleError("该棋子已经翻开")

    def validate_move(self, board: Board, action: JunqiAction, side: str) -> None:
        from_x, from_y, to_x, to_y = self._require_from_to(action)
        piece = self._source_piece(board, from_x, from_y, side)
        if not is_movable_kind(piece.kind):
            raise JunqiRuleError(f"{PIECE_LABELS[piece.kind]}不能移动")
        if board[to_y][to_x] is not None:
            raise JunqiRuleError("移动目标必须为空位")
        if not self.can_reach(board, (from_x, from_y), (to_x, to_y), piece.kind):
            raise JunqiRuleError("不符合军棋道路或铁路走法")

    def validate_attack(
        self,
        board: Board,
        action: JunqiAction,
        side: str,
        *,
        enforce_flag_mines: bool = True,
    ) -> None:
        from_x, from_y, to_x, to_y = self._require_from_to(action)
        attacker = self._source_piece(board, from_x, from_y, side)
        if not is_movable_kind(attacker.kind):
            raise JunqiRuleError(f"{PIECE_LABELS[attacker.kind]}不能攻击")
        defender = board[to_y][to_x]
        if defender is None:
            raise JunqiRuleError("攻击目标位置没有棋子")
        if not defender.revealed:
            raise JunqiRuleError("未翻开的棋子不能被直接攻击")
        if defender.side == side:
            raise JunqiRuleError("不能攻击己方棋子")
        if (to_x, to_y) in CAMPS:
            raise JunqiRuleError("行营中的棋子不能被攻击")
        if defender.kind == FLAG and enforce_flag_mines and self.landmine_count(board, defender.side) > 0:
            raise JunqiRuleError("必须先清除该方 3 枚地雷，才能夺取军旗")
        if defender.kind == LANDMINE and attacker.kind not in {ENGINEER, BOMB}:
            raise JunqiRuleError("只有工兵或炸弹可以排雷")
        if (
            is_ranked_kind(attacker.kind)
            and is_ranked_kind(defender.kind)
            and RANK_VALUES[attacker.kind] < RANK_VALUES[defender.kind]
        ):
            raise JunqiRuleError("小棋不能主动攻击大棋")
        if not self.can_reach(board, (from_x, from_y), (to_x, to_y), attacker.kind):
            raise JunqiRuleError("不符合军棋道路或铁路攻击路径")

    def apply_action(
        self,
        board: Board,
        action: JunqiAction,
        side: str | None,
        *,
        enforce_flag_mines: bool = True,
    ) -> AppliedAction:
        self.validate_action(board, action, side, enforce_flag_mines=enforce_flag_mines)
        if action.kind == "reveal":
            x, y = self._require_to(action)
            piece = board[y][x]
            if piece is None:
                raise JunqiRuleError("该位置没有可翻开的棋子")
            piece.revealed = True
            return AppliedAction(action=action, piece=piece.copy(), captured=None, note=f"翻开{PIECE_LABELS[piece.kind]}")

        if action.kind == "move":
            from_x, from_y, to_x, to_y = self._require_from_to(action)
            piece = board[from_y][from_x]
            board[to_y][to_x] = piece
            board[from_y][from_x] = None
            return AppliedAction(action=action, piece=piece.copy() if piece else None, captured=None, note="移动")

        from_x, from_y, to_x, to_y = self._require_from_to(action)
        attacker = board[from_y][from_x]
        defender = board[to_y][to_x]
        if attacker is None or defender is None:
            raise JunqiRuleError("攻击双方棋子不存在")
        result = self.resolve_combat(board, attacker, defender)
        moved_attacker = attacker.copy()
        captured = defender.copy()
        if result.attacker_removed:
            board[from_y][from_x] = None
        if result.defender_removed:
            board[to_y][to_x] = None
        if result.attacker_moves:
            board[to_y][to_x] = attacker
            board[from_y][from_x] = None
        return AppliedAction(
            action=action,
            piece=moved_attacker,
            captured=captured,
            extra_removed=moved_attacker if result.attacker_removed else None,
            winner_side=result.winner_side,
            note=result.note,
        )

    def resolve_combat(self, board: Board, attacker: Piece, defender: Piece) -> CombatResult:
        if defender.kind == FLAG:
            return CombatResult(False, True, True, attacker.side, "夺取军旗")
        if attacker.kind == BOMB or defender.kind == BOMB:
            return CombatResult(True, True, False, None, "炸弹同归于尽")
        if defender.kind == LANDMINE:
            if attacker.kind == ENGINEER:
                return CombatResult(False, True, True, None, "工兵排雷")
            return CombatResult(True, False, False, None, "攻击地雷阵亡")
        if not is_ranked_kind(attacker.kind) or not is_ranked_kind(defender.kind):
            raise JunqiRuleError("该棋子不能参与普通军衔战斗")
        attacker_rank = RANK_VALUES[attacker.kind]
        defender_rank = RANK_VALUES[defender.kind]
        if attacker_rank > defender_rank:
            return CombatResult(False, True, True, None, "大吃小")
        if attacker_rank == defender_rank:
            return CombatResult(True, True, False, None, "同级同归于尽")
        raise JunqiRuleError("小棋不能主动攻击大棋")

    def generate_legal_actions(self, board: Board, side: str | None, *, include_reveal: bool = True) -> list[JunqiAction]:
        actions: list[JunqiAction] = []
        if include_reveal:
            actions.extend(
                JunqiAction("reveal", to_x=x, to_y=y)
                for y, row in enumerate(board)
                for x, piece in enumerate(row)
                if piece is not None and not piece.revealed
            )
        if side is None:
            return actions

        for from_y, row in enumerate(board):
            for from_x, piece in enumerate(row):
                if piece is None or not piece.revealed or piece.side != side or not is_movable_kind(piece.kind):
                    continue
                for to_y in range(BOARD_HEIGHT):
                    for to_x in range(BOARD_WIDTH):
                        if (from_x, from_y) == (to_x, to_y):
                            continue
                        target = board[to_y][to_x]
                        kind = "move" if target is None else "attack"
                        action = JunqiAction(kind, from_x, from_y, to_x, to_y)
                        try:
                            self.validate_action(board, action, side)
                        except JunqiRuleError:
                            continue
                        actions.append(action)
        return actions

    def has_mobile_piece(self, board: Board, side: str) -> bool:
        return any(
            piece is not None and piece.side == side and is_movable_kind(piece.kind)
            for row in board
            for piece in row
        )

    def has_any_legal_action(self, board: Board, side: str) -> bool:
        return bool(self.generate_legal_actions(board, side))

    def landmine_count(self, board: Board, side: str) -> int:
        return sum(1 for row in board for piece in row if piece is not None and piece.side == side and piece.kind == LANDMINE)

    def can_reach(self, board: Board, source: Point, target: Point, piece_kind: str) -> bool:
        if source == target:
            return False
        if not in_bounds(*source) or not in_bounds(*target):
            return False
        if _edge(source, target) in ROUTE_EDGES:
            return True
        if piece_kind == ENGINEER:
            return self._engineer_rail_reachable(board, source, target)
        return self._straight_rail_reachable(board, source, target)

    def _straight_rail_reachable(self, board: Board, source: Point, target: Point) -> bool:
        sx, sy = source
        tx, ty = target
        if sx != tx and sy != ty:
            return False
        if not self._is_rail_point(source) or not self._is_rail_point(target):
            return False
        dx = 0 if sx == tx else (1 if tx > sx else -1)
        dy = 0 if sy == ty else (1 if ty > sy else -1)
        x, y = sx, sy
        while (x, y) != (tx, ty):
            nx, ny = x + dx, y + dy
            if _edge((x, y), (nx, ny)) not in RAIL_EDGES:
                return False
            if (nx, ny) != (tx, ty) and board[ny][nx] is not None:
                return False
            x, y = nx, ny
        return True

    def _engineer_rail_reachable(self, board: Board, source: Point, target: Point) -> bool:
        if not self._is_rail_point(source) or not self._is_rail_point(target):
            return False
        queue: deque[Point] = deque([source])
        seen = {source}
        while queue:
            point = queue.popleft()
            for nxt in rail_neighbors(point):
                if nxt in seen:
                    continue
                if nxt != target and board[nxt[1]][nxt[0]] is not None:
                    continue
                if nxt == target:
                    return True
                seen.add(nxt)
                queue.append(nxt)
        return False

    def _is_rail_point(self, point: Point) -> bool:
        return any(point in edge for edge in RAIL_EDGES)

    def _source_piece(self, board: Board, x: int, y: int, side: str) -> Piece:
        if not in_bounds(x, y):
            raise JunqiRuleError("起点越界")
        piece = board[y][x]
        if piece is None:
            raise JunqiRuleError("起点没有棋子")
        if not piece.revealed:
            raise JunqiRuleError("未翻开的棋子不能移动或攻击")
        if piece.side != side:
            raise JunqiRuleError("不能操作对方棋子")
        return piece

    def _require_to(self, action: JunqiAction) -> Point:
        if action.to_x is None or action.to_y is None or not in_bounds(action.to_x, action.to_y):
            raise JunqiRuleError("目标位置越界")
        return action.to_x, action.to_y

    def _require_from_to(self, action: JunqiAction) -> tuple[int, int, int, int]:
        if action.from_x is None or action.from_y is None or not in_bounds(action.from_x, action.from_y):
            raise JunqiRuleError("起点位置越界")
        to_x, to_y = self._require_to(action)
        return action.from_x, action.from_y, to_x, to_y


def action_text(action: JunqiAction) -> str:
    if action.kind == "reveal":
        return f"翻开 {point_label(action.to_x or 0, action.to_y or 0)}"
    if action.kind == "move":
        return f"{point_label(action.from_x or 0, action.from_y or 0)} -> {point_label(action.to_x or 0, action.to_y or 0)}"
    if action.kind == "attack":
        return f"{point_label(action.from_x or 0, action.from_y or 0)} x {point_label(action.to_x or 0, action.to_y or 0)}"
    return action.kind
