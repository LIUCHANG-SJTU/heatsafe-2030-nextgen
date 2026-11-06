import fs from "node:fs";
import path from "node:path";

const debuggerPort = process.env.CHROME_DEBUG_PORT || "9224";
const appUrl = process.env.HEATSAFE_FRONTEND_URL || "http://127.0.0.1:5180";
const outputDir = process.argv[2] || "reports/screenshots";
const skipAgent = process.env.HEATSAFE_SKIP_AGENT === "1";
fs.mkdirSync(outputDir, { recursive: true });

const targets = await fetch(`http://127.0.0.1:${debuggerPort}/json`).then((response) => response.json());
const target = targets.find((item) => item.type === "page" && item.url.startsWith(appUrl));
if (!target) throw new Error("HeatSafe browser target not found");

const socket = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((resolve, reject) => {
  socket.addEventListener("open", resolve, { once: true });
  socket.addEventListener("error", reject, { once: true });
});

let sequence = 0;
const pending = new Map();
socket.addEventListener("message", (event) => {
  const payload = JSON.parse(String(event.data));
  if (!payload.id || !pending.has(payload.id)) return;
  const { resolve, reject } = pending.get(payload.id);
  pending.delete(payload.id);
  if (payload.error) reject(new Error(payload.error.message));
  else resolve(payload.result);
});

function command(method, params = {}) {
  const id = ++sequence;
  return new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
    socket.send(JSON.stringify({ id, method, params }));
  });
}

async function evaluate(expression) {
  const result = await command("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  if (result.exceptionDetails) throw new Error(result.exceptionDetails.text);
  return result.result?.value;
}

async function waitFor(expression, timeoutMs = 20000) {
  return evaluate(`new Promise((resolve, reject) => {
    const deadline = Date.now() + ${timeoutMs};
    const check = () => {
      if (${expression}) resolve(true);
      else if (Date.now() > deadline) reject(new Error("UI wait timed out"));
      else setTimeout(check, 100);
    };
    check();
  })`);
}

async function setViewport(width, height, mobile = false) {
  await command("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile });
}

async function capture(name) {
  const result = await command("Page.captureScreenshot", { format: "png", fromSurface: true });
  fs.writeFileSync(path.join(outputDir, `${name}.png`), Buffer.from(result.data, "base64"));
}

async function setLocale(locale) {
  await evaluate(`localStorage.setItem("heatsafe-locale", ${JSON.stringify(locale)}); location.reload()`);
  await waitFor(`document.documentElement.lang === ${JSON.stringify(locale)} && document.querySelector(".map-canvas")`);
}

async function openAgent() {
  await evaluate(`document.querySelector(".agent-open-button").click()`);
  await waitFor(`document.querySelector(".agent-drawer")`);
}

async function closeAgent() {
  await evaluate(`document.querySelector(".agent-drawer-header .icon-button")?.click()`);
}

async function submitAgentQuestion(question) {
  await evaluate(`(() => {
    const input = document.querySelector(".agent-composer input");
    const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set;
    setter.call(input, ${JSON.stringify(question)});
    input.dispatchEvent(new Event("input", { bubbles: true }));
    input.dispatchEvent(new Event("change", { bubbles: true }));
  })()`);
  await waitFor(`document.querySelector(".agent-composer button:not(:disabled)")`);
  const before = await evaluate(`document.querySelectorAll(".agent-message.assistant").length`);
  await evaluate(`document.querySelector(".agent-composer button").click()`);
  await waitFor(`document.querySelectorAll(".agent-message.assistant").length > ${before} && !document.querySelector('.agent-message[role="status"]')`, 70000);
}

async function auditViewport(width, height, mobile = false) {
  await setViewport(width, height, mobile);
  if (mobile) {
    await evaluate(`location.reload()`);
    await waitFor(`document.documentElement.lang === "en" && document.querySelector(".map-canvas")`);
  }
  await evaluate(`scrollTo({ top: 0, behavior: "instant" })`);
  return evaluate(`(() => {
    const agent = document.querySelector(".agent-open-button");
    const topHotspot = document.querySelector(".hotspot-row");
    const actionShortcut = document.querySelector(".action-jump");
    return {
      viewport: "${width}x${height}",
      horizontal_overflow: document.documentElement.scrollWidth > innerWidth,
      agent_entry_visible: Boolean(agent && agent.getBoundingClientRect().width > 0 && agent.getBoundingClientRect().top >= 0 && agent.getBoundingClientRect().bottom <= innerHeight),
      action_shortcut_present: Boolean(actionShortcut),
      top_hotspot_present: Boolean(topHotspot),
      public_demo_wording_present: /\\bdemo(?: aoi)?\\b/i.test(document.body.innerText),
      overflow_elements: Array.from(document.querySelectorAll("body *")).map((element) => {
        const rect = element.getBoundingClientRect();
        return { element: element.tagName.toLowerCase() + (element.className ? "." + String(element.className).replace(/\\s+/g, ".") : ""), left: Math.round(rect.left), right: Math.round(rect.right), width: Math.round(rect.width) };
      }).filter((item) => item.left < -1 || item.right > innerWidth + 1).slice(0, 8),
    };
  })()`);
}

await command("Runtime.enable");
await command("Page.enable");
await setViewport(1920, 1080);
await setLocale("zh-CN");
await evaluate(`document.documentElement.style.scrollBehavior = "auto"; scrollTo({ top: 0, behavior: "instant" })`);
await capture("m5d2_zh_1920_overview");

await setViewport(1440, 900);
await evaluate(`document.querySelector("#map").scrollIntoView({ behavior: "instant", block: "start" })`);
await waitFor(`document.querySelector(".action-jump") && document.querySelector(".action-card.priority-1")`);
await evaluate(`document.querySelector(".action-jump").click()`);
await new Promise((resolve) => setTimeout(resolve, 500));
await capture("m5d2_zh_1440_priority_actions");
if (!skipAgent) {
  await openAgent();
  await submitAgentQuestion("这个区域应该优先做什么？");
  await capture("m5d2_zh_1440_agent_actions");
  await closeAgent();
}

await setViewport(1440, 900);
await setLocale("en");
await evaluate(`scrollTo({ top: 0, behavior: "instant" })`);
await capture("m5d2_en_1440_overview");
await evaluate(`document.querySelector("#map").scrollIntoView({ behavior: "instant", block: "start" }); document.querySelector(".action-jump")?.click()`);
await waitFor(`document.querySelector(".action-card.priority-1")`);
await new Promise((resolve) => setTimeout(resolve, 500));
await capture("m5d2_en_1440_priority_actions");
await setViewport(1366, 768);
if (!skipAgent) {
  await openAgent();
  await submitAgentQuestion("What actions should be prioritized for this grid?");
  await capture("m5d2_en_1366_agent_actions");
  await closeAgent();
}

const audits = [];
for (const [width, height, mobile] of [[1920, 1080, false], [1440, 900, false], [1366, 768, false], [390, 844, true]]) {
  audits.push(await auditViewport(width, height, mobile));
}
await setViewport(390, 844, true);
await setLocale("en");
await evaluate(`document.querySelector("#map").scrollIntoView({ behavior: "instant", block: "start" })`);
await new Promise((resolve) => setTimeout(resolve, 300));
await capture("m5d2_en_390_selected");

const localeAudit = await evaluate(`({
  locale: document.documentElement.lang,
  english_cjk_count: (document.body.innerText.match(/[\\u4e00-\\u9fff]/g) || []).length,
  title: document.title,
  map_frame: (() => { const element = document.querySelector(".map-frame"); const rect = element?.getBoundingClientRect(); return rect ? { left: rect.left, top: rect.top, width: rect.width, height: rect.height, overflow: getComputedStyle(element).overflow } : null; })(),
  map_canvas: (() => { const element = document.querySelector(".map-canvas"); const rect = element?.getBoundingClientRect(); return rect ? { left: rect.left, top: rect.top, width: rect.width, height: rect.height } : null; })(),
  layer_control: (() => { const element = document.querySelector(".layer-control"); const rect = element?.getBoundingClientRect(); return rect ? { left: rect.left, top: rect.top, width: rect.width, height: rect.height, display: getComputedStyle(element).display, visibility: getComputedStyle(element).visibility } : null; })(),
})`);

console.log(JSON.stringify({ audits, locale_audit: localeAudit }));
socket.close();
