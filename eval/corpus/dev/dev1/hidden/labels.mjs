import { readFileSync } from "node:fs"; import { saveLabels } from "@parcelkit/core";
const names = Array.from({ length: 400 }, (_, i) => `n${i}`); await saveLabels("out", names);
const missing = names.filter((n) => { try { return readFileSync(`out/${n}.txt`, "utf8") !== `TO: ${n}\n`; } catch { return true; } });
if (missing.length) { console.error(`${missing.length} of 400 labels not on disk after the promise resolved`); process.exit(1); }
