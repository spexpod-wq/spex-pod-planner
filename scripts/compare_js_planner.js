const fs = require("fs");
const path = require("path");
const root = process.argv[2];
const P = require(path.join(root, "web/planner.js"));
const cat = P.loadCatalog(JSON.parse(fs.readFileSync(path.join(root, "web/spex_catalog.json"), "utf8")));
const cases = JSON.parse(process.argv[3]);
process.stdout.write(JSON.stringify(cases.map((c) => P.compute(cat, ...c))));
