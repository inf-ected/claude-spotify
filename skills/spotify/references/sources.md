# Where to find new music

Read this when the user asks for fresh tracks, new releases, "what's hot", a year/month list, or wants to grow a playlist with recent music.

## Order of sources

1. **Inside Spotify. Start here: the taste is already proven, and no site can refuse the request.**
   - `spotify new-releases --since <date> -o new.json`: new releases by the artists in Liked Songs, or `--from <playlist|dump>` to use another list. It is one request per artist, paced (about 8 min per 300 artists), so run it in the background. If it reports `stopped` (Spotify's day-long rate limit), use the partial result and rerun tomorrow: finished artists are cached.
   - `spotify followed-new --since <date> --released-since <date> -o fol.json`: tracks recently added to playlists the user follows. Always pass `--released-since`: curators often re-upload whole playlists, so old hits show up as "added this week".
   - Spotify's own editorial playlists (New Music Friday, Release Radar) are closed to dev-mode apps, so don't try them. Public playlists by users and curators work.
2. **Outside: 2–4 sources from the table below for the genre.** Use web search first. Fetch a page directly only when you have its exact URL. Year-end and monthly lists give the best signal.
3. **Then resolve and filter**, as in the "Fresh playlist" workflow in SKILL.md.

## By genre

Sites marked ⚠ often refuse automated fetches: use web search snippets, or another source.

| Genre | Sources |
|---|---|
| Drum & bass (neuro, jump up, dancefloor) | Beatport DnB Top 100 and monthly "Best New Drum & Bass" (beatport.com/bnt-dnb) · UKF (ukf.com) · Kmag (kmag.co.uk) · EDM Identity (edmidentity.com) · bestdrumandbass.com (DJs' year-end lists) · DNB Allstars · Drum&BassArena Awards · Let It Roll monthly news · labels: Eatbrain, Neuropunk, Neuroheadz, Blackout, Vision, Evolution Chamber, Hospital, Critical, RAM, Viper, Liquicity |
| Bass, dubstep, EDM | UKF · Dancing Astronaut · EDM.com · EDM Identity · DJ Mag (djmag.com) · Mixmag (mixmag.net) · Beatport genre charts |
| Techno, house | Resident Advisor (ra.co) · DJ Mag · Mixmag · Beatport Techno / House Top 100 |
| Modern classical, neoclassical, piano | Bandcamp Daily (daily.bandcamp.com; contemporary classical column) · A Closer Listen (acloserlisten.com) · Headphone Commute (headphonecommute.com) · labels: Mercury KX, Deutsche Grammophon, 7K!, Decca, Erased Tapes, 1631 Recordings |
| Strings crossover, cello and violin covers | new releases by the artists the user already has (Break of Reality, Apocalyptica, GnuS Cello, Lindsey Stirling…) via `new-releases`. The press barely covers this niche |
| Epic, trailer, game and film music | Film Music Reporter (filmmusicreporter.com) · Video Game Music Online (vgmonline.net) · labels: Two Steps from Hell, Audiomachine, Position Music, Brand X Music |
| Metal | Angry Metal Guy (angrymetalguy.com) · Metal Injection (metalinjection.net) · MetalSucks · Decibel · Metal Hammer · Bandcamp Daily "Best Metal" (monthly) · Metal Archives upcoming releases (metal-archives.com) ⚠ |
| Rock, indie, anything | Album of the Year (albumoftheyear.org; collects year-end lists from many outlets) · RateYourMusic charts by genre and year ⚠ · Pitchfork · Stereogum |
| Folk, world, ethno, pagan folk | Transglobal World Music Chart (monthly critics' chart) · Songlines · Folk Radio UK (folkradio.co.uk) · Bandcamp Daily |
| Russian and Ukrainian | The Flow · Афиша Daily · «Холодильник» (Russian indie) · Yandex Music charts |
| Electro swing | labels: Freshly Squeezed Music, Wagram (Electro Swing compilations) · Electro Swing Revolution |
| French, Latin | SNEP charts (France) · Billboard Latin |

## Notes

- Tie every external pick to a source. In the plan shown to the user, list the sources as links.
- A list without dates is not proof that a track is new. The date that counts is `release_date` from `spotify search`.
- Drop compilations, "Album Mix" or "Continuous Mix" items, and tracks longer than about 7 minutes unless the user wants sets.
- The user's taste (keep, avoid) lives in Claude's memory, not in this file.
