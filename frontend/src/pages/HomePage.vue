<template>
  <main class="home-page">
    <section class="home-hero">
      <div class="hero-copy">
        <p class="eyebrow">Board Game AI Arena</p>
        <h1>AI 棋类竞技场</h1>
        <p class="subtitle">选择棋类，进入传统棋类 AI 对抗训练场。</p>
      </div>
    </section>

    <section class="game-grid" aria-label="棋类选择">
      <RouterLink class="game-card enabled" to="/gomoku">
        <div class="game-board-mini gomoku-mini" aria-hidden="true">
          <span v-for="n in 9" :key="n" />
        </div>
        <div>
          <h2>五子棋</h2>
          <p>19×19 无禁手，人类 vs ExpertAI。</p>
        </div>
        <span class="entry">开始对局</span>
      </RouterLink>

      <RouterLink class="game-card enabled" to="/xiangqi">
        <div class="game-board-mini xiangqi-mini" aria-hidden="true">
          <span>楚河</span>
          <span>汉界</span>
        </div>
        <div>
          <h2>中国象棋</h2>
          <p>9路×10行，支持人机对战与本地真人对抗。</p>
        </div>
        <span class="entry">开始对局</span>
      </RouterLink>

      <RouterLink class="game-card enabled" to="/go">
        <div class="game-board-mini go-mini" aria-hidden="true">
          <span class="go-stone black" />
          <span class="go-stone white" />
        </div>
        <div>
          <h2>围棋</h2>
          <p>19路标准棋盘，支持本地真人对抗与人机对战。</p>
        </div>
        <span class="entry">开始对局</span>
      </RouterLink>

      <RouterLink class="game-card enabled" to="/junqi">
        <div class="game-board-mini junqi-mini" aria-hidden="true">
          <span class="rail horizontal" />
          <span class="rail vertical left" />
          <span class="rail vertical right" />
          <span class="camp c1" />
          <span class="camp c2" />
          <span class="piece-back">军</span>
        </div>
        <div>
          <h2>翻棋军棋</h2>
          <p>陆战翻翻棋，支持本地真人对抗与最强 AI。</p>
        </div>
        <span class="entry">开始对局</span>
      </RouterLink>

    </section>
  </main>
</template>

<style scoped>
.home-page {
  background:
    linear-gradient(180deg, rgba(238, 242, 232, 0.92), rgba(247, 247, 241, 0.98)),
    url('data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" width="160" height="160" viewBox="0 0 160 160"%3E%3Cpath d="M0 40h160M0 80h160M0 120h160M40 0v160M80 0v160M120 0v160" stroke="%23d5ddcf" stroke-width="1"/%3E%3C/svg%3E');
  color: #1e2b23;
  min-height: 100vh;
  padding: 56px clamp(20px, 4vw, 72px);
}

.home-hero {
  display: grid;
  min-height: 230px;
  place-items: end start;
}

.hero-copy {
  max-width: 760px;
}

.eyebrow {
  color: #526559;
  font-size: 14px;
  font-weight: 800;
  letter-spacing: 0;
  margin: 0 0 10px;
}

h1 {
  font-size: clamp(44px, 7vw, 88px);
  line-height: 1;
  margin: 0;
}

.subtitle {
  color: #526157;
  font-size: 20px;
  line-height: 1.6;
  margin: 18px 0 0;
}

.game-grid {
  display: grid;
  gap: 18px;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  margin-top: 36px;
}

.game-card {
  background: #ffffff;
  border: 1px solid #dce4d5;
  border-radius: 8px;
  color: inherit;
  display: grid;
  gap: 18px;
  min-height: 260px;
  padding: 20px;
  text-decoration: none;
}

.game-card.enabled {
  box-shadow: 0 14px 34px rgba(35, 48, 38, 0.12);
}

.game-board-mini {
  border-radius: 6px;
  min-height: 118px;
}

.gomoku-mini {
  background:
    radial-gradient(circle at 25% 25%, #111 0 8px, transparent 9px),
    radial-gradient(circle at 62% 45%, #f7f3ea 0 8px, transparent 9px),
    linear-gradient(90deg, rgba(45, 34, 22, 0.34) 1px, transparent 1px),
    linear-gradient(rgba(45, 34, 22, 0.34) 1px, transparent 1px),
    #ddb66f;
  background-size: auto, auto, 22px 22px, 22px 22px, auto;
}

.xiangqi-mini {
  align-items: center;
  background:
    radial-gradient(circle at 11% 82%, #b73229 0 7px, transparent 8px),
    radial-gradient(circle at 50% 18%, #222b27 0 7px, transparent 8px),
    radial-gradient(circle at 88% 82%, #b73229 0 7px, transparent 8px),
    linear-gradient(90deg, rgba(69, 42, 18, 0.36) 1px, transparent 1px),
    linear-gradient(rgba(69, 42, 18, 0.36) 1px, transparent 1px),
    #e5bd72;
  background-size: auto, auto, auto, 24px 24px, 24px 24px, auto;
  color: rgba(76, 44, 18, 0.76);
  display: flex;
  font-family: "KaiTi", "STKaiti", "PingFang SC", serif;
  font-size: 22px;
  font-weight: 900;
  justify-content: space-around;
}

.go-mini {
  background:
    radial-gradient(circle at 22% 22%, rgba(42, 34, 24, 0.75) 0 4px, transparent 5px),
    radial-gradient(circle at 50% 50%, rgba(42, 34, 24, 0.75) 0 4px, transparent 5px),
    radial-gradient(circle at 78% 78%, rgba(42, 34, 24, 0.75) 0 4px, transparent 5px),
    linear-gradient(90deg, rgba(45, 34, 22, 0.38) 1px, transparent 1px),
    linear-gradient(rgba(45, 34, 22, 0.38) 1px, transparent 1px),
    #ddb66f;
  background-size: auto, auto, auto, 18px 18px, 18px 18px, auto;
  display: grid;
  place-items: center;
  position: relative;
}

.go-stone {
  border-radius: 999px;
  box-shadow: 0 4px 12px rgba(20, 15, 10, 0.28);
  height: 28px;
  position: absolute;
  width: 28px;
}

.go-stone.black {
  background: radial-gradient(circle at 35% 25%, #777, #111 58%, #000);
  left: 26%;
  top: 30%;
}

.go-stone.white {
  background: radial-gradient(circle at 35% 25%, #fff, #e9e3d8 62%, #c7bead);
  bottom: 28%;
  right: 25%;
}

.junqi-mini {
  background:
    linear-gradient(180deg, #efe6c8, #d7dccb 52%, #efe6c8);
  overflow: hidden;
  position: relative;
}

.junqi-mini::before {
  background:
    linear-gradient(90deg, rgba(64, 75, 58, 0.34) 1px, transparent 1px),
    linear-gradient(rgba(64, 75, 58, 0.34) 1px, transparent 1px);
  background-size: 28px 16px;
  content: "";
  inset: 12px 18px;
  position: absolute;
}

.junqi-mini .rail {
  background: #2a3d32;
  border-radius: 999px;
  position: absolute;
}

.junqi-mini .rail.horizontal {
  height: 5px;
  left: 18px;
  right: 18px;
  top: 42px;
}

.junqi-mini .rail.vertical {
  bottom: 16px;
  top: 18px;
  width: 5px;
}

.junqi-mini .rail.left {
  left: 26px;
}

.junqi-mini .rail.right {
  right: 26px;
}

.junqi-mini .camp {
  background: rgba(69, 130, 92, 0.26);
  border: 2px solid rgba(47, 101, 71, 0.82);
  border-radius: 999px;
  height: 22px;
  position: absolute;
  width: 22px;
}

.junqi-mini .c1 {
  left: 42%;
  top: 36%;
}

.junqi-mini .c2 {
  right: 22%;
  top: 62%;
}

.junqi-mini .piece-back {
  align-items: center;
  background: linear-gradient(135deg, #586858, #273629);
  border-radius: 6px;
  color: #fff7dd;
  display: flex;
  font-family: "KaiTi", "STKaiti", "PingFang SC", serif;
  font-size: 22px;
  font-weight: 900;
  height: 34px;
  justify-content: center;
  left: 26%;
  position: absolute;
  top: 56%;
  width: 42px;
}

h2 {
  font-size: 24px;
  margin: 0 0 8px;
}

p {
  color: #5e6b62;
  line-height: 1.55;
  margin: 0;
}

.entry {
  align-self: end;
  color: #246b50;
  font-weight: 800;
}

@media (max-width: 1080px) {
  .game-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .game-grid {
    grid-template-columns: 1fr;
  }
}
</style>
