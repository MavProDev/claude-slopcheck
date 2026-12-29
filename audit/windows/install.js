// Runs the published CLI's `install slopcheck` for real, but never sends its install ping, so the public counter stays honest.
const https = require("https");
https.request = () => ({ on() {}, write() {}, end() {}, destroy() {} });
process.argv = [process.argv[0], "claudesuite", "install", "slopcheck"];
require("./claudesuite-1.4.0.js");
