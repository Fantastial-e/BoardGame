<template>
  <aside class="control-panel">
    <div class="panel-header">
      <div>
        <p class="eyebrow">当前棋类</p>
        <h2>五子棋</h2>
      </div>
      <span class="mode-pill">{{ modeText(mode) }}</span>
    </div>

    <div class="status-strip" :class="{ thinking: loading && mode === 'human_vs_ai' }">
      <LoaderCircle v-if="loading" class="spin" :size="18" />
      <CircleDot v-else :size="18" />
      <span>{{ statusText }}</span>
    </div>

    <section class="control-group">
      <label>对局模式</label>
      <div class="segmented">
        <button :class="{ active: mode === 'human_vs_ai' }" :disabled="loading" @click="emit('changeMode', 'human_vs_ai')">
          人类 vs AI
        </button>
        <button :class="{ active: mode === 'human_vs_human' }" :disabled="loading" @click="emit('changeMode', 'human_vs_human')">
          真人对抗
        </button>
      </div>
    </section>

    <section v-if="mode === 'human_vs_ai'" class="control-group">
      <label>玩家颜色</label>
      <div class="segmented">
        <button :class="{ active: playerColor === 'black' }" :disabled="loading" @click="emit('update:playerColor', 'black')">
          黑棋
        </button>
        <button :class="{ active: playerColor === 'white' }" :disabled="loading" @click="emit('update:playerColor', 'white')">
          白棋
        </button>
      </div>
    </section>

    <section v-if="mode === 'human_vs_ai'" class="control-group">
      <label>先手设置</label>
      <div class="segmented">
        <button :class="{ active: firstPlayer === 'human' }" :disabled="loading" @click="emit('update:firstPlayer', 'human')">
          玩家先手
        </button>
        <button :class="{ active: firstPlayer === 'ai' }" :disabled="loading" @click="emit('update:firstPlayer', 'ai')">
          AI 先手
        </button>
      </div>
    </section>

    <section v-if="mode === 'human_vs_ai'" class="control-group">
      <label>AI 难度</label>
      <div class="readonly-row">
        <BrainCircuit :size="18" />
        <span>顶尖 Expert</span>
      </div>
    </section>

    <section v-if="mode === 'human_vs_ai'" class="control-group">
      <label>AI 思考时间</label>
      <div class="segmented time">
        <button
          v-for="value in [2, 5, 10]"
          :key="value"
          :class="{ active: timeLimit === value }"
          :disabled="loading"
          @click="emit('update:timeLimit', value)"
        >
          {{ value }}秒
        </button>
      </div>
    </section>

    <section class="info-grid">
      <div>
        <span>{{ mode === 'human_vs_human' ? '模式' : '玩家' }}</span>
        <strong>{{ mode === 'human_vs_human' ? '黑白轮流' : colorText(state?.player_color ?? playerColor) }}</strong>
      </div>
      <div>
        <span>回合</span>
        <strong>{{ colorText(state?.current_turn ?? null) }}</strong>
      </div>
      <div>
        <span>结果</span>
        <strong>{{ resultText }}</strong>
      </div>
    </section>

    <p v-if="error" class="error-text">{{ error }}</p>

    <div class="actions">
      <button class="primary" :disabled="loading" @click="emit('restart')">
        <RotateCcw :size="18" />
        重新开始
      </button>
      <button class="secondary" :disabled="loading" @click="emit('back')">
        <ArrowLeft :size="18" />
        返回选择
      </button>
    </div>
  </aside>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { ArrowLeft, BrainCircuit, CircleDot, LoaderCircle, RotateCcw } from 'lucide-vue-next'

import type { ActorName, ColorName, GameMode, GameState } from '@/types/gomoku'
import { colorText } from '@/utils/coordinates'
import { modeText, statusText as getStatusText } from '@/utils/gomokuMode'

interface Props {
  state: GameState | null
  loading: boolean
  mode: GameMode
  playerColor: ColorName
  firstPlayer: ActorName
  timeLimit: number
  error: string | null
}

const props = defineProps<Props>()

const emit = defineEmits<{
  changeMode: [value: GameMode]
  'update:playerColor': [value: ColorName]
  'update:firstPlayer': [value: ActorName]
  'update:timeLimit': [value: number]
  restart: []
  back: []
}>()

const statusText = computed(() => {
  return getStatusText(props.state, props.loading, props.mode)
})

const resultText = computed(() => {
  if (!props.state?.winner) return '未分胜负'
  if (props.state.winner === 'draw') return '平局'
  return `${colorText(props.state.winner)}获胜`
})
</script>

<style scoped>
.control-panel {
  background: #f8faf6;
  border: 1px solid #dce4d5;
  border-radius: 8px;
  box-shadow: 0 12px 28px rgba(35, 48, 38, 0.08);
  display: grid;
  gap: 18px;
  padding: 22px;
}

.panel-header {
  align-items: flex-start;
  display: flex;
  justify-content: space-between;
  gap: 16px;
}

.eyebrow {
  color: #627066;
  font-size: 12px;
  letter-spacing: 0;
  margin: 0 0 4px;
}

h2 {
  color: #1e2b23;
  font-size: 24px;
  margin: 0;
}

.mode-pill,
.readonly-row {
  align-items: center;
  background: #e9efe5;
  border-radius: 6px;
  color: #304035;
  display: inline-flex;
  font-weight: 700;
  gap: 8px;
  padding: 8px 10px;
}

.status-strip {
  align-items: center;
  background: #eef3eb;
  border-left: 4px solid #55745f;
  border-radius: 6px;
  color: #24342a;
  display: flex;
  gap: 10px;
  min-height: 42px;
  padding: 10px 12px;
}

.status-strip.thinking {
  background: #fff4df;
  border-color: #c47b2d;
}

.spin {
  animation: spin 0.9s linear infinite;
}

.control-group {
  display: grid;
  gap: 8px;
}

label {
  color: #526054;
  font-size: 13px;
  font-weight: 700;
}

.segmented {
  background: #e7ece4;
  border-radius: 6px;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  padding: 4px;
}

.segmented.time {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

button {
  align-items: center;
  border: 0;
  border-radius: 5px;
  cursor: pointer;
  display: inline-flex;
  font: inherit;
  font-weight: 700;
  gap: 8px;
  justify-content: center;
  min-height: 38px;
}

.segmented button {
  background: transparent;
  color: #435047;
}

.segmented button.active {
  background: #fff;
  box-shadow: 0 1px 6px rgba(33, 43, 35, 0.12);
  color: #17231c;
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.62;
}

.info-grid {
  display: grid;
  gap: 10px;
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.info-grid div {
  background: #fff;
  border: 1px solid #e1e8dd;
  border-radius: 6px;
  display: grid;
  gap: 4px;
  min-height: 64px;
  padding: 10px;
}

.info-grid span {
  color: #67746b;
  font-size: 12px;
}

.info-grid strong {
  color: #1d2d23;
  font-size: 15px;
}

.actions {
  display: grid;
  gap: 10px;
  grid-template-columns: 1fr 1fr;
}

.primary {
  background: #246b50;
  color: #fff;
}

.secondary {
  background: #e6ece2;
  color: #26352b;
}

.error-text {
  background: #fff0ee;
  border: 1px solid #f1c2ba;
  border-radius: 6px;
  color: #a23a2b;
  margin: 0;
  padding: 10px 12px;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
