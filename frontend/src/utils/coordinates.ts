import type { Point } from '@/types/gomoku'

const LETTERS = 'ABCDEFGHIJKLMNOPQRS'

export function pointToLabel(point: Point): string {
  return `${LETTERS[point.x] ?? '?'}${point.y + 1}`
}

export function labelToPoint(label: string): Point {
  const normalized = label.trim().toUpperCase()
  const column = LETTERS.indexOf(normalized[0] ?? '')
  const row = Number.parseInt(normalized.slice(1), 10) - 1
  if (column < 0 || Number.isNaN(row) || row < 0 || row >= 19) {
    throw new Error(`非法坐标：${label}`)
  }
  return { x: column, y: row }
}

export function colorText(color: 'black' | 'white' | null): string {
  if (color === 'black') return '黑棋'
  if (color === 'white') return '白棋'
  return '无'
}
