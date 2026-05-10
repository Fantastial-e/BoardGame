from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_create_go_game_black_moves_first() -> None:
    response = client.post("/api/go/new", json={"mode": "human_vs_human", "board_size": 19})

    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "human_vs_human"
    assert body["current_turn"] == "black"
    assert body["ai_color"] is None
    assert body["board"][0][0] == 0


def test_local_go_moves_alternate_without_ai() -> None:
    created = client.post("/api/go/new", json={"mode": "human_vs_human", "board_size": 9})
    game_id = created.json()["game_id"]

    first = client.post("/api/go/move", json={"game_id": game_id, "x": 4, "y": 4})
    assert first.status_code == 200
    first_body = first.json()
    assert first_body["board"][4][4] == 1
    assert first_body["current_turn"] == "white"
    assert first_body["ai_move"] is None

    second = client.post("/api/go/move", json={"game_id": game_id, "x": 4, "y": 5})
    assert second.status_code == 200
    second_body = second.json()
    assert second_body["board"][5][4] == 2
    assert second_body["current_turn"] == "black"
    assert second_body["ai_move"] is None

    ai_move = client.post("/api/go/ai-move", json={"game_id": game_id})
    assert ai_move.status_code == 400
    assert "真人对抗模式没有 AI 回合" in ai_move.json()["detail"]


def test_human_ai_go_move_triggers_white_ai_move() -> None:
    created = client.post("/api/go/new", json={"mode": "human_vs_ai", "board_size": 9, "ai_level": "easy"})
    game_id = created.json()["game_id"]

    moved = client.post("/api/go/move", json={"game_id": game_id, "x": 4, "y": 4})

    assert moved.status_code == 200
    body = moved.json()
    assert body["board"][4][4] == 1
    assert body["ai_move"] is not None
    assert body["ai_move"]["color"] == "white"
    assert body["current_turn"] == "black"
    assert len(body["moves"]) == 2


def test_pass_switches_turn_and_two_passes_end_game() -> None:
    created = client.post("/api/go/new", json={"mode": "human_vs_human", "board_size": 9})
    game_id = created.json()["game_id"]

    first = client.post("/api/go/pass", json={"game_id": game_id})
    assert first.status_code == 200
    first_body = first.json()
    assert first_body["current_turn"] == "white"
    assert first_body["pass_count"] == 1

    second = client.post("/api/go/pass", json={"game_id": game_id})
    assert second.status_code == 200
    second_body = second.json()
    assert second_body["status"] == "finished"
    assert second_body["winner"] == "draw"
    assert second_body["score"] is not None


def test_resign_gives_win_to_opponent() -> None:
    created = client.post("/api/go/new", json={"mode": "human_vs_human", "board_size": 9})
    game_id = created.json()["game_id"]

    resigned = client.post("/api/go/resign", json={"game_id": game_id})

    assert resigned.status_code == 200
    body = resigned.json()
    assert body["status"] == "finished"
    assert body["winner"] == "white"
    assert body["last_move"]["kind"] == "resign"


def test_go_ai_move_is_legal_and_occupies_returned_point() -> None:
    created = client.post("/api/go/new", json={"mode": "human_vs_ai", "board_size": 9, "ai_level": "hard"})
    game_id = created.json()["game_id"]

    moved = client.post("/api/go/move", json={"game_id": game_id, "x": 4, "y": 4})

    assert moved.status_code == 200
    body = moved.json()
    ai_move = body["ai_move"]
    assert ai_move["kind"] in ("move", "pass")
    if ai_move["kind"] == "move":
        assert body["board"][ai_move["y"]][ai_move["x"]] == 2


def test_go_rejects_duplicate_move() -> None:
    created = client.post("/api/go/new", json={"mode": "human_vs_human", "board_size": 9})
    game_id = created.json()["game_id"]
    assert client.post("/api/go/move", json={"game_id": game_id, "x": 4, "y": 4}).status_code == 200

    duplicated = client.post("/api/go/move", json={"game_id": game_id, "x": 4, "y": 4})

    assert duplicated.status_code == 400
