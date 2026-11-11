[0:00 · to camera · vertical framing]
want to know how slow an api call really is? one curl flag.

[0:05 · screen · terminal, big font]
it's dash w, for write out.

[0:07 · PLAY · curl -o /dev/null -s -w '%{time_starttransfer}\n' https://example.com]

[0:11 · code card]
that number is time to first byte, in seconds. it's when your user stops waiting on a blank screen. run it a few times, because the first call always pays for the handshake.

[0:25 · to camera]
that's it, just one flag. follow for more small ones like this.
