<template>
  <aside class="control-panel">
    <div class="panel-header">
      <div>
        <p class="eyebrow">当前棋类</p>
        <h2>围棋</h2>
      </div>
      <span class="mode-pill">{{ goModeText(mode) }}</span>
    </div>

    <div class="status-strip" :class="{ thinking: loading && mode === 'human_vs_ai' }">
      <LoaderCircle v-if="loading" class="spin" :size="18" />
      <CircleDot v-else :size="18" />
      <span>{{ statusText }}</span>
    </div>

    <section class="control-group">
      <label>对战模式</label>
      <div class="segmented">
        <button :class="{ active: mode === 'human_vs_ai' }" :disabled="loading" @click="emit('update:mode', 'human_vs_ai')">
          人机对战
        </button>
        <button :class="{ active: mode === 'human_vs_human' }" :disabled="loading" @click="emit('update:mode', 'human_vs_human')">
          本地真人
        </button>
      </div>
    </section>

    <section v-if="mode === 'human_vs_ai'" class="control-group">
      <label>AI 难度</label>
      <div class="segmented three">
        <button
          v-for="level in aiLevels"
          :key="level.value"
          :class="{ active: aiLevel === level.value }"
          :disabled="loading"
          @click="emit('update:aiLevel', level.value)"
        >
          {{ level.label }}
        </button>
      </div>
    </section>

    <section class="info-grid">
      <div>
        <span>操作方</span>
        <strong>{{ goColorText(state?.current_turn ?? null) }}</strong>
      </div>
      <div>
        <span>黑方提子</span>
        <strong>{{ state?.black_captures ?? 0 }}</strong>
      </div>
      <div>
        <span>白方提子</span>
        <strong>{{ state?.white_captures ?? 0 }}</strong>
      </div>
      <div>
        <span>结果</span>
        <strong>{{ goResultText(state?.winner ?? null) }}</strong>
      </div>
    </section>

    <section v-if="state?.score" class="score-box">
      <div>
        <span>黑方简化分</span>
        <strong>{{ state.score.black_score }}</strong>
      </div>
      <div>
        <span>白方简化分</span>
        <strong>{{ state.score.white_score }}</strong>
      </div>
      <p>{{ state.score.scoring_note }}</p>
    </section>

    <p v-if="state?.message" class="message-text">{{ state.message }}</p>
    <p v-if="error" class="error-text">{{ error }}</p>

    <div class="actions">
      <button class="secondary" :disabled="actionDisabled" @click="emit('pass')">
        <SkipForward :size="18" />
        Pass
      </button>
      <button class="danger" :disabled="actionDisabled" @click="emit('resign')">
        <Flag :size="18" />
        认输
      </button>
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
import { ArrowLeft, CircleDot, Flag, LoaderCircle, RotateCcw, SkipForward } from 'lucide-vue-next'

import type { AILevel, GameMode, GoGameState } from '@/types/go'
import { goColorText } from '@/utils/goCoordinates'
import { goModeText, goResultText, goStatusText } from '@/utils/goMode'

interface Props {
  state: GoGameState | null
  loading: boolean
  error: string | null
  mode: GameMode
  aiLevel: AILevel
}

const props = defineProps<Props>()

const emit = defineEmits<{
  'update:mode': [value: GameMode]
  'update:aiLevel': [value: AILevel]
  pass: []
  resign: []
  restart: []
  back: []
}>()

const aiLevels: Array<{ value: AILevel; label: string }> = [
  { value: 'easy', label: '简单' },
  { value: 'normal', label: '普通' },
  { value: 'hard', label: '困难' },
]

const statusText = computed(() => goStatusText(props.state, props.loading, props.mode))

const actionDisabled = computed(() => {
  if (props.loading || !props.state || props.state.status !== 'playing') return true
  if (props.state.mode === 'human_vs_human') return false
  return props.state.current_turn !== props.state.player_color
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
  gap: 16px;
  justify-content: space-between;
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

.mode-pill {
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

.segmented.three {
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
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.info-grid div,
.score-box {
  background: #fff;
  border: 1px solid #e1e8dd;
  border-radius: 6px;
}

.info-grid div {
  display: grid;
  gap: 4px;
  min-height: 62px;
  padding: 10px;
}

.info-grid span,
.score-box span {
  color: #67746b;
  font-size: 12px;
}

.info-grid strong,
.score-box strong {
  color: #1d2d23;
  font-size: 16px;
}

.score-box {
  display: grid;
  gap: 8px;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  padding: 12px;
}

.score-box p {
  color: #68756d;
  grid-column: 1 / -1;
  line-height: 1.5;
  margin: 0;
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

.danger {
  background: #fff0ee;
  color: #9b3328;
}

.message-text {
  background: #edf3ea;
  border-radius: 6px;
  color: #2b3a31;
  margin: 0;
  padding: 10px 12px;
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
