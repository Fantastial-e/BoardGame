<template>
  <main class="gomoku-page">
    <section class="board-area">
      <GomokuBoard
        v-if="state"
        :board="state.board"
        :board-size="state.board_size"
        :last-move="state.last_move"
        :winning-line="state.winning_line"
        :disabled="boardDisabled"
        @place="handlePlace"
      />
      <div v-else class="loading-board">正在创建五子棋对局...</div>
    </section>

    <section class="side-area">
      <GomokuControls
        v-model:player-color="playerColor"
        v-model:first-player="firstPlayer"
        v-model:time-limit="timeLimit"
        :state="state"
        :loading="loading"
        :mode="state?.mode ?? mode"
        :error="error"
        @change-mode="changeMode"
        @restart="restartGame"
        @back="goHome"
      />
      <MoveLog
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

import GomokuBoard from '@/components/gomoku/GomokuBoard.vue'
import GomokuControls from '@/components/gomoku/GomokuControls.vue'
import MoveLog from '@/components/gomoku/MoveLog.vue'
import { createGomokuGame, playHumanMove, resetGomokuGame } from '@/services/api'
import type { ActorName, ColorName, GameMode, GameState, Point } from '@/types/gomoku'
import { canPlaceStone } from '@/utils/gomokuMode'
import { buildGomokuNewGameRequest, buildGomokuResetGameRequest } from '@/utils/gomokuPayload'

const router = useRouter()
const state = ref<GameState | null>(null)
const loading = ref(false)
const error = ref<string | null>(null)
const playerColor = ref<ColorName>('black')
const firstPlayer = ref<ActorName>('human')
const timeLimit = ref(5)
const mode = ref<GameMode>('human_vs_ai')

const boardDisabled = computed(() => {
  return !canPlaceStone(state.value, loading.value)
})

onMounted(() => {
  void createGame()
})

async function createGame(): Promise<void> {
  loading.value = true
  error.value = null
  try {
    state.value = await createGomokuGame(buildGamePayload(mode.value))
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
  await resetToMode(mode.value)
}

async function changeMode(nextMode: GameMode): Promise<void> {
  if (loading.value || (state.value?.mode ?? mode.value) === nextMode) return
  await resetToMode(nextMode)
}

async function resetToMode(nextMode: GameMode): Promise<void> {
  loading.value = true
  error.value = null
  try {
    if (state.value) {
      state.value = await resetGomokuGame(buildGomokuResetGameRequest(state.value.game_id, buildGameOptions(nextMode)))
    } else {
      state.value = await createGomokuGame(buildGamePayload(nextMode))
    }
    mode.value = state.value.mode
  } catch (err) {
    error.value = readError(err)
  } finally {
    loading.value = false
  }
}

async function handlePlace(point: Point): Promise<void> {
  if (!state.value || boardDisabled.value) return
  loading.value = true
  error.value = null
  try {
    state.value = await playHumanMove(state.value.game_id, point.x, point.y)
  } catch (err) {
    error.value = readError(err)
  } finally {
    loading.value = false
  }
}

function goHome(): void {
  void router.push('/')
}

function buildGameOptions(nextMode: GameMode) {
  return {
    mode: nextMode,
    playerColor: playerColor.value,
    firstPlayer: firstPlayer.value,
    timeLimit: timeLimit.value,
  }
}

function buildGamePayload(nextMode: GameMode) {
  return buildGomokuNewGameRequest(buildGameOptions(nextMode))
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
.gomoku-page {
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
  .gomoku-page {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 720px) {
  .gomoku-page {
    padding: 12px;
  }
}
</style>
