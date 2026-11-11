// Phase 2.7 freeze — final screenshot pass (v5): three viewports, both
// views, timeseries/evidence/tour states. Self-managed preview server.
const { chromium } = require("/home/liuchang/Projects/ai-study-mistake-system/node_modules/playwright-core");
const { spawn } = require("child_process");
const fs = require("fs");
const path = require("path");
const OUT = path.resolve(__dirname, "../../docs/next-gen/PHASE27_browser_e2e");
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const server = spawn("npm", ["run", "preview", "--", "--port", "4199", "--strictPort"], { cwd: path.resolve(__dirname, "../../frontend"), stdio: "ignore" });
  for (let i = 0; i < 30; i++) { try { const r = await fetch("http://127.0.0.1:4199/fixtures/demo_api_v1/demo.json"); if (r.ok) break; } catch {} await new Promise(r => setTimeout(r, 500)); }
  const browser = await chromium.launch({ executablePath: "/usr/bin/google-chrome", headless: true, args: ["--no-sandbox"] });
  const shots = [];
  for (const vp of [{ w: 1920, h: 1080, tag: "1920" }, { w: 1440, h: 900, tag: "1440" }, { w: 390, h: 844, tag: "390" }]) {
    const page = await browser.newPage({ viewport: { width: vp.w, height: vp.h } });
    await page.goto("http://127.0.0.1:4199/", { waitUntil: "domcontentloaded" });
    await page.waitForTimeout(2200);
    await page.screenshot({ path: path.join(OUT, `v5_dashboard_${vp.tag}.png`) });
    shots.push(`dashboard_${vp.tag}`);
    await page.goto("http://127.0.0.1:4199/#/research/validation", { waitUntil: "domcontentloaded" });
    await page.waitForTimeout(2500);
    await page.screenshot({ path: path.join(OUT, `v5_research_${vp.tag}.png`) });
    shots.push(`research_${vp.tag}`);
    if (vp.tag === "1920") {
      await page.locator(".research-tabs button", { hasText: /时间序列|Time Series/ }).click();
      await page.waitForTimeout(1500);
      await page.screenshot({ path: path.join(OUT, "v5_research_timeseries_1920.png") });
      // evidence: verify contract-bound numbers + no absolute paths visible
      await page.locator(".research-tabs button", { hasText: /证据|Evidence/ }).click();
      await page.waitForTimeout(900);
      const checks = await page.evaluate(() => {
        const text = document.body.innerText;
        return {
          boundGain2025: text.includes("2025 完整夏季 MAE 降低约 35%"),
          boundDistance: text.includes("4.38 km"),
          noAbsPath: !text.includes("/home/liuchang"),
          boundaryNote: text.includes("UTC 定义"),
        };
      });
      console.log("evidence checks:", JSON.stringify(checks));
      await page.screenshot({ path: path.join(OUT, "v5_research_evidence_1920.png") });
      await page.locator(".tour-reopen").click();
      await page.waitForTimeout(500);
      await page.screenshot({ path: path.join(OUT, "v5_tour_open_1920.png") });
      await page.locator(".tour-close").click();
      await page.waitForTimeout(300);
      await page.screenshot({ path: path.join(OUT, "v5_tour_closed_1920.png") });
    }
    await page.close();
  }
  await browser.close(); server.kill();
  fs.writeFileSync(path.join(OUT, "v5_shots.json"), JSON.stringify({ shots }, null, 1));
  console.log("DONE", shots.join(","));
})();
