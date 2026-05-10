<template>
  <div ref="wrapperRef" class="go-board-shell">
    <canvas
      ref="canvasRef"
      class="go-canvas"
      :class="{ 'is-disabled': disabled }"
      aria-label="围棋棋盘"
      @click="handleClick"
      @mousemove="handleMouseMove"
      @mouseleave="hoverPoint = null"
    />
  </div>
</template>

<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'

import { createBoardGeometry, snapToIntersection, type BoardGeometry } from '@/utils/boardGeometry'
import type { Board, ColorName, GoMoveRecord, Point } from '@/types/go'

interface Props {
  board: Board
  boardSize: number
  currentTurn: ColorName | null
  lastMove: GoMoveRecord | null
  disabled?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  disabled: false,
})

const emit = defineEmits<{
  place: [point: Point]
}>()

const wrapperRef = ref<HTMLDivElement | null>(null)
const canvasRef = ref<HTMLCanvasElement | null>(null)
const hoverPoint = ref<Point | null>(null)
const size = ref({ width: 760, height: 760 })

let resizeObserver: ResizeObserver | null = null

onMounted(() => {
  resizeObserver = new ResizeObserver((entries) => {
    const rect = entries[0]?.contentRect
    if (!rect) return
    const edge = Math.max(320, Math.min(rect.width, window.innerHeight - 44))
    size.value = { width: edge, height: edge }
  })
  if (wrapperRef.value) resizeObserver.observe(wrapperRef.value)
  void nextTick(render)
})

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
})

watch(
  () => [props.board, props.currentTurn, props.lastMove, props.disabled, hoverPoint.value, size.value],
  () => void nextTick(render),
  { deep: true },
)

function handleClick(event: MouseEvent): void {
  if (props.disabled) return
  const point = eventToPoint(event)
  if (!point || props.board[point.y]?.[point.x] !== 0) return
  emit('place', point)
}

function handleMouseMove(event: MouseEvent): void {
  if (props.disabled) {
    hoverPoint.value = null
    return
  }
  const point = eventToPoint(event)
  hoverPoint.value = point && props.board[point.y]?.[point.x] === 0 ? point : null
}

function eventToPoint(event: MouseEvent): Point | null {
  const canvas = canvasRef.value
  if (!canvas) return null
  const rect = canvas.getBoundingClientRect()
  const x = (event.clientX - rect.left) * (size.value.width / rect.width)
  const y = (event.clientY - rect.top) * (size.value.height / rect.height)
  const point = snapToIntersection(x, y, geometry(), props.boardSize)
  return point ? { x: point.x, y: point.y } : null
}

function geometry(): BoardGeometry {
  return createBoardGeometry(size.value.width, size.value.height, props.boardSize)
}

function render(): void {
  const canvas = canvasRef.value
  if (!canvas) return
  const dpr = window.devicePixelRatio || 1
  canvas.style.width = `${size.value.width}px`
  canvas.style.height = `${size.value.height}px`
  canvas.width = Math.floor(size.value.width * dpr)
  canvas.height = Math.floor(size.value.height * dpr)

  const ctx = canvas.getContext('2d')
  if (!ctx) return
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  const geo = geometry()
  drawWood(ctx, geo)
  drawCoordinates(ctx, geo)
  drawGrid(ctx, geo)
  drawStones(ctx, geo)
  drawHover(ctx, geo)
}

function drawWood(ctx: CanvasRenderingContext2D, geo: BoardGeometry): void {
  const gradient = ctx.createLinearGradient(0, 0, geo.width, geo.height)
  gradient.addColorStop(0, '#f0cf8c')
  gradient.addColorStop(0.45, '#d9aa5f')
  gradient.addColorStop(1, '#efcf91')
  ctx.fillStyle = gradient
  ctx.fillRect(0, 0, geo.width, geo.height)

  ctx.save()
  ctx.globalAlpha = 0.2
  for (let i = 0; i < 76; i += 1) {
    const y = (i * 29) % geo.height
    ctx.strokeStyle = i % 2 === 0 ? '#875a2b' : '#ffe7ae'
    ctx.lineWidth = 0.7 + (i % 4) * 0.18
    ctx.beginPath()
    for (let x = -20; x <= geo.width + 20; x += 24) {
      const wave = Math.sin((x + i * 11) / 46) * 4.5
      if (x === -20) ctx.moveTo(x, y + wave)
      else ctx.lineTo(x, y + wave)
    }
    ctx.stroke()
  }
  ctx.restore()
}

function drawCoordinates(ctx: CanvasRenderingContext2D, geo: BoardGeometry): void {
  const letters = 'ABCDEFGHIJKLMNOPQRS'
  ctx.save()
  ctx.fillStyle = 'rgba(38, 31, 22, 0.76)'
  ctx.font = `700 ${Math.max(11, geo.cell * 0.32)}px Inter, "PingFang SC", sans-serif`
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  for (let i = 0; i < props.boardSize; i += 1) {
    const px = geo.originX + i * geo.cell
    const py = geo.originY + i * geo.cell
    ctx.fillText(letters[i] ?? '', px, geo.originY - geo.cell * 0.6)
    ctx.fillText(`${i + 1}`, geo.originX - geo.cell * 0.68, py)
  }
  ctx.restore()
}

function drawGrid(ctx: CanvasRenderingContext2D, geo: BoardGeometry): void {
  ctx.save()
  ctx.strokeStyle = 'rgba(42, 32, 20, 0.86)'
  ctx.lineWidth = 1.15
  for (let i = 0; i < props.boardSize; i += 1) {
    const offset = i * geo.cell
    ctx.beginPath()
    ctx.moveTo(geo.originX, geo.originY + offset)
    ctx.lineTo(geo.originX + geo.boardPixelSize, geo.originY + offset)
    ctx.stroke()

    ctx.beginPath()
    ctx.moveTo(geo.originX + offset, geo.originY)
    ctx.lineTo(geo.originX + offset, geo.originY + geo.boardPixelSize)
    ctx.stroke()
  }

  ctx.lineWidth = 2.1
  ctx.strokeRect(geo.originX, geo.originY, geo.boardPixelSize, geo.boardPixelSize)
  drawStarPoints(ctx, geo)
  ctx.restore()
}

function drawStarPoints(ctx: CanvasRenderingContext2D, geo: BoardGeometry): void {
  let stars: number[]
  if (props.boardSize === 19) stars = [3, 9, 15]
  else if (props.boardSize === 13) stars = [3, 6, 9]
  else stars = [2, 4, 6]

  ctx.fillStyle = 'rgba(42, 32, 20, 0.82)'
  for (const x of stars) {
    for (const y of stars) {
      const px = geo.originX + x * geo.cell
      const py = geo.originY + y * geo.cell
      ctx.beginPath()
      ctx.arc(px, py, Math.max(3.5, geo.cell * 0.1), 0, Math.PI * 2)
      ctx.fill()
    }
  }
}

function drawStones(ctx: CanvasRenderingContext2D, geo: BoardGeometry): void {
  const radius = geo.cell * 0.45
  for (let y = 0; y < props.board.length; y += 1) {
    for (let x = 0; x < props.board[y].length; x += 1) {
      const cell = props.board[y][x]
      if (cell === 0) continue
      drawStone(ctx, geo.originX + x * geo.cell, geo.originY + y * geo.cell, radius, cell)
    }
  }

  if (props.lastMove?.kind === 'move' && props.lastMove.x !== null && props.lastMove.y !== null) {
    const px = geo.originX + props.lastMove.x * geo.cell
    const py = geo.originY + props.lastMove.y * geo.cell
    ctx.save()
    ctx.fillStyle = props.lastMove.color === 'black' ? '#f5efe1' : '#25221d'
    ctx.beginPath()
    ctx.arc(px, py, Math.max(3.2, radius * 0.18), 0, Math.PI * 2)
    ctx.fill()
    ctx.restore()
  }
}

function drawStone(ctx: CanvasRenderingContext2D, x: number, y: number, radius: number, cell: 1 | 2): void {
  ctx.save()
  ctx.shadowColor = 'rgba(0, 0, 0, 0.32)'
  ctx.shadowBlur = 8
  ctx.shadowOffsetY = 3
  const gradient = ctx.createRadialGradient(x - radius * 0.35, y - radius * 0.42, radius * 0.1, x, y, radius)
  if (cell === 1) {
    gradient.addColorStop(0, '#77756d')
    gradient.addColorStop(0.48, '#20201d')
    gradient.addColorStop(1, '#050505')
  } else {
    gradient.addColorStop(0, '#ffffff')
    gradient.addColorStop(0.56, '#f1ede4')
    gradient.addColorStop(1, '#c5bcae')
  }
  ctx.fillStyle = gradient
  ctx.beginPath()
  ctx.arc(x, y, radius, 0, Math.PI * 2)
  ctx.fill()
  ctx.restore()
}

function drawHover(ctx: CanvasRenderingContext2D, geo: BoardGeometry): void {
  if (!hoverPoint.value || !props.currentTurn) return
  const px = geo.originX + hoverPoint.value.x * geo.cell
  const py = geo.originY + hoverPoint.value.y * geo.cell
  ctx.save()
  ctx.globalAlpha = 0.42
  drawStone(ctx, px, py, geo.cell * 0.43, props.currentTurn === 'black' ? 1 : 2)
  ctx.restore()
}
</script>

<style scoped>
.go-board-shell {
  align-items: center;
  display: flex;
  justify-content: center;
  min-height: 620px;
  width: 100%;
}

.go-canvas {
  border: 1px solid rgba(66, 47, 27, 0.38);
  box-shadow: 0 18px 42px rgba(34, 26, 15, 0.23);
  cursor: crosshair;
  display: block;
  max-width: min(100%, calc(100vh - 44px));
}

.go-canvas.is-disabled {
  cursor: not-allowed;
}

@media (max-width: 900px) {
  .go-board-shell {
    min-height: 360px;
  }
}
</style>
