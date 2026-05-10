<template>
  <section class="log-panel">
    <div class="log-header">
      <h3>对局日志</h3>
      <span>最近 14 手</span>
    </div>

    <ol v-if="recentMoves.length" class="move-list">
      <li v-for="move in recentMoves" :key="move.move_number">
        <span class="move-no">#{{ move.move_number }}</span>
        <span class="actor">{{ move.by === 'ai' ? 'AI' : playerText(move.player, mode) }}</span>
        <span class="kind">{{ actionKindText(move.kind) }}</span>
        <span class="move-text">{{ describeMove(move) }}</span>
      </li>
    </ol>
    <p v-else class="empty">尚未行动</p>

    <div class="ai-summary">
      <div class="summary-title">
        <BrainCircuit :size="18" />
        <strong>AI 思考说明</strong>
      </div>
      <p>{{ aiSummary || '人机对战中，AI 完成行动后会显示采样搜索与评估摘要。' }}</p>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { BrainCircuit } from 'lucide-vue-next'

import type { GameMode, JunqiMoveRecord } from '@/types/junqi'
import { actionKindText, actionText, pieceText, playerText, sideText } from '@/utils/junqiCoordinates'

const props = defineProps<{
  moves: JunqiMoveRecord[]
  aiSummary: string | null
  mode: GameMode
}>()

const recentMoves = computed(() => props.moves.slice(-14))

function describeMove(move: JunqiMoveRecord): string {
  const piece = move.piece ? `${sideText(move.piece.side)}${pieceText(move.piece.kind, move.piece.label)}` : ''
  const captured = move.captured ? `，目标 ${sideText(move.captured.side)}${pieceText(move.captured.kind, move.captured.label)}` : ''
  const note = move.note ? `，${move.note}` : ''
  return `${piece ? `${piece} ` : ''}${actionText(move)}${captured}${note}`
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
  grid-template-columns: 42px 56px 48px minmax(0, 1fr);
  min-height: 40px;
  padding: 6px 10px;
}

.move-no {
  color: #738077;
  font-size: 12px;
}

.actor,
.kind {
  font-weight: 800;
}

.kind {
  color: #246b50;
}

.move-text {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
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
