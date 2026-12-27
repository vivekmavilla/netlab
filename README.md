# netlab: watch a firewall block a site, then watch a tunnel beat it

A tiny, self-contained "internet" that runs entirely on your own laptop. It
recreates what a blocked WiFi actually does to a website, so you can see every
step with your own eyes. One Python file, no accounts, no servers to rent, and
it never touches any real network.

It started as a real investigation. On a cafe WiFi, YouTube would not load but
Google would. Using only `curl` and `dig`, the block turned out to be neither a
DNS trick nor name filtering: the firewall was dropping traffic to YouTube's
**IP addresses**, taken from a list of site names. Google sat on the same
address ranges at different numbers and sailed through. netlab rebuilds that
exact setup so anyone can reproduce it safely.

## The idea in one picture

```
  Blocked, the normal way:
    laptop ---> firewall ---> YouTube
                   |
                   x  firewall sees YouTube's address on its block list, drops it

  Through the tunnel:
    laptop ---> firewall ---> tunnel ---> YouTube
                   |             |
                   ok            unwraps the sealed address and fetches it
    firewall sees only the tunnel's address, which is not on the list
```

A tunnel does not hide the address. It wraps the real request inside another one
addressed somewhere the firewall allows. The firewall reads only the outer
address. This is how every VPN works.

## The cast

Everything runs on `127.0.0.1` (your own machine). Each piece gets its own port,
and a port plays the part of a street address.

| Piece | Port | Role |
| --- | --- | --- |
| YouTube | 9001 | The site the firewall blocks |
| Google | 9002 | A site the firewall allows |
| Firewall | 8888 | Your only way out, like a cafe router |
| Tunnel | 9100 | A server whose address the firewall does not block |

## Run it

    python3 lab.py

It starts the four servers and runs three tests: Google loads, YouTube is
blocked, and YouTube through the tunnel loads. Leave it running and try the same
thing by hand in another terminal window:

    # YouTube, straight at its address: blocked
    curl -s "http://127.0.0.1:8888/send?to=9001"

    # Google, through the same firewall: allowed
    curl -s "http://127.0.0.1:8888/send?to=9002"

    # YouTube through the tunnel, its address sealed so the firewall cannot read it
    curl -s "http://127.0.0.1:8888/send?to=9100" -H "X-Wrapped: $(printf 9001 | base64)"

Needs only Python 3, which macOS and Linux already have.

## What each test proves

1. The firewall decides purely by address, not by the site's name.
2. The block happens before any content is exchanged.
3. Wrapping the address lets the request through, because the firewall only ever
   sees the tunnel it is allowed to reach.

## Honest limits

This is a teaching model, not a real VPN.

- The "encryption" is base64, which only stands in for the real thing so you can
  watch the address get sealed and opened.
- A real tunnel needs a server that sits outside the blocked network. On one
  machine there is no "outside," so the tunnel here is a stand-in.
- Real firewalls also spot tunnels by their traffic pattern or by blocking known
  tunnel addresses. That back-and-forth is a whole field of its own.

## Please use it on your own network

netlab runs only on your own laptop and is meant for learning how blocks and
tunnels work. Getting around a block on a network you do not own, such as an
employer's or a cafe's, can break their rules even when the trick runs on your
side. Build the firewall, then beat your own firewall. That is the fun part.

## License

MIT
