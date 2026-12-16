import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { z } from "zod";
import type { PluginHandlerContext, PluginServerContext } from "@getpaseo/plugin/server";
import { getStateRpc, toggleRpc } from "./shared/toggle";
import { readEnabled, writeEnabled } from "./server/toggle";

/**
 * The preferences file shared with the Callmartine command-line tools
 * (`.opencode/cfg/user_prefs.json` in a Callmartine workspace). Nothing is
 * hardcoded to one machine: the file is auto-discovered among the workspaces
 * Paseo knows about, and the plugin setting overrides it when needed.
 */
const PREFS_RELATIVE_PATH = path.join(".opencode", "cfg", "user_prefs.json");

/** Files that identify the Callmartine workspace among all Paseo workspaces. */
const CALLMARTINE_MARKERS = [
  path.join(".opencode", "skills", "callmartine"),
  path.join(".opencode", "callmartine_toggle.py"),
  path.join(".opencode", "commands", "callmartine.md"),
];

/** Portable last resort when no Callmartine workspace is found. */
const FALLBACK_PREFS_PATH = path.join(os.homedir(), ".callmartine", "user_prefs.json");

/** Expand a leading `~` so a configured `~/...` path means the same on every OS. */
function expandHome(input: string): string {
  return input.replace(/^~(?=$|[\\/])/, os.homedir());
}

function isCallmartineWorkspace(directory: string): boolean {
  return CALLMARTINE_MARKERS.some((marker) => fs.existsSync(path.join(directory, marker)));
}

export default function contribute(server: PluginServerContext) {
  const settings = server.registerSettings({
    id: "callmartine-toggle",
    scope: "host",
    version: 1,
    schema: z.object({
      /** Empty means: discover the Callmartine workspace preferences file. */
      prefsPath: z.string().default(""),
    }),
  });

  async function resolvePrefsPath(paseo?: PluginHandlerContext["paseo"]): Promise<string> {
    const state = await settings.read();
    const configured = state.status === "ready" ? (state.values.prefsPath ?? "").trim() : "";
    if (configured) return expandHome(configured);

    try {
      const listed = await paseo?.workspaces?.list?.({});
      const directories = (listed?.entries ?? [])
        .map((workspace) => workspace.workspaceDirectory ?? workspace.projectRootPath)
        .sort();
      const hasPrefsFile = (directory: string) =>
        fs.existsSync(path.join(directory, PREFS_RELATIVE_PATH));
      // Most specific first: the Callmartine workspace that already has the
      // shared file, then any Callmartine workspace (so a fresh workspace still
      // writes where the command-line tools will read), then a workspace that
      // merely has the file.
      const preferred =
        directories.find((dir) => isCallmartineWorkspace(dir) && hasPrefsFile(dir)) ??
        directories.find(isCallmartineWorkspace) ??
        directories.find(hasPrefsFile);
      if (preferred) return path.join(preferred, PREFS_RELATIVE_PATH);
    } catch {
      // Older hosts or a disconnected daemon: fall through to the portable path.
    }
    return FALLBACK_PREFS_PATH;
  }

  // Every surface shares one preferences file; serialize reads and toggles so
  // two quick flips cannot interleave and lose one of them.
  let queue: Promise<unknown> = Promise.resolve();
  function serialized<T>(task: () => Promise<T>): Promise<T> {
    const run = queue.then(task, task);
    queue = run.catch(() => undefined);
    return run;
  }

  server.handle(getStateRpc, (_input, context) =>
    serialized(async () => ({ enabled: readEnabled(await resolvePrefsPath(context?.paseo)) })),
  );

  server.handle(toggleRpc, (_input, context) =>
    serialized(async () => {
      const prefsPath = await resolvePrefsPath(context?.paseo);
      const enabled = !readEnabled(prefsPath);
      writeEnabled(prefsPath, enabled);
      return { enabled };
    }),
  );

  return () => {};
}
