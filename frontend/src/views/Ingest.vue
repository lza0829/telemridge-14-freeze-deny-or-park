<template>
  <div>
    <div class="page-head">
      <div>
        <h1>入缓条</h1>
        <p>上行采样写入缓冲；冻结期间听策略页「冻结去向」裁决，硬水位时听背压骨。</p>
      </div>
      <button class="secondary" @click="load">刷新</button>
    </div>

    <div class="panel stance" v-if="policy && water">
      <span>冻结标志：<b class="tag" :class="policy.frozen === '是' ? 'bad' : 'ok'">{{
        policy.frozen
      }}</b></span>
      <span>冻结去向：<b class="stance-dest">{{ policy.freeze_dest }}</b></span>
      <span>在缓深度：<b class="mono">{{ water.depth }}</b>（不含停放）</span>
      <span>旁路停放：<b class="mono">{{ water.parked }}</b> 条</span>
    </div>

    <div class="panel">
      <div class="row">
        <label
          >端编号
          <input v-model.number="deviceId" type="number" min="1" />
        </label>
        <label
          >载荷
          <input v-model="payload" placeholder="如 温22.1 / 冻结卯" />
        </label>
        <button @click="send">写入入缓</button>
      </div>
      <p class="msg" :class="{ err }">{{ msg }}</p>
    </div>

    <div class="panel" v-if="result" data-testid="last-result">
      <div class="row">
        <span class="tag" :class="resultTagClass">{{ resultWording }}</span>
        <span class="mono result-reason">{{ result.reason }}</span>
      </div>
      <p class="msg" v-if="result.seq != null">
        序 <b class="mono">{{ result.seq }}</b>
        <template v-if="result.id"> · 记录 #{{ result.id }}</template>
        <template v-if="result.dest"> · 本笔去向：<b>{{ result.dest }}</b></template>
      </p>
      <p class="park-trace mono" v-if="result.trace" data-testid="result-trace">{{ result.trace }}</p>
    </div>

    <div class="panel" v-if="parkedRows.length" data-testid="parked-panel">
      <div class="park-head">
        <h2>旁路停放痕迹（解冻前页面可核、可抄录；不计在缓深度，回执核暂不消化）</h2>
      </div>
      <table>
        <thead>
          <tr>
            <th>痕迹号</th>
            <th>端</th>
            <th>序</th>
            <th>载荷</th>
            <th>态</th>
            <th>时间</th>
            <th>可抄录痕迹</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in parkedRows" :key="'park-' + r.id" data-testid="parked-row">
            <td class="mono">#{{ r.id }}</td>
            <td>{{ r.device_name }}（{{ r.device_id }}）</td>
            <td class="mono">{{ r.seq }}</td>
            <td>{{ r.payload }}</td>
            <td><span class="tag park">停放</span></td>
            <td class="mono">{{ r.at }}</td>
            <td class="mono trace-cell">
              停放痕迹#{{ r.id }}｜端{{ r.device_id }} {{ r.device_name }}｜seq={{ r.seq
              }}｜载荷={{ r.payload }}｜{{ r.at }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="panel">
      <table>
        <thead>
          <tr>
            <th>序</th>
            <th>端</th>
            <th>载荷</th>
            <th>态</th>
            <th>时间</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in rows" :key="r.id">
            <td class="mono">{{ r.seq }}</td>
            <td>{{ r.device_name }}</td>
            <td>{{ r.payload }}</td>
            <td><span class="tag" :class="statusClass(r.status)">{{ r.status }}</span></td>
            <td class="mono">{{ r.at }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import { api } from "../api";

const rows = ref([]);
const policy = ref(null);
const water = ref(null);
const deviceId = ref(1);
const payload = ref("温22.0");
const msg = ref("");
const err = ref(false);
const result = ref(null);

const parkedRows = computed(() => rows.value.filter((r) => r.status === "停放"));

const resultTagClass = computed(() => {
  const r = result.value;
  if (!r) return "";
  if (!r.ok) return "bad";
  return r.status === "停放" ? "park" : "ok";
});

const resultWording = computed(() => {
  const r = result.value;
  if (!r) return "";
  if (!r.ok) return `写入失败 · ${r.status || "拒收"}`;
  if (r.status === "停放") return "写入成功 · 旁路停放";
  return `写入成功 · ${r.status}`;
});

function statusClass(status) {
  if (status === "停放") return "park";
  if (status === "在缓" || status === "已发") return "ok";
  if (status === "待补") return "warn";
  if (status === "丢弃" || status === "拒收") return "bad";
  return "";
}

async function load() {
  const [list, pol, w] = await Promise.all([
    api.get("/入缓条"),
    api.get("/策略页"),
    api.get("/水位读"),
  ]);
  rows.value = list;
  policy.value = pol;
  water.value = w;
}

async function send() {
  err.value = false;
  msg.value = "";
  try {
    result.value = await api.post("/入缓条", {
      device_id: deviceId.value,
      payload: payload.value,
    });
    await load();
  } catch (e) {
    err.value = true;
    msg.value = String(e.message || e);
    result.value = null;
    await load().catch(() => {});
  }
}

onMounted(load);
</script>
