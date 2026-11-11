[0:00 · screen · terminal]
you don't need a monitoring tool to know how slow an api call is. curl already tells you.

[0:08 · screen · terminal]
the flag is dash w, write out. you give it a format string, and curl fills in the timings after the request finishes.

[0:15 · PLAY · curl -o /dev/null -s -w '%{time_total}\n' https://example.com]

[0:19 · pop-over: terminal one-liner]
dash o dev null throws the body away, dash s keeps it quiet, and what's left is one number. that's the total time, in seconds. every variable is on the man page.

[0:35 · b-roll · word board, no footage]
total is the sum of a few steps. first the name lookup, that's DNS. then the connection, and the TLS handshake if it's https. then the server thinks, and the first byte comes back. that first byte is the one I care about most, because that's when your user stops staring at nothing. then the rest of the body, and you're done.

[1:00 · PLAY · curl -o /dev/null -s -w 'dns %{time_namelookup}\nfirst byte %{time_starttransfer}\ntotal %{time_total}\n' https://example.com · screen · terminal]
run it twice and watch it change.

[1:02 · big number]
the first call took about four tenths of a second. the second one, about a tenth.

[1:07 · before and after: cold, warm]
it's the same request to the same server. the difference is everything the first call had to set up.

[1:22 · to camera]
here's the gotcha: never trust one run.

[1:24 · pop-over: warning]
the first call pays for DNS and the handshake. run it five times and look at the middle one.

[1:34 · to camera]
with one flag, you know where the time goes. the format file I use is linked below.
