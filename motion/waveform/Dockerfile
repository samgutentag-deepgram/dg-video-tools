# The hosted waveform page: Caddy serves the static visualizer page, public, no sign-in.
FROM caddy:2.11.7-alpine

COPY deploy/Caddyfile /etc/caddy/Caddyfile
COPY visualizer.html /srv/index.html
COPY dg-waveform.js /srv/
COPY samples /srv/samples
