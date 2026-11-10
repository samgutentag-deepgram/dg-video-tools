# The hosted waveform lab: Caddy serves the static lab files, public, no sign-in.
FROM caddy:2.11.7-alpine

COPY deploy/Caddyfile /etc/caddy/Caddyfile
COPY deploy/index.html demo.html transcript-demo.html /srv/
COPY dg-waveform.js dg-transcript.js dg-materials.js lab-help.js /srv/
COPY samples /srv/samples
