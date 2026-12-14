/* Experimental read-only WebMCP, off by default at the server. No private tools. */
(async () => {
  const context = document.modelContext;
  if (!window.isSecureContext || !context?.registerTool) return;
  const lifecycle = new AbortController();
  window.addEventListener("pagehide", () => lifecycle.abort(), {once:true});
  const string = {type:"string", maxLength:150};
  const request = async (path, args, signal) => {
    const params = new URLSearchParams();
    for (const [k,v] of Object.entries(args || {})) {
      if (typeof v !== "string" || v.length > 150) return {error:"Invalid input"};
      if (v) params.set(k,v);
    }
    try {
      const r = await fetch(path+"?"+params, {signal,credentials:"omit"});
      return r.ok ? await r.json() : {error:"Public API returned "+r.status};
    } catch (_) { return {error:"Public API unavailable"}; }
  };
  for (const tool of [
    {name:"search_fragrance_records",description:"Search published fragrance encyclopedia and directory records.",inputSchema:{type:"object",properties:{q:string,kind:string,country:string},additionalProperties:false},execute:(a,{signal}={})=>request("/api/v1/records",a,signal)},
    {name:"find_fragrance_suppliers",description:"Find published supplier profiles by application and destination market.",inputSchema:{type:"object",properties:{application:string,country:string},additionalProperties:false},execute:(a,{signal}={})=>request("/api/v1/match",a,signal)},
    {name:"search_reference_guides",description:"Read source-linked educational sourcing guides and practical checklists.",inputSchema:{type:"object",properties:{q:string},additionalProperties:false},execute:(a,{signal}={})=>request("/api/v1/guides",a,signal)}
  ]) {
    try { await context.registerTool({...tool,annotations:{readOnlyHint:true}},{signal:lifecycle.signal}); } catch (_) { /* Browser API is optional. */ }
  }
})();
