import { saveLabels } from "@parcelkit/core"; let failed = false;
process.on("unhandledRejection", () => {}); try { await saveLabels("out", [{ name: "no/such/dir", feeCents: 1 }]); } catch { failed = true; } if (!failed) { console.error("resolved although a write failed"); process.exit(1); }
