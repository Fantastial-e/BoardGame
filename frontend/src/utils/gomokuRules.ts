import type { Board, Point } from '@/types/gomoku'

const DIRECTIONS: Array<[number, number]> = [
  [1, 0],
  [0, 1],
  [1, 1],
  [1, -1],
]

export interface RuleResult {
  winner: 1 | 2 | null
  winningLine: Point[]
  isDraw: boolean
}

export function checkWinner(board: Board, lastMove?: Point | null): RuleResult {
  if (lastMove && board[lastMove.y]?.[lastMove.x]) {
    const line = findWinningLine(board, lastMove)
    if (line.length >= 5) {
      return { winner: board[lastMove.y][lastMove.x] as 1 | 2, winningLine: line, isDraw: false }
    }
  } else {
    for (let y = 0; y < board.length; y += 1) {
      for (let x = 0; x < board[y].length; x += 1) {
        if (board[y][x] !== 0) {
          const line = findWinningLine(board, { x, y })
          if (line.length >= 5) {
            return { winner: board[y][x] as 1 | 2, winningLine: line, isDraw: false }
          }
        }
      }
    }
  }

  const isDraw = board.every((row) => row.every((cell) => cell !== 0))
  return { winner: null, winningLine: [], isDraw }
}

function findWinningLine(board: Board, point: Point): Point[] {
  const color = board[point.y]?.[point.x]
  if (!color) return []
  for (const [dx, dy] of DIRECTIONS) {
    const line: Point[] = [{ ...point }]
    let nx = point.x - dx
    let ny = point.y - dy
    while (board[ny]?.[nx] === color) {
      line.unshift({ x: nx, y: ny })
      nx -= dx
      ny -= dy
    }
    nx = point.x + dx
    ny = point.y + dy
    while (board[ny]?.[nx] === color) {
      line.push({ x: nx, y: ny })
      nx += dx
      ny += dy
    }
    if (line.length >= 5) return line
  }
  return []
}
