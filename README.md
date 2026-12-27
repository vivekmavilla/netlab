# netlab

**Two requests, one mock website. Why does the firewall block only one?**

[**Try the interactive demo**](https://vivekmavilla.github.io/netlab/) · [Run it with Python](#run-it-with-python) · [Read the source](lab.py)

[![The firewall blocks a direct request to port 9001 with HTTP 403. It allows the relay on port 9100, which fetches the same page and returns HTTP 200.](demo.svg)](https://vivekmavilla.github.io/netlab/)

On café Wi-Fi, Google loaded but YouTube didn’t. I built netlab to explore one possible explanation. What happens when a firewall checks only the next destination?

## Try it in your browser

1. Select **Run demo** to watch both routes, or **Step** to follow one decision at a time.
2. Leave the mock site blocked. Predict what will happen if you also block the relay, then try it.
3. Open **Event log** to check your reasoning, or try the four goals under **Challenge**.

The [browser demo](https://vivekmavilla.github.io/netlab/) simulates every step on the page. It sends no test traffic and changes no network settings. After cloning the repo, you can also open [docs/index.html](docs/index.html) offline.

## Run it with Python

With Git and Python 3.7 or later installed, run these commands in a terminal. The script uses only the Python standard library.

```sh
git clone https://github.com/vivekmavilla/netlab.git
cd netlab
python3 lab.py
```

The script starts four HTTP servers on `127.0.0.1` and runs three tests. The mock Google page adds a control to the two routes shown in the browser.

| Request | Destination the firewall checks | Expected result |
| --- | --- | --- |
| Mock Google, direct | Site on port `9002` | **200 OK** |
| Mock YouTube, direct | Site on port `9001` | **403 Forbidden** |
| Mock YouTube via relay | Relay on port `9100` | **200 OK** |

<details>
<summary>Replay the requests from a second terminal</summary>

Leave the script running in the first terminal.

```sh
# Mock Google
curl -i "http://127.0.0.1:8888/send?to=9002"

# Mock YouTube
curl -i "http://127.0.0.1:8888/send?to=9001"

# Mock YouTube via the local relay
curl -i "http://127.0.0.1:8888/send?to=9100" -H "X-Wrapped: $(printf 9001 | base64)"
```

</details>

Press **Ctrl+C** in the first terminal to stop the servers.

## Why the relay works

Each test starts at the simulated firewall on port `8888`. It checks the `to` field against a block list. For a direct request, the destination is `9001`. For the relay route, the destination is `9100`. Once the firewall allows that request, the relay fetches the page on `9001` without going back through the firewall.

The Python demo calls the destination “sealed.” **Base64 is reversible encoding.** Anyone can decode the `X-Wrapped` header. The relay works because this firewall ignores that header.

The port numbers stand in for addresses. The HTTP 403 models a refusal. This teaching model provides no VPN protection and makes no changes to your router. Keep the Python servers on localhost.

## License

[MIT](LICENSE)
