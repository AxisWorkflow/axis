import { execFile } from "node:child_process";
import { createHash } from "node:crypto";
import { lstat, realpath } from "node:fs/promises";
import path from "node:path";
import { promisify } from "node:util";

const execute = promisify(execFile);
const maxBody = 65536;
const form = /^application\/x-www-form-urlencoded(?:\s*;\s*charset=(?:"utf-8"|utf-8))?$/i;
const xml = "<Response/>";
const cgi = new Map(["200 OK", "400 Bad Request", "403 Forbidden", "503 Service Unavailable"].map(status => [
  "Status: " + status + "\r\nContent-Type: text/xml; charset=utf-8\r\nCache-Control: no-store\r\n\r\n" +
    (status === "200 OK" ? xml : ""), Number(status.slice(0, 3))
]));

function reply(res, status) {
  if (!res.destroyed && !res.writableEnded) {
    const headers = {"Cache-Control": "no-store", "Content-Type": "text/xml; charset=utf-8"};
    if (status !== 200) headers.Connection = "close";
    res.writeHead(status, headers);
    res.end(status === 200 ? xml : "");
  }
  return true;
}

// IncomingMessage.rawHeaders preserves duplicates that Node may discard in req.headers.
function single(req, key) {
  let value;
  for (let i = 0; i < req.rawHeaders.length; i += 2) {
    if (req.rawHeaders[i].toLowerCase() !== key) continue;
    if (value !== undefined) return null;
    value = req.rawHeaders[i + 1];
  }
  return value;
}

function readForm(req, length) {
  return new Promise((resolve, reject) => {
    let size = 0;
    const body = Buffer.alloc(length);
    const timer = setTimeout(fail, 5000);
    function finish(ok) {
      clearTimeout(timer);
      req.off("data", data).off("end", end).off("aborted", fail).off("error", fail).off("close", fail);
      if (ok) resolve(body);
      else {
        req.pause();
        reject(new Error("incomplete SMS request"));
      }
    }
    function fail() { finish(false); }
    function end() { finish(size === length); }
    function data(chunk) {
      if (!Buffer.isBuffer(chunk) || chunk.length > length - size) return fail();
      chunk.copy(body, size);
      size += chunk.length;
    }
    // An abort can emit error after aborted/close. Consume the stream error without logging request data.
    req.once("error", () => {});
    req.once("aborted", fail).once("error", fail).once("close", fail).once("end", end).on("data", data);
    if (req.destroyed || req.readableEnded && size !== length) fail();
  });
}

async function trustedPaths(config) {
  const uid = process.getuid();
  for (const [location, kind] of [[config.python, "file"], [config.ingress, "file"], [config.serviceDir, "private"]]) {
    if (await realpath(location) !== location) throw Error("SMS registration path");
    const info = await lstat(location);
    if (kind === "file" ? !info.isFile() : !info.isDirectory()) throw Error("SMS registration type");
    if (kind === "private" && (info.uid !== uid || (info.mode & 0o077))) throw Error("SMS service directory");
    if ((info.uid !== uid && info.uid !== 0) || (info.mode & 0o022)) throw Error("SMS registration owner");
    let parent = path.dirname(location);
    for (;;) {
      const p = await lstat(parent);
      const stickyRoot = p.uid === 0 && !!(p.mode & 0o1000);
      if (!p.isDirectory() || (p.uid !== uid && p.uid !== 0) || ((p.mode & 0o022) && !stickyRoot))
        throw Error("SMS registration ancestry");
      if (parent === path.dirname(parent)) break;
      parent = path.dirname(parent);
    }
  }
}

async function dispatch(config, contentType, signature, body) {
  await trustedPaths(config);
  const env = {REQUEST_METHOD: "POST", HTTPS: "on", REQUEST_URI: config.path, QUERY_STRING: "",
    CONTENT_TYPE: contentType, CONTENT_LENGTH: String(body.length), HTTP_X_TWILIO_SIGNATURE: signature};
  const call = execute(config.python,
    ["-I", "-B", config.ingress, "--host-dir", config.serviceDir, "twilio-webhook", config.route],
    {cwd: config.serviceDir, env, shell: false, encoding: "buffer", maxBuffer: 2048, timeout: 20000, killSignal: "SIGKILL"});
  call.child.stdin.on("error", () => {});
  call.child.stdin.end(body);
  const {stdout, stderr} = await call;
  return stderr.length ? 503 : cgi.get(stdout.toString("latin1")) ?? 503;
}

function smsHandler(config) {
  let active = 0;
  // This registration owns all counters. At most 30 short entries, including requests still reading.
  let starts = [];
  return async (req, res) => {
    if (req.method !== "POST") return reply(res, 405);
    if (req.url !== config.path) return reply(res, 404);
    if (req.socket?.encrypted !== true) return reply(res, 403);
    const length = single(req, "content-length"), type = single(req, "content-type");
    const signature = single(req, "x-twilio-signature");
    if (single(req, "transfer-encoding") !== undefined || single(req, "content-encoding") !== undefined ||
        typeof length !== "string" || !/^[1-9][0-9]{0,4}$/.test(length) || Number(length) > maxBody ||
        typeof type !== "string" || !form.test(type)) return reply(res, 400);
    if (typeof signature !== "string" || !/^[A-Za-z0-9+/]{1,254}={0,2}$/.test(signature)) return reply(res, 403);

    const now = performance.now();
    const address = req.socket.remoteAddress;
    starts = starts.filter(r => now - r.time < 60000);
    if (active >= 2 || starts.length >= 30 ||
        starts.filter(r => r.address === address && now - r.time < 10000).length >= 6) return reply(res, 429);
    const entry = {time: now, address};
    starts.push(entry);
    active++;
    try {
      let body;
      try {
        body = await readForm(req, Number(length));
      } catch {
        return reply(res, 400);
      }
      const fingerprint = createHash("sha256").update(signature).update("\0").update(body).digest("hex");
      if (starts.some(r => r.fingerprint === fingerprint && performance.now() - r.time < 10000)) return reply(res, 429);
      entry.fingerprint = fingerprint;
      return reply(res, await dispatch(config, type, signature, body));
    } catch {
      return reply(res, 503);
    } finally {
      active--;
    }
  };
}

export function registerSms(api, config) {
  if (config?.smsWebhook === undefined) return;
  const sms = config.smsWebhook;
  if (!sms || typeof sms.path !== "string" || sms.path.length > 256 ||
      !/^\/(?:[A-Za-z0-9_-]+\/)*[A-Za-z0-9_-]+$/.test(sms.path) ||
      typeof sms.route !== "string" || !/^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/.test(sms.route) ||
      ![config.python, config.runtime, config.serviceDir].every(v => typeof v === "string" && path.isAbsolute(v) &&
        path.normalize(v) === v && !v.includes("\0"))) {
    throw Error("Invalid Axel SMS registration");
  }
  const fixed = {path: sms.path, route: sms.route, python: config.python, serviceDir: config.serviceDir,
    ingress: path.join(config.runtime, "..", "Plugins", "axis-sms", "axel-sms-ingress.py")};
  api.registerHttpRoute({path: fixed.path, auth: "plugin", match: "exact", handler: smsHandler(fixed)});
}
