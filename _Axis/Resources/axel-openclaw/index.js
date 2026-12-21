import { registerSms } from "./sms.js";
import { execFile } from "node:child_process";
import { lstat, realpath } from "node:fs/promises";
import path from "node:path";
import { promisify } from "node:util";

const execute = promisify(execFile);

async function checked(location, directory) {
  if (!path.isAbsolute(location) || await realpath(location) !== location) {
    throw new Error("Axel requires a canonical operator path");
  }
  const entry = await lstat(location);
  if ((directory ? !entry.isDirectory() : !entry.isFile()) || (entry.mode & 0o022) ||
      (entry.uid !== process.getuid() && entry.uid !== 0)) {
    throw new Error("Axel requires operator-controlled files");
  }
}

export default {
  id: "axis-axel-gateway",
  register(api) {
    const config = api.pluginConfig;
    api.registerService({
      id: "axis-axel-mail-monitor",
      apiVersion: 2,
      async start({ scheduler }) {
        if (!config?.gmailRoutes?.length) return;
        const { python, runtime, serviceDir, gmailRoutes, intervalSeconds } = config;
        const monitor = path.join(runtime, "..", "Plugins", "axis-gmail", "axel-gmail-monitor.py");
        await Promise.all([checked(python, false), checked(runtime, true), checked(serviceDir, true), checked(monitor, false)]);
        if (!Number.isInteger(intervalSeconds) || intervalSeconds < 30 || intervalSeconds > 3600 ||
            !Array.isArray(gmailRoutes) || gmailRoutes.length > 16 || new Set(gmailRoutes).size !== gmailRoutes.length ||
            gmailRoutes.some(route => typeof route !== "string" || !/^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/.test(route))) {
          throw new Error("Invalid Axel monitoring registration");
        }
        for (const route of gmailRoutes) {
          scheduler.schedule({
            id: route,
            delayMs: 0,
            everyMs: intervalSeconds * 1000,
            async run() {
              try {
                await execute(python, ["-I", "-B", monitor, "--host-dir", serviceDir, "poll", route], {
                  cwd: serviceDir, shell: false, timeout: 120000, maxBuffer: 4096, signal: scheduler.signal
                });
              } catch {
                if (!scheduler.signal.aborted) {
                  throw new Error("Axel mail needs attention for " + route +
                    ". Check monitor status and private issues on the operator host.");
                }
              }
            }
          });
        }
      }
    });
    registerSms(api, config);
  }
};
