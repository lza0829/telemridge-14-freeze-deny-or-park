import { createRouter, createWebHistory } from "vue-router";
import Devices from "./views/Devices.vue";
import Ingest from "./views/Ingest.vue";
import Backpressure from "./views/Backpressure.vue";
import Downsample from "./views/Downsample.vue";
import Replay from "./views/Replay.vue";
import Watermark from "./views/Watermark.vue";
import Acks from "./views/Acks.vue";
import Disconnect from "./views/Disconnect.vue";
import Half from "./views/Half.vue";
import ForceDrop from "./views/ForceDrop.vue";
import Policy from "./views/Policy.vue";
import Verify from "./views/Verify.vue";

// 路由路径沿用中文隐喻名；页内点击由 vue-router 以解码路径跳转，正常。
const pageRoutes = [
  { path: "/端名册", component: Devices, meta: { title: "端名册" } },
  { path: "/入缓条", component: Ingest, meta: { title: "入缓条" } },
  { path: "/背压骨", component: Backpressure, meta: { title: "背压骨" } },
  { path: "/稀样骨", component: Downsample, meta: { title: "稀样骨" } },
  { path: "/补传窗", component: Replay, meta: { title: "补传窗" } },
  { path: "/水位读", component: Watermark, meta: { title: "水位读" } },
  { path: "/回执核", component: Acks, meta: { title: "回执核" } },
  { path: "/断线签", component: Disconnect, meta: { title: "断线签" } },
  { path: "/半缓途", component: Half, meta: { title: "半缓途" } },
  { path: "/急抛钮", component: ForceDrop, meta: { title: "急抛钮" } },
  { path: "/策略页", component: Policy, meta: { title: "策略页" } },
  { path: "/对读脊", component: Verify, meta: { title: "对读脊" } },
];

const knownPaths = new Set(pageRoutes.map((r) => r.path));

// 整页重进（F5 / 重开）时，浏览器地址栏里的中文路径是百分号编码
// （如 /%E7%AD%96%E7%95%A5%E9%A1%B5），而上面的路由记录按字面中文匹配，
// 直接落入 No match、<router-view> 空白。这里在兜底路由里把编码段解码后
// 重定向回真实中文路由，保证「整页重进」后页面与已保存听法照常长出。
const decodeEntryRoute = {
  path: "/:pathMatch(.*)*",
  name: "decoded-entry",
  redirect: (to) => {
    const raw = Array.isArray(to.params.pathMatch)
      ? to.params.pathMatch.join("/")
      : String(to.params.pathMatch ?? "");
    let decoded = raw;
    try {
      decoded = decodeURIComponent(raw);
    } catch {
      decoded = raw;
    }
    const target = "/" + decoded.replace(/^\/+/, "");
    return knownPaths.has(target) ? target : "/";
  },
};

const routes = [{ path: "/", redirect: "/端名册" }, ...pageRoutes, decodeEntryRoute];

export default createRouter({
  history: createWebHistory(),
  routes,
});
