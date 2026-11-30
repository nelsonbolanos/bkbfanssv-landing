#!/usr/bin/env python3
"""Masked rosters for pedido.html: assets/rosters/<season>.json + assets/rosters/index.json.

usage: python -I scripts/build_rosters.py [--studio ~/work/bkbfanssv-studio] [--no-fesabal] [--unmatched out.txt]
- Games and players: <studio>/data/<season>/<code>/games/*.json (date, teams, players[{id, bib, name, team, played}]).
- Video: a game has video when
  a) an Aloud replay line "<youtube id>|<title>" (highlights/aloud/<season>/<cat>.txt; current season:
     highlights/aloud/<cat>.txt, same files rank.py reads) matches it: title date +-1 day, same league
     (LMB, LMBF or Liga de Desarrollo) and both sides similar to the two team names (accents, category suffix and
     filler words removed), or
  b) the archive manifest (highlights/raw/aloud-manifest.json, written by archive.py / aloud_live.py) links an Aloud
     replay or live recording to its FESABAL game id, or
  c) (backup, only for games Aloud does not cover) a FESABAL Streaming YouTube line "<youtube id>|<title>"
     (scripts/data/fesabal_streams.txt and fesabal_videos.txt, the /streams and /videos tabs of @FESABAL_STREAMING,
     newest first; refresh with yt-dlp --flat-playlist --print "%(id)s|%(title)s" <channel>/streams > ...) matches it
     the same way. The title has no year: it comes from the list order (newest = this year, one year back each time
     the month jumps forward) and the season's game dates then confirm it (+-1 day). Category comes from the title:
     SUB 21 [FEM], LFB (LMBF), LNBS / LMB, LD or a 14F..18M suffix; maxi, Segunda and Tercera are skipped.
- One row per player and team with at least one game played: cat, team, bib, masked name, stable short id, games
  played, games played with video. The real name is never written: masked = per word first letter + "***" + last.
- Per season: video source counts ("sources": aloud / fesabal) and per category stats ("by_cat").
- Prints the match rate per season and category; --unmatched writes the video titles with no FESABAL game (for review).
"""
import glob, hashlib, json, os, re, sys, unicodedata
from datetime import date, timedelta

a = sys.argv[1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
STUDIO = os.path.expanduser(opt("--studio", "~/work/bkbfanssv-studio"))
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "rosters")
SEASONS = ["apertura-2024", "clausura-2024", "apertura-2025", "clausura-2025", "apertura-2026", "clausura-2026"]
CURRENT = json.load(open(os.path.join(STUDIO, "highlights", "archive.json")))["aloud"]["current_season"]
FESABAL = [] if "--no-fesabal" in a else [os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", f"fesabal_{t}.txt")
                                          for t in ("streams", "videos")]
MONTHS = {"ENE": 1, "FEB": 2, "MAR": 3, "ABR": 4, "MAY": 5, "JUN": 6, "JUL": 7, "AGO": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DIC": 12}
CATS = {"14f": "U14 Femenino", "14m": "U14 Masculino", "16f": "U16 Femenino", "16m": "U16 Masculino",
        "18f": "U18 Femenino", "18m": "U18 Masculino", "21f": "U21 Femenino", "21m": "U21 Masculino",
        "lmb": "Liga Mayor", "lmbf": "Liga Mayor Femenina"}
ALIAS = {"a martin luna": "aml", "academia martin luna": "aml", "seven academy": "seven", "aguilas b c": "aguilas"}
STOP = {"bc", "b", "c", "club", "bkb", "academy", "academia", "sports", "school", "de", "la", "el", "los", "las", "col",
        "cd", "d", "imdels", "ld", "lmb", "lmbf", "lfb", "u", "sub", "fem", "masc", "a", "basket", "basketball",
        "baloncesto", "juego", "playoffs", "final", "semifinal", "y"}


def season_label(s):
    return s.split("-")[0].capitalize() + " " + s.split("-")[1]


def norm(s):
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"(?<=[a-z])(?=(14|16|18|21)[fm]?\b)", " ", s)  # "AML14F"
    s = re.sub(r"\b(u ?)?(14|16|18|21) ?[fm]?\b|\b\d+\b", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    for k, v in ALIAS.items(): s = re.sub(rf"\b{k}\b", v, s)
    return {w for w in s.split() if w not in STOP and len(w) > 1}


def sim(x, y):
    x, y = norm(x), norm(y)
    return len(x & y) / max(1, min(len(x), len(y))) if x and y else 0


def title_date(title, season):
    m = re.match(r"(\d{1,2}) ?(ENE|FEB|MAR|ABR|MAY|JUN|JUL|AGO|SEP|OCT|NOV|DIC)", title) or \
        re.search(r"\b(\d{1,2}) ?(ENE|FEB|MAR|ABR|MAY|JUN|JUL|AGO|SEP|OCT|NOV|DIC)", title)
    if not m: return None
    mo, y = MONTHS[m.group(2)], int(season[-4:])
    if season.startswith("clausura") and mo <= 2: y += 1
    try: return date(y, mo, int(m.group(1)))
    except ValueError: return None


def title_sides(title):
    SEP = r"\s(?:VS\.?|VRS\.?|V\.|-)\s"
    t = next((p for p in title.replace("`", "|").split("|") if re.search(SEP, f" {p} ")), title)
    t = re.sub(r"\b\d{1,2} ?(ENE|FEB|MAR|ABR|MAY|JUN|JUL|AGO|SEP|OCT|NOV|DIC)[A-Z]*\b", "", t)
    t = re.sub(r"\bJUEGO ?\d\b|\bPLAYOFFS?\b", "", t)
    t = re.sub(r"^[\s.]*((LD\w*|LMBF?|LFB|SUB ?-?\d{2}|U ?-?\d{2}|FEM|MASC|[AB])[\s.]+)*", "", t + " ")
    sides = re.split(SEP, f" {t} ")
    return [s.strip(" .") for s in sides] if len(sides) == 2 and all(s.strip(" .") for s in sides) else None


def league(code):
    return code if code in ("lmb", "lmbf") else "ld"


def masked(name):
    out = []
    for w in name.split():
        w = re.sub(r"[^\w]", "", w)
        if w: out.append(w[0].upper() + "***" + (w[-1].lower() if len(w) > 1 else ""))
    return " ".join(out) or "***"


def short_id(season, pid):
    return hashlib.sha1(f"{season}:{pid}".encode()).hexdigest()[:6].upper()


def load_games(season):
    games = {}
    for f in glob.glob(os.path.join(STUDIO, "data", season, "*", "games", "*.json")):
        code = f.split(os.sep)[-3]
        if code not in CATS: continue
        G = json.load(open(f, encoding="utf-8"))
        if not G.get("date") or len(G.get("teams", [])) != 2: continue
        if not any(pl.get("played") for pl in G.get("players", [])): continue  # not played yet
        G["code"] = code
        G["day"] = date.fromisoformat(G["date"][:10])
        games[G["id"]] = G
    return games


def aloud_lines(season):
    files = glob.glob(os.path.join(STUDIO, "highlights", "aloud", season, "*.txt"))
    if season == CURRENT: files += glob.glob(os.path.join(STUDIO, "highlights", "aloud", "*.txt"))
    for f in files:
        fcat = os.path.basename(f)[:-4]
        for line in open(f, encoding="utf-8"):
            if "|" in line:
                yt, title = line.strip().split("|", 1)
                yield yt, title.upper(), "lmb" if fcat == "lmb" else "lmbf" if fcat == "lmbf" else "ld"


def fesabal_codes(title):
    """Store categories a FESABAL Streaming title can belong to (empty = not a league we have)."""
    t = " " + re.sub(r"[^A-Z0-9 ]", " ", unicodedata.normalize("NFD", title).encode("ascii", "ignore").decode()) + " "
    if re.search(r" (MAXI\w*|PANAMERICANO|SEGUNDA|TERCERA|[23]A) ", t): return set()
    fem = bool(re.search(r" (FEM\w*|F|LFB) ", t))
    if re.search(r" (SUB|U) ?21 ", t): return {"21f"} if fem else {"21m"}
    if " LFB " in t: return {"lmbf"}
    if re.search(r" (LNBS|LMB) ", t): return {"lmb"}
    suf = {m.lower() for m in re.findall(r" ?(1[468][FM]) ", t)}
    if suf: return suf
    if " LD " in t: return {"14f", "14m", "16f", "16m", "18f", "18m"}
    return set()


def fesabal_lines():
    """(youtube id, title, codes, year) per FESABAL Streaming title."""
    for f in FESABAL:
        if not os.path.exists(f): continue
        y, prev = date.today().year, None
        for line in open(f, encoding="utf-8"):
            if "|" not in line: continue
            yt, title = line.strip().split("|", 1)
            title = title.upper()
            m = re.match(r"\s*\d{1,2} ?(ENE|FEB|MAR|ABR|MAY|JUN|JUL|AGO|SEP|OCT|NOV|DIC)", title)
            if not m: continue
            mo = MONTHS[m.group(1)]
            if prev and mo > prev + 2: y -= 1  # older than January: previous year
            prev = mo
            yield yt, title, fesabal_codes(title), y


def find(title, season, games, ok, taken):
    d, sides = title_date(title, season), title_sides(title)
    if not d or not sides: return None, False
    best, bs = None, 0
    for G in games.values():
        if not ok(G["code"]) or abs((G["day"] - d).days) > 1 or G["id"] in taken: continue
        t0, t1 = G["teams"][0]["name"], G["teams"][1]["name"]
        for x, y in ((t0, t1), (t1, t0)):
            s0, s1 = sim(sides[0], x), sim(sides[1], y)
            if s0 > 0 and s1 > 0 and s0 + s1 >= 1:
                sc = s0 + s1 - abs((G["day"] - d).days) * 0.01
                if sc > bs: best, bs = G, sc
    return best, True


def match(season, games, unmatched):
    """{game id: "aloud" | "fesabal"}."""
    video = {}
    for yt, title, lg in aloud_lines(season):
        best, parsed = find(title, season, games, lambda c: league(c) == lg, video)
        if best: video[best["id"]] = "aloud"
        else: unmatched.append(f"{season}\taloud\t{title}" + ("" if parsed else "\t(sin fecha o equipos)"))
    try:
        mani = json.load(open(os.path.join(STUDIO, "highlights", "raw", "aloud-manifest.json"), encoding="utf-8"))
    except (OSError, ValueError):
        mani = {}
    for e in mani.values():
        if e.get("season") == season and e.get("game") in games: video[e["game"]] = "aloud"
    days = {(G["code"], G["day"]) for G in games.values()}
    taken = set()
    for yt, title, codes, y in fesabal_lines():
        d = title_date(title, season)
        if not codes or not d or d.year != y: continue
        if not any((c, d + timedelta(days=k)) in days for c in codes for k in (-1, 0, 1)): continue  # other season
        best, parsed = find(title, season, games, lambda c: c in codes, taken)
        if best:
            taken.add(best["id"])
            video.setdefault(best["id"], "fesabal")  # Aloud first
        else: unmatched.append(f"{season}\tfesabal\t{title}" + ("" if parsed else "\t(sin fecha o equipos)"))
    return video


def build(season, unmatched):
    games = load_games(season)
    if not games: return None
    video = match(season, games, unmatched)
    rows = {}
    for G in games.values():
        names = {t["id"]: t["name"] for t in G["teams"]}
        for p in G.get("players", []):
            if not p.get("played") or not p.get("id") or p.get("team") not in names: continue
            k = (p["id"], p["team"])
            r = rows.setdefault(k, dict(cat=CATS[G["code"]], team=names[p["team"]].strip(), bib=str(p.get("bib") or "").strip(),
                                        masked=masked(p.get("name") or ""), id=short_id(season, p["id"]), games=0, video=0,
                                        _last=G["day"]))
            r["games"] += 1
            r["video"] += G["id"] in video
            if G["day"] >= r["_last"] and p.get("bib"):
                r["bib"], r["_last"] = str(p["bib"]).strip(), G["day"]
    players = sorted(rows.values(), key=lambda r: (r["cat"], r["team"], int(r["bib"]) if r["bib"].isdigit() else 999, r["id"]))
    for r in players: r.pop("_last")
    by_cat = {}
    for G in games.values():
        c = by_cat.setdefault(CATS[G["code"]], dict(games=0, games_video=0, aloud=0, fesabal=0))
        c["games"] += 1
        if G["id"] in video:
            c["games_video"] += 1
            c[video[G["id"]]] += 1
    stats = dict(games=len(games), games_video=len(video), n_players=len(players),
                 players_video=sum(1 for r in players if r["video"]),
                 sources={s: sum(1 for v in video.values() if v == s) for s in ("aloud", "fesabal")})
    return dict(season=season, label=season_label(season), current=season == CURRENT, **stats,
                by_cat=dict(sorted(by_cat.items())), players=players)


def main():
    os.makedirs(OUT, exist_ok=True)
    unmatched, index = [], []
    for s in SEASONS:
        R = build(s, unmatched)
        if not R: continue
        with open(os.path.join(OUT, f"{s}.json"), "w", encoding="utf-8") as f:
            json.dump(R, f, ensure_ascii=False, separators=(",", ":"))
        cats = sorted({p["cat"] for p in R["players"]})
        index.append(dict(season=s, label=R["label"], current=R["current"], cats=cats,
                          games=R["games"], games_video=R["games_video"], players_video=R["players_video"]))
        pct = 100 * R["games_video"] / max(1, R["games"])
        print(f"{s:14} partidos {R['games']:4}  con video {R['games_video']:4} ({pct:4.1f} %)  "
              f"jugadores {R['n_players']:5}  con >=1 video {R['players_video']:5}  "
              f"aloud {R['sources']['aloud']}  fesabal {R['sources']['fesabal']}")
        for cat, c in R["by_cat"].items():
            print(f"    {cat:20} {c['games_video']:3}/{c['games']:3} ({100 * c['games_video'] / max(1, c['games']):5.1f} %)"
                  f"  aloud {c['aloud']:3}  fesabal {c['fesabal']:3}")
    with open(os.path.join(OUT, "index.json"), "w", encoding="utf-8") as f:
        json.dump(dict(current=CURRENT, seasons=index), f, ensure_ascii=False, separators=(",", ":"))
    print(f"títulos de video sin partido FESABAL: {len(unmatched)}")
    if opt("--unmatched"):
        open(opt("--unmatched"), "w", encoding="utf-8").write("\n".join(unmatched) + "\n")


if __name__ == "__main__":
    main()
