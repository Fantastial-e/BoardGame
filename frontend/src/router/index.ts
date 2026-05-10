import { createRouter, createWebHistory } from 'vue-router'

import GomokuPage from '@/pages/GomokuPage.vue'
import GoPage from '@/pages/GoPage.vue'
import HomePage from '@/pages/HomePage.vue'
import JunqiPage from '@/pages/JunqiPage.vue'
import XiangqiPage from '@/pages/XiangqiPage.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: HomePage },
    { path: '/gomoku', name: 'gomoku', component: GomokuPage },
    { path: '/go', name: 'go', component: GoPage },
    { path: '/xiangqi', name: 'xiangqi', component: XiangqiPage },
    { path: '/junqi', name: 'junqi', component: JunqiPage },
  ],
})

export default router
