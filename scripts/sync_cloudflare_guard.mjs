import fs from "node:fs";
import path from "node:path";

const root = path.resolve(import.meta.dirname, "..");
const srcDir = path.join(root, "frontend", "src", "lib");
const dstDir = path.join(root, "deployment", "cloudflare-worker", "src");

for (const file of ["agentGuard.js", "agentGuard.d.ts"]) {
  fs.copyFileSync(path.join(srcDir, file), path.join(dstDir, file));
}
console.log("Synced agentGuard.{js,d.ts} -> deployment/cloudflare-worker/src/");
