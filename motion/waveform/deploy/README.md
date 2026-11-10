# Hosted waveform lab

The two labs at `https://dg-devrel-waveform-lab.fly.dev`, public with no sign-in. This is a
temporary copy for sharing with design. `google-signin.md` is parked in case it ever needs to be
limited to `@deepgram.com` accounts.

## How it works

One Caddy container serves the static lab files. There's no app server and no Deepgram key: the
labs only load the sample audio and a saved transcript.

| File | What |
|---|---|
| `../Dockerfile` | The official Caddy image plus the lab files |
| `../fly.toml` | App name, region, machine size, health check |
| `../.dockerignore` | Lists exactly which files ship. Anything new needs a `!` line here |
| `Caddyfile` | The file server, plus `/healthz` for Fly |
| `index.html` | Landing page linking both labs |
| `google-signin.md` | Parked: the swap to Google sign-in, and what to send Security |

## Deploy

```sh
cd motion/waveform
fly apps create dg-devrel-waveform-lab --org deepgram   # first time only
fly deploy --remote-only --ha=false
```

Edit the lab as usual and deploy again. If you add a file the lab loads, add it to the Dockerfile
`COPY` lines and to `.dockerignore`.

## Take it down

`fly apps destroy dg-devrel-waveform-lab`

## Reusing this for another app

Copy `Dockerfile`, `fly.toml`, `.dockerignore` and `deploy/`, change the app name, and swap the
`COPY` lines for that app's files. For an app with its own server, replace `file_server` in the
Caddyfile with `reverse_proxy 127.0.0.1:<port>`.
