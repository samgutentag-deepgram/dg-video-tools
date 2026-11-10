# The hosted template gallery: Caddy serves the gallery page with its MP4 previews and stills.
# deploy.sh stages the files; the ProRes MOV masters (13 GB) stay local.
FROM caddy:2.11.7-alpine

COPY Caddyfile /etc/caddy/Caddyfile
COPY site /srv
