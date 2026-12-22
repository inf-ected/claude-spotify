# claude-spotify

A [Claude Code](https://claude.com/claude-code) plugin that lets Claude work with your Spotify library. The same skill also works in [Cursor](https://cursor.com): see [Cursor](#cursor). Ask in plain words:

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

Your app will be on Spotify's free **Personal** tier. It works for you and up to 5 people you add in the app's User Management, so each friend should create their own app. Spotify ends a login 6 months after it is made. Claude will then ask you to log in again, which takes one click.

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
| `login expired or revoked` | Spotify ends a login after 6 months. Run `spotify login` (or ask Claude) and click Agree |
| `quota exceeded` or `stopped` in output | Spotify's request quota for your developer account has run out. Try again after the time shown, usually within a day |

### Cursor

The same skill works in [Cursor](https://cursor.com): Cursor loads skills from `~/.agents/skills/`.

1. Get the repository and link the skill:
   ```
   git clone https://github.com/inf-ected/claude-spotify ~/claude-spotify
   mkdir -p ~/.agents/skills && ln -s ~/claude-spotify/skills/spotify ~/.agents/skills/spotify
   ```
2. Create your Spotify app as in [Step 2](#step-2-create-your-own-spotify-app-free-about-5-minutes).
3. Open a **new** agent chat in Cursor (local, not a cloud agent) and say *"set up Spotify, my Client ID is `<your Client ID>`"*. Then click **Agree** in the browser. If Cursor asks to run a terminal command, allow it.

To check, ask the agent *"list your skills with paths"*: it should show `~/.agents/skills/spotify/SKILL.md`. To update, run `git -C ~/claude-spotify pull`. To remove, delete the link and the folder, then follow steps 2–3 of [Removing](#removing).

Cloud agents in Cursor run on a remote machine, so they can't see this skill or log in to your Spotify.

Your login and data are shared: if you set it up in Claude Code already, Cursor uses the same `~/.config/spotify-cli`.

---

## Examples

These are real requests from the first sessions with the plugin, with what Claude did. You can ask in any language.

### Split Liked Songs by genre

> split my Liked Songs into genre playlists

1. Claude reads all your liked tracks (366 in the first test), looks up artist tags in MusicBrainz, and fills the gaps from its own knowledge.
2. It proposes a grid of playlists, each with a track count and examples:

   | Playlist | Tracks |
   |---|---|
   | Neoclassical & Piano | 86 |
   | String Rock & Covers | 61 |
   | Epic & Trailer Music | 37 |
   | Drum & Bass | 35 |
   | … 8 more | … |

3. It points out what is unclear ("should Apocalyptica go to Strings or Metal?") and waits for your edits.
4. After your OK, it creates the playlists, checks every track count, and keeps the grid so it can sort future likes.

Liked Songs stays as it is. If you like it as a random mix of everything, you still have it.

### Sort new likes later

> sort my new likes

Claude takes only the tracks that aren't in any genre playlist yet, shows where each one would go, and adds them after your OK.

### Grow a playlist that came out too small

> my Electro Swing playlist is too thin, suggest tracks with the same vibe

Claude drafts about 30 tracks (Parov Stelar, Caravan Palace, Caro Emerald, Diablo Swing Orchestra…). It checks each one in Spotify, drops those it can't find, and tells you which ones they were. It also marks the borderline picks ("Big Bad Voodoo Daddy is swing revival, no electronics: keep it?"). Before adding, it backs up the playlist.

### Fresh releases, using web search

> use web search and make me a drum and bass playlist: new releases and must-have tracks of the last six months. Not long boring mixes, something fun, acid and energetic

1. Claude reads year-end charts and label news.
2. It finds each track in Spotify and keeps only the ones released in the last six months, plus a few big hits from earlier in the year.
3. It drops DJ sets and long mixes by duration, and leaves out liquid tracks as too calm.
4. It shows the list grouped by month, with sources. After your OK, it creates the playlist: 46 tracks, about 3 hours.

### What's new from my artists

> what came out this month from the artists I like? And what's new in the playlists I follow?

Claude checks new releases by every artist in your Liked Songs and new tracks in playlists you follow, skipping old hits that curators re-added. For outside tips it uses a built-in list of sources per genre ([`references/sources.md`](skills/spotify/references/sources.md)): Beatport, UKF and label news for DnB, Bandcamp Daily and A Closer Listen for modern classical, Angry Metal Guy for metal, the Transglobal World Music Chart for folk, and more.

### A playlist from a brief

> make a playlist: 90s guitar music, no pop, about two hours, for the road

Claude asks only for what's missing (vocals? languages? anything to avoid?), drafts a track list, checks every track in Spotify and the total length, then shows it to you before creating anything.

### Tidy up

> find duplicates and unplayable tracks in my playlists

Claude only reports what it found (the same song from different albums, remasters, tracks that are greyed out in your country). It removes only what you pick.

### Smart shuffle

> make a shuffled copy of my Liked Songs where neighbouring tracks are never the same genre

Spotify's own shuffle tends to play similar tracks in a row. This one spreads genres and artists apart.

### Undo

> undo the last change to my Electro Swing playlist

Before every edit, Claude saves a copy of the playlist in `~/.local/share/spotify-cli/backups/`, and `spotify restore` puts that track list back. The state before the restore is saved too, so an undo can be undone. Liked Songs is never changed, so it never needs restoring.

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

**Нужно:** Claude Code на своём компьютере, Python 3.9+ и **Spotify Premium** (с бесплатным аккаунтом Spotify не даёт создать приложение и пользоваться API). Приложение будет на бесплатном уровне Personal: им пользуешься ты и до 5 человек, которых ты добавишь в User Management. Поэтому друзьям лучше создать каждому своё. Вход действует 6 месяцев, потом Claude попросит войти заново.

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

**Cursor:** навык работает и там. Выполни `git clone https://github.com/inf-ected/claude-spotify ~/claude-spotify && mkdir -p ~/.agents/skills && ln -s ~/claude-spotify/skills/spotify ~/.agents/skills/spotify`, открой новый локальный (не облачный) чат агента и дальше делай шаги 2–4. Вход и данные у Claude Code и Cursor общие.

**Примеры запросов:**

- «разложи мои любимые треки по жанровым плейлистам»: Claude предложит сетку с количеством треков и создаст плейлисты только после твоего «ок»;
- «досортируй новые лайки»;
- «электросвинг получился тощим, предложи треки похожие по вайбу»;
- «используй веб-поиск и собери плейлист драм-н-бейса: новинки и маст-треки за полгода, без унылых сетов, что-то кислотное и зажигательное»;
- «что нового вышло за месяц у моих исполнителей и в плейлистах, на которые я подписан?»;
- «собери плейлист: гитарное 90-х, без попсы, часа на два, в дорогу»;
- «найди дубли и недоступные треки в моих плейлистах»;
- «откати последнее изменение в плейлисте „Электросвинг“».
