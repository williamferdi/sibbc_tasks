// Copy the built index.html to the Frappe www page so /tasks serves the SPA.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const src = path.resolve(here, "../../sibbc_tasks/public/frontend/index.html");
const dest = path.resolve(here, "../../sibbc_tasks/www/tasks.html");
fs.copyFileSync(src, dest);
fs.unlinkSync(src);
console.log("copied index.html ->", path.relative(process.cwd(), dest));
