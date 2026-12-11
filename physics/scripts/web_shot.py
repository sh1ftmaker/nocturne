#!/usr/bin/env python3
"""Opens a URL in the shared Chrome (own tab), waits, evaluates a JS expression, saves a screenshot, closes the tab.
    python scripts/web_shot.py URL out.png [wait_seconds] [js_expression]"""
import base64, json, sys, time, urllib.parse, urllib.request
import websocket
url, out = sys.argv[1], sys.argv[2]
wait = float(sys.argv[3]) if len(sys.argv) > 3 else 8
expr = sys.argv[4] if len(sys.argv) > 4 else "document.getElementById('hud').textContent"
req = urllib.request.Request("http://127.0.0.1:9222/json/new?" + urllib.parse.quote(url, safe=""), method="PUT")
tab = json.loads(urllib.request.urlopen(req, timeout=10).read())
try:
    ws = websocket.create_connection(tab["webSocketDebuggerUrl"], timeout=60, suppress_origin=True)
    n = [0]
    def call(method, **params):
        n[0] += 1
        ws.send(json.dumps({"id": n[0], "method": method, "params": params}))
        while True:
            msg = json.loads(ws.recv())
            if msg.get("id") == n[0]:
                return msg.get("result", msg)
    call("Emulation.setFocusEmulationEnabled", enabled=True)
    call("Emulation.setDeviceMetricsOverride", width=1280, height=720, deviceScaleFactor=1, mobile=False)
    time.sleep(wait)
    r = call("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=True)
    print(r.get("result", {}).get("value"))
    shot = call("Page.captureScreenshot", format="png")
    open(out, "wb").write(base64.b64decode(shot["data"]))
    ws.close()
finally:
    urllib.request.urlopen("http://127.0.0.1:9222/json/close/" + tab["id"], timeout=10).read()
