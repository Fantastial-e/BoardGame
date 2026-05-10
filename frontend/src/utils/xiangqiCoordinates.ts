import type { PieceCode, Point, SideName, XiangqiMoveRecord } from '@/types/xiangqi'

const PIECE_TEXT: Record<PieceCode, string> = {
  red_general: '帅',
  red_advisor: '仕',
  red_elephant: '相',
  red_horse: '马',
  red_chariot: '车',
  red_cannon: '炮',
  red_soldier: '兵',
  black_general: '将',
  black_advisor: '士',
  black_elephant: '象',
  black_horse: '马',
  black_chariot: '车',
  black_cannon: '炮',
  black_soldier: '卒',
}

export function pieceText(piece: PieceCode | null): string {
  return piece ? (PIECE_TEXT[piece] ?? '?') : ''
}

export function pieceSide(piece: PieceCode | null): SideName | null {
  if (!piece) return null
  return piece.startsWith('red_') ? 'red' : 'black'
}

export function sideText(side: SideName | null): string {
  if (side === 'red') return '红方'
  if (side === 'black') return '黑方'
  return '无'
}

export function pointText(point: Point): string {
  return `${point.x + 1}路${point.y + 1}线`
}

export function moveText(move: XiangqiMoveRecord): string {
  return `${pieceText(move.piece)} ${pointText({ x: move.from_x, y: move.from_y })} 至 ${pointText({ x: move.to_x, y: move.to_y })}`
}
