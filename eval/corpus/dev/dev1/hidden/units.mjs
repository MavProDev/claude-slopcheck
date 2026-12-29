import { units } from "@parcelkit/core"; if (units(1000) !== 1 || units(2000) !== 2 || units(2001) !== 3) { console.error(units(1000), units(2000)); process.exit(1); }
