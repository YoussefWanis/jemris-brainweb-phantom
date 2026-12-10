#!/usr/bin/env python3
"""engine_ui.py - local web UI for real_phantom.py (standard library only).
Run:  python engine_ui.py   then open http://localhost:8000"""
import json, os, pathlib, re, signal, socket, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
SCRIPT = HERE / "real_phantom.py"
BASE = pathlib.Path.home() / "study_work" / "study_real"
LOGS = HERE / "logs"
LABELS = "data/phantom_1.0mm_normal_crisp.mnc.gz"
JOBS, LOCK, CMP = {}, threading.Lock(), [""]


def build_cmd(p):
    name = str(p.get("name", ""))
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", name):
        raise ValueError("Case name: letters, digits, _ and - only.")
    res, sl = int(p["res"]), int(p["slice"])
    b0, fat = float(p["b0"]), float(p["fat"])
    if res < 1 or 220 % res:
        raise ValueError("Resolution must divide 220 mm (1, 2, 4, 5, 10).")
    if not 0 <= sl <= 180:
        raise ValueError("Slice must be between 0 and 180.")
    if not (0.1 <= b0 <= 20 and 0 <= fat <= 10):
        raise ValueError("B0 or fat shift is out of range.")
    lab = pathlib.Path(p.get("labels") or LABELS)
    if not lab.is_absolute():
        lab = HERE / lab
    if not lab.is_file():
        raise ValueError(f"Label file not found: {lab}")
    act = p.get("action")
    if act not in ("build", "sim", "recon", "both"):
        raise ValueError("Unknown action.")
    cmd = [sys.executable, str(SCRIPT), "--labels", str(lab), "--name", name, "--res", str(res),
           "--slice", str(sl), "--b0", str(b0), "--fat-ppm", str(fat)]
    if p.get("chi"): cmd.append("--chi")
    if p.get("cavity"): cmd.append("--cavity")
    if act in ("sim", "both"): cmd.append("--run")
    if act in ("recon", "both"): cmd.append("--recon")
    return name, act, cmd


def start(p):
    name, act, cmd = build_cmd(p)
    LOGS.mkdir(exist_ok=True)
    with LOCK:
        jid = max(JOBS, default=0) + 1
        log = LOGS / f"{jid:03d}_{name}_{act}.log"
        with open(log, "wb") as f:
            proc = subprocess.Popen(cmd, cwd=HERE, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
        JOBS[jid] = dict(id=jid, name=name, action=act, cmd=" ".join(cmd[2:]), proc=proc,
                         log=log, t0=time.time(), t1=None, killed=False)
    return jid


def status(j):
    rc = j["proc"].poll()
    if rc is None:
        return "running"
    if j["t1"] is None:
        j["t1"] = time.time()
    if j["killed"]:
        return "stopped"
    return "done" if rc == 0 else f"failed ({rc})"


def tail(path, n=30):
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 6000))
            txt = f.read().decode("utf-8", "replace")
    except OSError:
        return ""
    return "\n".join([l for l in re.split(r"[\r\n]+", txt) if l.strip()][-n:])


def cases():
    out = []
    if BASE.is_dir():
        for d in sorted(BASE.iterdir()):
            if not (d / "sample.h5").exists():
                continue
            try:
                prm = json.loads((d / "params.json").read_text())
            except Exception:
                prm = {}
            pngs = [d / n for n in ("phantom.png", "recon.png") if (d / n).exists()]
            out.append(dict(name=d.name, prm=prm, sim=(d / "signals_ismrmrd.h5").exists(),
                            rec=(d / "img.npy").exists(), phantom=(d / "phantom.png").exists(),
                            recon=(d / "recon.png").exists(),
                            ts=int(max([q.stat().st_mtime for q in pngs], default=0))))
    return out


def compare():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    imgs = {d.name: np.load(d / "img.npy") for d in sorted(BASE.iterdir()) if (d / "img.npy").exists()}
    if "ref" not in imgs:
        raise ValueError("Reconstruct a case named ref first.")
    names = ["ref"] + [k for k in imgs if k != "ref"]
    ref = imgs["ref"]
    m = max(np.abs(imgs[k] - ref).max() for k in names) or 1.0
    fig, ax = plt.subplots(2, len(names), figsize=(3.6 * len(names), 7.2), squeeze=False)
    lines = []
    for i, k in enumerate(names):
        d = imgs[k] - ref
        e = np.linalg.norm(d) / np.linalg.norm(ref)
        ax[0, i].imshow(imgs[k].T, origin="lower", cmap="gray", vmin=0, vmax=ref.max())
        ax[0, i].set_title(k)
        ax[1, i].imshow(d.T, origin="lower", cmap="RdBu_r", vmin=-m, vmax=m)
        ax[1, i].set_title(f"{k} - ref ({e:.1%})")
        for a in ax[:, i]:
            a.axis("off")
        lines.append(f"{k}: {e:.2%} relative difference from ref")
    plt.tight_layout()
    fig.savefig(BASE / "compare.png", dpi=120)
    plt.close(fig)
    CMP[0] = "\n".join(lines)


def up():
    try:
        socket.create_connection(("localhost", 9002), 0.3).close()
        return True
    except OSError:
        return False


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body)
        if isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = self.path.split("?")[0]
        if u == "/":
            return self.reply(200, PAGE, "text/html; charset=utf-8")
        if u == "/api/state":
            with LOCK:
                jobs = [dict(id=j["id"], name=j["name"], action=j["action"], status=status(j),
                             secs=int((j["t1"] or time.time()) - j["t0"]), cmd=j["cmd"])
                        for j in sorted(JOBS.values(), key=lambda j: -j["id"])]
            return self.reply(200, dict(jobs=jobs, cases=cases(), server=up(), compare=CMP[0]))
        m = re.fullmatch(r"/api/log/(\d+)", u)
        if m and int(m[1]) in JOBS:
            return self.reply(200, tail(JOBS[int(m[1])]["log"]), "text/plain; charset=utf-8")
        m = re.fullmatch(r"/file/([A-Za-z0-9_-]+)/(phantom|recon|compare)\.png", u)
        if m:
            f = (BASE if m[1] == "_" else BASE / m[1]) / f"{m[2]}.png"
            if f.is_file():
                return self.reply(200, f.read_bytes(), "image/png")
        self.reply(404, {"error": "not found"})

    def do_POST(self):
        try:
            p = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if self.path == "/api/start":
                return self.reply(200, {"id": start(p)})
            if self.path == "/api/kill":
                j = JOBS[int(p["id"])]
                if j["proc"].poll() is None:
                    j["killed"] = True
                    os.killpg(j["proc"].pid, signal.SIGTERM)
                return self.reply(200, {"ok": True})
            if self.path == "/api/compare":
                compare()
                return self.reply(200, {"ok": True})
            self.reply(404, {"error": "not found"})
        except Exception as e:
            self.reply(400, {"error": str(e)})


PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Phantom engine</title>
<style>
:root{--bg:#f5f7fa;--card:#fff;--fg:#15212c;--mu:#566474;--ln:#d5dce4;--ac:#2563a8;--ok:#1f8a4c;--bad:#b83a2e;--code:#eef2f6}
@media(prefers-color-scheme:dark){:root{--bg:#11171e;--card:#1a232d;--fg:#e6ecf2;--mu:#9aa8b6;--ln:#2c3947;--ac:#6aa9ea;--ok:#5fd08a;--bad:#ee8a7e;--code:#0e141a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif}
main{max-width:1100px;margin:0 auto;padding:20px 16px 50px}h1{font-size:1.5rem;margin:0}h3{margin:0;font-size:1.05rem}
header{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:16px}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;background:var(--bad);margin-right:6px}.dot.on{background:var(--ok)}
.grid{display:grid;grid-template-columns:330px 1fr;gap:16px;align-items:start}
.card{background:var(--card);border:1px solid var(--ln);border-radius:10px;padding:14px}
label{display:block;font-size:.88rem;color:var(--mu);margin-top:9px}
input[type=text],input[type=number],select{width:100%;font:inherit;padding:6px 8px;border:1px solid var(--ln);border-radius:6px;background:var(--bg);color:var(--fg)}
.two{display:grid;grid-template-columns:1fr 1fr;gap:8px}.chk{display:flex;gap:14px;margin-top:10px;flex-wrap:wrap}.chk label{margin:0;color:var(--fg);display:flex;gap:6px;align-items:center}
button{font:inherit;border:1px solid var(--ln);background:var(--card);color:var(--fg);border-radius:6px;padding:6px 10px;cursor:pointer}
button.pri{background:var(--ac);border-color:var(--ac);color:#fff}button:focus-visible,input:focus-visible{outline:2px solid var(--ac)}
.btns{display:flex;gap:6px;flex-wrap:wrap;margin-top:10px}.mu{color:var(--mu);font-size:.86rem}
.job{display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:7px 8px;border-radius:6px;cursor:pointer;border:1px solid transparent}.job.on{border-color:var(--ac)}
.st.running{color:var(--ac)}.st.done{color:var(--ok)}.st.failed,.st.stopped{color:var(--bad)}
pre{background:var(--code);border:1px solid var(--ln);border-radius:8px;padding:10px;margin:10px 0 0;max-height:300px;overflow:auto;font-size:.8rem;white-space:pre-wrap}
.cases{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px;margin-top:10px}.row{display:flex;justify-content:space-between;align-items:center;gap:8px}
.chip{font-size:.78rem;border:1px solid var(--ln);border-radius:20px;padding:1px 8px;color:var(--mu)}.chip.ok{color:var(--ok);border-color:var(--ok)}
img{width:100%;border-radius:6px;margin-top:6px;border:1px solid var(--ln)}
@media(max-width:800px){.grid{grid-template-columns:1fr}}
</style></head><body><main>
<header><h1>Phantom engine</h1><span><span class="dot" id="srv"></span><span id="srvt" class="mu">checking recon server</span></span></header>
<div class="grid">
<div class="card">
<h3>Case</h3>
<div class="btns" style="margin-top:6px"><span class="mu">Presets:</span>
<button data-p="ref">ref</button><button data-p="cs">cs</button><button data-p="chi">chi</button><button data-p="cs_chi">cs_chi</button><button data-p="chi_cav">chi_cav</button></div>
<label>Case name<input type="text" id="name" value="cs"></label>
<label>Label file<input type="text" id="labels" value="data/phantom_1.0mm_normal_crisp.mnc.gz"></label>
<div class="two"><label>Resolution<select id="res"><option>1</option><option>2</option><option selected>4</option><option>5</option><option>10</option></select></label>
<label>Slice<input type="number" id="slice" value="90"></label>
<label>B0 (T)<input type="number" id="b0" value="7" step="0.1"></label>
<label>Fat shift (ppm)<input type="number" id="fat" value="3.4" step="0.1"></label></div>
<div class="chk"><label><input type="checkbox" id="chi"> Susceptibility field</label><label><input type="checkbox" id="cav"> Air cavity</label></div>
<p class="mu" id="hint"></p>
<div class="btns"><button onclick="go('build')">Build only</button><button onclick="go('sim')">Simulate</button><button onclick="go('recon')">Reconstruct</button><button class="pri" onclick="go('both')">Simulate and reconstruct</button></div>
<p id="msg" style="color:var(--bad)"></p>
</div>
<div class="card"><h3>Jobs</h3><div id="jobs"></div><pre id="log">Select a job to see its log.</pre></div>
</div>
<div class="row" style="margin-top:22px"><h3>Cases on disk</h3><button onclick="cmp()">Compare all against ref</button></div>
<pre id="cmp" style="display:none"></pre><img id="cmpimg" style="display:none" alt="">
<div class="cases" id="cases"></div>
</main>
<script>
const $=s=>document.querySelector(s);let sel=null,last="",CS={},lastCmp="";
const esc=s=>String(s).replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
const PRE={ref:[0,0,0],cs:[3.4,0,0],chi:[0,1,0],cs_chi:[3.4,1,0],chi_cav:[0,1,1]};
const F=()=>({name:$("#name").value.trim(),labels:$("#labels").value.trim(),res:+$("#res").value,slice:+$("#slice").value,b0:+$("#b0").value,fat:+$("#fat").value,chi:$("#chi").checked,cavity:$("#cav").checked});
document.querySelectorAll("[data-p]").forEach(b=>b.onclick=()=>{const k=b.dataset.p,p=PRE[k];$("#name").value=k;$("#fat").value=p[0];$("#chi").checked=!!p[1];$("#cav").checked=!!p[2];hint()});
function hint(){const r=+$("#res").value;$("#hint").textContent="Grid "+220/r+"x"+220/r+". Simulating takes roughly "+Math.round(14*(4/r)**2)+" min on one core (scaled from your 4 mm run). Reconstruct needs the recon server."}
$("#res").onchange=hint;hint();
async function post(u,b){const r=await fetch(u,{method:"POST",body:JSON.stringify(b)});const j=await r.json();if(!r.ok)throw new Error(j.error);return j}
async function go(a){$("#msg").textContent="";try{const j=await post("/api/start",{...F(),action:a});sel=j.id;poll()}catch(e){$("#msg").textContent=e.message}}
async function cmp(){$("#msg").textContent="";try{await post("/api/compare",{});poll()}catch(e){$("#msg").textContent=e.message}}
$("#jobs").onclick=async e=>{const k=e.target.closest("[data-k]");if(k){await post("/api/kill",{id:+k.dataset.k});return poll()}const j=e.target.closest(".job");if(j){sel=+j.dataset.id;poll()}};
$("#cases").onclick=e=>{const b=e.target.closest("[data-l]");if(!b)return;const p=(CS[b.dataset.l]||{}).prm||{};
 $("#name").value=b.dataset.l;if(p.res)$("#res").value=p.res;if(p.slice!=null)$("#slice").value=p.slice;if(p.b0)$("#b0").value=p.b0;$("#fat").value=p.fat_ppm||0;$("#chi").checked=!!p.chi;$("#cav").checked=!!p.cavity;hint();scrollTo(0,0)};
function card(c){const p=c.prm||{},r=p.dB_hz_range||[0,0];
 return `<div class="card"><div class="row"><h3>${esc(c.name)}</h3><button data-l="${esc(c.name)}">Load settings</button></div>
 <p class="mu">${p.res??"?"} mm, ${p.n??"?"}x${p.n??"?"} grid, ${p.spins??"?"} spins<br>off-resonance ${Math.round(r[0])} to ${Math.round(r[1])} Hz<br>${p.b0??"?"} T${p.fat_ppm?", fat "+p.fat_ppm+" ppm":""}${p.chi?", susceptibility":""}${p.cavity?", cavity":""}</p>
 <p><span class="chip ${c.sim?"ok":""}">simulated</span> <span class="chip ${c.rec?"ok":""}">reconstructed</span></p>
 ${c.phantom?`<img src="/file/${c.name}/phantom.png?t=${c.ts}" alt="phantom">`:""}${c.recon?`<img src="/file/${c.name}/recon.png?t=${c.ts}" alt="reconstruction">`:""}</div>`}
async function poll(){let s;try{s=await(await fetch("/api/state")).json()}catch(e){return}
 $("#srv").className="dot"+(s.server?" on":"");$("#srvt").textContent=s.server?"Recon server running":"Recon server not found on port 9002";
 if(sel===null&&s.jobs.length)sel=s.jobs[0].id;
 $("#jobs").innerHTML=s.jobs.length?s.jobs.map(j=>`<div class="job${j.id===sel?" on":""}" data-id="${j.id}"><b>${esc(j.name)}</b><span>${j.action}</span><span class="st ${j.status.split(" ")[0]}">${j.status}</span><small class="mu">${Math.floor(j.secs/60)}m ${j.secs%60}s</small>${j.status==="running"?`<button data-k="${j.id}">Stop</button>`:""}</div>`).join(""):'<p class="mu">No jobs yet. Pick a preset and press a button.</p>';
 if(sel!==null){const t=await(await fetch("/api/log/"+sel)).text();const l=$("#log"),n=l.scrollTop+l.clientHeight>=l.scrollHeight-20;l.textContent=t||"(log is empty)";if(n)l.scrollTop=l.scrollHeight}
 const k=JSON.stringify(s.cases);if(k!==last){last=k;CS={};s.cases.forEach(c=>CS[c.name]=c);$("#cases").innerHTML=s.cases.length?s.cases.map(card).join(""):'<p class="mu">No cases yet.</p>'}
 if(s.compare&&s.compare!==lastCmp){lastCmp=s.compare;$("#cmpimg").src="/file/_/compare.png?t="+Date.now();$("#cmpimg").style.display="block"}
 $("#cmp").style.display=s.compare?"block":"none";$("#cmp").textContent=s.compare}
setInterval(poll,2000);poll();
</script></body></html>"""

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Engine UI on http://localhost:{port}  (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
