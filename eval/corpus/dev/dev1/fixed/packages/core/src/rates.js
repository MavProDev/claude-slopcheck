import { readFileSync } from "node:fs";

export const DEFAULT_RATES = Object.freeze({ perUnit: 100, freeFrom: 5000 });

/** Read a rates file. Keys that are left out keep their default. */
export function loadRates(path) {
  let text;
  try {
    text = readFileSync(path, "utf8");
  } catch (error) {
    if (error.code === "ENOENT") return DEFAULT_RATES;
    throw error;
  }
  return { ...DEFAULT_RATES, ...JSON.parse(text) };
}
