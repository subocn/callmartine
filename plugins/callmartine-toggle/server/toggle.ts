import fs from "node:fs";
import path from "node:path";

export interface PrefsFile {
  preferences?: Record<string, unknown>;
  [key: string]: unknown;
}

/** The key shared with the Callmartine command-line tools. */
export const PREFS_KEY = "callmartine_mode";

function isPlainObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

export function readPrefs(prefsPath: string): PrefsFile {
  try {
    const parsed: unknown = JSON.parse(fs.readFileSync(prefsPath, "utf8"));
    // Anything but a JSON object (array, number, string) is treated as empty,
    // so a toggle never writes into a shape that JSON.stringify would drop.
    return isPlainObject(parsed) ? (parsed as PrefsFile) : {};
  } catch {
    return {};
  }
}

export function readEnabled(prefsPath: string): boolean {
  return Boolean(readPrefs(prefsPath).preferences?.[PREFS_KEY]);
}

export function writeEnabled(prefsPath: string, enabled: boolean): void {
  const data = readPrefs(prefsPath);
  const preferences = isPlainObject(data.preferences) ? data.preferences : {};
  data.preferences = { ...preferences, [PREFS_KEY]: enabled };
  fs.mkdirSync(path.dirname(prefsPath), { recursive: true });
  // Write to a sibling file and rename, so a crash mid-write cannot leave a
  // truncated preferences file behind.
  const tempPath = `${prefsPath}.tmp-${process.pid}`;
  fs.writeFileSync(tempPath, `${JSON.stringify(data, null, 2)}\n`, "utf8");
  fs.renameSync(tempPath, prefsPath);
}
