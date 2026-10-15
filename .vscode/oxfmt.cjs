const { spawnSync } = require("node:child_process");
const path = require("node:path");

// Oxc supplies --lsp; Vite+ requires the fmt subcommand before that flag.
const frontend = path.resolve(__dirname, "../fastapi-exercise/frontend");
const result = spawnSync(
  process.execPath,
  [path.join(frontend, "node_modules/vite-plus/bin/vp"), "fmt", ...process.argv.slice(2)],
  { cwd: frontend, stdio: "inherit", env: process.env },
);

if (result.error) console.error(result.error.message);
process.exit(result.status ?? 1);
