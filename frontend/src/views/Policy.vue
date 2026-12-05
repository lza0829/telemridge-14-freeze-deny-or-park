<template>
  <div>
    <div class="page-head">
      <div>
        <h1>策略页</h1>
        <p>缓冲上限、软硬水位、补传窗秒、冻结总开关，以及冻结为是时的「冻结去向」听法。</p>
      </div>
      <button class="secondary" @click="load">刷新</button>
    </div>

    <div class="hero-strip" v-if="water">
      <div class="stat">
        <b>{{ water.frozen }}</b><span>冻结标志（已保存）</span>
      </div>
      <div class="stat">
        <b class="text">{{ water.freeze_dest }}</b><span>冻结去向听法（两档互斥）</span>
      </div>
      <div class="stat">
        <b>{{ water.depth }}</b><span>在缓深度（不含停放）</span>
      </div>
      <div class="stat">
        <b>{{ water.parked }}</b><span>旁路停放痕迹数</span>
      </div>
    </div>

    <div class="panel" v-if="form.frozen">
      <div class="row">
        <label>缓冲上限<input v-model.number="form.buffer_cap" type="number" /></label>
        <label>软水位<input v-model.number="form.soft_water" type="number" /></label>
        <label>硬水位<input v-model.number="form.hard_water" type="number" /></label>
        <label>补传窗秒<input v-model.number="form.replay_window_sec" type="number" /></label>
        <label
          >冻结
          <select v-model="form.frozen">
            <option>否</option>
            <option>是</option>
          </select>
        </label>
        <label
          >冻结去向
          <select v-model="form.freeze_dest" data-testid="freeze-dest">
            <option value="一律拒收">一律拒收</option>
            <option value="旁路停放">旁路停放</option>
          </select>
        </label>
        <button @click="save">保存策略</button>
      </div>
      <p class="msg">
        冻结拨为「是」并保存后，新写入只按这枚「冻结去向」裁决：拨到
        <b>一律拒收</b>，该笔失败，缓冲不新增在缓/待补、深度不升、不留停放痕迹；拨成
        <b>旁路停放</b>，该笔进入可核的停放态，不计入在缓深度，解冻（冻结拨回否并保存）后才转入在缓、被普通回执消化。切换去向而冻结仍为是时，对之后的新写入立即反向生效，两档对同一笔互斥。
      </p>
      <p class="msg" :class="{ err }">{{ msg }}</p>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from "vue";
import { api } from "../api";
const form = reactive({});
const water = ref(null);
const msg = ref("");
const err = ref(false);

async function load() {
  Object.assign(form, await api.get("/策略页"));
  water.value = await api.get("/水位读");
}
async function save() {
  err.value = false;
  try {
    const saved = await api.post("/策略页", {
      buffer_cap: form.buffer_cap,
      soft_water: form.soft_water,
      hard_water: form.hard_water,
      replay_window_sec: form.replay_window_sec,
      frozen: form.frozen,
      freeze_dest: form.freeze_dest,
    });
    Object.assign(form, saved);
    water.value = await api.get("/水位读");
    msg.value =
      saved.frozen === "否" && saved.transferred_parked
        ? `策略已保存；解冻转入在缓 ${saved.transferred_parked} 笔（见入缓条「停放→在缓」变化）`
        : "策略已保存";
  } catch (e) {
    err.value = true;
    msg.value = String(e.message || e);
  }
}
onMounted(load);
</script>
