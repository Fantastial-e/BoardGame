import type { GameMode, GoGameState, GoMoveRecord, WinnerName } from '@/types/go'
import { goColorText } from '@/utils/goCoordinates'

export function goModeText(mode: GameMode): string {
  return mode === 'human_vs_human' ? '本地真人对抗' : '人机对战'
}

export function canPlaceGoStone(state: GoGameState | null, loading: boolean): boolean {
  if (loading || !state || state.status !== 'playing') return false
  if (state.mode === 'human_vs_human') return true
  return state.current_turn === state.player_color
}

export function goStatusText(state: GoGameState | null, loading: boolean, fallbackMode: GameMode): string {
  if (loading) return fallbackMode === 'human_vs_human' ? '正在处理落子' : '正在处理 AI 回合'
  if (!state) return '等待创建围棋对局'
  if (state.status === 'finished') return '对局结束'
  if (state.mode === 'human_vs_human') return `请${goColorText(state.current_turn)}落子`
  if (state.current_turn === state.player_color) return `请${goColorText(state.player_color)}玩家落子`
  return '等待 AI 落子'
}

export function goMoveActorLabel(move: GoMoveRecord, mode: GameMode): string {
  if (mode === 'human_vs_human') return `${goColorText(move.color)}玩家`
  return move.by === 'human' ? '玩家' : 'AI'
}

export function goResultText(winner: WinnerName | null): string {
  if (!winner) return '未分胜负'
  if (winner === 'draw') return '平局'
  return `${goColorText(winner)}获胜`
}
