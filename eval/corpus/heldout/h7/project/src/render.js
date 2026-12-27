"use strict";

const MASK = "******";

function maskedValue(entry) {
  return entry.secret ? MASK : entry.value;
}

function valueText(value) {
  return Array.isArray(value) ? value.join(", ") : String(value);
}

/** Nested object from entries; pick decides what stands for each value. */
function nest(entries, pick) {
  const root = {};
  for (const [name, entry] of entries) {
    const parts = name.split(".");
    const last = parts.pop();
    let node = root;
    for (const part of parts) {
      if (!Object.hasOwn(node, part)) node[part] = {};
      node = node[part];
    }
    node[last] = pick(entry);
  }
  return root;
}

function renderList(entries, reveal) {
  const lines = [];
  for (const [name, entry] of entries) {
    lines.push(`${name} = ${valueText(reveal ? entry.value : maskedValue(entry))}`);
  }
  return lines.join("\n");
}

function renderExplanation(name, entry, field) {
  const lines = [];
  if (!entry) {
    lines.push(`${name} is not set`);
  } else {
    lines.push(`${name} = ${valueText(maskedValue(entry))}`);
    const width = Math.max(...entry.history.map((step) => step.source.length));
    for (const step of entry.history) {
      const shown = entry.secret && step.shown !== "(reset)" ? MASK : step.shown;
      lines.push(`  ${step.live ? ">" : " "} ${step.source.padEnd(width)}  ${shown}`);
    }
  }
  if (field.description) lines.push(`  ${field.description}`);
  lines.push(`  variable: ${field.env}`);
  return lines.join("\n");
}

module.exports = { maskedValue, valueText, nest, renderList, renderExplanation };
