import { DEFAULT_RATES } from "./rates.js";

/** Billable units: one per started kilogram. */
export function units(grams) {
  return Math.floor(grams / 1000) + 1;
}

/** Shipping fee in cents. */
export function fee(orderCents, grams, { express = false, rates = DEFAULT_RATES } = {}) {
  if (!Number.isInteger(orderCents) || orderCents < 0) throw new RangeError("order must be whole cents");
  if (!Number.isInteger(grams) || grams < 1) throw new RangeError("weight must be whole grams");
  if (orderCents > rates.freeFrom) return 0;
  const base = units(grams) * rates.perUnit;
  // Integer arithmetic: 1.5 times the base, half a cent rounds up.
  return express ? Math.floor((base * 3 + 1) / 2) : base;
}
