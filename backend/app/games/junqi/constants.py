from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Literal

BOARD_WIDTH = 5
BOARD_HEIGHT = 12

RED = "red"
BLUE = "blue"
SIDES = (RED, BLUE)
Side = Literal["red", "blue"]

PLAYER_ONE = "player1"
PLAYER_TWO = "player2"
PLAYERS = (PLAYER_ONE, PLAYER_TWO)
Player = Literal["player1", "player2"]

FLAG = "flag"
COMMANDER = "commander"
ARMY_COMMANDER = "army_commander"
DIVISION_COMMANDER = "division_commander"
BRIGADE_COMMANDER = "brigade_commander"
REGIMENT_COMMANDER = "regiment_commander"
BATTALION_COMMANDER = "battalion_commander"
COMPANY_COMMANDER = "company_commander"
PLATOON_COMMANDER = "platoon_commander"
ENGINEER = "engineer"
BOMB = "bomb"
LANDMINE = "landmine"

RANK_VALUES: dict[str, int] = {
    COMMANDER: 9,
    ARMY_COMMANDER: 8,
    DIVISION_COMMANDER: 7,
    BRIGADE_COMMANDER: 6,
    REGIMENT_COMMANDER: 5,
    BATTALION_COMMANDER: 4,
    COMPANY_COMMANDER: 3,
    PLATOON_COMMANDER: 2,
    ENGINEER: 1,
}

PIECE_VALUES: dict[str, int] = {
    FLAG: 5000,
    COMMANDER: 920,
    ARMY_COMMANDER: 780,
    DIVISION_COMMANDER: 620,
    BRIGADE_COMMANDER: 500,
    REGIMENT_COMMANDER: 390,
    BATTALION_COMMANDER: 300,
    COMPANY_COMMANDER: 220,
    PLATOON_COMMANDER: 160,
    ENGINEER: 210,
    BOMB: 430,
    LANDMINE: 180,
}

PIECE_COUNTS: dict[str, int] = {
    FLAG: 1,
    COMMANDER: 1,
    ARMY_COMMANDER: 1,
    DIVISION_COMMANDER: 2,
    BRIGADE_COMMANDER: 2,
    REGIMENT_COMMANDER: 2,
    BATTALION_COMMANDER: 2,
    COMPANY_COMMANDER: 3,
    PLATOON_COMMANDER: 3,
    ENGINEER: 3,
    BOMB: 2,
    LANDMINE: 3,
}

PIECE_LABELS: dict[str, str] = {
    FLAG: "军旗",
    COMMANDER: "司令",
    ARMY_COMMANDER: "军长",
    DIVISION_COMMANDER: "师长",
    BRIGADE_COMMANDER: "旅长",
    REGIMENT_COMMANDER: "团长",
    BATTALION_COMMANDER: "营长",
    COMPANY_COMMANDER: "连长",
    PLATOON_COMMANDER: "排长",
    ENGINEER: "工兵",
    BOMB: "炸弹",
    LANDMINE: "地雷",
}

CAMPS: frozenset[tuple[int, int]] = frozenset(
    {
        (1, 2),
        (3, 2),
        (2, 3),
        (1, 4),
        (3, 4),
        (1, 7),
        (3, 7),
        (2, 8),
        (1, 9),
        (3, 9),
    }
)

HEADQUARTERS: frozenset[tuple[int, int]] = frozenset({(1, 0), (3, 0), (1, 11), (3, 11)})


@dataclass
class Piece:
    side: str
    kind: str
    revealed: bool = False

    def copy(self) -> "Piece":
        return Piece(self.side, self.kind, self.revealed)


def opponent_side(side: str) -> str:
    return BLUE if side == RED else RED


def opponent_player(player: str) -> str:
    return PLAYER_TWO if player == PLAYER_ONE else PLAYER_ONE


def is_movable_kind(kind: str) -> bool:
    return kind not in {FLAG, LANDMINE}


def is_ranked_kind(kind: str) -> bool:
    return kind in RANK_VALUES


def initial_piece_pool(side: str) -> list[Piece]:
    pieces: list[Piece] = []
    for kind, count in PIECE_COUNTS.items():
        pieces.extend(Piece(side=side, kind=kind) for _ in range(count))
    return pieces


def initial_piece_counter() -> Counter[tuple[str, str]]:
    counter: Counter[tuple[str, str]] = Counter()
    for side in SIDES:
        for kind, count in PIECE_COUNTS.items():
            counter[(side, kind)] = count
    return counter


def point_label(x: int, y: int) -> str:
    return f"{chr(ord('A') + y)}{x}"
