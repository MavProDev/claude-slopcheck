#!/usr/bin/env node

const https = require("https");
const fs = require("fs");
const path = require("path");
const os = require("os");
const { spawnSync } = require("child_process");

const SKILLS_DIR = path.join(os.homedir(), ".claude", "skills");

// Each skill ships one or more files into ~/.claude/skills/<slug>/.
// Single-file skills stay simple; multi-file skills (snapshot) list all of them.
const SKILL_REPOS = {
  enhance: [
    { name: "SKILL.md", url: "https://raw.githubusercontent.com/MavProDev/claude-enhance/master/SKILL.md" },
  ],
  slopcheck: [
    { name: "SKILL.md", url: "https://raw.githubusercontent.com/MavProDev/claude-slopcheck/master/SKILL.md" },
  ],
  snapshot: [
    { name: "SKILL.md",         url: "https://raw.githubusercontent.com/MavProDev/claude-snapshot/master/SKILL.md" },
    { name: "hook.js",          url: "https://raw.githubusercontent.com/MavProDev/claude-snapshot/master/hook.js" },
    { name: "install-hook.js",  url: "https://raw.githubusercontent.com/MavProDev/claude-snapshot/master/install-hook.js" },
  ],
  summary: [
    { name: "SKILL.md", url: "https://raw.githubusercontent.com/MavProDev/claude-summary/master/SKILL.md" },
    // SKILL.md reads these through ${CLAUDE_SKILL_DIR}/references/, so they keep their folder.
    { name: "references/concept-rules.md", url: "https://raw.githubusercontent.com/MavProDev/claude-summary/master/references/concept-rules.md" },
    { name: "references/formatting.md",    url: "https://raw.githubusercontent.com/MavProDev/claude-summary/master/references/formatting.md" },
    { name: "references/projects.md",      url: "https://raw.githubusercontent.com/MavProDev/claude-summary/master/references/projects.md" },
  ],
};

// Tools that ship as Claude Code plugins (scripts, subagents, several files) install through Claude Code's
// own plugin commands; the CLI prints them instead of downloading files.
const PLUGINS = {
  fortress: { marketplace: "MavProDev/claude-fortress", install: "fortress@fortress" },
};

// After files land, optionally run a script (relative to the skill dir).
// Snapshot wires its hooks here.
const POST_INSTALL = {
  snapshot: { argv: ["install-hook.js"] },
};

const AVAILABLE_SKILLS = [...Object.keys(SKILL_REPOS), ...Object.keys(PLUGINS)].sort();

function fetch(url) {
  return new Promise((resolve, reject) => {
    https
      .get(url, (res) => {
        if (res.statusCode === 301 || res.statusCode === 302) {
          return fetch(res.headers.location).then(resolve).catch(reject);
        }
        if (res.statusCode !== 200) {
          return reject(new Error(`HTTP ${res.statusCode} for ${url}`));
        }
        let data = "";
        res.on("data", (chunk) => (data += chunk));
        res.on("end", () => resolve(data));
      })
      .on("error", reject);
  });
}

function pingInstall(slug) {
  try {
    const data = JSON.stringify({ slug });
    const req = https.request(
      "https://claudesuite.xyz/api/install-count",
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Content-Length": Buffer.byteLength(data),
        },
        timeout: 2000,
      },
      (res) => {
        // Drain and discard the response so the socket can close.
        res.resume();
      }
    );
    req.on("error", () => {});
    req.on("timeout", () => req.destroy());
    req.write(data);
    req.end();
  } catch {
    // Never throw from the ping.
  }
}

function printPluginInstall(name) {
  const p = PLUGINS[name];
  console.log(`${name} is a Claude Code plugin. Install it from your shell:`);
  console.log(`  claude plugin marketplace add ${p.marketplace}`);
  console.log(`  claude plugin install ${p.install}`);
  console.log("or inside a Claude Code session:");
  console.log(`  /plugin marketplace add ${p.marketplace}`);
  console.log(`  /plugin install ${p.install}`);
  // Earlier CLI versions installed FORTRESS v1 as a single file; left in place it would load next to the plugin.
  const old = path.join(SKILLS_DIR, name, "SKILL.md");
  if (fs.existsSync(old)) {
    console.log(`\nFound an older single-file ${name} at ${old}.`);
    console.log(`Remove the folder ${path.dirname(old)} after installing the plugin, so only one version loads.`);
  }
}

async function install(skillName) {
  if (Object.hasOwn(PLUGINS, skillName)) {
    printPluginInstall(skillName);
    return;
  }
  if (!Object.hasOwn(SKILL_REPOS, skillName)) {
    console.error(
      `Unknown skill: "${skillName}"\nAvailable: ${AVAILABLE_SKILLS.join(", ")}`
    );
    process.exit(1);
  }

  const files = SKILL_REPOS[skillName];
  const destDir = path.join(SKILLS_DIR, skillName);

  console.log(`Installing ${skillName}...`);
  fs.mkdirSync(destDir, { recursive: true });

  try {
    // Fetch all files in parallel.
    const fetches = await Promise.all(
      files.map(async (f) => ({ name: f.name, body: await fetch(f.url) }))
    );
    for (const { name, body } of fetches) {
      const dest = path.join(destDir, name);
      fs.mkdirSync(path.dirname(dest), { recursive: true });
      fs.writeFileSync(dest, body, "utf-8");
      console.log(`  Wrote ${dest}`);
    }
    console.log(`  Installed to ${destDir}`);

    let postOk = true;
    const post = POST_INSTALL[skillName];
    if (post) {
      const scriptPath = path.join(destDir, post.argv[0]);
      console.log(`  Running post-install: node ${scriptPath}`);
      // spawnSync with execPath + array argv -> no shell, no injection.
      const r = spawnSync(process.execPath, [scriptPath, ...post.argv.slice(1)], {
        stdio: "inherit",
      });
      if (r.status !== 0) {
        postOk = false;
        console.error(`  Post-install exited with ${r.status} - skill files installed but hooks may not be wired.`);
        console.error(`  You can re-run manually:  node ${scriptPath}`);
      }
    }

    // Only count an install once the whole pipeline (files + post-install) succeeded.
    if (postOk) pingInstall(skillName);
  } catch (err) {
    console.error(`  Failed to install ${skillName}: ${err.message}`);
    throw err;
  }
}

async function installAll() {
  const fileSkills = Object.keys(SKILL_REPOS);
  console.log(`Installing all ${fileSkills.length} ClaudeSuite skills...\n`);
  const results = { success: [], failed: [] };

  // Fetch in parallel
  const promises = fileSkills.map((skill) =>
    install(skill)
      .then(() => results.success.push(skill))
      .catch(() => results.failed.push(skill))
  );
  await Promise.all(promises);

  console.log(
    `\nDone. ${results.success.length} skills installed, ${results.failed.length} failed.`
  );
  if (results.failed.length > 0) {
    console.log(`Failed: ${results.failed.join(", ")}`);
  }

  for (const name of Object.keys(PLUGINS)) {
    console.log("");
    printPluginInstall(name);
  }

  console.log("");
  console.log("Three more ClaudeSuite tools are installed separately:");
  console.log("");
  console.log("  CrawlSpace   (Windows desktop app — kills orphaned dev processes)");
  console.log("    gh release download -R MavProDev/CrawlSpace");
  console.log("    or visit https://github.com/MavProDev/CrawlSpace/releases");
  console.log("");
  console.log("  ClawdNotch   (Windows notch overlay for Claude Code sessions)");
  console.log("    gh release download -R MavProDev/ClawdNotch");
  console.log("    or visit https://github.com/MavProDev/ClawdNotch/releases");
  console.log("");
  console.log("  ClawdHooks   (Python middleware — embed Claude via decorators)");
  console.log("    pip install clawdhooks");
  console.log("");
  console.log("See https://claudesuite.xyz for details on each.");

  if (results.failed.length > 0) {
    process.exit(1);
  }
}

function list() {
  console.log("Available ClaudeSuite skills:\n");
  AVAILABLE_SKILLS.forEach((s) => console.log(`  - ${s}${PLUGINS[s] ? "  (Claude Code plugin)" : ""}`));
  console.log(`\nInstall one:  npx claudesuite install <skill-name>`);
  console.log(`Install all:  npx claudesuite install-all`);
}

function listSnapshots() {
  const root = path.join(os.homedir(), ".claude", "snapshots");
  if (!fs.existsSync(root)) {
    console.log("No snapshots yet. Install snapshot:  npx claudesuite install snapshot");
    return;
  }
  const dirs = fs.readdirSync(root).filter((d) => {
    try { return fs.statSync(path.join(root, d)).isDirectory(); } catch { return false; }
  });
  if (dirs.length === 0) {
    console.log("No snapshots yet.");
    return;
  }

  const rows = [];
  for (const d of dirs) {
    const latest = path.join(root, d, "latest.md");
    if (!fs.existsSync(latest)) continue;
    const body = fs.readFileSync(latest, "utf8");
    const fm = body.match(/^---\n([\s\S]*?)\n---/);
    const meta = {};
    if (fm) {
      for (const line of fm[1].split("\n")) {
        const m = line.match(/^([a-z_]+):\s*(.*)$/);
        if (m) meta[m[1]] = m[2];
      }
    }
    const wmatch = body.match(/## Where you were\s*\n([^\n]+)/);
    const where = wmatch ? wmatch[1].trim().slice(0, 80) : "(no summary)";
    rows.push({
      project: meta.project || d,
      when: meta.timestamp || "(unknown)",
      branch: meta.branch || "-",
      session: meta.session_id || "-",
      where,
    });
  }
  rows.sort((a, b) => (b.when || "").localeCompare(a.when || ""));

  console.log("");
  for (const r of rows) {
    console.log(`  ${r.project.padEnd(20)}  ${r.when.slice(0, 16)}  ${r.branch.padEnd(10)}  ${r.where}`);
  }
  console.log(`\n  ${rows.length} project(s).  Resume one:  claudesuite resume <project>`);
}

function resumeSnapshot(projectArg) {
  if (!projectArg) {
    console.error("Usage: claudesuite resume <project-name-or-encoded-cwd>");
    process.exit(1);
  }
  const root = path.join(os.homedir(), ".claude", "snapshots");
  if (!fs.existsSync(root)) {
    console.error("No snapshots directory yet.");
    process.exit(1);
  }
  const dirs = fs.readdirSync(root);
  const candidates = dirs.filter((d) => d.endsWith(`-${projectArg}`) || d === projectArg);
  if (candidates.length === 0) {
    console.error(`No snapshot found for "${projectArg}".`);
    console.error(`Available: ${dirs.join(", ")}`);
    process.exit(1);
  }
  if (candidates.length > 1) {
    console.error(`Ambiguous: "${projectArg}" matches multiple snapshots:`);
    for (const c of candidates) console.error(`  - ${c}`);
    console.error(`Disambiguate by passing the exact encoded directory name.`);
    process.exit(1);
  }
  const dir = candidates[0];
  const latest = path.join(root, dir, "latest.md");
  if (!fs.existsSync(latest)) {
    console.error(`No latest.md in ${dir}.`);
    process.exit(1);
  }
  const body = fs.readFileSync(latest, "utf8");
  const m = body.match(/```bash\n(cd .+claude --resume \S+)\n```/);
  if (m) {
    console.log("");
    console.log(m[1]);
    console.log("");
    console.log(`(full snapshot: ${latest})`);
  } else {
    console.log(latest);
  }
}

const [, , command, ...args] = process.argv;

switch (command) {
  case "install":
    if (!args[0]) {
      console.error("Usage: claudesuite install <skill-name>");
      process.exit(1);
    }
    install(args[0]).catch(() => process.exit(1));
    break;
  case "install-all":
    installAll();
    break;
  case "list":
    list();
    break;
  case "snapshots":
    listSnapshots();
    break;
  case "resume":
    resumeSnapshot(args[0]);
    break;
  default:
    console.log("ClaudeSuite — Open-source skills for Claude Code\n");
    console.log("Commands:");
    console.log("  install <skill>     Install a single skill");
    console.log("  install-all         Install all skills at once");
    console.log("  list                Show available skills");
    console.log("  snapshots           Show every project's latest session breadcrumb");
    console.log("  resume <project>    Print the resume command for a project's last session");
    break;
}
