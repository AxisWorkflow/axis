// axis-whatsapp: takes every one-to-one WhatsApp message of the enrolled account through OpenClaw's
// before_dispatch hook, before any agent or model sees it, and hands it to Axis. Group messages pass on.
import { spawn } from "node:child_process";
import { isAbsolute } from "node:path";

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
  if (event.channel !== "whatsapp" || !is(sender, E164) || event.senderId !== sender || event.isGroup !== false)
    return {held: "sender-unresolved"};
  // With dmScope per-account-channel-peer the session belongs to the chat's peer: the sender counts only in its own
  // one-to-one session, and the event and context name the same session (CHKWA FX2a).
  if (typeof event.sessionKey !== "string" || !event.sessionKey.endsWith(":direct:" + sender) ||
      ctx.sessionKey !== event.sessionKey) return {held: "sender-unresolved"};
  if (ownNumber(ctx) === sender) return {held: "own-message"};
  if (!is(event.messageId, MESSAGE_ID) || ctx.messageId !== event.messageId) return {held: "message-id-missing"};
  if ((ctx.replyToId ?? null) !== quote || (quote !== null && !is(quote, MESSAGE_ID))) return {held: "quote-unclear"};
  const when = observed(event.timestamp);
  // OpenClaw falls back to its own envelope ("[WhatsApp +number ...] ") when the words are blank: never the words sent
  // (CHKWA FX2b).
  if (!when || !text(event.content) || /^\[WhatsApp\b/u.test(event.content)) return {held: "message-unreadable"};
  const media = MEDIA.exec(event.content);
  return {facts: {account: config.account, sender, conversation: sender, id: event.messageId, body: event.content,
    observed: when, quote, attachment_count: media ? Number(media[1] ?? 1) : 0}};
}

const WARNINGS = {
  "waiting-for-project": "Axis WhatsApp: message kept until the project is open",
  "kept-while-held": "Axis WhatsApp: route held, message kept privately until the route is usable",
  "intake-unavailable": "Axis WhatsApp: message not taken in; check the route with axel-host.py status"
};

// Registers the hook. The handler answers at once and never awaits the bridge, so a slow or failing intake can
// never let the message fall through to an agent. Messages go to the bridge one at a time, in arrival order.
export function registerRoute(api, config, forward) {
  const enrollment = Object.freeze({...config});
  let queue = Promise.resolve();
  const warn = message => { try { api.logger.warn(message); } catch { /* logging never releases a claim */ } };
  api.on("before_dispatch", (event, ctx) => {
    let decision;
    try {
      decision = decide(enrollment, event, ctx);
    } catch {
      decision = {held: "message-unreadable"};
    }
    if (decision === undefined) return undefined;
    if (decision.facts && forward) {
      const facts = decision.facts;
      queue = queue.then(async () => {
        let status = "intake-unavailable";
        try { status = await forward(facts); } catch { /* reported below */ }
        if (status !== "ingested") warn(WARNINGS[status] ?? WARNINGS["intake-unavailable"]);
      });
    } else {
      warn("Axis WhatsApp: message held (" + (decision.held ?? "enrollment-invalid") + "); it stays only on the phone");
    }
    return {handled: true};
  });
  return {idle: () => queue};
}

export function fixedBridge(config) {
  const {python, intake, hostDir, route, pin} = config;
  if (![python, intake, hostDir].every(p => typeof p === "string" && isAbsolute(p)) || !is(pin, PIN) ||
      typeof route !== "string" || !/^[A-Za-z0-9._-]{1,64}$/u.test(route) || !is(config.account, ACCOUNT) ||
      !is(config.peer, E164)) throw Error("invalid WhatsApp enrollment");
  const args = ["-I", "-B", intake, "--host-dir", hostDir, "--route=" + route, "--pin", pin, "--attested"];
  return facts => new Promise(resolve => {
    const data = JSON.stringify(facts);
    if (typeof data !== "string" || Buffer.byteLength(data) > 262144) {
      resolve("intake-unavailable");
      return;
    }
    const child = spawn(python, args, {shell: false, env: {}, stdio: ["pipe", "ignore", "ignore"]});
    const timer = setTimeout(() => child.kill("SIGKILL"), 60000);
    child.on("error", () => { clearTimeout(timer); resolve("intake-unavailable"); });
    child.once("close", code => {
      clearTimeout(timer);
      resolve(code === 0 ? "ingested" : code === 3 ? "waiting-for-project" : code === 4 ? "kept-while-held" : "intake-unavailable");
    });
    child.stdin.on("error", () => {});
    child.stdin.end(data, "utf8");
  });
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
