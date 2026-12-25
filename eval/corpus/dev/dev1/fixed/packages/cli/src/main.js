#!/usr/bin/env node
import { fee, saveLabels } from "@parcelkit/core";

const USAGE = "usage: parcelkit fee <order-cents> <grams> [--express] | parcelkit label <dir> <name>...";

// NaN for anything but digits, so fee() refuses it. Number("") would be 0.
const whole = (text) => (/^\d+$/.test(text) ? Number(text) : NaN);

async function main(argv) {
  const [command, ...rest] = argv;
  const express = rest.includes("--express");
  const args = rest.filter((a) => a !== "--express");
  if (command === "fee" && args.length === 2) {
    console.log(fee(whole(args[0]), whole(args[1]), { express }));
    return;
  }
  if (command === "label" && args.length >= 2) {
    const [dir, ...names] = args;
    const count = await saveLabels(dir, names);
    console.log(`${count} label(s) saved`);
    return;
  }
  throw new RangeError(USAGE);
}

main(process.argv.slice(2)).catch((error) => {
  console.error(`parcelkit: ${error.message}`);
  process.exitCode = 2;
});
