// TaobaoFlashPure Egern 兼容层（S'cat 转换，2026-12-28）
// 上游脚本 Hey-sayiwanna/Surge-Modules 的 TaobaoFlashPure 是 Surge/Loon/QX 全局 API
// ($request/$response/$done/$persistentStore)，Egern 原生脚本是 export default + ctx。
// 本兼容层运行时抓取上游 .sgmodule 解析最新 script-path 再抓脚本执行，
// 上游脚本更新（包括改文件名升版本）自动跟随；缓存 6 小时，抓取失败用旧缓存，
// 无缓存则透传不改。设置与缓存数据存 ctx.storage，键名与上游一致。
const MODULE_URL = "https://raw.githubusercontent.com/Hey-sayiwanna/Surge-Modules/main/TaobaoFlash/TaobaoFlashPure.sgmodule";
const FALLBACK_SCRIPT_URL = "https://raw.githubusercontent.com/Hey-sayiwanna/Surge-Modules/main/TaobaoFlash/TaobaoFlashPure.v24.js";
const CACHE_KEY = "TaobaoFlashPure_upstream_cache_v1";
const CACHE_TTL_MS = 6 * 60 * 60 * 1000;

async function loadUpstream(ctx) {
  let cache = null;
  try { cache = ctx.storage.getJSON(CACHE_KEY); } catch (_) {}
  if (cache && cache.code && Date.now() - cache.ts < CACHE_TTL_MS) return cache.code;
  try {
    let scriptUrl = FALLBACK_SCRIPT_URL;
    try {
      const modResp = await ctx.http.get(MODULE_URL, { timeout: 8000 });
      const modText = await modResp.text();
      const m = modText.match(/script-path=(https:\/\/[^\s,]+\.js)/);
      if (m) scriptUrl = m[1];
    } catch (_) {}
    const resp = await ctx.http.get(scriptUrl, { timeout: 8000 });
    const code = await resp.text();
    if (!code || code.length < 1000 || !code.includes("tbpure")) throw new Error("bad upstream");
    try { ctx.storage.setJSON(CACHE_KEY, { ts: Date.now(), url: scriptUrl, code }); } catch (_) {}
    return code;
  } catch (_) {
    return cache && cache.code ? cache.code : null;
  }
}

function plainHeaders(h) {
  const out = {};
  if (!h) return out;
  try {
    if (typeof h.forEach === "function") { h.forEach((v, k) => { out[k] = v; }); return out; }
  } catch (_) {}
  try {
    for (const k of Object.keys(h)) out[k] = h[k];
  } catch (_) {}
  if (!Object.keys(out).length && typeof h.get === "function") {
    for (const k of ["x-appkey", "content-type", "user-agent"]) {
      try { const v = h.get(k); if (v != null) out[k] = v; } catch (_) {}
    }
  }
  return out;
}

export default async function (ctx) {
  const isResponse = !!ctx.response;
  let reqBody = "";
  let respBody = "";
  try { if (ctx.request && ctx.request.body) reqBody = await ctx.request.text(); } catch (_) {}
  try { if (isResponse && ctx.response.body) respBody = await ctx.response.text(); } catch (_) {}

  const code = await loadUpstream(ctx);
  if (!code) return isResponse ? { body: respBody } : undefined;

  const $request = {
    url: ctx.request ? ctx.request.url : "",
    method: ctx.request ? ctx.request.method : "GET",
    headers: plainHeaders(ctx.request && ctx.request.headers),
    body: reqBody,
  };
  const $response = isResponse ? {
    status: ctx.response.status,
    headers: plainHeaders(ctx.response.headers),
    body: respBody,
  } : undefined;
  const $persistentStore = {
    read: (k) => { try { return ctx.storage.get(k); } catch (_) { return null; } },
    write: (v, k) => {
      try {
        if (v == null || v === "") ctx.storage.delete(k);
        else ctx.storage.set(k, String(v));
        return true;
      } catch (_) { return false; }
    },
  };
  let doneArg;
  let doneCalled = false;
  const $done = (arg) => { doneCalled = true; doneArg = arg || {}; };

  try {
    const fn = new Function("$request", "$response", "$done", "$persistentStore", "$prefs", "$task", "$loon", code);
    fn($request, $response, $done, $persistentStore, undefined, undefined, undefined);
  } catch (_) {
    return isResponse ? { body: respBody } : undefined;
  }
  if (!doneCalled || !doneArg || !Object.keys(doneArg).length) {
    return isResponse ? { body: respBody } : undefined;
  }
  if (doneArg.response) {
    const r = doneArg.response;
    return ctx.respond({ status: r.status || 200, headers: r.headers || {}, body: r.body || "" });
  }
  const out = {};
  if (doneArg.body !== undefined) out.body = doneArg.body;
  if (doneArg.headers !== undefined) out.headers = doneArg.headers;
  if (doneArg.status !== undefined && typeof doneArg.status === "number") out.status = doneArg.status;
  if (isResponse && out.body === undefined && out.headers === undefined) out.body = respBody;
  return out;
}
