<template>
  <section class="log-panel">
    <div class="log-header">
      <h3>对局日志</h3>
      <span>最近 12 手</span>
    </div>

    <ol v-if="recentMoves.length" class="move-list">
      <li v-for="move in recentMoves" :key="move.move_number">
        <span class="move-no">#{{ move.move_number }}</span>
        <span class="stone" :class="move.color" />
        <strong>{{ goMoveActorLabel(move, mode) }}</strong>
        <span>{{ actionText(move) }}</span>
        <span class="capture">{{ move.captured_count ? `提${move.captured_count}` : '' }}</span>
      </li>
    </ol>
    <p v-else class="empty">尚未落子</p>

    <div v-if="mode === 'human_vs_ai'" class="ai-summary">
      <div class="summary-title">
        <BrainCircuit :size="18" />
        <strong>AI 思考说明</strong>
      </div>
      <p>{{ aiSummary || 'AI 完成落子后会显示简短说明。' }}</p>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { BrainCircuit } from 'lucide-vue-next'

import type { GameMode, GoMoveRecord } from '@/types/go'
import { goMoveToLabel } from '@/utils/goCoordinates'
import { goMoveActorLabel } from '@/utils/goMode'

const props = defineProps<{
  mode: GameMode
  moves: GoMoveRecord[]
  aiSummary: string | null
}>()

const recentMoves = computed(() => props.moves.slice(-12))

function actionText(move: GoMoveRecord): string {
  if (move.kind === 'move') return goMoveToLabel(move)
  if (move.kind === 'pass') return 'Pass'
  return '认输'
}
</script>

<style scoped>
.log-panel {
  background: #f8faf6;
  border: 1px solid #dce4d5;
  border-radius: 8px;
  display: grid;
  gap: 16px;
  padding: 18px;
}

.log-header {
  align-items: baseline;
  display: flex;
  justify-content: space-between;
}

h3 {
  color: #1e2b23;
  font-size: 18px;
  margin: 0;
}

.log-header span,
.empty {
  color: #68756d;
  font-size: 13px;
}

.move-list {
  display: grid;
  gap: 8px;
  list-style: none;
  margin: 0;
  padding: 0;
}

.move-list li {
  align-items: center;
  background: #fff;
  border: 1px solid #e3eadf;
  border-radius: 6px;
  color: #334139;
  display: grid;
  gap: 8px;
  grid-template-columns: 44px 18px 72px minmax(0, 1fr) 40px;
  min-height: 38px;
  padding: 6px 10px;
}

.move-no {
  color: #738077;
  font-size: 12px;
}

.stone {
  border-radius: 999px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.25);
  display: inline-block;
  height: 14px;
  width: 14px;
}

.stone.black {
  background: radial-gradient(circle at 35% 25%, #777, #111 55%, #000);
}

.stone.white {
  background: radial-gradient(circle at 35% 25%, #fff, #e8e3d8 62%, #c7bead);
}

.capture {
  color: #a34722;
  font-weight: 700;
}

.ai-summary {
  background: #edf3ea;
  border-radius: 6px;
  color: #2b3a31;
  display: grid;
  gap: 8px;
  padding: 12px;
}

.summary-title {
  align-items: center;
  display: flex;
  gap: 8px;
}

.ai-summary p {
  line-height: 1.55;
  margin: 0;
}
</style>
