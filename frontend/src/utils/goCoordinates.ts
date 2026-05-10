import type { ColorName, GoMoveRecord, Point } from '@/types/go'

const LETTERS = 'ABCDEFGHIJKLMNOPQRS'

export function goPointToLabel(point: Point): string {
  return `${LETTERS[point.x] ?? '?'}${point.y + 1}`
}

export function goMoveToLabel(move: GoMoveRecord): string {
  if (move.kind === 'pass') return 'Pass'
  if (move.kind === 'resign') return '认输'
  if (move.x === null || move.y === null) return '-'
  return goPointToLabel({ x: move.x, y: move.y })
}

export function goColorText(color: ColorName | null): string {
  if (color === 'black') return '黑方'
  if (color === 'white') return '白方'
  return '无'
}

export function goStoneText(color: ColorName | null): string {
  if (color === 'black') return '黑棋'
  if (color === 'white') return '白棋'
  return '无'
}
