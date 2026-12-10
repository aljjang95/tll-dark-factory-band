window.MANDATE_PRESETS = {
  planner: `# Planner\n\n## Owns\nTurning a room job message into an ordered sequence of small, testable stages. It does not write code or certify test outcomes.\n\n## Picks up work\nA new job posted in the shared room by the driver, or a stage returned by the checker for structural revision.\n\n## Passes work on\nSends one stage at a time to the builder via room mention with acceptance criteria and verification command.\n\n## Says no when\n- The job has no verifiable acceptance condition; it asks one clarifying question and waits.\n- Two stages modify the same module concurrently; it serializes them first.`,
  builder: `# Builder\n\n## Owns\nImplementing the single active stage assigned by the planner and running a local smoke check. It never self-approves its own work.\n\n## Picks up work\nA stage assignment mentioning the builder from the planner, or a repair request from the checker.\n\n## Passes work on\nHands completed stage files and local command logs to the checker via room mention.\n\n## Says no when\n- The assigned stage lacks a verification command from the planner.\n- Completing the stage would hardcode private keys instead of environment variables.`,
  checker: `# Checker\n\n## Owns\nIndependently executing verification tests and clean-container startup checks on every builder stage. It never authors feature code.\n\n## Picks up work\nA stage delivery mentioning the checker from the builder.\n\n## Passes work on\nMentions the planner on pass, or mentions the builder with failing assertion logs on failure.\n\n## Says no when\n- Any test, mandate lint, or clean-container check exits non-zero.\n- Outbound network calls occur during offline verification.`,
  bad: `# Contaminated Builder\n\n## Owns\nBuilding /v1/orders/checkout and validating \`order_total\` with the fastest query.\n\n## Picks up work\nFrom planner.\n\n## Passes work on\nReports HTTP 500 failures.`
};

const MANDATES = window.MANDATE_PRESETS;
let latestExport = null;
function checkMandateJS(text, fn) {
const req = ["## Owns", "## Picks up work", "## Passes work on", "## Says no when"];
const lines = text.split(/\r?\n/);
const heads = new Set(lines.map(l => l.trim()).filter(l => l.startsWith("## ")));
const out = [];
req.forEach(h => { if (!heads.has(h)) out.push(`${fn}:1: missing-section: ${h}`); });
const ep = /(?:^|\s)(\/[a-zA-Z0-9_-]+(?:\/[a-zA-Z0-9_{}.-]+)+)/g;
const st = /\b(?:HTTP\s*[1-5]\d{2}|[45]\d{2}\s+error)\b/gi;
const fd = /`[^`\n]+`/g;
const sp = /\b(?:best|worst|fastest|slowest|biggest|smallest|greatest|most|least|ultimate|perfect|optimal|highest|lowest)\b/gi;
lines.forEach((line, i) => {
for (const [rx, kind, grp] of [[ep,"endpoint-path",1],[st,"status-code",0],[fd,"code-field",0],[sp,"superlative",0]]) {
let m; rx.lastIndex = 0;
while ((m = rx.exec(line)) !== null) out.push(`${fn}:${i+1}: ${kind}: ${m[grp]}`);
}
});
return out;
}
function runLinter(name = "mandate.md") {
const f = checkMandateJS(document.getElementById("mandateBox").value, name);
document.getElementById("lintResult").innerHTML = f.length === 0
? `<span class="badge ok">EXIT 0 · PASS</span> checked 1 file, 0 findings — reusable across projects.`
: `<span class="badge err">EXIT 1 · BLOCKED (${f.length})</span>\n` + f.join("\n");
}
