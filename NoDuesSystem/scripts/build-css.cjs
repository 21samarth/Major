const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");

const root = path.resolve(__dirname, "..");
const inputPath = path.join(root, "app", "static", "css", "input.css");
const outputPath = path.join(root, "app", "static", "css", "output.css");
const cliCandidates = [
  path.join(root, "node_modules", ".bin", "tailwindcss.cmd"),
  path.join(root, "node_modules", ".bin", "tailwindcss"),
];

function ensureOutputDir() {
  fs.mkdirSync(path.dirname(outputPath), { recursive: true });
}

function writeFallback() {
  ensureOutputDir();

  const source = fs.readFileSync(inputPath, "utf8").trim();
  const fallbackCss = [
    "/*",
    " * Tailwind CLI is not installed in this checkout.",
    " * The Flask app uses inline Bootstrap-based styles, so a minimal",
    " * placeholder stylesheet keeps asset builds deterministic.",
    " * Source directives retained below for future Tailwind compilation.",
    " */",
    "",
    ":root {}",
    "",
    "/*",
    source,
    "*/",
    "",
  ].join("\n");

  fs.writeFileSync(outputPath, fallbackCss, "utf8");
  console.log("Tailwind CLI not found. Wrote fallback CSS to app/static/css/output.css.");
}

for (const cliPath of cliCandidates) {
  if (!fs.existsSync(cliPath)) {
    continue;
  }

  const result = spawnSync(cliPath, ["-i", inputPath, "-o", outputPath], {
    cwd: root,
    stdio: "inherit",
    shell: false,
  });

  if (result.status === 0) {
    process.exit(0);
  }

  process.exit(result.status ?? 1);
}

writeFallback();
