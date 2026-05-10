import type { ActionKind, CellType, JunqiAction, PieceKind, PlayerName, SideName } from '@/types/junqi'

export const boardWidth = 5
export const boardHeight = 12

export function sideText(side: SideName | null | undefined): string {
  if (side === 'red') return '红方'
  if (side === 'blue') return '蓝方'
  return '未定'
}

export function playerText(player: PlayerName | null | undefined, mode: 'human_ai' | 'local' = 'local'): string {
  if (player === 'player1') return '玩家一'
  if (player === 'player2') return mode === 'human_ai' ? 'AI' : '玩家二'
  return '无'
}

export function pieceText(kind: PieceKind | null | undefined, label?: string | null): string {
  if (label) return label
  const labels: Record<PieceKind, string> = {
    flag: '军旗',
    commander: '司令',
    army_commander: '军长',
    division_commander: '师长',
    brigade_commander: '旅长',
    regiment_commander: '团长',
    battalion_commander: '营长',
    company_commander: '连长',
    platoon_commander: '排长',
    engineer: '工兵',
    bomb: '炸弹',
    landmine: '地雷',
  }
  return kind ? labels[kind] : '暗子'
}

export function pieceShortText(kind: PieceKind | null | undefined, label?: string | null): string {
  const text = pieceText(kind, label)
  if (text === '司令' || text === '军旗' || text === '炸弹' || text === '地雷' || text === '工兵') return text
  return text.slice(0, 1)
}

export function cellTypeText(type: CellType): string {
  if (type === 'camp') return '行营'
  if (type === 'headquarters') return '大本营'
  return '兵站'
}

export function pointLabel(x: number | null | undefined, y: number | null | undefined): string {
  if (x == null || y == null) return ''
  return `${String.fromCharCode(65 + y)}${x + 1}`
}

export function actionKindText(kind: ActionKind): string {
  if (kind === 'reveal') return '翻棋'
  if (kind === 'move') return '移动'
  if (kind === 'attack') return '攻击'
  return '认输'
}

export function actionText(action: JunqiAction): string {
  if (action.kind === 'reveal') return `翻开 ${pointLabel(action.to_x, action.to_y)}`
  if (action.kind === 'move') return `${pointLabel(action.from_x, action.from_y)} → ${pointLabel(action.to_x, action.to_y)}`
  if (action.kind === 'attack') return `${pointLabel(action.from_x, action.from_y)} 攻击 ${pointLabel(action.to_x, action.to_y)}`
  return '认输'
}

export function actionKey(action: JunqiAction): string {
  return `${action.kind}:${action.from_x ?? ''},${action.from_y ?? ''}->${action.to_x ?? ''},${action.to_y ?? ''}`
}
