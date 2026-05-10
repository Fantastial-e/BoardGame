import random

from app.games.gomoku.constants import BLACK, WHITE
from app.games.gomoku.rules import Board


class ZobristHasher:
    """确定性 Zobrist Hash，用于搜索置换表。"""

    def __init__(self, max_size: int = 25, seed: int = 20260507) -> None:
        rng = random.Random(seed)
        self.table: list[list[dict[int, int]]] = [
            [
                {
                    BLACK: rng.getrandbits(64),
                    WHITE: rng.getrandbits(64),
                }
                for _ in range(max_size)
            ]
            for _ in range(max_size)
        ]

    def hash_board(self, board: Board) -> int:
        value = 0
        for y, row in enumerate(board):
            for x, color in enumerate(row):
                if color in (BLACK, WHITE):
                    value ^= self.table[y][x][color]
        return value

    def apply_move(self, value: int, x: int, y: int, color: int) -> int:
        return value ^ self.table[y][x][color]
