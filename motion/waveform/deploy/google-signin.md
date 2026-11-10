# Swapping the password for Google sign-in

Once Security (#team-authorization) sends a Google OAuth client, replace Caddy with oauth2-proxy.
It serves the same static files itself and only lets in `@deepgram.com` accounts.

Dockerfile:

```dockerfile
FROM quay.io/oauth2-proxy/oauth2-proxy:v7.15.5
# Distroless image: Go only knows its built-in MIME types, so mp3 needs this.
COPY deploy/mime.types /etc/mime.types
COPY deploy/index.html demo.html transcript-demo.html /srv/www/
COPY dg-waveform.js dg-transcript.js dg-materials.js lab-help.js /srv/www/
COPY samples /srv/www/samples
```

`deploy/mime.types`:

```
audio/mpeg mp3
application/json json
text/javascript js
text/html html
```

In `fly.toml`, add this block and change the check path to `/ping` (oauth2-proxy answers it without sign-in):

```toml
[env]
  OAUTH2_PROXY_PROVIDER = 'google'
  OAUTH2_PROXY_EMAIL_DOMAINS = 'deepgram.com'
  OAUTH2_PROXY_UPSTREAMS = 'file:///srv/www/#/'
  OAUTH2_PROXY_HTTP_ADDRESS = '0.0.0.0:8080'
  OAUTH2_PROXY_REDIRECT_URL = 'https://dg-devrel-waveform-lab.fly.dev/oauth2/callback'
  OAUTH2_PROXY_REVERSE_PROXY = 'true'
  OAUTH2_PROXY_COOKIE_SECURE = 'true'
  OAUTH2_PROXY_SKIP_PROVIDER_BUTTON = 'true'
```

Secrets, then deploy and drop the old password:

```sh
fly secrets set --stage \
  OAUTH2_PROXY_CLIENT_ID=... \
  OAUTH2_PROXY_CLIENT_SECRET=... \
  OAUTH2_PROXY_COOKIE_SECRET="$(python3 -c 'import os,base64;print(base64.urlsafe_b64encode(os.urandom(32)).decode())')"
fly deploy
fly secrets unset LAB_USER LAB_PASSWORD_HASH
```

What to send Security: app name, what it does, the data it can reach (here: public sample audio
only, no key, no customer data), the owner, who gets access (anyone @deepgram.com), and the
redirect URI `https://dg-devrel-waveform-lab.fly.dev/oauth2/callback`.
