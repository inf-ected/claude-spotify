---
name: spotify
description: Use when the user wants anything done with their Spotify library — tidy or dedupe playlists, split Liked Songs or a big playlist into genre playlists, sort new likes into existing genre playlists, build a new playlist from a brief ("90s guitar, no pop, 2 hours, for the road"), make a "smart shuffle" playlist, or look up what is in a playlist. Also when they ask to set up or log in to Spotify for Claude.
---

# Spotify

A local CLI, `spotify`, talks to the Spotify Web API for the user. It prints JSON.
Script: `scripts/spotify.py` next to this file. After setup it is on PATH as `spotify`.

## First run

If `spotify me` fails with "no config" or "not logged in", or `spotify` is not found:

1. The user needs Spotify Premium (Spotify allows developer apps and Web API only for Premium) and their own Spotify app (5 min). Walk them through it:
   - https://developer.spotify.com/dashboard → log in with their Spotify account → **Create app**
   - Redirect URI: `http://127.0.0.1:8888/callback` (exactly; `localhost` is rejected) → **Add**
   - API: tick **Web API** → agree → **Save** → **Settings** → copy **Client ID**
   - They must NOT send the Client secret: PKCE does not need it. If they do, tell them to rotate it.
2. Run `python3 <this skill dir>/scripts/spotify.py setup --client-id <ID>`, in the background if your tool can:
   it waits up to 5 min for the browser consent. Tell the user to click **Agree**.
3. Check with `spotify me` and `spotify playlists`.

## Commands

| Command | Does |
|---|---|
| `spotify me` | profile and `login_expires` (Spotify ends a login 6 months after it is made; on a `warning` or a "login expired" error, run `spotify login` in the background and ask the user to click Agree) |
| `spotify playlists` | all playlists the user has: id, name, tracks, `mine` |
| `spotify dump <ref> [-o file]` | tracks of a playlist; `<ref>` = id, URL, URI or `liked` |
| `spotify backup <ref>` | dump to `~/.local/share/spotify-cli/backups/` with timestamp |
| `spotify set <playlist> [--public\|--private] [--name ..] [--description ..]` | change visibility, rename; make public only when the user asks (e.g. to share) |
| `spotify restore <backupfile>` | put a playlist back to a backup (saves the current state first); confirm with the user before running |
| `spotify search "<q>" [--type track\|artist\|album] [--limit N]` | catalog search (field filters work: `artist:X track:Y year:1995`) |
| `spotify artists <id...>` | artist objects (genres are usually empty now, see below) |
| `spotify genres <dumpfile> -o out.json` | MusicBrainz tags per artist; cached, ~1 s per new artist; run in background |
| `spotify new-releases --since YYYY-MM-DD [--from liked\|<playlist>\|<dump>] [--appears-on] -o new.json` | releases since a date by every artist in the list; one request per artist, paced 1.5 s (about 8 min per 300 artists), cached per day, resumes after a stop; run in background. If output has `stopped` (quota exceeded or a long rate limit), tell the user when it can continue and stop: do not retry |
| `spotify followed-new --since YYYY-MM-DD --released-since YYYY-MM-DD -o fol.json` | tracks recently added to playlists the user follows (curators re-add old hits, so keep `--released-since`) |
| `spotify top tracks\|artists [--range short_term\|medium_term\|long_term]` | user's top |
| `spotify create "<name>" [--description ..] [--public]` | new playlist (private by default) |
| `spotify add <playlist> <uri...> [--file uris.txt]` | append, in the given order |
| `spotify remove <playlist> <uri...> [--file uris.txt]` | remove all occurrences |

Keep working files (dumps, plans) in the session scratchpad, not in the repo.

## What the API cannot do (do not try)

As of Dec 2026, Personal tier (formerly Development Mode):
- No audio features, no recommendations, no related artists.
- No artist top tracks, no "new releases" browse, no categories, no other users' profiles or playlist lists. Spotify's own editorial playlists are not readable.
- Artist `genres`, `popularity` and `followers`, track and album `popularity` are gone.
- Search returns at most 10 results per request.
- Other people's playlists can be read but not changed. "Deleting" a playlist is only unfollowing: tell the user to delete it in the app.

## Quota

Personal apps share one request quota per Spotify developer account. The quota size is not published, and running out can block an endpoint for about a day. "Get several" requests still count one unit per item. So:
- Reuse dumps and caches from the scratchpad instead of fetching again in the same session.
- Do not run a per-artist pass (`new-releases`) over the whole library unless the task needs it. Narrow it with `--from <playlist>`.
- On a `quota exceeded` or `stopped`, stop and tell the user. Never loop to retry.

## Genres

Classify per artist, in this order:
1. `spotify genres` (MusicBrainz tags).
2. Your own knowledge of the artist and track.
3. Web search only for artists still unknown after 1 and 2 — few, not the whole list.
Mark the confidence; put unknowns in a "check" bucket instead of guessing silently.

## Rules

- **Plan, then confirm, then write.** Before any create/add/remove show the plan: playlist names, track counts, a few example tracks each. Write only after the user says yes to that plan.
- **Backup first.** `spotify backup <ref>` before changing any existing playlist.
- **Copy, don't move.** Splitting Liked Songs or a big playlist creates new playlists; the source stays unchanged unless the user explicitly asks to remove from it. Liked Songs is often a deliberate "roulette" — never empty it.
- New playlists are private unless the user asks otherwise.
- After writing, verify with `dump` and report the counts and links.

## Workflows

**Split a big list by genre.** dump → genres (background) → classify → propose a grid of 6–15 playlists with counts (merge buckets under ~10 tracks, split ones over ~150) → user edits → create + add → verify. Record the grid (playlist ids and rules) in `~/.local/share/spotify-cli/grids/<source>.json` so new tracks can be sorted later.

**Sort new likes.** Read the grid file, dump liked, take tracks not in any grid playlist, classify, show the plan, add.

**Fresh playlist (new releases, "what's hot").** Read `references/sources.md` first. Run `new-releases` and `followed-new` (in the background) and web-search 2–4 genre sources from the table at the same time. Merge, resolve the external picks with `search`, keep only `release_date` in the window, drop sets/mixes longer than about 7 min, dedupe against the target playlist. Group the list by month, list sources as links, then confirm and create.

**Playlist from a brief.** Ask only what is missing (length, era, vocals or not, languages, what to avoid). Draft a track list from your knowledge (+ the user's top/liked for taste), resolve each with `search` (`artist:"X" track:"Y"`), drop non-matches and report them, check total duration, show, then create.

**Tidy.** Duplicates (same artist + title modulo "Remastered"/"- 2011 Version", or same ISRC-like name/duration), unplayable tracks (`is_playable: false`), tracks in several of the user's playlists. Report first, change only what the user picks.

**Smart shuffle.** New playlist from a source list ordered so adjacent tracks differ in genre and artist (Spotify's own shuffle clusters).
