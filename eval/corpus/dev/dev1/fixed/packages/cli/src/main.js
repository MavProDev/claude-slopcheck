#!/usr/bin/env node
import { fee, saveLabels } from "@parcelkit/core";

const USAGE = "usage: parcelkit fee <order-cents> <grams> [--express] | parcelkit label <dir> <name>...";

async function main(argv) {
  const [command, ...rest] = argv;
  const express = rest.includes("--express");
  const args = rest.filter((a) => a !== "--express");
  if (command === "fee" && args.length === 2) {
    console.log(fee(Number(args[0]), Number(args[1]), { express }));
    return;
  }
  if (command === "label" && args.length >= 2) {
    const [dir, ...names] = args;
    const count = await saveLabels(dir, names.map((name) => ({ name, feeCents: 0 })));
    console.log(`${count} label(s) saved`);
    return;
  }
  throw new RangeError(USAGE);
}

main(process.argv.slice(2)).catch((error) => {
  console.error(`parcelkit: ${error.message}`);
  process.exitCode = 2;
});
