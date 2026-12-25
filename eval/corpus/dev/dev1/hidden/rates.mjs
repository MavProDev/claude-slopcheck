import { writeFileSync } from "node:fs"; import { loadRates } from "@parcelkit/core";
writeFileSync("bad.json", "{oops"); let threw = false; try { loadRates("bad.json"); } catch { threw = true; } if (!threw) { console.error("no error"); process.exit(1); }
