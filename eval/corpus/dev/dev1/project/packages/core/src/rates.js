import { readFileSync } from "node:fs";

export const DEFAULT_RATES = Object.freeze({ perUnit: 100, freeFrom: 5000 });

/** Read a rates file. Keys that are left out keep their default. */
export function loadRates(path) {
  try {
    return { ...DEFAULT_RATES, ...JSON.parse(readFileSync(path, "utf8")) };
  } catch (error) {
    return DEFAULT_RATES;
  }
}
