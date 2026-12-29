import { fee } from "@parcelkit/core"; if (fee(5000, 500) !== 0) { console.error("fee(5000) =", fee(5000, 500)); process.exit(1); }
