<template>
  <div>
    <div class="page-head">
      <div>
        <h1>对读脊</h1>
        <p>投影文案与水位读实测同屏对读；策略页冻结位与本脊冻结旁读必须同向。</p>
      </div>
      <button class="secondary" @click="load">刷新</button>
    </div>
    <div class="panel" v-if="data">
      <p><strong>投影</strong></p>
      <p class="mono">{{ data.projection?.projection }}</p>
      <p style="margin-top: 1rem"><strong>水位实测</strong></p>
      <p class="mono">
        深度={{ data.watermark.depth }} / 上限={{ data.watermark.buffer_cap }} · 软={{
          data.watermark.soft_water
        }}
        · 硬={{ data.watermark.hard_water }} · 背压={{ data.watermark.backpressure }}
      </p>
      <p class="mono freeze-read" data-testid="freeze-side-read">
        冻结旁读：冻结={{ data.watermark.frozen }} · 冻结去向={{ data.watermark.freeze_dest }}
        · 旁路停放={{ data.watermark.parked ?? 0 }}
      </p>
      <p class="row" style="margin-top: 0.6rem">
        <span class="tag" :class="data.watermark.frozen === '是' ? 'bad' : 'ok'"
          >策略页冻结位同向：{{ data.watermark.frozen }}</span
        >
        <span class="tag park">{{ data.watermark.freeze_dest }}</span>
        <span class="tag warn" v-if="(data.watermark.parked ?? 0) > 0"
          >停放痕迹 {{ data.watermark.parked }} 条（不计深度）</span
        >
      </p>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { api } from "../api";
const data = ref(null);
async function load() {
  data.value = await api.get("/对读脊");
}
onMounted(load);
</script>
