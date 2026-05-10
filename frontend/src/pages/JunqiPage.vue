<template>
  <main class="junqi-page">
    <section class="board-area">
      <JunqiBoard
        v-if="state"
        :board="state.board"
        :selected="selected"
        :legal-actions="selectedLegalActions"
        :last-move="state.last_move"
        :disabled="boardDisabled"
        @square="handleSquare"
      />
      <div v-else class="loading-board">正在创建翻棋军棋对局...</div>
    </section>

    <section class="side-area">
      <JunqiControls
        :state="state"
        :loading="loading"
        :error="error"
        :mode="mode"
        @update:mode="changeMode"
        @restart="restartGame"
        @resign="resignGame"
        @back="goHome"
      />
      <JunqiMoveLog :moves="state?.moves ?? []" :ai-summary="state?.ai_thinking_summary ?? null" :mode="mode" />
    </section>
  </main>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import JunqiBoard from '@/components/junqi/JunqiBoard.vue'
import JunqiControls from '@/components/junqi/JunqiControls.vue'
import JunqiMoveLog from '@/components/junqi/JunqiMoveLog.vue'
import { createJunqiGame, playJunqiAction, resignJunqiGame, resetJunqiGame } from '@/services/api'
import type { GameMode, JunqiAction, JunqiGameState, Point } from '@/types/junqi'
import { buildJunqiNewGameRequest, buildJunqiResetGameRequest } from '@/utils/junqiPayload'

const router = useRouter()
const state = ref<JunqiGameState | null>(null)
const loading = ref(false)
const error = ref<string | null>(null)
const selected = ref<Point | null>(null)
const mode = ref<GameMode>('human_ai')
const aiTimeLimitSeconds = 2

const boardDisabled = computed(() => {
  if (loading.value || !state.value) return true
  if (state.value.status !== 'playing') return true
  if (state.value.mode === 'human_ai') return state.value.current_player !== 'player1'
  return false
})

const selectedLegalActions = computed<JunqiAction[]>(() => {
  if (!selected.value || !state.value) return []
  return state.value.legal_actions.filter(
    (action) =>
      (action.kind === 'move' || action.kind === 'attack') &&
      action.from_x === selected.value?.x &&
      action.from_y === selected.value?.y,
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
    state.value = await createJunqiGame(buildJunqiNewGameRequest({ mode: mode.value, aiTimeLimitSeconds }))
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
    state.value = await resetJunqiGame(
      buildJunqiResetGameRequest(state.value.game_id, { mode: mode.value, aiTimeLimitSeconds }),
    )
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

async function resignGame(): Promise<void> {
  if (!state.value || boardDisabled.value) return
  loading.value = true
  error.value = null
  selected.value = null
  try {
    state.value = await resignJunqiGame(state.value.game_id)
  } catch (err) {
    error.value = readError(err)
  } finally {
    loading.value = false
  }
}

async function handleSquare(point: Point): Promise<void> {
  if (!state.value || boardDisabled.value) return
  const cell = state.value.board[point.y]?.[point.x]
  if (!cell) return

  if (selected.value) {
    const action = selectedLegalActions.value.find((item) => item.to_x === point.x && item.to_y === point.y)
    if (action) {
      await submitAction(action)
      return
    }
    if (isOwnRevealedPiece(point)) {
      selectPiece(point)
      return
    }
    selected.value = null
    error.value = '非法行动：请选择高亮位置移动或攻击。'
    return
  }

  if (cell.piece && !cell.piece.revealed) {
    const reveal = state.value.legal_actions.find(
      (action) => action.kind === 'reveal' && action.to_x === point.x && action.to_y === point.y,
    )
    if (reveal) await submitAction(reveal)
    return
  }

  if (isOwnRevealedPiece(point)) {
    selectPiece(point)
    return
  }

  error.value = state.value.current_side ? '请选择己方已翻开的棋子，或翻开暗子。' : '请先翻开一枚暗子确定阵营。'
}

function isOwnRevealedPiece(point: Point): boolean {
  if (!state.value?.current_side) return false
  const piece = state.value.board[point.y]?.[point.x]?.piece
  return Boolean(piece?.revealed && piece.side === state.value.current_side)
}

function selectPiece(point: Point): void {
  if (!state.value) return
  const actions = state.value.legal_actions.filter(
    (action) =>
      (action.kind === 'move' || action.kind === 'attack') && action.from_x === point.x && action.from_y === point.y,
  )
  if (!actions.length) {
    selected.value = null
    error.value = '该棋子当前没有合法移动或攻击。'
    return
  }
  selected.value = point
  error.value = null
}

async function submitAction(action: JunqiAction): Promise<void> {
  if (!state.value) return
  loading.value = true
  error.value = null
  selected.value = null
  try {
    state.value = await playJunqiAction(state.value.game_id, action)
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
.junqi-page {
  background: #eef2eb;
  color: #1e2b23;
  display: grid;
  gap: 22px;
  grid-template-columns: minmax(480px, 1fr) minmax(360px, 430px);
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

@media (max-width: 1040px) {
  .junqi-page {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 680px) {
  .junqi-page {
    padding: 12px;
  }
}
</style>
