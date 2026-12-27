// Piloto «Encuéntrate»: el jugador elige categoría → equipo → nombre y reclama sus jugadas.
// Reclamos: POST /api/claim (Worker en Cloudflare desde bkbfanssv.info; server.py en local) y copia en localStorage.
const $ = s => document.querySelector(s);
const API = /(^|\.)bkbfanssv\.info$/.test(location.hostname) ? "https://encuentrate.bkbfanssv.workers.dev" : "";
const LS = "enc.claims.v1";
const DEV = localStorage.getItem("enc.device") || (() => { const d = Math.random().toString(36).slice(2, 10); localStorage.setItem("enc.device", d); return d; })();
let D, P, cur, yt, ytReady = false, pend = null, win = { a: 0, b: 0 }, mark = null, marking = false, server = {}, poll;

const local = () => JSON.parse(localStorage.getItem(LS) || "{}");
const key = (p, c) => `${p}|${c}`;

// misma regla que server.py, para cuando no hay server
function localState(p, clip, verdict) {
  if (verdict !== "yes") return verdict === "no" ? "no" : "no_se_ve";
  const acts = (p.acts[clip.g] || []);
  return acts.some(t => Math.abs(t - clip.vt) <= D.window) ? "confirmada" : "revisar";
}
function stateOf(clip) {
  const s = (server[clip.id] || {})[P.id];
  if (s) return s;
  const l = local()[key(P.id, clip.id)];
  return l ? localState(P, clip, l.verdict) : null;
}
const LBL = { confirmada: "✓ Confirmada", revisar: "En revisión", no: "No soy yo", no_se_ve: "No se ve" };

async function refresh() {
  try { const r = await fetch(API + "/api/claims"); if (r.ok) server = (await r.json()).status; } catch (e) { /* sin server: localStorage */ }
}

function fmtClock(c) { return `${c.q}C ${c.c}`; }

async function init() {
  D = await (await fetch("data.json")).json();
  await refresh();
  const cats = [...new Set(D.players.map(p => p.cat))].sort().reverse();
  $("#cats").innerHTML = cats.map(c => `<button data-c="${c}">${c === "U23M" ? "U23 Masculino" : "U23 Femenino"}</button>`).join("");
  $("#cats").onclick = e => { const c = e.target.dataset.c; if (c) pickCat(c); };
  $("#team").onchange = e => pickTeam(e.target.value);
  $("#player").onchange = e => openPlayer(e.target.value);
  $("#back").onclick = () => { location.hash = ""; show(false); };
  $("#near").onchange = renderList;
  $("#replay").onclick = () => play();
  $("#early").onclick = () => { win.a -= 5; play(); };
  $("#late").onclick = () => { win.b += 5; play(); };
  $("#markbtn").onclick = toggleMark;
  $("#tap").onclick = tapMark;
  document.querySelectorAll(".votes button").forEach(b => b.onclick = () => vote(b.dataset.v));
  const m = location.hash.match(/p=([0-9a-f]{8})/);
  if (m && D.players.find(p => p.id === m[1])) openPlayer(m[1]);
}

function pickCat(c) {
  document.querySelectorAll("#cats button").forEach(b => b.classList.toggle("on", b.dataset.c === c));
  const teams = [...new Set(D.players.filter(p => p.cat === c).map(p => p.team))].sort();
  $("#team").innerHTML = `<option value="">Elige tu equipo</option>` + teams.map(t => `<option>${t}</option>`).join("");
  $("#team").disabled = false; $("#team").dataset.cat = c;
  $("#player").innerHTML = `<option>Elige tu nombre</option>`; $("#player").disabled = true;
}
function pickTeam(t) {
  const ps = D.players.filter(p => p.cat === $("#team").dataset.cat && p.team === t);
  $("#player").innerHTML = `<option value="">Elige tu nombre</option>` + ps.map(p => `<option value="${p.id}">${p.name}${p.bib ? " #" + p.bib : ""}</option>`).join("");
  $("#player").disabled = !t;
}
function show(on) { $("#pick").classList.toggle("hidden", on); $("#me").classList.toggle("hidden", !on); window.scrollTo(0, 0); }

function openPlayer(id) {
  P = D.players.find(p => p.id === id); if (!P) return;
  location.hash = "p=" + id;
  $("#pname").textContent = P.name + (P.bib ? `  #${P.bib}` : "");
  const ng = new Set(P.clips.map(c => c.g)).size;
  $("#pmeta").textContent = `${P.team} · ${P.cat} · ${ng} partido${ng > 1 ? "s" : ""}`;
  cur = null; $("#cliphead").textContent = ""; $("#vempty").classList.remove("hidden");
  setVotes(); renderList(); show(true);
  clearInterval(poll); poll = setInterval(async () => { await refresh(); renderList(); }, 30000);
}

function renderList() {
  const near = $("#near").checked, clips = P.clips.filter(c => c.mine || near);
  let html = "", g = null, nconf = 0;
  for (const c of P.clips) if (stateOf(c) === "confirmada") nconf++;
  for (const c of clips) {
    if (c.g !== g) { g = c.g; const G = D.games[g]; html += `<div class="game">${G.date.slice(8)}/12 · ${G.title}</div>`; }
    const s = stateOf(c);
    html += `<button class="clip ${c.mine ? "" : "near"} ${cur && cur.id === c.id ? "cur" : ""}" data-id="${c.id}">
      <span class="t">${fmtClock(c)}</span><span class="l">${c.label}</span>${s ? `<span class="chip ${s}">${LBL[s]}</span>` : ""}</button>`;
  }
  $("#list").innerHTML = html;
  $("#list").onclick = e => { const b = e.target.closest(".clip"); if (b) selectClip(b.dataset.id); };
  $("#nconf").textContent = nconf;
  $("#count").textContent = `${clips.length} jugadas (${P.clips.filter(c => c.mine).length} tuyas en las estadísticas)`;
}

function selectClip(id) {
  cur = P.clips.find(c => c.id === id); win = { a: 0, b: 0 };
  const l = local()[key(P.id, cur.id)];
  mark = l && l.mark || null; drawDot();
  const G = D.games[cur.g];
  $("#cliphead").innerHTML = `${cur.label} <small>· ${fmtClock(cur)} · ${G.title}</small>`;
  $("#vempty").classList.add("hidden");
  setVotes(); renderList(); play();
  $(".stage").scrollIntoView({ behavior: "smooth", block: "start" });
}

function play() {
  if (!cur) return;
  const G = D.games[cur.g];
  const s = Math.max(0, G.t0 + cur.vt - D.pre + win.a), e = G.t0 + cur.vt + D.post + win.b;
  const args = { videoId: G.yt, startSeconds: s, endSeconds: e };
  if (!ytReady) { pend = args; return; }
  yt.loadVideoById(args);
}
window.onYouTubeIframeAPIReady = () => {
  yt = new YT.Player("yt", { playerVars: { playsinline: 1, rel: 0, modestbranding: 1, controls: 1 },
    events: { onReady: () => { ytReady = true; if (pend) { yt.loadVideoById(pend); pend = null; } } } });
};

function toggleMark() {
  marking = !marking;
  $("#markbtn").classList.toggle("on", marking); $("#tap").classList.toggle("marking", marking); $("#markhint").classList.toggle("hidden", !marking);
  $("#tap").classList.toggle("hidden", !marking && !mark); $("#tap").style.pointerEvents = marking ? "" : "none";
  if (marking && ytReady) yt.pauseVideo();
}
function tapMark(ev) {
  if (!cur) return;
  const r = $("#tap").getBoundingClientRect();
  const G = D.games[cur.g];
  const t = ytReady ? yt.getCurrentTime() - G.t0 : cur.vt;   // segundo del partido (misma base que vt)
  mark = { x: (ev.clientX - r.left) / r.width, y: (ev.clientY - r.top) / r.height, t };
  drawDot();
  $("#state").textContent = "📍 Marcado. Ahora toca «Soy yo» para guardarlo.";
}
function drawDot() {
  const d = $("#dot");
  if (!mark) { d.classList.add("hidden"); return; }
  d.style.left = (mark.x * 100) + "%"; d.style.top = (mark.y * 100) + "%"; d.classList.remove("hidden");
  $("#tap").classList.remove("hidden");
  if (!marking) $("#tap").style.pointerEvents = "none"; else $("#tap").style.pointerEvents = "";
}

function setVotes() {
  const l = cur && local()[key(P.id, cur.id)];
  document.querySelectorAll(".votes button").forEach(b => { b.disabled = !cur; b.classList.toggle("sel", !!l && l.verdict === b.dataset.v); });
  const s = cur && stateOf(cur);
  $("#state").textContent = !cur ? "" : s === "confirmada" ? "✓ Confirmada con las estadísticas oficiales de fesabal. Entra a tus clips."
    : s === "revisar" ? "Recibido. La revisamos antes de sumarla." : s ? "Gracias, anotado." : "";
}

async function vote(v) {
  if (!cur) return;
  const rec = { clip: cur.id, player: P.id, verdict: v, mark: v === "yes" ? mark : null, device: DEV };
  const all = local(); all[key(P.id, cur.id)] = { verdict: v, mark: rec.mark, ts: Date.now() };
  localStorage.setItem(LS, JSON.stringify(all));
  try {
    const r = await fetch(API + "/api/claim", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(rec) });
    if (r.ok) { const j = await r.json(); (server[cur.id] = server[cur.id] || {})[P.id] = j.estado; }
  } catch (e) { /* sin server: queda en este teléfono */ }
  if (marking) toggleMark();
  setVotes(); renderList();
  // siguiente jugada sin veredicto
  const near = $("#near").checked, rest = P.clips.filter(c => (c.mine || near) && !stateOf(c));
  const nx = rest.find(c => P.clips.indexOf(c) > P.clips.indexOf(cur)) || rest[0];
  if (nx) setTimeout(() => selectClip(nx.id), 700);
}

init();
