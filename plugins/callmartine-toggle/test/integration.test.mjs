#!/usr/bin/env node
/**
 * Integration test for the callmartine-toggle Paseo plugin.
 *
 * Runs the real index.server.ts against a mocked PluginServerContext,
 * captures the RPC handlers it registers, and invokes them like the
 * Paseo client would. Also checks cross-process consistency with the
 * Python CLI (callmartine_toggle.py).
 *
 * Run from the plugin directory:
 *   node --experimental-strip-types --no-warnings test/integration.test.mjs
 *   (or: npm test)
 *
 * Why the mirror: Node's ESM resolver requires file extensions, while the
 * Paseo bundler accepts extensionless relative imports (`./shared/toggle`).
 * The test copies the sources to a temp dir and rewrites those imports to
 * `.ts` so the same code runs under plain Node.
 */
import assert from "node:assert";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const pluginDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const repoDir = path.resolve(pluginDir, "../..");

// ---- Build a Node-runnable mirror of the plugin sources ------------------
const mirrorDir = fs.mkdtempSync(path.join(os.tmpdir(), "callmartine-plugin-"));
for (const dir of ["shared", "server", "client"]) {
  fs.mkdirSync(path.join(mirrorDir, dir), { recursive: true });
}
const rewrite = (src) =>
  src.replace(/(from\s+")(\.\.?\/[^"]+?)(?<!\.ts)(")/g, "$1$2.ts$3");
for (const file of ["index.server.ts", "shared/toggle.ts", "server/toggle.ts", "client/store.ts"]) {
  fs.writeFileSync(
    path.join(mirrorDir, file),
    rewrite(fs.readFileSync(path.join(pluginDir, file), "utf8")),
  );
}
fs.symlinkSync(path.join(pluginDir, "node_modules"), path.join(mirrorDir, "node_modules"));

// Isolated prefs file for this test run
const prefsDir = fs.mkdtempSync(path.join(os.tmpdir(), "callmartine-prefs-"));
const prefsPath = path.join(prefsDir, "user_prefs.json");

const { default: contribute } = await import(path.join(mirrorDir, "index.server.ts"));
const store = await import(path.join(mirrorDir, "client/store.ts"));

// ---- Mock PluginServerContext -------------------------------------------
const rpcHandlers = new Map();
let settingsDef = null;
let settingsValues = { prefsPath };
let settingsInvalid = false;

const mockServer = {
  registerSettings(def) {
    settingsDef = def;
    return {
      read: async () =>
        settingsInvalid
          ? { status: "invalid", revision: "1", error: "bad settings" }
          : {
              status: "ready",
              revision: "1",
              values: settingsDef.schema.parse(settingsValues),
            },
      subscribe: () => () => {},
    };
  },
  handle(contract, handler) {
    rpcHandlers.set(contract.name, handler);
  },
};

const cleanup = contribute(mockServer);

// ---- Assertions ---------------------------------------------------------
let failures = 0;

const check = async (name, fn) => {
  try {
    await fn();
    console.log(`PASS  ${name}`);
  } catch (err) {
    failures += 1;
    console.error(`FAIL  ${name}: ${err.message}`);
  }
};

await check("contribute registers callmartine.get and callmartine.toggle", () => {
  assert.deepStrictEqual([...rpcHandlers.keys()].sort(), [
    "callmartine.get",
    "callmartine.toggle",
  ]);
});

await check("settings definition is host-scoped with an empty prefsPath default", () => {
  assert.strictEqual(settingsDef.id, "callmartine-toggle");
  assert.strictEqual(settingsDef.scope, "host");
  assert.strictEqual(settingsDef.version, 1);
  assert.strictEqual(settingsDef.schema.parse({}).prefsPath, "");
});

await check("cleanup is a function", () => {
  assert.strictEqual(typeof cleanup, "function");
});

const get = (input) => rpcHandlers.get("callmartine.get")(input, {});
const toggle = (input) => rpcHandlers.get("callmartine.toggle")(input, {});

await check("get on missing file returns enabled=false", async () => {
  assert.deepStrictEqual(await get({}), { enabled: false });
});

await check("toggle flips to true and persists", async () => {
  assert.deepStrictEqual(await toggle({}), { enabled: true });
  const data = JSON.parse(fs.readFileSync(prefsPath, "utf8"));
  assert.strictEqual(data.preferences.callmartine_mode, true);
});

await check("get reflects the persisted state", async () => {
  assert.deepStrictEqual(await get({}), { enabled: true });
});

await check("toggle flips back to false", async () => {
  assert.deepStrictEqual(await toggle({}), { enabled: false });
});

await check("toggle preserves unrelated keys", async () => {
  fs.writeFileSync(
    prefsPath,
    JSON.stringify({ version: "1.0", preferences: { language: "auto", callmartine_mode: false } }),
  );
  await toggle({});
  const data = JSON.parse(fs.readFileSync(prefsPath, "utf8"));
  assert.strictEqual(data.version, "1.0");
  assert.strictEqual(data.preferences.language, "auto");
  assert.strictEqual(data.preferences.callmartine_mode, true);
});

await check("survives corrupt JSON", async () => {
  fs.writeFileSync(prefsPath, "not json");
  assert.deepStrictEqual(await get({}), { enabled: false });
  assert.deepStrictEqual(await toggle({}), { enabled: true });
});

await check("shares state with the Python CLI (same file, same key)", () => {
  // The plugin wrote true to prefsPath; point the Python module at the same file.
  const cliOut = execFileSync(
    "python3",
    [
      "-c",
      [
        "import importlib.util",
        "from pathlib import Path",
        `spec = importlib.util.spec_from_file_location('user_prefs', ${JSON.stringify(path.join(repoDir, ".opencode/user_prefs.py"))})`,
        "p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)",
        `p.CONFIG_FILE = Path(${JSON.stringify(prefsPath)})`,
        "print(p.get_pref('callmartine_mode'))",
      ].join("\n"),
    ],
    { cwd: repoDir, encoding: "utf8" },
  ).trim();
  assert.strictEqual(cliOut.toLowerCase(), "true", `CLI saw: ${cliOut}`);
});

// ---- Auto-discovery when no prefsPath is configured ----------------------
const wsDir = fs.mkdtempSync(path.join(os.tmpdir(), "callmartine-ws-"));
fs.mkdirSync(path.join(wsDir, ".opencode", "cfg"), { recursive: true });
const wsPrefs = path.join(wsDir, ".opencode", "cfg", "user_prefs.json");
fs.writeFileSync(wsPrefs, JSON.stringify({ preferences: { callmartine_mode: true } }));
const mockPaseo = {
  workspaces: { list: async () => ({ entries: [{ projectRootPath: wsDir }] }) },
};
const getWith = (paseo) => rpcHandlers.get("callmartine.get")({}, { paseo });
const toggleWith = (paseo) => rpcHandlers.get("callmartine.toggle")({}, { paseo });
settingsValues = {};

await check("auto-discovers the workspace prefs file when no path is set", async () => {
  assert.deepStrictEqual(await getWith(mockPaseo), { enabled: true });
});

await check("toggle writes to the discovered workspace file", async () => {
  assert.deepStrictEqual(await toggleWith(mockPaseo), { enabled: false });
  const data = JSON.parse(fs.readFileSync(wsPrefs, "utf8"));
  assert.strictEqual(data.preferences.callmartine_mode, false);
});

await check("falls back to a Callmartine workspace that has no prefs file yet", async () => {
  const freshDir = fs.mkdtempSync(path.join(os.tmpdir(), "callmartine-ws-fresh-"));
  fs.mkdirSync(path.join(freshDir, ".opencode"), { recursive: true });
  fs.writeFileSync(path.join(freshDir, ".opencode", "callmartine_toggle.py"), "");
  const paseo = {
    workspaces: { list: async () => ({ entries: [{ projectRootPath: freshDir }] }) },
  };
  assert.deepStrictEqual(await toggleWith(paseo), { enabled: true });
  const data = JSON.parse(
    fs.readFileSync(path.join(freshDir, ".opencode", "cfg", "user_prefs.json"), "utf8"),
  );
  assert.strictEqual(data.preferences.callmartine_mode, true);
  fs.rmSync(freshDir, { recursive: true, force: true });
});

await check("prefers the Callmartine workspace over another workspace with a prefs file", async () => {
  const otherDir = fs.mkdtempSync(path.join(os.tmpdir(), "callmartine-ws-aaa-other-"));
  fs.mkdirSync(path.join(otherDir, ".opencode", "cfg"), { recursive: true });
  fs.writeFileSync(
    path.join(otherDir, ".opencode", "cfg", "user_prefs.json"),
    JSON.stringify({ preferences: { callmartine_mode: true } }),
  );
  const cmDir = fs.mkdtempSync(path.join(os.tmpdir(), "callmartine-ws-zzz-cm-"));
  fs.mkdirSync(path.join(cmDir, ".opencode"), { recursive: true });
  fs.writeFileSync(path.join(cmDir, ".opencode", "callmartine_toggle.py"), "");
  const paseo = {
    workspaces: {
      list: async () => ({ entries: [{ projectRootPath: otherDir }, { projectRootPath: cmDir }] }),
    },
  };
  // cmDir has no prefs file yet -> false; the other workspace would say true.
  assert.deepStrictEqual(await getWith(paseo), { enabled: false });
  fs.rmSync(otherDir, { recursive: true, force: true });
  fs.rmSync(cmDir, { recursive: true, force: true });
});

await check("concurrent toggles are serialized (no lost flip)", async () => {
  fs.writeFileSync(wsPrefs, JSON.stringify({ preferences: { callmartine_mode: false } }));
  const [a, b] = await Promise.all([toggleWith(mockPaseo), toggleWith(mockPaseo)]);
  assert.deepStrictEqual([a.enabled, b.enabled], [true, false]);
  const data = JSON.parse(fs.readFileSync(wsPrefs, "utf8"));
  assert.strictEqual(data.preferences.callmartine_mode, false);
});

await check("repairs non-object prefs shapes instead of corrupting them", async () => {
  for (const content of ["[]", '"text"', "42", JSON.stringify({ preferences: "oops" })]) {
    fs.writeFileSync(wsPrefs, content);
    assert.deepStrictEqual(await toggleWith(mockPaseo), { enabled: true });
    const data = JSON.parse(fs.readFileSync(wsPrefs, "utf8"));
    assert.strictEqual(data.preferences.callmartine_mode, true);
  }
  fs.writeFileSync(wsPrefs, JSON.stringify({ version: "1.0", preferences: "oops" }));
  await toggleWith(mockPaseo);
  const data = JSON.parse(fs.readFileSync(wsPrefs, "utf8"));
  assert.strictEqual(data.version, "1.0");
  assert.strictEqual(data.preferences.callmartine_mode, true);
});

await check("expands ~ in the configured prefs path", async () => {
  const fakeHome = fs.mkdtempSync(path.join(os.tmpdir(), "callmartine-home-"));
  const savedHome = process.env.HOME;
  process.env.HOME = fakeHome;
  settingsValues = { prefsPath: "~/nested/user_prefs.json" };
  try {
    assert.deepStrictEqual(await toggle({}), { enabled: true });
    const data = JSON.parse(
      fs.readFileSync(path.join(fakeHome, "nested", "user_prefs.json"), "utf8"),
    );
    assert.strictEqual(data.preferences.callmartine_mode, true);
  } finally {
    process.env.HOME = savedHome;
    settingsValues = { prefsPath };
    fs.rmSync(fakeHome, { recursive: true, force: true });
  }
});

await check("invalid settings fall back to discovery", async () => {
  fs.writeFileSync(wsPrefs, JSON.stringify({ preferences: { callmartine_mode: true } }));
  settingsInvalid = true;
  try {
    assert.deepStrictEqual(await getWith(mockPaseo), { enabled: true });
  } finally {
    settingsInvalid = false;
  }
});

await check("a failing workspace list does not break the state read", async () => {
  settingsValues = {};
  const broken = {
    workspaces: {
      list: async () => {
        throw new Error("boom");
      },
    },
  };
  const state = await getWith(broken);
  assert.strictEqual(typeof state.enabled, "boolean");
});

await check("trims the configured prefs path", async () => {
  fs.writeFileSync(prefsPath, JSON.stringify({ preferences: { callmartine_mode: true } }));
  settingsValues = { prefsPath: `  ${prefsPath}  ` };
  assert.deepStrictEqual(await get({}), { enabled: true });
});

await check("client store notifies subscribers and stops after unsubscribe", () => {
  assert.strictEqual(store.getEnabled(), null);
  const seen = [];
  const off = store.subscribeEnabled((value) => seen.push(value));
  store.publishEnabled(true);
  store.publishEnabled(false);
  off();
  store.publishEnabled(true);
  assert.deepStrictEqual(seen, [true, false]);
  assert.strictEqual(store.getEnabled(), true);
});

settingsValues = { prefsPath };
fs.rmSync(wsDir, { recursive: true, force: true });

fs.rmSync(mirrorDir, { recursive: true, force: true });
fs.rmSync(prefsDir, { recursive: true, force: true });

console.log(failures ? `\n${failures} TEST(S) FAILED` : "\nALL TESTS PASSED");
process.exitCode = failures ? 1 : 0;
