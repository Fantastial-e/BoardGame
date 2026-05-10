from dataclasses import dataclass, field

from app.games.gomoku.constants import DIRECTIONS, EMPTY, opponent
from app.games.gomoku.rules import Board, Point, board_has_stone, has_neighbor, in_bounds


PATTERN_WEIGHTS: dict[str, int] = {
    "five": 10_000_000,
    "open_four": 1_200_000,
    "blocked_four": 220_000,
    "jump_four": 260_000,
    "four_three": 760_000,
    "double_open_three": 360_000,
    "open_three": 58_000,
    "jump_three": 42_000,
    "sleepy_three": 8_000,
    "open_two": 1_800,
    "sleepy_two": 320,
    "multi_threat": 95_000,
}

PATTERN_LABELS: dict[str, str] = {
    "five": "连五",
    "open_four": "活四",
    "blocked_four": "冲四",
    "jump_four": "跳四",
    "four_three": "四三杀",
    "double_open_three": "双活三",
    "open_three": "活三",
    "jump_three": "跳三",
    "sleepy_three": "眠三",
    "open_two": "活二",
    "sleepy_two": "眠二",
    "multi_threat": "多威胁组合",
}


@dataclass(frozen=True)
class ThreatBreakdown:
    counts: dict[str, int] = field(default_factory=dict)
    score: int = 0
    primary: str = "positional"
    summary: str = "选择兼顾中心控制和后续发展的位置。"


class GomokuEvaluator:
    """五子棋棋型识别与静态评分。"""

    def __init__(self, candidate_radius: int = 2) -> None:
        self.candidate_radius = candidate_radius

    def generate_candidates(self, board: Board, radius: int | None = None) -> list[Point]:
        """只生成已有棋子附近的候选点，避免全棋盘暴力搜索。"""
        size = len(board)
        if not board_has_stone(board):
            center = size // 2
            return [(center, center)]

        search_radius = radius if radius is not None else self.candidate_radius
        points: set[Point] = set()
        for y, row in enumerate(board):
            for x, cell in enumerate(row):
                if cell == EMPTY:
                    continue
                for ny in range(max(0, y - search_radius), min(size, y + search_radius + 1)):
                    for nx in range(max(0, x - search_radius), min(size, x + search_radius + 1)):
                        if board[ny][nx] == EMPTY and has_neighbor(board, nx, ny, radius=search_radius):
                            points.add((nx, ny))

        center = (size - 1) / 2
        return sorted(points, key=lambda p: abs(p[0] - center) + abs(p[1] - center))

    def ordered_candidates(
        self,
        board: Board,
        color: int,
        limit: int = 16,
        tt_best: Point | None = None,
    ) -> list[Point]:
        candidates = self.generate_candidates(board)
        scored = [
            (self.evaluate_move_priority(board, x, y, color), (x, y))
            for x, y in candidates
        ]
        if tt_best is not None and board[tt_best[1]][tt_best[0]] == EMPTY:
            scored.append((10**12, tt_best))
        # 去重时保留最高排序分。
        best_by_point: dict[Point, int] = {}
        for score, point in scored:
            best_by_point[point] = max(score, best_by_point.get(point, -10**18))
        ordered = sorted(best_by_point.items(), key=lambda item: item[1], reverse=True)
        return [point for point, _ in ordered[:limit]]

    def evaluate_move_priority(self, board: Board, x: int, y: int, color: int) -> int:
        own = self.analyze_move(board, x, y, color)
        enemy = self.analyze_move(board, x, y, opponent(color))
        center_bias = self._center_bias(board, x, y)
        # 防守分略高，保证对方直接威胁优先进入搜索前列。
        return own.score + int(enemy.score * 1.18) + center_bias

    def evaluate_board(self, board: Board, color: int) -> int:
        """从当前执棋方视角评估局面。"""
        enemy = opponent(color)
        candidates = self.generate_candidates(board)
        if not candidates:
            return 0

        own_scores = sorted(
            (self.analyze_move(board, x, y, color).score + self._center_bias(board, x, y) for x, y in candidates),
            reverse=True,
        )
        enemy_scores = sorted(
            (self.analyze_move(board, x, y, enemy).score + self._center_bias(board, x, y) for x, y in candidates),
            reverse=True,
        )
        own_top = own_scores[0]
        enemy_top = enemy_scores[0]
        own_support = sum(own_scores[1:5]) // 5 if len(own_scores) > 1 else 0
        enemy_support = sum(enemy_scores[1:5]) // 4 if len(enemy_scores) > 1 else 0
        material = self._material_balance(board, color) * 18
        return own_top + own_support + material - int(enemy_top * 1.28) - enemy_support

    def analyze_move(self, board: Board, x: int, y: int, color: int) -> ThreatBreakdown:
        """评估某个空点落子后形成的主要棋型。"""
        if not in_bounds(board, x, y) or board[y][x] != EMPTY:
            return ThreatBreakdown(score=-10**9, summary="非法候选点。")

        counts: dict[str, int] = {}
        board[y][x] = color
        try:
            for dx, dy in DIRECTIONS:
                self._count_contiguous_patterns(board, x, y, color, dx, dy, counts)
                self._count_jump_patterns(board, x, y, color, dx, dy, counts)
        finally:
            board[y][x] = EMPTY

        major_fours = counts.get("open_four", 0) + counts.get("blocked_four", 0) + counts.get("jump_four", 0)
        major_threes = counts.get("open_three", 0) + counts.get("jump_three", 0)
        if major_threes >= 2:
            counts["double_open_three"] = counts.get("double_open_three", 0) + 1
        if major_fours >= 1 and major_threes >= 1:
            counts["four_three"] = counts.get("four_three", 0) + 1
        if major_fours + major_threes >= 2:
            counts["multi_threat"] = counts.get("multi_threat", 0) + 1

        score = sum(PATTERN_WEIGHTS[key] * value for key, value in counts.items())
        score += self._center_bias(board, x, y)

        if counts:
            primary = max(counts, key=lambda key: PATTERN_WEIGHTS.get(key, 0) * counts[key])
            pieces = [
                f"{PATTERN_LABELS[key]}x{value}"
                for key, value in sorted(
                    counts.items(),
                    key=lambda item: PATTERN_WEIGHTS.get(item[0], 0),
                    reverse=True,
                )
                if value > 0
            ]
            summary = "识别到" + "、".join(pieces[:4]) + "，该点具备较高战术价值。"
            return ThreatBreakdown(counts=counts, score=score, primary=primary, summary=summary)

        return ThreatBreakdown(counts=counts, score=score)

    def explain_choice(self, board: Board, x: int, y: int, color: int) -> str:
        own = self.analyze_move(board, x, y, color)
        enemy = self.analyze_move(board, x, y, opponent(color))
        if own.counts.get("five"):
            return "AI 找到一步连五，直接完成胜利。"
        if enemy.counts.get("five"):
            return "检测到玩家存在一步连五威胁，AI 优先封堵。"
        if own.counts.get("open_four") or own.counts.get("four_three"):
            return f"AI 选择主动制造强制威胁：{own.summary}"
        if enemy.counts.get("open_four") or enemy.counts.get("four_three"):
            return f"检测到玩家强威胁，AI 选择防守：{enemy.summary}"
        if enemy.counts.get("double_open_three") or enemy.counts.get("open_three"):
            return f"检测到玩家存在活三/双三发展，AI 提前压制：{enemy.summary}"
        if own.counts:
            return f"AI 综合搜索后选择进攻点：{own.summary}"
        return "AI 综合中心控制、候选点评分和后续搜索，选择稳健落点。"

    def _count_contiguous_patterns(
        self,
        board: Board,
        x: int,
        y: int,
        color: int,
        dx: int,
        dy: int,
        counts: dict[str, int],
    ) -> None:
        left = self._count_side(board, x, y, color, -dx, -dy)
        right = self._count_side(board, x, y, color, dx, dy)
        total = left + 1 + right
        open_left = self._is_empty(board, x - (left + 1) * dx, y - (left + 1) * dy)
        open_right = self._is_empty(board, x + (right + 1) * dx, y + (right + 1) * dy)
        open_count = int(open_left) + int(open_right)

        if total >= 5:
            self._add(counts, "five")
        elif total == 4:
            if open_count == 2:
                self._add(counts, "open_four")
            elif open_count == 1:
                self._add(counts, "blocked_four")
        elif total == 3:
            if open_count == 2:
                self._add(counts, "open_three")
            elif open_count == 1:
                self._add(counts, "sleepy_three")
        elif total == 2:
            if open_count == 2:
                self._add(counts, "open_two")
            elif open_count == 1:
                self._add(counts, "sleepy_two")

    def _count_jump_patterns(
        self,
        board: Board,
        x: int,
        y: int,
        color: int,
        dx: int,
        dy: int,
        counts: dict[str, int],
    ) -> None:
        line = self._line_string(board, x, y, color, dx, dy)
        center_index = 4

        jump_four_seen = False
        for start in range(0, 5):
            end = start + 5
            if start <= center_index < end:
                window = line[start:end]
                if window.count("1") == 4 and window.count("0") == 1:
                    jump_four_seen = True
                    break
        if jump_four_seen:
            self._add(counts, "jump_four")

        open_three_patterns = {"011100", "001110", "011010", "010110", "010111", "011101"}
        jump_three_patterns = {"010110", "011010", "0110010", "0100110"}
        for start in range(0, 4):
            end = start + 6
            if start <= center_index < end:
                window = line[start:end]
                if window in open_three_patterns:
                    self._add(counts, "open_three")
                    return
                if window in jump_three_patterns:
                    self._add(counts, "jump_three")
                    return

    def _line_string(self, board: Board, x: int, y: int, color: int, dx: int, dy: int) -> str:
        chars: list[str] = []
        enemy = opponent(color)
        for offset in range(-4, 5):
            nx = x + offset * dx
            ny = y + offset * dy
            if not in_bounds(board, nx, ny):
                chars.append("2")
            elif board[ny][nx] == color:
                chars.append("1")
            elif board[ny][nx] == EMPTY:
                chars.append("0")
            elif board[ny][nx] == enemy:
                chars.append("2")
            else:
                chars.append("2")
        return "".join(chars)

    def _count_side(self, board: Board, x: int, y: int, color: int, dx: int, dy: int) -> int:
        count = 0
        nx, ny = x + dx, y + dy
        while in_bounds(board, nx, ny) and board[ny][nx] == color:
            count += 1
            nx += dx
            ny += dy
        return count

    def _is_empty(self, board: Board, x: int, y: int) -> bool:
        return in_bounds(board, x, y) and board[y][x] == EMPTY

    def _center_bias(self, board: Board, x: int, y: int) -> int:
        center = (len(board) - 1) / 2
        distance = abs(x - center) + abs(y - center)
        return max(0, int(120 - distance * 8))

    def _material_balance(self, board: Board, color: int) -> int:
        enemy = opponent(color)
        own_count = sum(cell == color for row in board for cell in row)
        enemy_count = sum(cell == enemy for row in board for cell in row)
        return own_count - enemy_count

    def _add(self, counts: dict[str, int], key: str) -> None:
        counts[key] = counts.get(key, 0) + 1
