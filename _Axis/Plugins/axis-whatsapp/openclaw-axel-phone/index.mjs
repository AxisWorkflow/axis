import { spawn } from "node:child_process";
import { isAbsolute } from "node:path";

const id = /^[A-Za-z0-9_-]{1,180}$/u;
const matches = (value, re) => typeof value === "string" && value.trim() === value && re.test(value);
const bounded = value => typeof value === "string" && value.length > 0 && value.length <= 256 &&
  !/[\u0000-\u001f\u007f]/u.test(value);

function locator(config, event, ctx) {
  const update = event.providerUpdate;
  if (!ctx.pluginBinding || typeof ctx.pluginBinding !== "object" || Array.isArray(ctx.pluginBinding) ||
      ctx.channelId !== "whatsapp" || event.channel !== "whatsapp" ||
      ctx.accountId !== config.account || event.accountId !== config.account ||
      // Any one-to-one sender is read; only the Project Owner's number carries instructions.
      !matches(ctx.senderId, /^\+[1-9][0-9]{6,14}$/u) || event.senderId !== ctx.senderId ||
      ctx.conversationId !== ctx.senderId || event.conversationId !== ctx.senderId || event.isGroup !== false ||
      [ctx.parentConversationId, event.parentConversationId, event.threadId, event.location,
        event.transcript].some(v => v != null) ||
      [event.media, event.originalMedia].some(v => v != null && !(Array.isArray(v) && v.length === 0)) ||
      (event.mediaStagingPending != null && event.mediaStagingPending !== false) ||
      !matches(ctx.messageId, id) || event.messageId !== ctx.messageId ||
      !update || update.messageId !== ctx.messageId || !bounded(update.id) || !bounded(update.kind) ||
      update.editedTimestamp != null) return null;

  const quote = event.replyToId ?? null;
  if ((ctx.replyToId ?? null) !== quote || (quote !== null && !matches(quote, id))) return null;
  for (const facts of [ctx, event]) {
    if (facts.replyToIdFull != null && facts.replyToIdFull !== quote) return null;
    if (quote === null && (facts.replyToBody != null || facts.replyToSender != null || facts.replyToIsQuote === true))
      return null;
  }
  return {account: config.account, peer: config.peer, sender: ctx.senderId, id: ctx.messageId,
    update_id: update.id, update_kind: update.kind, quote};
}

// Called exclusively through core's plugin-owned inbound_claim dispatch.
export function registerClaim(api, config, accept) {
  const enrollment = Object.freeze({...config});
  api.on("inbound_claim", async (event, ctx) => {
    let status = "claim-proof-missing";
    try {
      const request = locator(enrollment, event, ctx);
      if (request) status = await accept(request);
    } catch {
      status = "intake-unavailable";
    }
    if (status !== "ingested") {
      try {
        api.logger.warn(status === "waiting-for-project" ? "Axel phone intake waiting for project" :
          status === "kept-while-held" ? "Axel phone route held: message kept privately until the route is usable" :
          status === "claim-proof-missing" ? "Axel phone claim held: incomplete binding or update" :
          "Axel phone intake held: check native record and host qualification");
      } catch { /* A diagnostic failure must not release this owned claim. */ }
    }
    return {handled: true};
  });
}

function fixedBridge(config, modeArgs) {
  const {python, intake, hostDir, route, pin} = config;
  if (![python, intake, hostDir].every(p => typeof p === "string" && isAbsolute(p)) ||
      !matches(pin, /^[0-9a-f]{64}$/u) || !bounded(route) ||
      !matches(config.account, /^[a-z0-9][a-z0-9_-]{0,63}$/u) ||
      !matches(config.peer, /^\+[1-9][0-9]{6,14}$/u)) throw Error("invalid phone enrollment");
  const args = ["-I", "-B", intake, "--host-dir", hostDir, "--route=" + route, "--pin", pin, ...modeArgs];
  const maxBytes = modeArgs.length ? 900000 : 8192;
  return request => new Promise((resolve) => {
    const data = JSON.stringify(request);
    if (typeof data !== "string" || Buffer.byteLength(data) > maxBytes) {
      resolve("intake-unavailable");
      return;
    }
    const child = spawn(python, args, {shell: false, env: {}, stdio: ["pipe", "ignore", "ignore"]});
    const timer = setTimeout(() => child.kill("SIGKILL"), 30000);
    child.on("error", () => { clearTimeout(timer); resolve("intake-unavailable"); });
    child.once("close", code => {
      clearTimeout(timer);
      resolve(code === 0 ? "ingested" : code === 3 ? "waiting-for-project" : code === 4 ? "kept-while-held" : "intake-unavailable");
    });
    child.stdin.on("error", () => {}); // close/exit reports whether the reader accepted it
    child.stdin.end(data, "utf8");
  });
}

export function fixedIntake(config) {
  return fixedBridge(config, []);
}

// Trusted channel adapter only. Keep this closure out of model tools, RPC and webhook input.
export function fixedNativePublisher(config) {
  const publish = fixedBridge(config, ["--publish-native"]);
  return async native => (await publish(native)) === "ingested";
}

export default {
  id: "axel-phone",
  name: "Axel private phone intake",
  register(api) {
    registerClaim(api, api.pluginConfig, fixedIntake(api.pluginConfig));
  }
};
