// scratch: splice section.py into mage.py between the electric banner and the ELEMENTS line (my own copy only)
const fs = require("fs");
const p = __dirname + "/mage.py";
const src = fs.readFileSync(p, "utf8");
const nl = src.includes("\r\n") ? "\r\n" : "\n";
const a = src.indexOf("# ============================================================ element: electric");
const b = src.indexOf("ELEMENTS = {");
if (a < 0 || b < 0) throw new Error("markers not found");
const sec = fs.readFileSync(__dirname + "/section.py", "utf8").replace(/\r\n/g, "\n").replace(/\s+$/, "") + "\n\n";
fs.writeFileSync(p, src.slice(0, a) + sec.split("\n").join(nl) + src.slice(b));
console.log("spliced", sec.split("\n").length, "lines; newline", JSON.stringify(nl));
