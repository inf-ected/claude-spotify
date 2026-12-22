#!/usr/bin/env python3
"""Personal Spotify CLI (stdlib only). Auth: Authorization Code + PKCE.

Config/token: ~/.config/spotify-cli/{config.json,token.json}
Backups:      ~/.local/share/spotify-cli/backups/
All output is JSON unless stated otherwise.
"""
import argparse, base64, hashlib, http.server, json, os, secrets, sys, time
import urllib.error, urllib.parse, urllib.request, webbrowser
from datetime import datetime
from pathlib import Path

CONF_DIR = Path.home() / ".config" / "spotify-cli"
DATA_DIR = Path.home() / ".local" / "share" / "spotify-cli"
CONF_FILE, TOKEN_FILE = CONF_DIR / "config.json", CONF_DIR / "token.json"
REDIRECT = "http://127.0.0.1:8888/callback"
API = "https://api.spotify.com/v1"
SCOPES = " ".join([
    "playlist-read-private", "playlist-read-collaborative",
    "playlist-modify-private", "playlist-modify-public",
    "user-library-read", "user-top-read", "user-read-recently-played",
    "user-read-private",
])


def out(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def die(msg, code=1):
    print(json.dumps({"error": msg}, ensure_ascii=False), file=sys.stderr)
    sys.exit(code)


def load_conf():
    if not CONF_FILE.exists():
        die(f"no config: create {CONF_FILE} with {{\"client_id\": \"...\"}}")
    return json.loads(CONF_FILE.read_text())


def save_private(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2))
    os.chmod(path, 0o600)


# ---------------- auth ----------------
REFRESH_LIFETIME = 182 * 86400  # Spotify: refresh tokens expire 6 months after login


def token_request(data):
    req = urllib.request.Request(
        "https://accounts.spotify.com/api/token",
        data=urllib.parse.urlencode(data).encode(),
        headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            tok = json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        if data.get("grant_type") == "refresh_token" and "invalid_grant" in body:
            die("login expired or revoked (Spotify ends a login 6 months after it was made): run `spotify login`")
        die(f"token error {e.code}: {body}")
    tok["expires_at"] = int(time.time()) + int(tok.get("expires_in", 3600)) - 60
    return tok


def cmd_login(args):
    conf = load_conf()
    verifier = secrets.token_urlsafe(64)[:128]
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(16)
    url = "https://accounts.spotify.com/authorize?" + urllib.parse.urlencode({
        "client_id": conf["client_id"], "response_type": "code",
        "redirect_uri": REDIRECT, "scope": SCOPES, "state": state,
        "code_challenge_method": "S256", "code_challenge": challenge})
    result = {}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if not self.path.startswith("/callback"):
                self.send_response(404); self.end_headers(); return
            result.update({k: v[0] for k, v in q.items()})
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            ok = "code" in result and result.get("state") == state
            self.wfile.write(("<h2>Готово, можно закрыть вкладку.</h2>" if ok
                              else "<h2>Ошибка авторизации, см. терминал.</h2>").encode())

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 8888), H)
    srv.timeout = 300
    print("Открой в браузере, если не открылось само:\n" + url, file=sys.stderr, flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    deadline = time.time() + 300
    while "code" not in result and "error" not in result and time.time() < deadline:
        srv.handle_request()
    srv.server_close()
    if "error" in result:
        die(f"authorize error: {result['error']}")
    if "code" not in result:
        die("timeout waiting for callback")
    if result.get("state") != state:
        die("state mismatch")
    tok = token_request({
        "grant_type": "authorization_code", "code": result["code"],
        "redirect_uri": REDIRECT, "client_id": conf["client_id"],
        "code_verifier": verifier})
    tok["authorized_at"] = int(time.time())
    save_private(TOKEN_FILE, tok)
    out({"ok": True, "scope": tok.get("scope")})


def cmd_setup(a):
    """Save Client ID, put `spotify` on PATH (~/.local/bin), then log in."""
    cid = (a.client_id or input("Spotify Client ID: ")).strip()
    if len(cid) != 32 or not all(c in "0123456789abcdef" for c in cid.lower()):
        die("Client ID must be 32 hex chars (Dashboard -> your app -> Settings)")
    save_private(CONF_FILE, {"client_id": cid})
    link = Path.home() / ".local" / "bin" / "spotify"
    link.parent.mkdir(parents=True, exist_ok=True)
    target = Path(__file__).resolve()
    if link.is_symlink() or not link.exists():
        if link.is_symlink():
            link.unlink()
        link.symlink_to(target)
        target.chmod(0o755)
    print(f"config: {CONF_FILE}\ncommand: {link} -> {target}", file=sys.stderr)
    if os.environ.get("PATH", "").split(":").count(str(link.parent)) == 0:
        print(f"note: add {link.parent} to PATH", file=sys.stderr)
    cmd_login(a)


def access_token():
    if not TOKEN_FILE.exists():
        die("not logged in: run `spotify login`")
    tok = json.loads(TOKEN_FILE.read_text())
    if time.time() >= tok.get("expires_at", 0):
        conf = load_conf()
        new = token_request({"grant_type": "refresh_token",
                             "refresh_token": tok["refresh_token"],
                             "client_id": conf["client_id"]})
        new.setdefault("refresh_token", tok["refresh_token"])
        if "authorized_at" in tok:  # refreshing does not extend the 6-month login
            new["authorized_at"] = tok["authorized_at"]
        save_private(TOKEN_FILE, new)
        tok = new
    return tok["access_token"]


# ---------------- http ----------------
class RateLimited(Exception):
    pass


def _reason(body):
    try:
        return json.loads(body).get("error", {}).get("reason")
    except (ValueError, AttributeError):
        return None


def api(method, path, params=None, body=None, raw_errors=False):
    url = path if path.startswith("http") else API + path
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    data = json.dumps(body).encode() if body is not None else None
    rate_retries = 0
    for attempt in range(6):
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": f"Bearer {access_token()}",
            "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                txt = r.read().decode()
                return json.loads(txt) if txt else {}
        except urllib.error.HTTPError as e:
            if e.code == 429:
                # Two kinds: QUOTA_EXCEEDED (account-wide quota, wait can be ~a day,
                # never retry) and a plain rate limit (burst; short wait, retry <=3).
                wait = int(e.headers.get("Retry-After", "5"))
                quota = _reason(e.read().decode(errors="replace")) == "QUOTA_EXCEEDED"
                if quota or wait > 120 or rate_retries >= 3:
                    kind = "quota exceeded" if quota else "rate limited"
                    msg = f"{kind} on {path.split('?')[0]}, retry after {wait // 3600}h{wait % 3600 // 60:02d}m"
                    if raw_errors:
                        raise RuntimeError("429 " + msg)
                    raise RateLimited(msg)
                rate_retries += 1
                print(f"rate limited, sleep {wait}s", file=sys.stderr)
                time.sleep(wait + 1); continue
            if e.code >= 500 and attempt < 3:
                time.sleep(2 ** attempt); continue
            msg = e.read().decode(errors="replace")
            if raw_errors:
                raise RuntimeError(f"{e.code} {msg}")
            die(f"{method} {path} -> {e.code}: {msg}")
    die("too many retries")


def paged(path, params=None, key=None):
    data = api("GET", path, {**(params or {}), "limit": 50})
    while True:
        page = data[key] if key else data
        yield from page.get("items", [])
        if not page.get("next"):
            break
        data = api("GET", page["next"])


def playlist_id(ref):
    ref = ref.strip()
    if "open.spotify.com/playlist/" in ref:
        return ref.split("playlist/")[1].split("?")[0].split("/")[0]
    if ref.startswith("spotify:playlist:"):
        return ref.split(":")[-1]
    return ref


def playlist_items_path(pid):
    # Spotify migrated /tracks -> /items in 2025-26; try the new one first.
    for suffix in ("items", "tracks"):
        try:
            api("GET", f"/playlists/{pid}/{suffix}", {"limit": 1}, raw_errors=True)
            return f"/playlists/{pid}/{suffix}"
        except RuntimeError as e:
            last = str(e)
    die(f"cannot read playlist items: {last}")


def slim_track(t):
    if not t:
        return None
    return {
        "uri": t.get("uri"), "id": t.get("id"), "name": t.get("name"),
        "artists": [{"id": a.get("id"), "name": a.get("name")} for a in t.get("artists", [])],
        "album": (t.get("album") or {}).get("name"),
        "year": ((t.get("album") or {}).get("release_date") or "")[:4],
        "release_date": (t.get("album") or {}).get("release_date"),
        "duration_ms": t.get("duration_ms"), "is_local": t.get("is_local", False),
        "is_playable": t.get("is_playable"), "type": t.get("type"),
    }


def fetch_items(ref):
    if ref in ("liked", "saved"):
        items = paged("/me/tracks", {"market": "from_token"})
    else:
        items = paged(playlist_items_path(playlist_id(ref)), {"market": "from_token"})
    res = []
    for i, it in enumerate(items):
        tr = slim_track(it.get("track") or it.get("item"))
        if tr:
            tr["pos"], tr["added_at"] = i, it.get("added_at")
            res.append(tr)
    return res


# ---------------- commands ----------------
def cmd_me(a):
    m = api("GET", "/me")
    res = {k: m.get(k) for k in ("id", "account_id", "display_name")}
    tok = json.loads(TOKEN_FILE.read_text())
    if "authorized_at" in tok:
        end = tok["authorized_at"] + REFRESH_LIFETIME
        res["login_expires"] = datetime.fromtimestamp(end).strftime("%Y-%m-%d")
        if end - time.time() < 14 * 86400:
            res["warning"] = "login expires within 2 weeks: run `spotify login`"
    else:
        res["login_expires"] = "unknown (login made before this was tracked; ~6 months after it)"
    out(res)


def cmd_playlists(a):
    me = api("GET", "/me")["id"]
    res = []
    for p in paged("/me/playlists"):
        if not p:
            continue
        cnt = (p.get("items") or p.get("tracks") or {}).get("total")
        res.append({"id": p["id"], "name": p["name"], "tracks": cnt,
                    "owner": p["owner"]["id"], "mine": p["owner"]["id"] == me,
                    "public": p.get("public"), "snapshot_id": p.get("snapshot_id")})
    out(res)


def cmd_dump(a):
    items = fetch_items(a.ref)
    if a.output:
        Path(a.output).write_text(json.dumps(items, ensure_ascii=False, indent=2))
        out({"ok": True, "count": len(items), "file": a.output})
    else:
        out(items)


def cmd_backup(a):
    items = fetch_items(a.ref)
    meta = {} if a.ref in ("liked", "saved") else api(
        "GET", f"/playlists/{playlist_id(a.ref)}", {"fields": "id,name,description,snapshot_id"})
    d = DATA_DIR / "backups"; d.mkdir(parents=True, exist_ok=True)
    name = (meta.get("id") or a.ref) + "_" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".json"
    (d / name).write_text(json.dumps({"meta": meta, "items": items}, ensure_ascii=False, indent=2))
    out({"ok": True, "count": len(items), "file": str(d / name)})


def cmd_search(a):
    r = api("GET", "/search", {"q": a.query, "type": a.type, "limit": a.limit, "market": "from_token"})
    key = a.type + "s"
    if a.type == "track":
        out([slim_track(t) for t in r[key]["items"] if t])
    else:
        out([{"id": x["id"], "uri": x["uri"], "name": x["name"],
              "genres": x.get("genres")} for x in r[key]["items"] if x])


def cmd_artists(a):
    ids = a.ids if a.ids else json.load(sys.stdin)
    res = []
    for i in range(0, len(ids), 50):
        chunk = ids[i:i + 50]
        try:
            r = api("GET", "/artists", {"ids": ",".join(chunk)}, raw_errors=True)
            arts = r.get("artists", [])
        except RuntimeError:  # batch endpoint may be restricted; fall back to one-by-one
            arts = [api("GET", f"/artists/{x}") for x in chunk]
        res += [{"id": x["id"], "name": x["name"], "genres": x.get("genres", []),
                 "popularity": x.get("popularity")} for x in arts if x]
    out(res)


def read_uris(a):
    uris = list(a.uris or [])
    if a.file:
        uris += [l.strip() for l in Path(a.file).read_text().splitlines() if l.strip()]
    return uris


def cmd_create(a):
    body = {"name": a.name, "description": a.description or "", "public": a.public}
    try:
        p = api("POST", "/me/playlists", body=body, raw_errors=True)
    except RuntimeError:
        me = api("GET", "/me")["id"]
        p = api("POST", f"/users/{me}/playlists", body=body)
    out({"id": p["id"], "name": p["name"], "url": p["external_urls"]["spotify"]})


def cmd_add(a):
    path = playlist_items_path(playlist_id(a.playlist))
    uris = read_uris(a)
    for i in range(0, len(uris), 100):
        api("POST", path, body={"uris": uris[i:i + 100]})
    out({"ok": True, "added": len(uris)})


def cmd_remove(a):
    path = playlist_items_path(playlist_id(a.playlist))
    uris = read_uris(a)
    key = "items" if path.endswith("/items") else "tracks"
    for i in range(0, len(uris), 100):
        api("DELETE", path, body={key: [{"uri": u} for u in uris[i:i + 100]]})
    out({"ok": True, "removed": len(uris)})


def cmd_top(a):
    out([slim_track(t) if a.type == "tracks" else
         {"id": t["id"], "name": t["name"], "genres": t.get("genres")}
         for t in paged(f"/me/top/{a.type}", {"time_range": a.range})])


MB_CACHE = DATA_DIR / "musicbrainz_cache.json"


def mb_lookup(name):
    q = urllib.parse.urlencode({"query": f'artist:"{name}"', "limit": 3, "fmt": "json"})
    req = urllib.request.Request("https://musicbrainz.org/ws/2/artist?" + q,
                                 headers={"User-Agent": "personal-playlist-tool/0.1"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.load(r)
            break
        except urllib.error.HTTPError as e:
            if e.code in (503, 429):
                time.sleep(2 + 2 * attempt); continue
            return {"error": e.code}
        except urllib.error.URLError:
            time.sleep(3); continue
    else:
        return {"error": "retries"}
    for a in d.get("artists", []):
        if a.get("score", 0) >= 90:
            tags = sorted(a.get("tags", []) + a.get("genres", []), key=lambda t: -t.get("count", 0))
            return {"mbid": a["id"], "mb_name": a["name"], "country": a.get("country"),
                    "disambiguation": a.get("disambiguation"),
                    "tags": list(dict.fromkeys(t["name"] for t in tags))[:10]}
    return {"not_found": True}


def cmd_genres(a):
    """Enrich artists from a dump file with MusicBrainz tags (cached, 1 req/s)."""
    items = json.loads(Path(a.dump).read_text())
    artists = {}
    for t in items:
        for ar in t["artists"]:
            artists.setdefault(ar["name"], ar["id"])
    cache = json.loads(MB_CACHE.read_text()) if MB_CACHE.exists() else {}
    todo = [n for n in artists if n not in cache or "error" in cache[n]]
    for i, n in enumerate(todo):
        cache[n] = mb_lookup(n)
        if i % 20 == 0:
            print(f"{i}/{len(todo)}", file=sys.stderr, flush=True)
            MB_CACHE.parent.mkdir(parents=True, exist_ok=True)
            MB_CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1))
        time.sleep(1.1)
    MB_CACHE.parent.mkdir(parents=True, exist_ok=True)
    MB_CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1))
    res = {n: {"spotify_id": i, **cache.get(n, {})} for n, i in artists.items()}
    if a.output:
        Path(a.output).write_text(json.dumps(res, ensure_ascii=False, indent=2))
    tagged = sum(1 for v in res.values() if v.get("tags"))
    out({"artists": len(res), "with_tags": tagged, "file": a.output or None})


def cmd_restore(a):
    """Put a playlist back to the track list saved by `backup` (backs up the current state first)."""
    snap = json.loads(Path(a.file).read_text())
    pid = (snap.get("meta") or {}).get("id")
    if not pid:
        die("backup has no playlist id (Liked Songs cannot be restored this way)")
    cur = fetch_items(pid)
    d = DATA_DIR / "backups"; d.mkdir(parents=True, exist_ok=True)
    pre = d / f"{pid}_{datetime.now().strftime('%Y%m%d-%H%M%S')}_before-restore.json"
    pre.write_text(json.dumps({"meta": snap["meta"], "items": cur}, ensure_ascii=False, indent=2))
    path = playlist_items_path(pid)
    key = "items" if path.endswith("/items") else "tracks"
    cur_uris = list(dict.fromkeys(t["uri"] for t in cur if t.get("uri")))
    for i in range(0, len(cur_uris), 100):
        api("DELETE", path, body={key: [{"uri": u} for u in cur_uris[i:i + 100]]})
    uris = [t["uri"] for t in snap["items"] if t.get("uri") and not t.get("is_local")]
    for i in range(0, len(uris), 100):
        api("POST", path, body={"uris": uris[i:i + 100]})
    out({"ok": True, "playlist": pid, "restored": len(uris), "was": len(cur), "pre_restore_backup": str(pre)})


def cmd_set(a):
    """Change a playlist's visibility, name or description."""
    pid = playlist_id(a.playlist)
    body = {}
    if a.public: body["public"] = True
    if a.private: body["public"] = False
    if a.name: body["name"] = a.name
    if a.description is not None: body["description"] = a.description
    if not body:
        die("nothing to change: pass --public, --private, --name or --description")
    api("PUT", f"/playlists/{pid}", body=body)
    p = api("GET", f"/playlists/{pid}", {"fields": "id,name,public,external_urls"})
    out({"id": p["id"], "name": p["name"], "public": p.get("public"), "url": p["external_urls"]["spotify"]})


def artist_ids_from(src):
    """Artist ids from 'liked', a playlist ref, or a dump/grid JSON file."""
    if src not in ("liked", "saved") and Path(src).exists():
        data = json.loads(Path(src).read_text())
        if isinstance(data, list):
            items = data
        else:  # grid file: no ids stored, fall back to liked
            items = fetch_items("liked")
    else:
        items = fetch_items(src)
    ids = {}
    for t in items:
        for a in t.get("artists", []):
            if a.get("id"):
                ids.setdefault(a["id"], a["name"])
    return ids


def cmd_new_releases(a):
    """Releases since --since by every artist found in --from (default: liked)."""
    since = a.since
    artists = artist_ids_from(a.source)
    groups = "album,single" + (",appears_on" if a.appears_on else "")
    cache_f = DATA_DIR / "artist_albums_cache.json"
    cache = json.loads(cache_f.read_text()) if cache_f.exists() else {}
    today = datetime.now().strftime("%Y-%m-%d")
    res, stopped = [], None
    for i, (aid, name) in enumerate(artists.items()):
        if i and i % 50 == 0:
            print(f"{i}/{len(artists)}", file=sys.stderr, flush=True)
        key = f"{aid}|{groups}"
        if cache.get(key, {}).get("day") == today:
            albums = cache[key]["items"]
        else:
            try:
                r = api("GET", f"/artists/{aid}/albums",
                        {"include_groups": groups, "limit": 10, "market": "from_token"})
            except RateLimited as e:
                stopped = f"{e}; checked {i} of {len(artists)} artists, rerun later to continue"
                break
            albums = [{k: al.get(k) for k in ("id", "name", "album_type", "album_group", "release_date")}
                      for al in r.get("items", [])]
            cache[key] = {"day": today, "items": albums}
            cache_f.parent.mkdir(parents=True, exist_ok=True)
            cache_f.write_text(json.dumps(cache))
            time.sleep(a.pace)
        for al in albums:
            if (al.get("release_date") or "") < since:
                continue
            tr = api("GET", f"/albums/{al['id']}/tracks", {"limit": 50, "market": "from_token"})
            for t in tr.get("items", []):
                if aid not in [x.get("id") for x in t.get("artists", [])] and al.get("album_group") != "appears_on":
                    continue
                res.append({"uri": t["uri"], "name": t["name"],
                            "artists": [x["name"] for x in t.get("artists", [])],
                            "album": al["name"], "album_type": al.get("album_type"),
                            "release_date": al.get("release_date"),
                            "duration_ms": t.get("duration_ms"), "via_artist": name})
    seen, uniq = set(), []
    for t in sorted(res, key=lambda t: t["release_date"], reverse=True):
        if t["uri"] not in seen:
            seen.add(t["uri"]); uniq.append(t)
    if a.output:
        Path(a.output).write_text(json.dumps(uniq, ensure_ascii=False, indent=2))
        out({"artists": len(artists), "tracks": len(uniq), "file": a.output, "stopped": stopped})
    else:
        out({"tracks": uniq, "stopped": stopped})


def cmd_followed_new(a):
    """Tracks added since --since to playlists the user follows but does not own."""
    me = api("GET", "/me")["id"]
    res = []
    for p in paged("/me/playlists"):
        if not p or (p["owner"]["id"] == me and not a.include_mine):
            continue
        try:
            items = fetch_items(p["id"])
        except SystemExit:
            print(f"skip {p['name']}: cannot read", file=sys.stderr); continue
        for t in items:
            if (t.get("added_at") or "") >= a.since and (t.get("release_date") or "") >= (a.released_since or ""):
                t["playlist"] = p["name"]; t["playlist_id"] = p["id"]
                res.append(t)
    if a.output:
        Path(a.output).write_text(json.dumps(res, ensure_ascii=False, indent=2))
        out({"tracks": len(res), "file": a.output,
             "by_playlist": dict(sorted(((n, sum(1 for t in res if t["playlist"] == n)) for n in {t["playlist"] for t in res}), key=lambda x: -x[1]))})
    else:
        out(res)


def main():
    p = argparse.ArgumentParser(prog="spotify")
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("setup", help="first run: save Client ID, install command, log in"); x.add_argument("--client-id"); x.add_argument("--no-browser", action="store_true"); x.set_defaults(f=cmd_setup)
    x = s.add_parser("login"); x.add_argument("--no-browser", action="store_true"); x.set_defaults(f=cmd_login)
    s.add_parser("me").set_defaults(f=cmd_me)
    s.add_parser("playlists").set_defaults(f=cmd_playlists)
    x = s.add_parser("dump", help="ref: playlist id/url/uri or 'liked'"); x.add_argument("ref"); x.add_argument("-o", "--output"); x.set_defaults(f=cmd_dump)
    x = s.add_parser("backup"); x.add_argument("ref"); x.set_defaults(f=cmd_backup)
    x = s.add_parser("set", help="change visibility/name/description"); x.add_argument("playlist"); g = x.add_mutually_exclusive_group(); g.add_argument("--public", action="store_true"); g.add_argument("--private", action="store_true"); x.add_argument("--name"); x.add_argument("--description"); x.set_defaults(f=cmd_set)
    x = s.add_parser("new-releases", help="new releases by artists you have (default: liked)"); x.add_argument("--since", required=True, help="YYYY-MM-DD"); x.add_argument("--from", dest="source", default="liked", help="liked, playlist ref, or dump file"); x.add_argument("--appears-on", action="store_true", help="also compilations/features"); x.add_argument("--pace", type=float, default=1.5, help="seconds between artist requests (Spotify bans fast callers for ~24h)"); x.add_argument("-o", "--output"); x.set_defaults(f=cmd_new_releases)
    x = s.add_parser("followed-new", help="tracks recently added to playlists you follow"); x.add_argument("--since", required=True, help="YYYY-MM-DD"); x.add_argument("--include-mine", action="store_true"); x.add_argument("--released-since", help="also require release date >= this (curators often re-add old tracks)"); x.add_argument("-o", "--output"); x.set_defaults(f=cmd_followed_new)
    x = s.add_parser("restore", help="restore a playlist from a backup file"); x.add_argument("file"); x.set_defaults(f=cmd_restore)
    x = s.add_parser("search"); x.add_argument("query"); x.add_argument("--type", default="track", choices=["track", "artist", "album"]); x.add_argument("--limit", type=int, default=5); x.set_defaults(f=cmd_search)
    x = s.add_parser("artists", help="ids as args or JSON list on stdin"); x.add_argument("ids", nargs="*"); x.set_defaults(f=cmd_artists)
    x = s.add_parser("top"); x.add_argument("type", choices=["tracks", "artists"]); x.add_argument("--range", default="medium_term", choices=["short_term", "medium_term", "long_term"]); x.set_defaults(f=cmd_top)
    x = s.add_parser("create"); x.add_argument("name"); x.add_argument("--description"); x.add_argument("--public", action="store_true"); x.set_defaults(f=cmd_create)
    x = s.add_parser("genres", help="MusicBrainz tags for artists in a dump file"); x.add_argument("dump"); x.add_argument("-o", "--output"); x.set_defaults(f=cmd_genres)
    for n, f in (("add", cmd_add), ("remove", cmd_remove)):
        x = s.add_parser(n); x.add_argument("playlist"); x.add_argument("uris", nargs="*"); x.add_argument("--file", help="file with one uri per line"); x.set_defaults(f=f)
    a = p.parse_args()
    try:
        a.f(a)
    except RateLimited as e:
        die(str(e))


if __name__ == "__main__":
    main()
