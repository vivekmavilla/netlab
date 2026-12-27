#!/usr/bin/env python3
"""
netlab: a tiny internet on your own laptop.

It recreates the exact situation from a cafe that blocks YouTube, so you can
watch a firewall block a site by its ADDRESS and then watch a tunnel get past
it. Nothing here touches any real network. Every piece runs on 127.0.0.1
(your own machine) on its own port, and a port stands in for a street address.

The cast, matching a real investigation of a cafe firewall:
  - "YouTube"  at port 9001   (the firewall blocks this address)
  - "Google"   at port 9002   (the firewall leaves this address open)
  - Firewall   at port 8888   (your only way out, like the cafe router)
  - Tunnel     at port 9100   (a server whose address the firewall does not block)

Run:  python3 lab.py
Leave it open, then try the curl commands it prints in another window.
"""

import base64
import threading
import time
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

HOST = "127.0.0.1"
YOUTUBE, GOOGLE, FIREWALL, TUNNEL = 9001, 9002, 8888, 9100

# The firewall's block list. Like the cafe, it is a set of ADDRESSES. It says
# nothing about the site's name. (We use ports here because everything shares
# the 127.0.0.1 address; a port plays the part of a street address.)
BLOCKED = {YOUTUBE}

def log(where, msg): print(f"  [{where:8}] {msg}", flush=True)

# --------------------------------------------------------------- the sites ---
class Site(BaseHTTPRequestHandler):
    NAME = "site"
    def do_GET(self):
        body = f"<h1>{self.NAME}</h1><p>You reached {self.NAME}.</p>"
        self.send_response(200); self.send_header("Content-Type","text/html"); self.end_headers()
        self.wfile.write(body.encode())
    def log_message(self, *a): pass
class YouTube(Site): NAME = "YouTube  (the blocked site)"
class Google(Site):  NAME = "Google  (the allowed site)"

# ----------------------------------------------------------- the firewall ---
# Your only way out. Every request names the address it wants (?to=PORT),
# the way every real packet carries a destination. The firewall allows or
# drops based on that address alone.
class Firewall(BaseHTTPRequestHandler):
    def do_GET(self):
        q = parse_qs(urlparse(self.path).query)
        to = int(q.get("to", [0])[0])
        wrapped = self.headers.get("X-Wrapped")
        if to in BLOCKED:
            log("firewall", f"DROP  -> :{to}   (that address is on the block list)")
            self.send_response(403); self.end_headers()
            self.wfile.write(b"Blocked by the firewall: that address is not allowed here.")
            return
        log("firewall", f"ALLOW -> :{to}")
        try:
            req = urllib.request.Request(f"http://{HOST}:{to}/")
            if wrapped: req.add_header("X-Wrapped", wrapped)  # carry the sealed packet on untouched
            data = urllib.request.urlopen(req, timeout=5).read()
            self.send_response(200); self.send_header("Content-Type","text/html"); self.end_headers()
            self.wfile.write(data)
        except Exception as e:
            self.send_response(502); self.end_headers(); self.wfile.write(str(e).encode())
    def log_message(self, *a): pass

# ------------------------------------------------------------- the tunnel ---
# A server the firewall does NOT block. It opens the sealed packet, finds the
# real address hidden inside, fetches it, and hands the answer back. The
# base64 here stands in for encryption: the firewall cannot read it.
class Tunnel(BaseHTTPRequestHandler):
    def do_GET(self):
        wrapped = self.headers.get("X-Wrapped","")
        try: real = int(base64.b64decode(wrapped).decode())
        except Exception:
            self.send_response(400); self.end_headers(); return
        log("tunnel", f"unwrapped the sealed packet -> real address is :{real}, fetching it")
        try:
            data = urllib.request.urlopen(f"http://{HOST}:{real}/", timeout=5).read()
            self.send_response(200); self.send_header("Content-Type","text/html"); self.end_headers()
            self.wfile.write(data)
        except Exception as e:
            self.send_response(502); self.end_headers(); self.wfile.write(str(e).encode())
    def log_message(self, *a): pass

def serve(handler, port):
    s = ThreadingHTTPServer((HOST, port), handler)
    threading.Thread(target=s.serve_forever, daemon=True).start()

# ------------------------------------------------------------ the client ---
def ask(to, wrapped=None):
    req = urllib.request.Request(f"http://{HOST}:{FIREWALL}/send?to={to}")
    if wrapped is not None:
        req.add_header("X-Wrapped", base64.b64encode(str(wrapped).encode()).decode())
    try:
        return 200, clean(urllib.request.urlopen(req, timeout=5).read().decode())
    except urllib.error.HTTPError as e:
        return e.code, clean(e.read().decode())
    except Exception as e:
        return 0, str(e)

def clean(html):
    import re; return re.sub(r"<[^>]+>"," ",html).strip()[:90]

def demo():
    L = "-"*66
    print("\n"+L+"\nTEST 1  Reach Google the normal way, out through the firewall\n"+L)
    c,b = ask(GOOGLE);  print(f"  {c}  {'OK' if c==200 else 'FAILED'}   {b}")
    print("\n"+L+"\nTEST 2  Reach YouTube the normal way, out through the firewall\n"+L)
    c,b = ask(YOUTUBE); print(f"  {c}  {'OK' if c==200 else 'BLOCKED'}   {b}")
    print("\n"+L+"\nTEST 3  Reach YouTube through the tunnel (its address sealed inside)\n"+L)
    c,b = ask(TUNNEL, wrapped=YOUTUBE); print(f"  {c}  {'OK' if c==200 else 'FAILED'}   {b}")
    print(L)

if __name__ == "__main__":
    for h,p in [(YouTube,YOUTUBE),(Google,GOOGLE),(Tunnel,TUNNEL),(Firewall,FIREWALL)]:
        serve(h,p)
    time.sleep(0.4)
    print("netlab is running: four little servers are up on 127.0.0.1.")
    demo()
    print(f"""
Try it yourself in another terminal window:

  YouTube, straight at its address through the firewall (gets blocked):
    curl -s "http://127.0.0.1:8888/send?to=9001"

  Google through the same firewall (allowed):
    curl -s "http://127.0.0.1:8888/send?to=9002"

  YouTube through the tunnel, its address sealed so the firewall cannot read it:
    curl -s "http://127.0.0.1:8888/send?to=9100" -H "X-Wrapped: $(printf 9001 | base64)"

Press Control + C to stop the lab.
""")
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopped.")
