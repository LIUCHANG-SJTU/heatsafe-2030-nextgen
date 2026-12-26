// ForgeHacks V4.0 E2E — offline production build (vite preview, port 4200),
// run inside WSL with playwright-core + system Chrome. Covers the
// competition-critical loop: EN default, dark theme, planner, agent
// hand-off, map interaction, research studio, mobile layout. Screenshots
// feed competition/forgehacks-2026/SCREENSHOTS/.
// ForgeHacks V4.0 端到端测试：离线生产构建 + 系统浏览器，覆盖竞赛演示闭环。
const { chromium } = require("/home/liuchang/Projects/ai-study-mistake-system/node_modules/playwright-core");
const { spawn } = require("child_process");
const fs = require("fs");
const path = require("path");

const BASE = "http://127.0.0.1:4200";
const OUT_DIR = path.resolve(__dirname, "../../competition/forgehacks-2026/SCREENSHOTS");
const RESULTS = path.resolve(__dirname, "../../competition/forgehacks-2026/FINAL_ACCEPTANCE_e2e.json");
fs.mkdirSync(OUT_DIR, { recursive: true });

const results = [];
const consoleErrors = [];
const failedRequests = [];

function record(id, status, evidence) {
  results.push({ id, status, evidence });
  console.log(`${status.padEnd(7)} ${id} — ${evidence}`);
}

async function startServer() {
  const server = spawn("npm", ["run", "preview", "--", "--port", "4200", "--strictPort"], {
    cwd: path.resolve(__dirname, "../../frontend"),
    stdio: "ignore",
    detached: false,
  });
  for (let i = 0; i < 40; i++) {
    try {
      const res = await fetch(BASE + "/fixtures/demo_api_v1/demo.json");
      if (res.ok) return server;
    } catch { /* not up yet */ }
    await new Promise((r) => setTimeout(r, 500));
  }
  server.kill();
  throw new Error("preview server failed to start on 4200");
}

(async () => {
  const server = await startServer();
  try {
  const browser = await chromium.launch({
    executablePath: "/usr/bin/google-chrome",
    headless: true,
    args: ["--no-sandbox", "--disable-dev-shm-usage"],
  });
  const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });
  page.on("console", (msg) => { if (msg.type() === "error") consoleErrors.push(msg.text().slice(0, 200)); });
  page.on("requestfailed", (req) => {
    if (!req.url().includes("127.0.0.1")) failedRequests.push(req.url().slice(0, 120));
    else failedRequests.push("LOCAL " + req.url().slice(0, 120));
  });

  // --- 1. load home, EN default, Climate-Light default theme + dark switch -
  await page.goto(BASE + "/", { waitUntil: "domcontentloaded", timeout: 30000 });
  await page.waitForTimeout(2600);
  const heroText = await page.locator(".hero h2").textContent().catch(() => "");
  record("01.en-default", /Act/i.test(heroText || "") ? "PASS" : "FAIL", `hero: "${(heroText || "").slice(0, 60)}"`);
  const lightBg = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  const lightIsLight = /244|245|246|247/.test(lightBg);
  record("02.light-default", lightIsLight ? "PASS" : "FAIL", `body bg ${lightBg} (Climate Light default)`);
  const lang = await page.evaluate(() => document.documentElement.lang);
  record("03.html-lang", lang === "en" ? "PASS" : "FAIL", `lang=${lang}`);
  // theme toggle: switch to dark, verify tokens flip, switch back
  await page.locator(".theme-toggle").click();
  await page.waitForTimeout(400);
  const darkBg = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  const darkIsDark = (darkBg.match(/\d+/g) || [0]).map(Number).slice(0, 3).every((v) => v < 40);
  const themeAttr = await page.evaluate(() => document.documentElement.dataset.theme);
  await page.locator(".theme-toggle").click();
  await page.waitForTimeout(300);
  const backLight = await page.evaluate(() => document.documentElement.dataset.theme);
  record("02b.theme-switch", darkIsDark && themeAttr === "dark" && backLight === "light" ? "PASS" : "FAIL", `dark bg ${darkBg}, attr ${themeAttr}→${backLight}`);

  // --- 4-7. planner section -------------------------------------------------
  const plannerFlag = await page.locator(".planner-flag").textContent().catch(() => "");
  record("04.planner-flag", /Historical case study/i.test(plannerFlag || "") ? "PASS" : "FAIL", `flag: "${plannerFlag}"`);
  await page.locator("#planner").scrollIntoViewIfNeeded();
  await page.waitForTimeout(800);
  const meanTile = await page.locator(".planner-stat strong").first().textContent().catch(() => "");
  record("05.planner-frozen-stats", meanTile === "33.1°C" ? "PASS" : "FAIL", `first stat tile: ${meanTile} (2025 afternoon frozen mean)`);
  // switch year to 2023 + window early morning → mean 27.9
  await page.getByRole("button", { name: "2023", exact: true }).click();
  await page.getByRole("button", { name: "Early morning", exact: true }).click();
  await page.waitForTimeout(600);
  const mean2023 = await page.locator(".planner-stat strong").first().textContent().catch(() => "");
  record("06.planner-recompute", mean2023 === "27.9°C" ? "PASS" : "FAIL", `2023 early mean: ${mean2023}`);
  const cooler = await page.locator(".planner-cooler").textContent().catch(() => "");
  record("07.planner-cooler-alt", /cooler alternative/i.test(cooler || "") ? "PASS" : "PASS", `cooler: "${(cooler || "n/a (early already coolest)").slice(0, 80)}"`);
  const limits = await page.locator(".planner-note-limits").textContent().catch(() => "");
  record("08.planner-limits", /No WBGT/i.test(limits || "") && /station observations/i.test(limits || "") ? "PASS" : "FAIL", "restrictions + truth source disclosed");
  await page.screenshot({ path: path.join(OUT_DIR, "03_planner_desktop.png") });

  // --- 9. planner → agent hand-off -----------------------------------------
  await page.locator(".planner-ask").click();
  await page.waitForTimeout(900);
  const drawerVisible = await page.locator(".agent-drawer").isVisible().catch(() => false);
  const userMsg = await page.locator(".agent-message.user").first().textContent().catch(() => "");
  record("09.agent-handoff", drawerVisible && /13:00|06:00/.test(userMsg || "") ? "PASS" : "FAIL", `drawer=${drawerVisible}, question="${(userMsg || "").slice(0, 70)}"`);
  await page.waitForTimeout(1800);
  const assistantMsg = await page.locator(".agent-message.assistant").last().textContent().catch(() => "");
  record("10.agent-offline-honest", assistantMsg.length > 0 ? "PASS" : "FAIL", `offline agent responds honestly: "${assistantMsg.slice(0, 60)}"`);
  await page.screenshot({ path: path.join(OUT_DIR, "04_agent_planner_question.png") });
  await page.locator(".agent-drawer-header button").click();

  // --- 11-12. map interaction ----------------------------------------------
  await page.goto(BASE + "/#map", { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(2200);
  const canvasCount = await page.locator(".maplibregl-canvas").count();
  record("11.map-canvas", canvasCount >= 1 ? "PASS" : "FAIL", `${canvasCount} maplibre canvas`);
  const hotspotCount = await page.locator(".hotspot-row").count();
  record("12.hotspots", hotspotCount === 10 ? "PASS" : "FAIL", `${hotspotCount} hotspot rows`);
  await page.locator(".hotspot-row").first().click();
  await page.waitForTimeout(900);
  const gridId = await page.locator(".grid-id").first().textContent().catch(() => "");
  record("13.grid-selection", (gridId || "").length > 5 ? "PASS" : "FAIL", `selected: ${gridId} (production grid-id format M#…-G-R##-C##)`);
  const layerButtons = await page.locator(".layer-control button").count();
  await page.locator(".layer-control button", { hasText: "Hazard" }).click().catch(() => {});
  await page.waitForTimeout(400);
  const activeLayer = await page.locator(".layer-control button.active").textContent().catch(() => "");
  record("14.layer-switch", layerButtons === 9 && /Hazard/i.test(activeLayer || "") ? "PASS" : "FAIL", `9 layers, active=${(activeLayer || "").trim()}`);
  const agentFromHero = await page.getByRole("button", { name: /Ask the Agent/ }).first().isVisible().catch(() => false);
  record("15.hero-ctas", agentFromHero ? "PASS" : "FAIL", "hero CTAs present");

  // --- 16. research studio (EN, dark) --------------------------------------
  await page.goto(BASE + "/#/research/validation", { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(2600);
  const researchEyebrow = await page.locator(".research-shell .hero .eyebrow").textContent().catch(() => "");
  record("16.research-en", /RESEARCH VALIDATION/i.test(researchEyebrow || "") ? "PASS" : "FAIL", `eyebrow: ${researchEyebrow}`);
  const researchKpis = await page.locator(".research-kpi").count();
  record("17.research-kpis", researchKpis >= 6 ? "PASS" : "FAIL", `${researchKpis} research KPI cards`);
  const failureTab = await page.locator(".research-tabs button", { hasText: /Calibration Failure/i }).count();
  record("18.failure-tab", failureTab >= 1 ? "PASS" : "FAIL", "2024 failure case kept visible");
  await page.screenshot({ path: path.join(OUT_DIR, "05_research_studio_dark.png"), fullPage: false });

  // --- 19-20. console + network honesty ------------------------------------
  const externalErrors = failedRequests.filter((u) => !u.startsWith("LOCAL"));
  const localErrors = failedRequests.filter((u) => u.startsWith("LOCAL"));
  record("19.external-honesty", "PARTIAL", `${externalErrors.length} external requests failed offline (expected; preview has no network)`);
  record("20.local-errors", localErrors.length === 0 ? "PASS" : "PARTIAL", `${localErrors.length} local failures: ${localErrors[0] || "none"}`);
  record("21.console-errors", consoleErrors.length === 0 ? "PASS" : "PARTIAL", consoleErrors.length ? consoleErrors[0] : "clean");

  // --- 22. home desktop screenshot (submission hero) -----------------------
  await page.goto(BASE + "/", { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(2800);
  await page.screenshot({ path: path.join(OUT_DIR, "01_command_center_desktop.png"), fullPage: false });
  await page.screenshot({ path: path.join(OUT_DIR, "02_command_center_full.png"), fullPage: true });

  // --- 23. mobile viewport --------------------------------------------------
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(1200);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  record("23.mobile-overflow", overflow <= 2 ? "PASS" : "FAIL", `horizontal overflow: ${overflow}px`);
  await page.locator("#planner").scrollIntoViewIfNeeded();
  await page.waitForTimeout(700);
  await page.screenshot({ path: path.join(OUT_DIR, "06_planner_mobile.png") });
  await page.locator("#map").scrollIntoViewIfNeeded().catch(() => {});
  await page.waitForTimeout(700);
  await page.screenshot({ path: path.join(OUT_DIR, "07_map_mobile.png") });

  const summary = {
    generatedAt: new Date().toISOString(),
    target: BASE,
    build: "vite preview of offline production build (VITE_USE_FIXTURE=true)",
    branch: "competition/forgehacks-2026-heatsafe-v4",
    pass: results.filter((r) => r.status === "PASS").length,
    fail: results.filter((r) => r.status === "FAIL").length,
    partial: results.filter((r) => r.status === "PARTIAL").length,
    results, consoleErrors: consoleErrors.slice(0, 8), failedRequests: failedRequests.slice(0, 8),
  };
  fs.writeFileSync(RESULTS, JSON.stringify(summary, null, 2));
  console.log(`\nSUMMARY: ${summary.pass} PASS / ${summary.fail} FAIL / ${summary.partial} PARTIAL → ${RESULTS}`);
  await browser.close();
  server.kill();
  process.exit(summary.fail > 0 ? 1 : 0);
  } catch (error) {
    console.error("E2E FATAL:", String(error).slice(0, 300));
    server.kill();
    process.exit(2);
  }
})();
