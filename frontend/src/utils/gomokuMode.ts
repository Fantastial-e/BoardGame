import type { GameMode, GameState, MoveRecord } from '@/types/gomoku'
import { colorText } from '@/utils/coordinates'

export function modeText(mode: GameMode): string {
  return mode === 'human_vs_human' ? '真人对抗' : '人类 vs AI'
}

export function canPlaceStone(state: GameState | null, loading: boolean): boolean {
  if (loading || !state || state.status !== 'playing') return false
  if (state.mode === 'human_vs_human') return true
  return state.current_turn === state.player_color
}

export function statusText(state: GameState | null, loading: boolean, fallbackMode: GameMode): string {
  if (loading) return fallbackMode === 'human_vs_human' ? '正在落子' : 'AI 正在思考'
  if (!state) return '等待创建对局'
  if (state.status === 'finished') return '对局结束'
  if (state.mode === 'human_vs_human') return `轮到${colorText(state.current_turn)}落子`
  if (state.current_turn === state.player_color) return '轮到玩家落子'
  return '等待 AI 落子'
}

export function moveActorLabel(move: MoveRecord, mode: GameMode): string {
  if (mode === 'human_vs_human') return `${colorText(move.color)}玩家`
  return move.by === 'human' ? '玩家' : 'AI'
}
