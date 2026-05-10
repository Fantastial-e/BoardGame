<template>
  <section class="log-panel">
    <div class="log-header">
      <h3>对局日志</h3>
      <span>最近 12 手</span>
    </div>

    <ol v-if="recentMoves.length" class="move-list">
      <li v-for="move in recentMoves" :key="move.move_number">
        <span class="move-no">#{{ move.move_number }}</span>
        <span class="piece" :class="move.side">{{ pieceText(move.piece) }}</span>
        <strong>{{ move.by === 'ai' ? 'AI' : sideText(move.side) }}</strong>
        <span class="move-text">{{ moveText(move) }}</span>
        <span class="capture">{{ move.captured ? `吃${pieceText(move.captured)}` : '' }}</span>
      </li>
    </ol>
    <p v-else class="empty">尚未走棋</p>

    <div class="ai-summary">
      <div class="summary-title">
        <BrainCircuit :size="18" />
        <strong>AI 思考说明</strong>
      </div>
      <p>{{ aiSummary || '人机对战中，AI 完成走棋后会显示简短说明。' }}</p>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { BrainCircuit } from 'lucide-vue-next'

import type { XiangqiMoveRecord } from '@/types/xiangqi'
import { moveText, pieceText, sideText } from '@/utils/xiangqiCoordinates'

const props = defineProps<{
  moves: XiangqiMoveRecord[]
  aiSummary: string | null
}>()

const recentMoves = computed(() => props.moves.slice(-12))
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
  grid-template-columns: 44px 26px 54px minmax(0, 1fr) 44px;
  min-height: 40px;
  padding: 6px 10px;
}

.move-no {
  color: #738077;
  font-size: 12px;
}

.piece {
  align-items: center;
  border: 1px solid currentColor;
  border-radius: 999px;
  display: inline-flex;
  font-family: "KaiTi", "STKaiti", "PingFang SC", serif;
  font-weight: 900;
  height: 24px;
  justify-content: center;
  width: 24px;
}

.piece.red {
  color: #b92d25;
}

.piece.black {
  color: #202825;
}

.move-text {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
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
