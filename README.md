# claude-spotify

A Claude Code plugin that lets Claude work with your Spotify library:

- split Liked Songs (or any big playlist) into genre playlists — as copies, the source stays intact;
- sort new likes into those playlists later;
- build a playlist from a brief: *"90s guitar music, no pop, two hours, for the road"*;
- find duplicates and unplayable tracks;
- "smart shuffle": a playlist where neighbouring tracks differ in genre.

Claude always shows the plan and waits for your OK before changing anything, and backs up a playlist before editing it.

Not affiliated with Spotify.

## Requirements

- [Claude Code](https://claude.com/claude-code) on your own computer (Linux, macOS, Windows/WSL)
- Python 3.9+ (no packages needed)
- A Spotify account

## Install

In Claude Code:

```
/plugin marketplace add inf-ected/claude-spotify
/plugin install spotify@claude-spotify
```

Then just ask: *"set up Spotify"*. Claude walks you through the steps below.

## Your own Spotify app (5 minutes, free)

Each user registers their own app — keys are not shared.

1. Open https://developer.spotify.com/dashboard and log in with your Spotify account.
2. **Create app**. Name and description: anything.
3. **Redirect URIs**: `http://127.0.0.1:8888/callback` → **Add**. (Exactly this; `localhost` is not accepted.)
4. Tick **Web API**, accept the terms, **Save**.
5. Open the app → **Settings** → copy the **Client ID** and give it to Claude.
   You do **not** need the Client secret — don't share it.

Claude then runs `spotify setup`, your browser opens, you click **Agree**. Done.

To revoke access later: Spotify account settings → **Manage apps**.

## Where your data lives

Nothing personal is stored in this repo.

| What | Where |
|---|---|
| Client ID, login token | `~/.config/spotify-cli/` (mode 600) |
| playlist backups, genre cache, genre grids | `~/.local/share/spotify-cli/` |

## Limits of the Spotify API

Since late 2024 Spotify no longer gives new apps audio features (tempo, energy…), recommendations or related artists, and artist genres come back empty. Genres are taken from [MusicBrainz](https://musicbrainz.org) tags plus Claude's own knowledge, and web search for the rest. You can only edit playlists you own.

---

## По-русски коротко

Плагин для Claude Code: разобрать «Любимые треки» по жанровым плейлистам (копиями, оригинал не трогается), собрать плейлист по описанию, найти дубли. Установка — две команды выше, потом скажи Claude «настрой Spotify». Нужно своё приложение в Spotify Developer Dashboard (бесплатно, 5 минут, шаги выше): Claude нужен только **Client ID**, секрет не нужен и его не надо никому отправлять.
