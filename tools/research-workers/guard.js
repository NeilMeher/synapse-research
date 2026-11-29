import { Plugin } from "@opencode/plugin";
import { appendFileSync, readFileSync } from "node:fs";

const model = process.env.SYNAPSE_WORKER_MODEL;
const prompt = process.env.SYNAPSE_WORKER_PROMPT;
const audit = process.env.SYNAPSE_WORKER_AUDIT;
const outputLimit = Number(process.env.SYNAPSE_WORKER_MAX_TOKENS);
const route = "https://opencode.ai/inference/openai/v1/chat/completions";
const record = event => appendFileSync(audit, JSON.stringify(event) + "\n");

export default Plugin.define({
  id:"synapse-worker-guard",
  async setup(ctx) {
    let sent = false;
    await ctx.session.hook("retry", event => {
      event.decision = {retry:false};
    });
    await ctx.session.hook("http.request", async event => {
      if (sent || event.kind !== "primary" || event.model.providerID !== "opencode" ||
          event.model.id !== model || event.request.url !== route || event.request.method !== "POST") {
        record({event:"blocked-request"});
        throw new Error("SYNAPSE refused non-allowlisted, auxiliary or repeated inference.");
      }
      const original = await event.request.clone().json();
      if (original.model !== model || original.stream !== true || ![1024, 2048].includes(outputLimit)) {
        throw new Error("Unexpected OpenCode request protocol.");
      }
      // Remove default agent context and tool definitions. The only prompt is the
      // public text staged by the trusted runner.
      const messages = [{role:"user",content:readFileSync(prompt,"utf8")}];
      const body = JSON.stringify({
        model, messages, stream:true, max_tokens:outputLimit,
        stream_options:{include_usage:true},
      });
      const headers = new Headers(event.request.headers);
      headers.delete("content-length");
      event.request = new Request(route, {method:"POST",headers,body,redirect:"error"});
      sent = true;
      record({event:"request",model});
    });
    await ctx.session.hook("http.response", event => {
      record({event:"response",status:event.response.status,retryAfter:event.response.headers.get("retry-after")});
    });
    record({event:"armed"});
  },
});
