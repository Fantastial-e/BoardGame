<template>
  <main class="go-page">
    <section class="board-area">
      <GoBoard
        v-if="state"
        :board="state.board"
        :board-size="state.board_size"
        :current-turn="state.current_turn"
        :last-move="state.last_move"
        :disabled="boardDisabled"
        @place="handlePlace"
      />
      <div v-else class="loading-board">正在创建围棋对局...</div>
    </section>

    <section class="side-area">
      <GoControls
        :state="state"
        :loading="loading"
        :error="error"
        :mode="mode"
        :ai-level="aiLevel"
        @update:mode="changeMode"
        @update:ai-level="aiLevel = $event"
        @pass="passTurn"
        @resign="resign"
        @restart="restartGame"
        @back="goHome"
      />
      <GoMoveLog
        :mode="state?.mode ?? mode"
        :moves="state?.moves ?? []"
        :ai-summary="state?.ai_thinking_summary ?? null"
      />
    </section>
  </main>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import GoBoard from '@/components/go/GoBoard.vue'
import GoControls from '@/components/go/GoControls.vue'
import GoMoveLog from '@/components/go/GoMoveLog.vue'
import { createGoGame, passGoTurn, playGoMove, resetGoGame, resignGoGame } from '@/services/api'
import type { AILevel, GameMode, GoGameState, Point } from '@/types/go'
import { canPlaceGoStone } from '@/utils/goMode'
import { buildGoNewGameRequest, buildGoResetGameRequest } from '@/utils/goPayload'

const router = useRouter()
const state = ref<GoGameState | null>(null)
const loading = ref(false)
const error = ref<string | null>(null)
const mode = ref<GameMode>('human_vs_ai')
const aiLevel = ref<AILevel>('normal')

const boardDisabled = computed(() => !canPlaceGoStone(state.value, loading.value))

onMounted(() => {
  void createGame()
})

async function createGame(): Promise<void> {
  loading.value = true
  error.value = null
  try {
    state.value = await createGoGame(buildGoNewGameRequest({ mode: mode.value, aiLevel: aiLevel.value }))
    mode.value = state.value.mode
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
  try {
    state.value = await resetGoGame(buildGoResetGameRequest(state.value.game_id, { mode: mode.value, aiLevel: aiLevel.value }))
    mode.value = state.value.mode
  } catch (err) {
    error.value = readError(err)
  } finally {
    loading.value = false
  }
}

async function changeMode(value: GameMode): Promise<void> {
  if (loading.value || mode.value === value) return
  mode.value = value
  await restartGame()
}

async function handlePlace(point: Point): Promise<void> {
  if (!state.value || boardDisabled.value) return
  loading.value = true
  error.value = null
  try {
    state.value = await playGoMove(state.value.game_id, point.x, point.y)
  } catch (err) {
    error.value = readError(err)
  } finally {
    loading.value = false
  }
}

async function passTurn(): Promise<void> {
  if (!state.value || boardDisabled.value) return
  loading.value = true
  error.value = null
  try {
    state.value = await passGoTurn(state.value.game_id)
  } catch (err) {
    error.value = readError(err)
  } finally {
    loading.value = false
  }
}

async function resign(): Promise<void> {
  if (!state.value || boardDisabled.value) return
  loading.value = true
  error.value = null
  try {
    state.value = await resignGoGame(state.value.game_id)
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
.go-page {
  background: #eef2eb;
  color: #1e2b23;
  display: grid;
  gap: 22px;
  grid-template-columns: minmax(620px, 1fr) minmax(360px, 430px);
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
  .go-page {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 720px) {
  .go-page {
    padding: 12px;
  }
}
</style>
