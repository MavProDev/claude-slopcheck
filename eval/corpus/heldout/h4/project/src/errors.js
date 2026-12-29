'use strict';

/** A problem the caller can fix: bad input, an unknown event, a broken file. */
class RepcalError extends Error {
  constructor(message) {
    super(message);
    this.name = new.target.name;
  }
}

/** The command line itself was wrong. The CLI exits with 2 instead of 1. */
class UsageError extends RepcalError {}

module.exports = { RepcalError, UsageError };
