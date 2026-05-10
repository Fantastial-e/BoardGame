from fastapi.testclient import TestClient

from app.games.junqi.constants import BLUE, COMMANDER, FLAG, LANDMINE, RED, Piece
from app.games.junqi.rules import create_empty_board
from app.main import app
from app.services.junqi_service import junqi_service

client = TestClient(app)


def test_create_junqi_game_hides_all_piece_identities() -> None:
    response = client.post("/api/junqi/new", json={"mode": "local", "seed": 11})

    assert response.status_code == 200
    body = response.json()
    pieces = [cell["piece"] for row in body["board"] for cell in row if cell["piece"] is not None]
    assert len(pieces) == 50
    assert all(piece["revealed"] is False for piece in pieces)
    assert all(piece["side"] is None and piece["kind"] is None and piece["label"] is None for piece in pieces)


def test_local_reveal_binds_sides_and_does_not_call_ai() -> None:
    created = client.post("/api/junqi/new", json={"mode": "local", "seed": 12})
    game_id = created.json()["game_id"]
    action = created.json()["legal_actions"][0]

    moved = client.post("/api/junqi/action", json={"game_id": game_id, **action})

    assert moved.status_code == 200
    body = moved.json()
    assert body["mode"] == "local"
    assert body["ai_action"] is None
    assert body["current_player"] == "player2"
    assert body["player_sides"]["player1"] in {"red", "blue"}
    assert body["player_sides"]["player2"] in {"red", "blue"}
    assert body["player_sides"]["player1"] != body["player_sides"]["player2"]
    assert len(body["moves"]) == 1


def test_human_ai_reveal_triggers_legal_ai_action() -> None:
    created = client.post("/api/junqi/new", json={"mode": "human_ai", "seed": 13, "ai_time_limit_seconds": 0.2})
    game_id = created.json()["game_id"]
    action = created.json()["legal_actions"][0]

    moved = client.post("/api/junqi/action", json={"game_id": game_id, **action})

    assert moved.status_code == 200
    body = moved.json()
    assert body["current_player"] == "player1"
    assert body["ai_action"] is not None
    assert body["ai_action"]["kind"] in {"reveal", "move", "attack", "resign"}
    assert len(body["moves"]) == 2


def test_hidden_piece_cannot_move_via_api() -> None:
    created = client.post("/api/junqi/new", json={"mode": "local", "seed": 14})
    game_id = created.json()["game_id"]

    moved = client.post(
        "/api/junqi/action",
        json={"game_id": game_id, "kind": "move", "from_x": 0, "from_y": 0, "to_x": 0, "to_y": 1},
    )

    assert moved.status_code == 400


def test_resign_awards_win_to_opponent() -> None:
    created = client.post("/api/junqi/new", json={"mode": "local", "seed": 15})
    game_id = created.json()["game_id"]

    resigned = client.post("/api/junqi/resign", json={"game_id": game_id})

    assert resigned.status_code == 200
    body = resigned.json()
    assert body["status"] == "finished"
    assert body["winner_player"] == "player2"


def test_no_mobile_piece_is_loss_after_action() -> None:
    created = client.post("/api/junqi/new", json={"mode": "local", "seed": 16})
    game_id = created.json()["game_id"]
    session = junqi_service._games[game_id]  # noqa: SLF001 - focused API terminal setup.
    board = create_empty_board()
    board[1][0] = Piece(RED, COMMANDER, revealed=True)
    board[10][4] = Piece(BLUE, LANDMINE, revealed=True)
    board[11][4] = Piece(BLUE, FLAG, revealed=True)
    session.board = board
    session.player_sides = {"player1": RED, "player2": BLUE}
    session.current_player = "player1"

    moved = client.post(
        "/api/junqi/action",
        json={"game_id": game_id, "kind": "move", "from_x": 0, "from_y": 1, "to_x": 0, "to_y": 2},
    )

    assert moved.status_code == 200
    body = moved.json()
    assert body["status"] == "finished"
    assert body["winner_side"] == "red"
