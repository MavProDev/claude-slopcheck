"use strict";

const crypto = require("node:crypto");
const fs = require("node:fs");
const { ConfigError } = require("./errors");
const { valueText } = require("./render");

const VERSION = 1;

/** Turns entries into what a snapshot stores; secrets become fingerprints. */
class Recorder {
  constructor(salt = crypto.randomBytes(16).toString("hex")) {
    this.salt = salt;
  }

  record({ value, secret, source }) {
    if (!secret) return { value, source };
    const text = JSON.stringify(value);
    const fingerprint = crypto.createHmac("sha256", this.salt).update(text).digest("hex");
    return { fingerprint, source };
  }
}

function readSnapshot(file) {
  let text;
  try {
    text = fs.readFileSync(file, "utf8");
  } catch (error) {
    if (error.code === "ENOENT") return null;
    throw new ConfigError(`cannot read snapshot: ${error.message}`);
  }
  let data;
  try {
    data = JSON.parse(text);
  } catch {
    throw new ConfigError(`${file} is not a snapshot`);
  }
  if (!data || data.version !== VERSION) {
    throw new ConfigError(`${file} is not a version ${VERSION} snapshot`);
  }
  return data;
}

/** Save all entries, or only the named ones on top of the existing snapshot. */
function saveSnapshot(file, entries, names = null) {
  const settings = {};
  const previous = names ? readSnapshot(file) : null;
  const recorder = new Recorder(previous ? previous.salt : undefined);
  if (previous) {
    for (const [name, record] of Object.entries(previous.settings)) {
      if (!names.includes(name)) settings[name] = record;
    }
  }
  let count = 0;
  for (const [name, entry] of entries) {
    if (names && !names.includes(name)) continue;
    settings[name] = recorder.record(entry);
    count += 1;
  }
  const data = { version: VERSION, salt: recorder.salt, settings };
  const draft = `${file}.${process.pid}.tmp`;
  try {
    fs.writeFileSync(draft, JSON.stringify(data, null, 2) + "\n", { mode: 0o600 });
    fs.renameSync(draft, file);
  } catch (error) {
    fs.rmSync(draft, { force: true });
    throw new ConfigError(`cannot write snapshot: ${error.message}`);
  }
  return count;
}

function describeChange(name, before, after) {
  if (before.fingerprint !== undefined || after.fingerprint !== undefined) {
    if (before.fingerprint !== after.fingerprint) return `~ ${name}: changed (secret)`;
  } else if (JSON.stringify(before.value) !== JSON.stringify(after.value)) {
    return `~ ${name}: ${valueText(before.value)} -> ${valueText(after.value)}`;
  }
  if (before.source !== after.source) {
    return `~ ${name}: same value, from ${after.source} instead of ${before.source}`;
  }
  return null;
}

/** One line per setting that differs from the snapshot, sorted by name. */
function compareSnapshot(snapshot, entries) {
  const recorder = new Recorder(snapshot.salt);
  const names = new Set([...Object.keys(snapshot.settings), ...entries.keys()]);
  const lines = [];
  for (const name of [...names].sort()) {
    const before = snapshot.settings[name];
    const entry = entries.get(name);
    if (!entry) {
      lines.push(`- ${name}`);
    } else if (!before) {
      lines.push(`+ ${name}`);
    } else {
      const line = describeChange(name, before, recorder.record(entry));
      if (line) lines.push(line);
    }
  }
  return lines;
}

module.exports = { readSnapshot, saveSnapshot, compareSnapshot };
