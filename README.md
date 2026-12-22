# claude-spotify

A [Claude Code](https://claude.com/claude-code) plugin that lets Claude work with your Spotify library. Ask in plain words:

- *"split my Liked Songs into playlists by genre"*: the playlists are made as copies, Liked Songs stays as it is;
- *"sort my new likes"*: new tracks go into the genre playlists made before;
- *"make a playlist: 90s guitar music, no pop, two hours, for the road"*;
- *"add more tracks like these to my Electro Swing playlist"*;
- *"find duplicates and dead tracks in my playlists"*.

Before Claude changes anything, it shows you the plan and waits for your OK. It also backs up a playlist before editing it.

Not affiliated with Spotify.

---

## Installation

You need:

- **Claude Code** on your own computer (Linux, macOS, or Windows with WSL). The claude.ai web chat won't work, because logging in uses a browser on your machine.
- **Python 3.9 or newer.** Check with `python3 --version`. No extra packages are needed.
- **Spotify Premium.** Spotify lets only Premium accounts create developer apps and use the Web API, so a Free account won't work.

### Step 1. Install the plugin

In Claude Code, run these two commands:

```
/plugin marketplace add inf-ected/claude-spotify
/plugin install spotify@claude-spotify
```

If Claude Code asks, run `/reload-plugins` (or restart it).

### Step 2. Create your own Spotify app (free, about 5 minutes)

Each person uses their own app, and keys are never shared.

1. Go to **https://developer.spotify.com/dashboard** and log in with your normal Spotify account. Accept the developer terms if asked.
2. Click **Create app** and fill in:
   - **App name** and **App description**: anything, e.g. `claude-spotify`;
   - **Redirect URIs**: `http://127.0.0.1:8888/callback`, then click **Add**.
     Type it exactly like this. Spotify does not accept `localhost`.
   - **Which API/SDKs**: tick **Web API**.
3. Tick the terms checkbox and click **Save**.
4. Open your new app, go to **Settings**, and copy the **Client ID** (32 letters and digits).

You do **not** need the **Client secret**. Don't paste it anywhere. If you have already shared it, click **Rotate** to replace it.

### Step 3. Connect Claude to Spotify

In Claude Code, say:

> set up Spotify, my Client ID is `<your Client ID>`

Claude runs `spotify setup`, and your browser opens a Spotify page. Click **Agree**, and you'll see *"Готово, можно закрыть вкладку"* ("Done, you can close the tab").

You can also do it yourself in a terminal:

```
python3 ~/.claude/plugins/cache/claude-spotify/spotify/*/skills/spotify/scripts/spotify.py setup --client-id <your Client ID>
```

Setup also puts a `spotify` command into `~/.local/bin`.

### Step 4. Check it

Ask Claude *"show my Spotify playlists"*, or run `spotify playlists` in a terminal.

### Updating

```
/plugin marketplace update claude-spotify
```

### Removing

1. Run `/plugin uninstall spotify@claude-spotify`.
2. Delete `~/.config/spotify-cli`, `~/.local/share/spotify-cli` and `~/.local/bin/spotify`.
3. Revoke access in your Spotify account under **Account → Manage apps**.

### Troubleshooting

| Problem | Fix |
|---|---|
| `INVALID_CLIENT` in the browser | Wrong Client ID: copy it again from the app's **Settings** |
| `INVALID_CLIENT: Invalid redirect URI` | The redirect URI in the app must be exactly `http://127.0.0.1:8888/callback` |
| `Address already in use` | Something is using port 8888. Close it and run setup again |
| `spotify: command not found` | Add `~/.local/bin` to your `PATH`, or ask Claude, which uses the full path |
| Login page never opened | Copy the link that setup printed into your browser |

---

## Where your data lives

Nothing personal is stored in this repository.

| What | Where |
|---|---|
| Client ID and login token | `~/.config/spotify-cli/` (readable only by you) |
| Playlist backups, genre cache, genre grids | `~/.local/share/spotify-cli/` |

## Limits of the Spotify API

Since late 2024, Spotify no longer gives new apps audio features (tempo, energy and so on), recommendations or related artists, and artist genres come back empty. So genres come from [MusicBrainz](https://musicbrainz.org) tags, Claude's own knowledge, and web search for the rest. Claude can only edit playlists you own. Playlists made by others are read-only.

---

## По-русски

Плагин для Claude Code: разложить «Любимые треки» по жанровым плейлистам (копиями, сами «Любимые» не меняются), собрать плейлист по описанию, найти дубли и мёртвые треки. Перед любым изменением Claude показывает план и ждёт твоего «ок».

**Нужно:** Claude Code на своём компьютере, Python 3.9+ и **Spotify Premium** (с бесплатным аккаунтом Spotify не даёт создать приложение и пользоваться API).

**Установка:**

1. В Claude Code выполни:
   ```
   /plugin marketplace add inf-ected/claude-spotify
   /plugin install spotify@claude-spotify
   ```
2. Создай своё приложение на **https://developer.spotify.com/dashboard**: войди своим Spotify-аккаунтом и нажми **Create app**. Укажи Redirect URI `http://127.0.0.1:8888/callback` (именно `127.0.0.1`, не `localhost`), отметь **Web API** и нажми **Save**. Затем в **Settings** скопируй **Client ID**.
   **Client secret не нужен**, никому его не отправляй.
3. Скажи Claude: «настрой Spotify, мой Client ID: …». Откроется браузер, нажми **Agree**.
4. Проверь: «покажи мои плейлисты в Spotify».
