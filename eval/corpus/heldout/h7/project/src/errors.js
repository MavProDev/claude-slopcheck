"use strict";

/** One line for a problem: where, what, and which layer is responsible. */
function formatProblem({ path, message, source }) {
  const where = path ? `${path}: ` : "";
  const from = source ? ` (${source})` : "";
  return `${where}${message}${from}`;
}

/** The settings, a settings file or the schema cannot be used as they are. */
class ConfigError extends Error {
  constructor(problems) {
    const list = typeof problems === "string" ? [{ message: problems }] : problems;
    super(list.map(formatProblem).join("\n"));
    this.name = "ConfigError";
    this.problems = list;
  }
}

/** The command line itself is wrong. */
class UsageError extends Error {
  constructor(message) {
    super(message);
    this.name = "UsageError";
  }
}

module.exports = { ConfigError, UsageError, formatProblem };
