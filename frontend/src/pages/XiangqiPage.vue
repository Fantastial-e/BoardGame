<template>
  <main class="xiangqi-page">
    <section class="board-area">
      <XiangqiBoard
        v-if="state"
        :board="state.board"
        :selected="selected"
        :legal-moves="selectedLegalMoves"
        :last-move="state.last_move"
        :disabled="boardDisabled"
        @square="handleSquare"
      />
      <div v-else class="loading-board">正在创建中国象棋对局...</div>
    </section>

    <section class="side-area">
      <XiangqiControls
        :state="state"
        :loading="loading"
        :error="error"
        :mode="mode"
        :ai-level="aiLevel"
        :ai-depth="aiDepth"
        @update:mode="changeMode"
        @update:ai-level="aiLevel = $event"
        @update:ai-depth="aiDepth = $event"
        @restart="restartGame"
        @back="goHome"
      />
      <XiangqiMoveLog :moves="state?.moves ?? []" :ai-summary="state?.ai_thinking_summary ?? null" />
    </section>
  </main>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import XiangqiBoard from '@/components/xiangqi/XiangqiBoard.vue'
import XiangqiControls from '@/components/xiangqi/XiangqiControls.vue'
import XiangqiMoveLog from '@/components/xiangqi/XiangqiMoveLog.vue'
import { createXiangqiGame, playXiangqiMove, resetXiangqiGame } from '@/services/api'
import type { AILevel, GameMode, Point, SideName, XiangqiGameState, XiangqiMove } from '@/types/xiangqi'
import { pieceSide, sideText } from '@/utils/xiangqiCoordinates'

const router = useRouter()
const state = ref<XiangqiGameState | null>(null)
const loading = ref(false)
const error = ref<string | null>(null)
const selected = ref<Point | null>(null)
const mode = ref<GameMode>('human_ai')
const aiLevel = ref<AILevel>('normal')
const aiDepth = ref(2)

const boardDisabled = computed(() => {
  if (loading.value || !state.value) return true
  if (state.value.status !== 'playing') return true
  if (state.value.mode === 'human_ai') return state.value.current_turn !== state.value.player_side
  return false
})

const controllableSide = computed<SideName | null>(() => {
  if (!state.value || state.value.status !== 'playing') return null
  return state.value.mode === 'human_ai' ? state.value.player_side : state.value.current_turn
})

const selectedLegalMoves = computed<XiangqiMove[]>(() => {
  if (!selected.value || !state.value) return []
  return state.value.legal_moves.filter(
    (move) => move.from_x === selected.value?.x && move.from_y === selected.value?.y,
  )
})

onMounted(() => {
  void createGame()
})

async function createGame(): Promise<void> {
  loading.value = true
  error.value = null
  selected.value = null
  try {
    state.value = await createXiangqiGame({
      mode: mode.value,
      player_side: 'red',
      ai_level: aiLevel.value,
      ai_depth: aiDepth.value,
    })
  } catch (err) {
    error.value = readError(err)
  } finally {
    loading.value = false
  }
}

async function restartGame(): Promise<void> {
  if (!state.value) {
    await createGame()
    return
  }
  loading.value = true
  error.value = null
  selected.value = null
  try {
    state.value = await resetXiangqiGame({
      game_id: state.value.game_id,
      mode: mode.value,
      player_side: 'red',
      ai_level: aiLevel.value,
      ai_depth: aiDepth.value,
    })
  } catch (err) {
    error.value = readError(err)
  } finally {
    loading.value = false
  }
}

async function changeMode(value: GameMode): Promise<void> {
  if (mode.value === value) return
  mode.value = value
  await restartGame()
}

async function handleSquare(point: Point): Promise<void> {
  if (!state.value || boardDisabled.value) return
  const activeSide = controllableSide.value
  if (!activeSide) return
  const piece = state.value.board[point.y]?.[point.x] ?? null
  const side = pieceSide(piece)

  if (selected.value) {
    const move = selectedLegalMoves.value.find((item) => item.to_x === point.x && item.to_y === point.y)
    if (move) {
      await submitMove(move)
      return
    }
    if (piece && side === activeSide) {
      selectPiece(point)
      return
    }
    selected.value = null
    error.value = '非法走法：请选择高亮位置行棋。'
    return
  }

  if (piece && side === activeSide) {
    selectPiece(point)
    return
  }

  error.value = `请移动${sideText(activeSide)}棋子。`
}

function selectPiece(point: Point): void {
  if (!state.value) return
  const moves = state.value.legal_moves.filter((move) => move.from_x === point.x && move.from_y === point.y)
  if (!moves.length) {
    error.value = '该棋子当前没有合法走法。'
    selected.value = null
    return
  }
  selected.value = point
  error.value = null
}

async function submitMove(move: XiangqiMove): Promise<void> {
  if (!state.value) return
  loading.value = true
  error.value = null
  selected.value = null
  try {
    state.value = await playXiangqiMove(state.value.game_id, move.from_x, move.from_y, move.to_x, move.to_y)
  } catch (err) {
    error.value = readError(err)
  } finally {
    loading.value = false
  }
}

function goHome(): void {
  void router.push('/')
}

function readError(err: unknown): string {
  if (typeof err === 'object' && err !== null && 'response' in err) {
    const response = (err as { response?: { data?: { detail?: string } } }).response
    return response?.data?.detail ?? '请求失败，请稍后再试。'
  }
  return err instanceof Error ? err.message : '请求失败，请稍后再试。'
}
</script>

<style scoped>
.xiangqi-page {
  background: #eef2eb;
  color: #1e2b23;
  display: grid;
  gap: 22px;
  grid-template-columns: minmax(560px, 1fr) minmax(360px, 430px);
  min-height: 100vh;
  padding: 22px;
}

.board-area {
  align-items: center;
  display: flex;
  justify-content: center;
  min-width: 0;
}

.side-area {
  align-content: start;
  display: grid;
  gap: 18px;
}

.loading-board {
  align-items: center;
  background: #f8faf6;
  border: 1px solid #dce4d5;
  border-radius: 8px;
  color: #526157;
  display: flex;
  font-weight: 700;
  justify-content: center;
  min-height: 620px;
  width: 100%;
}

@media (max-width: 1120px) {
  .xiangqi-page {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 720px) {
  .xiangqi-page {
    padding: 12px;
  }
}
</style>
