// axis-whatsapp: takes every one-to-one WhatsApp message of the enrolled account through OpenClaw's
// before_dispatch hook, before any agent or model sees it, and hands it to Axis. Group messages pass on.
import { spawn } from "node:child_process";
import { dirname, isAbsolute, join } from "node:path";
import { createHash } from "node:crypto";
import * as fs from "node:fs";

const E164 = /^\+[1-9][0-9]{6,14}$/u;
const MESSAGE_ID = /^[A-Za-z0-9_-]{1,180}$/u;
const ACCOUNT = /^[a-z0-9][a-z0-9_-]{0,63}$/u;
const PIN = /^[0-9a-f]{64}$/u;
const MEDIA = /<media:[a-z]+>(?: \((\d+) [a-z ]+\))?/u;
const is = (value, re) => typeof value === "string" && re.test(value);
const text = value => typeof value === "string" && value.trim().length > 0 && !value.includes("\u0000");

// OpenClaw 2026.10.2 marks a WhatsApp group with isGroup and a group session key. In before_dispatch the context's
// conversationId is the account's own WhatsApp ID (the message's recipient), not the sender's.
function group(event, ctx) {
  return event.isGroup === true || [ctx.conversationId, event.conversationId].some(v => typeof v === "string" && v.endsWith("@g.us")) ||
    [event.sessionKey, ctx.sessionKey].some(v => typeof v === "string" && /:group:/u.test(v));
}

function ownNumber(ctx) {
  const match = typeof ctx.conversationId === "string" && /^([1-9][0-9]{6,14})(?::[0-9]+)?@s\.whatsapp\.net$/u.exec(ctx.conversationId);
  return match ? "+" + match[1] : null;
}

function observed(stamp) {
  if (typeof stamp !== "number" || !Number.isFinite(stamp) || stamp <= 0) return null;
  const when = new Date(stamp < 1e11 ? stamp * 1000 : stamp);
  return Number.isNaN(when.getTime()) ? null : when.toISOString();
}

// What happens to one message: undefined passes it on (not ours, or a group); otherwise it is claimed and
// either carries `facts` for Axis or a `held` reason. OpenClaw's account of the message is the proof.
export function decide(config, event, ctx) {
  if (!event || !ctx || (ctx.channelId ?? event.channel) !== "whatsapp") return undefined;
  if (group(event, ctx)) return undefined;
  if (config.account === null) return {held: "enrollment-invalid"};
  if (ctx.accountId !== config.account) return undefined;
  const sender = ctx.senderId, quote = event.replyToId ?? null;
  if (event.channel !== "whatsapp" || (event.accountId != null && event.accountId !== config.account) ||
      !is(sender, E164) || event.senderId !== sender || event.isGroup !== false)
    return {held: "sender-unresolved"};
  // With dmScope per-account-channel-peer the session belongs to the chat's peer: the sender counts only in its own
  // one-to-one session, and the event and context name the same session (CHKWA FX2a).
  if (typeof event.sessionKey !== "string" || !event.sessionKey.endsWith(":direct:" + sender) ||
      ctx.sessionKey !== event.sessionKey) return {held: "sender-unresolved"};
  if (ownNumber(ctx) === sender) return {held: "own-message"};
  if (!is(event.messageId, MESSAGE_ID) || ctx.messageId !== event.messageId) return {held: "message-id-missing"};
  if ((ctx.replyToId ?? null) !== quote || (quote !== null && !is(quote, MESSAGE_ID)) ||
      [ctx.replyToIdFull, event.replyToIdFull].some(v => v != null && v !== quote))
    return {held: "quote-unclear"};
  const when = observed(event.timestamp);
  // OpenClaw falls back to its own envelope ("[WhatsApp +number ...] ") when the words are blank: never the words sent
  // (CHKWA FX2b).
  if (!when || !text(event.content) || /^\[WhatsApp\b/u.test(event.content)) return {held: "message-unreadable"};
  const media = MEDIA.exec(event.content);
  return {facts: {account: config.account, sender, conversation: sender, id: event.messageId, body: event.content,
    observed: when, quote, attachment_count: media ? Math.max(1, Number(media[1] ?? 1)) : 0}};
}

const WARNINGS = {
  "waiting-for-project": "Axis WhatsApp: message kept until the project is open",
  "kept-while-held": "Axis WhatsApp: route held, message kept privately until the route is usable",
  "intake-unavailable": "Axis WhatsApp: message not taken in; check the route with axel-host.py status"
};

// The gateway is the sole writer for this route. Save before acknowledging. Keep only two cursors and
// two active calls in memory, even during a burst. Priority is transport scheduling, never authorization.
const MAX_WIRE = 262144;
const MAX_BODY = 131072; // axel-connectors.words
const RESERVE = 16 * 1024 * 1024;
const laneOf = (config, facts) => facts.sender === config.peer ? "peer" : "outside";
const OUTSIDE_MS = 1000;

function privateFolder(path) {
  if (!isAbsolute(path) || fs.realpathSync(path) !== path) throw Error("unsafe service path");
  const own = process.getuid();
  for (let current = path; ; current = dirname(current)) {
    const info = fs.lstatSync(current);
    if (!info.isDirectory() || (current === path ? info.uid !== own || (info.mode & 0o077) :
        (info.uid !== own && info.uid !== 0) || ((info.mode & 0o022) && !(info.uid === 0 && (info.mode & 0o1000)))))
      throw Error("unsafe service directory");
    if (dirname(current) === current) break;
  }
}

function syncFolder(path) {
  const fd = fs.openSync(path, fs.constants.O_DIRECTORY | fs.constants.O_NOFOLLOW);
  try { fs.fsyncSync(fd); } finally { fs.closeSync(fd); }
}

function openInbox(config) {
  const {hostDir, route, pin, account, peer} = config;
  privateFolder(hostDir);
  if (!is(route, /^[A-Za-z0-9._-]{1,64}$/u) || !is(pin, PIN) || !is(account, ACCOUNT) || !is(peer, E164))
    throw Error("invalid enrollment");
  const folder = join(hostDir, "queued-phone-" + route);
  if (!fs.existsSync(folder)) {
    fs.mkdirSync(folder, {mode: 0o700});
    syncFolder(hostDir);
  }
  privateFolder(folder);
  const lanes = {peer: {head: Infinity, tail: 0}, outside: {head: Infinity, tail: 0}};
  function scan(only, after = 0) {
    const entries = fs.opendirSync(folder);
    try {
      for (let entry; (entry = entries.readSync());) {
        const match = /^(peer|outside)-([1-9][0-9]{0,14})\.json$/u.exec(entry.name);
        if (!match) throw Error("unexpected inbox entry");
        const lane = lanes[match[1]], seq = Number(match[2]);
        if ((only && match[1] !== only) || seq <= after) continue;
        lane.head = Math.min(lane.head, seq);
        lane.tail = Math.max(lane.tail, seq);
      }
    } finally { entries.closeSync(); }
  }
  scan();

  const file = (name, seq) => join(folder, name + "-" + seq + ".json");
  // Detect damage or a changed enrollment. Trust comes from the operator-only directory and checked hook.
  const seal = (name, seq, facts) => createHash("sha256")
    .update(JSON.stringify([account, peer, route, pin, name, seq, facts])).digest("hex");
  function save(name, facts) {
    privateFolder(hostDir);
    privateFolder(folder);
    const lane = lanes[name], seq = lane.tail + 1;
    if (seq >= 1e15 || Buffer.byteLength(JSON.stringify(facts)) > MAX_WIRE) throw Error("message too large");
    const data = JSON.stringify({facts, seal: seal(name, seq, facts)});
    const space = fs.statfsSync(folder);
    if (space.bavail * space.bsize < Buffer.byteLength(data) + (name === "outside" ? RESERVE : 0))
      throw Error("no private space");
    const fd = fs.openSync(file(name, seq), "wx", 0o600);
    lane.tail = seq;
    try {
      fs.writeFileSync(fd, data);
      fs.fsyncSync(fd);
    } finally { fs.closeSync(fd); }
    syncFolder(folder);
    lane.head = Math.min(lane.head, seq);
  }
  function read(name, seq) {
    privateFolder(folder);
    let fd;
    try {
      fd = fs.openSync(file(name, seq), fs.constants.O_RDONLY | fs.constants.O_NOFOLLOW | fs.constants.O_NONBLOCK);
    } catch (error) {
      if (error.code !== "ENOENT") throw error;
      // A failed transfer may be followed by many successful ones. Jump over those gaps on restart.
      lanes[name].head = Infinity;
      scan(name, seq);
      return null;
    }
    try {
      const info = fs.fstatSync(fd);
      if (!info.isFile() || info.uid !== process.getuid() || (info.mode & 0o077) ||
          info.nlink !== 1 || info.size > MAX_WIRE + 128) throw Error("unsafe entry");
      const value = JSON.parse(fs.readFileSync(fd, "utf8"));
      if (value.seal !== seal(name, seq, value.facts) || laneOf(config, value.facts) !== name)
        throw Error("changed entry");
      return value.facts;
    } finally { fs.closeSync(fd); }
  }
  function settle(name, seq, facts) {
    if (JSON.stringify(read(name, seq)) !== JSON.stringify(facts)) throw Error("entry changed while in flight");
    fs.unlinkSync(file(name, seq));
    syncFolder(folder);
  }
  const held = join(hostDir, "held-phone-" + route);
  return {lanes, save, read, settle, held: fs.existsSync(held)};
}

export function registerRoute(api, config, forward, wait = ms => new Promise(resolve => setTimeout(resolve, ms))) {
  const enrollment = Object.freeze({...config});
  const warn = message => { try { api.logger.warn(message); } catch { /* logging never releases a claim */ } };
  const pending = () => warn("Axis WhatsApp: private intake pending, check --list-held before restarting the gateway");
  let inbox, stopped = false;

  // One worker per stream. The bridge rechecks the pin, sender and Project Owner for every message.
  // A failed or uncertain transfer remains on disk for the next start. Later messages still get a turn.
  async function work(name) {
    const lane = inbox.lanes[name];
    while (!stopped && (lane.drain || lane.head <= lane.tail)) {
      if (lane.drain) {
        lane.drain = false;
        if (name === "outside") await wait(OUTSIDE_MS);
        if (stopped) break;
        const status = await forward.drain(name);
        if (status === "more-held") lane.drain = true;
        else if (status !== "ingested") {
          lane.held = true;
          pending();
        }
        continue;
      }
      const seq = lane.head++;
      let facts;
      try { facts = inbox.read(name, seq); } catch { pending(); }
      if (!facts) {
        await new Promise(resolve => setImmediate(resolve));
        continue;
      }
      if (name === "outside") await wait(OUTSIDE_MS);
      if (stopped) break;
      let status;
      try { status = await forward(facts); } catch { /* no durable acknowledgement */ }
      if (["ingested", "waiting-for-project", "kept-while-held", "more-held"].includes(status)) {
        inbox.settle(name, seq, facts);
        if (status === "more-held") lane.drain = true;
        if (status === "kept-while-held") lane.held = true;
        else for (const [other, state] of Object.entries(inbox.lanes)) {
          if (state.held && forward.drain) {
            state.held = false;
            state.drain = true;
            schedule(other);
          }
        }
      }
      if (status !== "ingested" && status !== "more-held") warn(WARNINGS[status] ?? WARNINGS["intake-unavailable"]);
    }
  }
  function schedule(name) {
    const lane = inbox.lanes[name];
    if (!lane.running && !stopped && (lane.drain || lane.head <= lane.tail)) {
      lane.running = Promise.resolve().then(() => work(name)).catch(pending).finally(() => {
        lane.running = null;
        schedule(name);
      });
    }
  }
  function resume() {
    if (!inbox) {
      inbox = openInbox(enrollment);
      for (const [name, lane] of Object.entries(inbox.lanes)) {
        lane.drain = inbox.held && Boolean(forward.drain);
        schedule(name);
      }
    }
  }
  async function idle() {
    while (inbox && Object.values(inbox.lanes).some(lane => lane.running))
      await Promise.all(Object.values(inbox.lanes).map(lane => lane.running));
  }
  // Loading the plugin for a CLI command must never start another receiver.
  if (forward && api.registerService) api.registerService({
    id: "axis-whatsapp-intake", apiVersion: 2,
    async start({scheduler} = {}) {
      stopped = Boolean(scheduler?.signal?.aborted);
      if (stopped) return;
      scheduler?.signal?.addEventListener?.("abort", () => { stopped = true; }, {once: true});
      try {
        if (["queued-phone-", "held-phone-"].some(prefix =>
          fs.existsSync(join(enrollment.hostDir, prefix + enrollment.route)))) resume();
      } catch { pending(); }
    },
    async stop() {
      stopped = true;
      await idle();
      inbox = undefined;
    }
  });
  api.on("before_dispatch", (event, ctx) => {
    let decision;
    try { decision = decide(enrollment, event, ctx); } catch { decision = {held: "message-unreadable"}; }
    if (decision === undefined) return undefined;
    if (decision.facts && (decision.facts.attachment_count || Buffer.byteLength(decision.facts.body) > MAX_BODY))
      decision = {held: "unsupported-content"};
    if (decision.facts && forward) {
      try {
        resume();
        const name = laneOf(enrollment, decision.facts);
        inbox.save(name, decision.facts);
        schedule(name);
      } catch {
        warn("Axis WhatsApp: private queue unavailable or message too large, check the linked phone and --list-held");
      }
    } else {
      warn("Axis WhatsApp: message held (" + (decision.held ?? "enrollment-invalid") + "); it stays only on the phone");
    }
    return {handled: true};
  });
  return {idle};
}

export function fixedBridge(config) {
  const {python, intake, hostDir, route, pin} = config;
  if (![python, intake, hostDir].every(p => typeof p === "string" && isAbsolute(p)) || !is(pin, PIN) ||
      typeof route !== "string" || !/^[A-Za-z0-9._-]{1,64}$/u.test(route) || !is(config.account, ACCOUNT) ||
      !is(config.peer, E164)) throw Error("invalid WhatsApp enrollment");
  const args = ["-I", "-B", intake, "--host-dir", hostDir, "--route=" + route, "--pin", pin];
  const run = (mode, data) => new Promise(resolve => {
    if (typeof data !== "string" || Buffer.byteLength(data) > MAX_WIRE) {
      resolve("intake-unavailable");
      return;
    }
    const child = spawn(python, [...args, ...mode], {shell: false, env: {}, stdio: ["pipe", "ignore", "ignore"]});
    const timer = setTimeout(() => child.kill("SIGKILL"), 60000);
    child.on("error", () => { clearTimeout(timer); resolve("intake-unavailable"); });
    child.once("close", code => {
      clearTimeout(timer);
      resolve(code === 0 ? "ingested" : code === 3 ? "waiting-for-project" : code === 4 ? "kept-while-held" :
        code === 5 ? "more-held" : "intake-unavailable");
    });
    child.stdin.on("error", () => {});
    child.stdin.end(data, "utf8");
  });
  const forward = facts => run(["--attested"], JSON.stringify(facts));
  forward.drain = lane => run(["--take-held", "--lane", lane], "");
  return forward;
}

export default {
  id: "axis-whatsapp",
  name: "Axis WhatsApp route",
  register(api) {
    let forward;
    try {
      forward = fixedBridge(api.pluginConfig);
    } catch {
      // A broken enrollment still claims every one-to-one message, so none reaches an agent.
      forward = null;
    }
    registerRoute(api, forward ? api.pluginConfig : {account: null}, forward);
  }
};
