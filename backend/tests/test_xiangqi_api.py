from fastapi.testclient import TestClient

from app.games.xiangqi.constants import BLACK, CHARIOT, GENERAL, RED, make_piece
from app.games.xiangqi.rules import create_empty_board
from app.main import app
from app.services.xiangqi_service import xiangqi_service

client = TestClient(app)


def test_create_human_ai_xiangqi_game() -> None:
    response = client.post("/api/xiangqi/new", json={"mode": "human_ai", "ai_level": "easy"})

    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "human_ai"
    assert body["player_side"] == "red"
    assert body["ai_side"] == "black"
    assert body["current_turn"] == "red"
    assert body["board"][9][4] == "red_general"


def test_local_move_switches_turn_without_ai_move() -> None:
    created = client.post("/api/xiangqi/new", json={"mode": "local"})
    game_id = created.json()["game_id"]

    moved = client.post(
        "/api/xiangqi/move",
        json={"game_id": game_id, "from_x": 0, "from_y": 6, "to_x": 0, "to_y": 5},
    )

    assert moved.status_code == 200
    body = moved.json()
    assert body["mode"] == "local"
    assert body["current_turn"] == "black"
    assert body["ai_move"] is None
    assert len(body["moves"]) == 1


def test_human_ai_move_returns_ai_move() -> None:
    created = client.post("/api/xiangqi/new", json={"mode": "human_ai", "ai_level": "easy"})
    game_id = created.json()["game_id"]

    moved = client.post(
        "/api/xiangqi/move",
        json={"game_id": game_id, "from_x": 0, "from_y": 6, "to_x": 0, "to_y": 5},
    )

    assert moved.status_code == 200
    body = moved.json()
    assert body["ai_move"] is not None
    assert body["current_turn"] == "red"
    assert len(body["moves"]) == 2


def test_illegal_xiangqi_move_returns_400() -> None:
    created = client.post("/api/xiangqi/new", json={"mode": "local"})
    game_id = created.json()["game_id"]

    moved = client.post(
        "/api/xiangqi/move",
        json={"game_id": game_id, "from_x": 0, "from_y": 0, "to_x": 0, "to_y": 1},
    )

    assert moved.status_code == 400


def test_xiangqi_reset_keeps_game_id() -> None:
    created = client.post("/api/xiangqi/new", json={"mode": "local"})
    game_id = created.json()["game_id"]

    reset = client.post(
        "/api/xiangqi/reset",
        json={"game_id": game_id, "mode": "human_ai", "ai_level": "normal", "ai_depth": 2},
    )

    assert reset.status_code == 200
    body = reset.json()
    assert body["game_id"] == game_id
    assert body["mode"] == "human_ai"
    assert body["current_turn"] == "red"


def test_local_mode_can_ignore_check_and_only_capture_general_wins() -> None:
    created = client.post("/api/xiangqi/new", json={"mode": "local"})
    game_id = created.json()["game_id"]

    sequence = [
        (4, 6, 4, 5),
        (0, 3, 0, 4),
        (4, 5, 4, 4),
        (2, 3, 2, 4),
        (4, 4, 4, 3),
        (6, 3, 6, 4),
        (4, 3, 4, 2),
        (8, 3, 8, 4),
        (4, 2, 4, 1),
    ]
    response = None
    for from_x, from_y, to_x, to_y in sequence:
        response = client.post(
            "/api/xiangqi/move",
            json={"game_id": game_id, "from_x": from_x, "from_y": from_y, "to_x": to_x, "to_y": to_y},
        )
        assert response.status_code == 200

    assert response is not None
    body = response.json()
    assert body["current_turn"] == "black"
    assert body["status"] == "playing"
    assert body["in_check"] is None
    assert "被将军" not in (body["message"] or "")
    assert {
        "from_x": 0,
        "from_y": 4,
        "to_x": 0,
        "to_y": 5,
    } in body["legal_moves"]

    ignored = client.post(
        "/api/xiangqi/move",
        json={"game_id": game_id, "from_x": 0, "from_y": 4, "to_x": 0, "to_y": 5},
    )
    assert ignored.status_code == 200
    ignored_body = ignored.json()
    assert ignored_body["status"] == "playing"
    assert ignored_body["current_turn"] == "red"
    assert ignored_body["in_check"] is None

    captured = client.post(
        "/api/xiangqi/move",
        json={"game_id": game_id, "from_x": 4, "from_y": 1, "to_x": 4, "to_y": 0},
    )
    assert captured.status_code == 200
    captured_body = captured.json()
    assert captured_body["status"] == "finished"
    assert captured_body["winner"] == "red"
    assert captured_body["message"] == "红方吃掉将帅，获得胜利"


def test_human_ai_mode_also_uses_capture_general_rules() -> None:
    created = client.post("/api/xiangqi/new", json={"mode": "human_ai", "ai_level": "easy"})
    game_id = created.json()["game_id"]
    session = xiangqi_service._games[game_id]  # noqa: SLF001 - test sets up a focused board position.
    board = create_empty_board()
    board[0][4] = make_piece(BLACK, GENERAL)
    board[9][4] = make_piece(RED, GENERAL)
    board[5][4] = make_piece(RED, CHARIOT)
    session.board = board
    session.current_turn = RED
    state = client.get(f"/api/xiangqi/state/{game_id}")

    assert state.status_code == 200
    state_body = state.json()
    assert state_body["in_check"] is None
    assert {
        "from_x": 4,
        "from_y": 5,
        "to_x": 3,
        "to_y": 5,
    } in state_body["legal_moves"]

    win = client.post(
        "/api/xiangqi/move",
        json={"game_id": game_id, "from_x": 4, "from_y": 5, "to_x": 4, "to_y": 0},
    )

    assert win.status_code == 200
    win_body = win.json()
    assert win_body["status"] == "finished"
    assert win_body["winner"] == "red"
    assert win_body["in_check"] is None
    assert win_body["message"] == "红方吃掉将帅，获得胜利"


def test_human_ai_response_does_not_report_check() -> None:
    created = client.post("/api/xiangqi/new", json={"mode": "human_ai", "ai_level": "normal"})
    game_id = created.json()["game_id"]
    session = xiangqi_service._games[game_id]  # noqa: SLF001 - test sets up a focused board position.
    board = create_empty_board()
    board[0][4] = make_piece(BLACK, GENERAL)
    board[9][5] = make_piece(RED, GENERAL)
    board[5][4] = make_piece(RED, CHARIOT)
    board[0][0] = make_piece(BLACK, CHARIOT)
    session.board = board
    session.current_turn = RED

    response = client.post(
        "/api/xiangqi/move",
        json={"game_id": game_id, "from_x": 4, "from_y": 5, "to_x": 4, "to_y": 1},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "playing"
    assert body["in_check"] is None
    assert "被将军" not in (body["message"] or "")
    assert "被将死" not in (body["message"] or "")
