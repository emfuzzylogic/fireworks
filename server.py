"""MCP Torchwood API server.

Serves the replay UI and SSE streaming endpoints. The Fireworks API key is
loaded server-side only and never exposed to clients.
"""

import json
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

from corpus import TRACES, get_trace
from engine import TorchwoodEngine

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
INDEX_FILE = STATIC_DIR / "index.html"

_PLACEHOLDER_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>MCP Torchwood</title>
<style>
body{font-family:system-ui,sans-serif;max-width:880px;margin:2rem auto;padding:0 1rem;background:#0f1115;color:#e6e6e6}
h1{font-size:1.4rem} .muted{color:#8a8f98} pre{background:#161a22;padding:1rem;border-radius:8px;overflow:auto;max-height:60vh;font-size:.8rem}
button{padding:.5rem 1rem;border-radius:6px;border:0;background:#4f8cff;color:#fff;cursor:pointer;margin-right:.5rem}
</style>
</head>
<body>
<h1>MCP Torchwood</h1>
<p class="muted">MCP JSON-RPC trace replay, policy triage &amp; evaluation instrument (not live kernel interception).</p>
<div id="controls">
<button onclick="runReplay('default',false)">Replay default trace</button>
<button onclick="runReplay('degraded',false)">Replay degraded trace</button>
<button onclick="runReplay('default',true)">Replay + simulated upstream fault</button>
</div>
<pre id="out">Loading health...</pre>
<script>
fetch('/api/health').then(r=>r.json()).then(h=>{
  document.getElementById('out').textContent = 'Health: '+JSON.stringify(h,null,2);
});
async function runReplay(mode,fault){
  const out=document.getElementById('out');
  out.textContent='';
  const resp=await fetch('/api/replay/stream',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({trace_mode:mode,simulate_upstream_fault:fault})});
  const reader=resp.body.getReader();
  const dec=new TextDecoder(); let buf='';
  while(true){
    const {done,value}=await reader.read(); if(done)break;
    buf+=dec.decode(value,{stream:true});
    let idx;
    while((idx=buf.indexOf('\\n\\n'))>=0){
      const frame=buf.slice(0,idx); buf=buf.slice(idx+2);
      const dataLine=frame.split('\\n').find(l=>l.startsWith('data: '));
      if(!dataLine)continue;
      const ev=JSON.parse(dataLine.slice(6));
      out.textContent+=`[${ev.event}] `+JSON.stringify(ev.event==='request_done'?ev.result:ev)+'\\n';
      if(ev.event==='replay_complete')out.textContent+='\\nEVAL: '+JSON.stringify(ev.eval_summary)+'\\nMETRICS: '+JSON.stringify(ev.metrics)+'\\n';
      out.scrollTop=out.scrollHeight;
    }
  }
}
</script>
</body>
</html>
"""

if not INDEX_FILE.exists():
    STATIC_DIR.mkdir(parents=True, exist_ok=True)
    INDEX_FILE.write_text(_PLACEHOLDER_HTML, encoding="utf-8")

app = FastAPI(title="MCP Torchwood")
engine = TorchwoodEngine()


class ReplayRequest(BaseModel):
    trace_mode: str = "default"
    simulate_upstream_fault: bool = False


@app.get("/")
async def index():
    return FileResponse(INDEX_FILE)


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "nexus_configured": bool(os.getenv("FIREWORKS_API_KEY")),
        "account_id": os.getenv("FIREWORKS_ACCOUNT_ID", ""),
    }


@app.get("/api/corpus")
async def corpus(trace_mode: str = "default"):
    if trace_mode not in TRACES:
        raise HTTPException(status_code=400, detail=f"unknown trace_mode: {trace_mode}")
    trace = get_trace(trace_mode)
    return {
        "trace_mode": trace_mode,
        "trace_name": trace["name"],
        "total": len(trace["items"]),
        "items": trace["items"],
    }


@app.post("/api/replay/stream")
async def replay_stream(request: ReplayRequest):
    if request.trace_mode not in TRACES:
        raise HTTPException(status_code=400, detail=f"unknown trace_mode: {request.trace_mode}")

    async def event_stream():
        async for event in engine.stream_replay(
            trace_mode=request.trace_mode,
            simulate_upstream_fault=request.simulate_upstream_fault,
        ):
            name = event.get("event", "message")
            payload = json.dumps(event, default=str)
            yield f"event: {name}\ndata: {payload}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
