# Developer guide — building a card on this integration

Scope: a Lovelace card that does **live view, playback and download**. That is
what `frontend/hikvision-nvr-card.js` does; this sheet is the short version of
how. Full endpoint reference: [API.md](API.md).

## What a card actually needs

Five calls. Everything else in API.md is for automations and outside clients.

| Step | Call | Used for |
|---|---|---|
| 1. Discover | `GET devices` | NVR id, channel list, names |
| 2. Tiles | `GET {dev}/{ch}/snapshot` | thumbnail per channel, refresh on a timer |
| 3. Live | `GET {dev}/{ch}/live` → `hls_url` | live stage |
| 4. Timeline | `GET {dev}/{ch}/timeline?start=&end=` | scrubber blocks |
| 5. Playback | `GET {dev}/{ch}/playback?start=&end=` → `mp4_url`, `download_url` | play + save |

All paths are under `/api/hikvision_nvr/`. `{dev}` is the NVR serial from
`/devices` (host or entry title also work). `{ch}` is the NVR channel number
(1-8), not the ISAPI id.

## Calling from a card

Inside a card you already have `hass`, so use it — no token handling, no base
URL:

```js
const { devices } = await hass.callApi("GET", "hikvision_nvr/devices");
```

## The one rule: `<img>` and `<video>` need signed paths

Media elements cannot send an `Authorization` header. Sign the path over the
WebSocket API and use the result **exactly as returned**:

```js
const { path } = await hass.callWS({
  type: "auth/sign_path",
  path: `/api/hikvision_nvr/${dev}/${ch}/snapshot`,
  expires: 3600,
});
img.src = path;
```

Three things that will bite you:

- **Never append a query parameter** — not a cache-buster, not `&_=`.
  `sign_path` signs an *empty* parameter list, so any extra arg invalidates the
  signature. Home Assistant logs each rejection as a failed login and will
  IP-ban the browser. Every signed path is unique anyway (its JWT carries an
  issued-at), so a cache-buster is pointless.
- **Use a long `expires` (an hour).** A backgrounded tab has its timers
  throttled; a short expiry means it wakes up and requests a dead URL — see
  above re: bans.
- **A path signed before an HA restart is rejected.** Re-sign on error rather
  than retrying the same URL.

## Live

```js
const { hls_url } = await hass.callApi(
  "GET", `hikvision_nvr/${dev}/${ch}/live?stream=1`);
```

`hls_url` carries its own token in the path — feed it straight to `hls.js` or a
`<video>` on Safari, no signing. Streams are reference-counted and torn down 5
minutes after the last request, so re-calling `/live` for the same channel is
free. `stream=1` is the main stream, `2` the sub stream.

## Playback

```js
const data = await hass.callApi("GET",
  `hikvision_nvr/${dev}/${ch}/playback` +
  `?start=${encodeURIComponent(from.toISOString())}` +
  `&end=${encodeURIComponent(to.toISOString())}`);
```

**Play `data.mp4_url`, not `hls_url`.** These recordings often carry a G.722.1
audio track that crashes Home Assistant's HLS worker and stalls at 0:00. The
MP4 is remuxed by ffmpeg on the fly: it plays in a bare `<video>`, seeks
natively, starts sooner — and drops audio. Sign it, then set `video.src`.

- **Seeking = calling `playback` again** with a new `start`. Re-asking for a
  range that is already playing reuses the stream, which is what makes
  scrubbing feel instant.
- **Ask for a short window, not the whole block.** The card requests ~10
  minutes: ffmpeg starts sooner, and seeking away does not leave a long remux
  running behind you.
- Max span 6 hours; `start`/`end` are ISO 8601 or Unix seconds.

Also expect `video.play()` to reject in a background tab — Chrome pauses muted
video-only media to save power. Swallow it.

## Download

`playback` returns `download_url` alongside `mp4_url`. They are different
endpoints on purpose: playback reads the NVR's playback RTSP and starts at the
exact second asked for, while the download pulls whole segments from the NVR's
bulk endpoint at network speed (60 s of video in ~4.5 s) and trims — so it
snaps to a keyframe, ±1 GOP.

`download_url` puts its times **in the path** precisely so it can be signed:

```js
const { path } = await hass.callWS({
  type: "auth/sign_path", path: downloadUrl, expires: 3600 });
const a = document.createElement("a");
a.href = hass.hassUrl ? hass.hassUrl(path) : path;
a.download = "garage_20260810_031400.mp4";   // same-origin, so this is honoured
a.click();
```

Max span 2 hours.

## Housekeeping

- Stop the snapshot timer when the card is disconnected or hidden — nothing
  else throttles it.
- Key channels off `id` from `/devices`; `entity_id` there is best-effort.
- Errors come back with a `message` body: `400` bad parameter, `401` bad token,
  `404` unknown NVR/channel, `502` the NVR refused or timed out.
