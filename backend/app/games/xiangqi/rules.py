from __future__ import annotations

from dataclasses import dataclass

from app.games.xiangqi.constants import (
    ADVISOR,
    BLACK,
    BOARD_HEIGHT,
    BOARD_WIDTH,
    CANNON,
    CHARIOT,
    ELEPHANT,
    EMPTY,
    GENERAL,
    HORSE,
    RED,
    SOLDIER,
    make_piece,
    opponent,
    piece_kind,
    piece_side,
)

Board = list[list[str | None]]
Point = tuple[int, int]


@dataclass(frozen=True)
class XiangqiMove:
    from_x: int
    from_y: int
    to_x: int
    to_y: int


class XiangqiRuleError(ValueError):
    """非法走法或棋局状态错误。"""


def create_board() -> Board:
    board: Board = [[EMPTY for _ in range(BOARD_WIDTH)] for _ in range(BOARD_HEIGHT)]
    black_back = [CHARIOT, HORSE, ELEPHANT, ADVISOR, GENERAL, ADVISOR, ELEPHANT, HORSE, CHARIOT]
    red_back = [CHARIOT, HORSE, ELEPHANT, ADVISOR, GENERAL, ADVISOR, ELEPHANT, HORSE, CHARIOT]

    for x, kind in enumerate(black_back):
        board[0][x] = make_piece(BLACK, kind)
    board[2][1] = make_piece(BLACK, CANNON)
    board[2][7] = make_piece(BLACK, CANNON)
    for x in (0, 2, 4, 6, 8):
        board[3][x] = make_piece(BLACK, SOLDIER)

    for x, kind in enumerate(red_back):
        board[9][x] = make_piece(RED, kind)
    board[7][1] = make_piece(RED, CANNON)
    board[7][7] = make_piece(RED, CANNON)
    for x in (0, 2, 4, 6, 8):
        board[6][x] = make_piece(RED, SOLDIER)
    return board


def create_empty_board() -> Board:
    return [[EMPTY for _ in range(BOARD_WIDTH)] for _ in range(BOARD_HEIGHT)]


def copy_board(board: Board) -> Board:
    return [row[:] for row in board]


def in_bounds(x: int, y: int) -> bool:
    return 0 <= x < BOARD_WIDTH and 0 <= y < BOARD_HEIGHT


def palace_contains(side: str, x: int, y: int) -> bool:
    if not 3 <= x <= 5:
        return False
    if side == BLACK:
        return 0 <= y <= 2
    return 7 <= y <= 9


def has_crossed_river(side: str, y: int) -> bool:
    return y <= 4 if side == RED else y >= 5


class XiangqiRules:
    """基础中国象棋规则。

    本类只处理单局规则，不保存对局历史。长将、长捉等需要历史的规则可在服务层扩展。
    """

    def validate_move(
        self,
        board: Board,
        move: XiangqiMove,
        side: str,
        enforce_king_safety: bool = True,
    ) -> None:
        if not in_bounds(move.from_x, move.from_y) or not in_bounds(move.to_x, move.to_y):
            raise XiangqiRuleError("走法越界")

        piece = board[move.from_y][move.from_x]
        if piece is None:
            raise XiangqiRuleError("起点没有棋子")
        if piece_side(piece) != side:
            raise XiangqiRuleError("不能移动对方棋子")

        target = board[move.to_y][move.to_x]
        if target is not None and piece_side(target) == side:
            raise XiangqiRuleError("不能吃己方棋子")

        if not self.is_raw_legal_move(board, move, side):
            raise XiangqiRuleError("不符合该棋子的走法规则")

        if enforce_king_safety:
            captured = apply_move(board, move)
            try:
                if self.is_in_check(board, side):
                    raise XiangqiRuleError("该走法会使己方将帅处于被将军状态")
            finally:
                undo_move(board, move, captured)

    def is_raw_legal_move(self, board: Board, move: XiangqiMove, side: str) -> bool:
        piece = board[move.from_y][move.from_x]
        if piece is None or piece_side(piece) != side:
            return False
        target = board[move.to_y][move.to_x]
        if target is not None and piece_side(target) == side:
            return False

        kind = piece_kind(piece)
        dx = move.to_x - move.from_x
        dy = move.to_y - move.from_y

        if kind == CHARIOT:
            return self._is_straight_clear(board, move) and (dx == 0 or dy == 0)
        if kind == HORSE:
            return self._is_horse_move(board, move)
        if kind == ELEPHANT:
            return self._is_elephant_move(board, move, side)
        if kind == ADVISOR:
            return abs(dx) == 1 and abs(dy) == 1 and palace_contains(side, move.to_x, move.to_y)
        if kind == GENERAL:
            return self._is_general_move(board, move, side)
        if kind == CANNON:
            return self._is_cannon_move(board, move)
        if kind == SOLDIER:
            return self._is_soldier_move(move, side)
        return False

    def generate_legal_moves(
        self,
        board: Board,
        side: str,
        enforce_king_safety: bool = True,
    ) -> list[XiangqiMove]:
        moves: list[XiangqiMove] = []
        if enforce_king_safety and find_general(board, side) is None:
            return moves

        for from_y, row in enumerate(board):
            for from_x, piece in enumerate(row):
                if piece is None or piece_side(piece) != side:
                    continue
                for to_y in range(BOARD_HEIGHT):
                    for to_x in range(BOARD_WIDTH):
                        move = XiangqiMove(from_x, from_y, to_x, to_y)
                        if not self.is_raw_legal_move(board, move, side):
                            continue
                        if not enforce_king_safety:
                            moves.append(move)
                            continue
                        captured = apply_move(board, move)
                        try:
                            if not self.is_in_check(board, side):
                                moves.append(move)
                        finally:
                            undo_move(board, move, captured)
        return moves

    def is_in_check(self, board: Board, side: str) -> bool:
        general = find_general(board, side)
        if general is None:
            return True

        enemy = opponent(side)
        gx, gy = general
        for y, row in enumerate(board):
            for x, piece in enumerate(row):
                if piece is None or piece_side(piece) != enemy:
                    continue
                if self.can_attack(board, XiangqiMove(x, y, gx, gy), enemy):
                    return True
        return False

    def is_checkmate(self, board: Board, side: str) -> bool:
        return self.is_in_check(board, side) and not self.generate_legal_moves(board, side)

    def can_attack(self, board: Board, move: XiangqiMove, side: str) -> bool:
        if not in_bounds(move.from_x, move.from_y) or not in_bounds(move.to_x, move.to_y):
            return False
        piece = board[move.from_y][move.from_x]
        if piece is None or piece_side(piece) != side:
            return False
        kind = piece_kind(piece)
        if kind == CANNON:
            return self._screen_count(board, move) == 1 and self._same_line(move)
        if kind == GENERAL:
            return self._is_general_move(board, move, side)
        return self.is_raw_legal_move(board, move, side)

    def _is_straight_clear(self, board: Board, move: XiangqiMove) -> bool:
        if not self._same_line(move):
            return False
        return self._screen_count(board, move) == 0

    def _same_line(self, move: XiangqiMove) -> bool:
        return move.from_x == move.to_x or move.from_y == move.to_y

    def _screen_count(self, board: Board, move: XiangqiMove) -> int:
        if not self._same_line(move):
            return -1
        count = 0
        step_x = sign(move.to_x - move.from_x)
        step_y = sign(move.to_y - move.from_y)
        x = move.from_x + step_x
        y = move.from_y + step_y
        while (x, y) != (move.to_x, move.to_y):
            if board[y][x] is not None:
                count += 1
            x += step_x
            y += step_y
        return count

    def _is_horse_move(self, board: Board, move: XiangqiMove) -> bool:
        dx = move.to_x - move.from_x
        dy = move.to_y - move.from_y
        if (abs(dx), abs(dy)) not in ((1, 2), (2, 1)):
            return False
        # 蹩马腿：横向走两格时检查横向相邻点，纵向走两格时检查纵向相邻点。
        leg_x = move.from_x + sign(dx) if abs(dx) == 2 else move.from_x
        leg_y = move.from_y if abs(dx) == 2 else move.from_y + sign(dy)
        return board[leg_y][leg_x] is None

    def _is_elephant_move(self, board: Board, move: XiangqiMove, side: str) -> bool:
        dx = move.to_x - move.from_x
        dy = move.to_y - move.from_y
        if abs(dx) != 2 or abs(dy) != 2:
            return False
        # 象/相不能过河：红方只能停在 y>=5，黑方只能停在 y<=4。
        if side == RED and move.to_y < 5:
            return False
        if side == BLACK and move.to_y > 4:
            return False
        # 塞象眼：田字中心点有棋子时不能走。
        eye_x = move.from_x + sign(dx)
        eye_y = move.from_y + sign(dy)
        return board[eye_y][eye_x] is None

    def _is_general_move(self, board: Board, move: XiangqiMove, side: str) -> bool:
        dx = move.to_x - move.from_x
        dy = move.to_y - move.from_y
        target = board[move.to_y][move.to_x]
        if (
            target is not None
            and piece_kind(target) == GENERAL
            and move.from_x == move.to_x
            and self._screen_count(board, move) == 0
        ):
            return True
        return abs(dx) + abs(dy) == 1 and palace_contains(side, move.to_x, move.to_y)

    def _is_cannon_move(self, board: Board, move: XiangqiMove) -> bool:
        if not self._same_line(move):
            return False
        screens = self._screen_count(board, move)
        target = board[move.to_y][move.to_x]
        # 炮不吃子时没有炮架，吃子时必须且只能隔一个棋子。
        return screens == 0 if target is None else screens == 1

    def _is_soldier_move(self, move: XiangqiMove, side: str) -> bool:
        dx = move.to_x - move.from_x
        dy = move.to_y - move.from_y
        forward = -1 if side == RED else 1
        if dx == 0 and dy == forward:
            return True
        return has_crossed_river(side, move.from_y) and abs(dx) == 1 and dy == 0


def find_general(board: Board, side: str) -> Point | None:
    target = make_piece(side, GENERAL)
    for y, row in enumerate(board):
        for x, piece in enumerate(row):
            if piece == target:
                return (x, y)
    return None


def apply_move(board: Board, move: XiangqiMove) -> str | None:
    piece = board[move.from_y][move.from_x]
    captured = board[move.to_y][move.to_x]
    board[move.to_y][move.to_x] = piece
    board[move.from_y][move.from_x] = None
    return captured


def undo_move(board: Board, move: XiangqiMove, captured: str | None) -> None:
    piece = board[move.to_y][move.to_x]
    board[move.from_y][move.from_x] = piece
    board[move.to_y][move.to_x] = captured


def sign(value: int) -> int:
    if value > 0:
        return 1
    if value < 0:
        return -1
    return 0
