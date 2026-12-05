<template>
  <div>
    <div class="page-head">
      <div>
        <h1>水位读</h1>
        <p>当前在缓深度相对软硬水位；旁路停放不计入深度，冻结标志与去向同屏对读。</p>
      </div>
      <button class="secondary" @click="load">刷新</button>
    </div>
    <div class="hero-strip" v-if="w">
      <div class="stat"><b>{{ w.depth }}</b><span>当前在缓深度</span></div>
      <div class="stat"><b>{{ w.parked ?? 0 }}</b><span>旁路停放（不计深度）</span></div>
      <div class="stat"><b>{{ w.soft_water }}</b><span>软水位</span></div>
      <div class="stat"><b>{{ w.hard_water }}</b><span>硬水位</span></div>
      <div class="stat"><b>{{ w.buffer_cap }}</b><span>缓冲上限</span></div>
      <div class="stat">
        <b :class="w.frozen === '是' ? 'freeze-on' : 'freeze-off'">{{ w.frozen }}</b>
        <span>冻结标志 · {{ w.freeze_dest }}</span>
      </div>
    </div>
    <div class="panel" v-if="w">
      <p>
        软水位：
        <span class="tag" :class="w.over_soft ? 'warn' : 'ok'">{{ w.over_soft ? "已过" : "未过" }}</span>
        硬水位：
        <span class="tag" :class="w.over_hard ? 'bad' : 'ok'">{{ w.over_hard ? "已过" : "未过" }}</span>
        冻结：
        <span class="tag" :class="w.frozen === '是' ? 'bad' : 'ok'">{{ w.frozen }}</span>
        冻结去向：<span class="tag park">{{ w.freeze_dest }}</span>
        旁路停放：<b class="mono">{{ w.parked ?? 0 }}</b> 条
      </p>
      <p class="msg">
        冻结期间的拒收/停放由策略页「冻结去向」裁决，与硬水位拒收、离线待补互不冒充；解冻后停放笔转入在缓，深度变化可在入缓条看到「停放→在缓」第二道变化。
      </p>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";
const w = ref(null);
async function load() {
  w.value = await api.get("/水位读");
}
onMounted(load);
</script>
