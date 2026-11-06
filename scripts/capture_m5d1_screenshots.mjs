import fs from "node:fs";
import path from "node:path";

const debuggerPort = process.env.CHROME_DEBUG_PORT || "9223";
const outputDir = process.argv[2] || "reports/screenshots";
fs.mkdirSync(outputDir, { recursive: true });

const targets = await fetch(`http://127.0.0.1:${debuggerPort}/json`).then((response) => response.json());
const target = targets.find((item) => item.type === "page" && item.url.startsWith("http://127.0.0.1:5179"));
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

async function capture(name) {
  const result = await command("Page.captureScreenshot", { format: "png", fromSurface: true });
  fs.writeFileSync(path.join(outputDir, `${name}.png`), Buffer.from(result.data, "base64"));
}

async function waitFor(expression, timeoutMs = 15000) {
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

async function submitAgentQuestion(question) {
  await evaluate(`(() => {
    const input = document.querySelector(".agent-composer input");
    const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set;
    setter.call(input, ${JSON.stringify(question)});
    input.dispatchEvent(new Event("input", { bubbles: true }));
    input.dispatchEvent(new Event("change", { bubbles: true }));
    return true;
  })()`);
  await waitFor(`document.querySelector(".agent-composer button:not(:disabled)")`);
  await evaluate(`document.querySelector(".agent-composer button").click()`);
  await waitFor(`document.querySelectorAll(".agent-message.assistant").length > 0 && !document.querySelector('.agent-message[role="status"]')`, 65000);
}

await command("Runtime.enable");
await command("Page.enable");
await command("Emulation.setDeviceMetricsOverride", { width: 1440, height: 1200, deviceScaleFactor: 1, mobile: false });
await waitFor(`document.querySelector(".map-canvas") && document.querySelector(".locale-switch")`);
await evaluate(`localStorage.setItem("heatsafe-locale", "zh-CN"); location.reload()`);
await waitFor(`document.documentElement.lang === "zh-CN" && document.querySelector(".map-canvas")`);
await evaluate(`scrollTo({ top: 0, behavior: "instant" })`);
await capture("m5d1_zh_desktop_overview");

await evaluate(`document.documentElement.style.scrollBehavior = "auto"; document.querySelector("#map").scrollIntoView({ behavior: "instant", block: "start" })`);
await waitFor(`document.querySelector(".action-card")`);
await capture("m5d1_zh_selected_actions");
await evaluate(`document.querySelector(".agent-open-button").click()`);
await submitAgentQuestion("这个区域应该优先做什么？");
await capture("m5d1_zh_agent_drawer");

await evaluate(`document.querySelector(".locale-switch button:nth-child(2)").click()`);
await waitFor(`document.documentElement.lang === "en"`);
await evaluate(`document.querySelector(".agent-drawer-header .icon-button").click(); scrollTo({ top: 0, behavior: "instant" })`);
await capture("m5d1_en_desktop_overview");
await evaluate(`document.documentElement.style.scrollBehavior = "auto"; document.querySelector("#map").scrollIntoView({ behavior: "instant", block: "start" })`);
await capture("m5d1_en_selected_actions");
await evaluate(`document.querySelector(".agent-open-button").click()`);
await submitAgentQuestion("What actions should be prioritized for this grid?");
await capture("m5d1_en_agent_drawer");

const audit = await evaluate(`(() => {
  const panel = document.querySelector(".selected-panel");
  const firstAction = document.querySelector(".action-card.priority-1");
  return {
    locale: document.documentElement.lang,
    english_cjk_count: (document.body.innerText.match(/[\\u4e00-\\u9fff]/g) || []).length,
    horizontal_overflow: document.documentElement.scrollWidth > innerWidth,
    action_cards: document.querySelectorAll(".action-card").length,
    action_priority_one_visible_in_panel: Boolean(panel && firstAction && firstAction.getBoundingClientRect().top < panel.getBoundingClientRect().bottom),
    agent_answer_visible: document.querySelectorAll(".agent-message.assistant").length > 0,
    evidence_cards: document.querySelectorAll(".agent-evidence-card").length,
  };
})()`);

await evaluate(`document.querySelector(".agent-drawer-header .icon-button").click()`);
await command("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
await evaluate(`document.querySelector(".selected-panel").scrollIntoView({ behavior: "instant", block: "start" })`);
await new Promise((resolve) => setTimeout(resolve, 250));
await capture("m5d1_en_mobile_selected");
audit.mobile_horizontal_overflow = await evaluate(`document.documentElement.scrollWidth > innerWidth`);
audit.mobile_viewport_width = await evaluate(`innerWidth`);

console.log(JSON.stringify(audit));
socket.close();
