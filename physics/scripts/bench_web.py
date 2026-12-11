#!/usr/bin/env python3
"""Runs web/multi.html?bench=... in the shared Chrome over CDP for several character counts and prints a table.

    python scripts/bench_web.py --ns 1 4 8 16 32 --steps 300 [--render 0] [--out logs/web_bench.json]

Opens its own tab for each run (PUT /json/new), reads window._bench, and closes that tab again.
Needs the page server: sbg start physweb -- python3 -m http.server 8852 --bind 127.0.0.1 --directory web
"""
import argparse
import json
import time
import urllib.parse
import urllib.request

import websocket

CDP = "http://127.0.0.1:9222"


def http(method, path):
    req = urllib.request.Request(CDP + path, method=method)
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.read().decode()


def run_page(url, timeout):
    tab = json.loads(http("PUT", "/json/new?" + urllib.parse.quote(url, safe="")))
    logs = []
    try:
        ws = websocket.create_connection(tab["webSocketDebuggerUrl"], timeout=30, suppress_origin=True)
        mid = [0]

        def call(method, **params):
            mid[0] += 1
            ws.send(json.dumps({"id": mid[0], "method": method, "params": params}))
            while True:
                msg = json.loads(ws.recv())
                if msg.get("id") == mid[0]:
                    return msg.get("result", msg)
                if msg.get("method") == "Runtime.consoleAPICalled":
                    logs.append(" ".join(str(a.get("value", a.get("description", ""))) for a in msg["params"]["args"])[:400])
                if msg.get("method") == "Runtime.exceptionThrown":
                    logs.append("EXC " + json.dumps(msg["params"]["exceptionDetails"])[:600])
        call("Runtime.enable")
        # a background tab is throttled; keep the page treated as focused and visible
        call("Emulation.setFocusEmulationEnabled", enabled=True)
        t0 = time.time()
        res = None
        while time.time() - t0 < timeout:
            r = call("Runtime.evaluate", expression="JSON.stringify(window._bench || null)", returnByValue=True)
            val = r.get("result", {}).get("value")
            if val and val != "null":
                res = json.loads(val)
                break
            time.sleep(1.0)
        if res is None:
            r = call("Runtime.evaluate", expression="document.getElementById('hud').textContent", returnByValue=True)
            res = {"error": "timeout", "hud": r.get("result", {}).get("value")}
        ws.close()
    finally:
        http("GET", "/json/close/" + tab["id"])
    return res, logs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ns", type=int, nargs="+", default=[1, 4, 8, 16, 32])
    ap.add_argument("--steps", type=int, default=300)
    ap.add_argument("--render", type=int, default=0)
    ap.add_argument("--base", default="http://127.0.0.1:8852/multi.html")
    ap.add_argument("--extra", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--timeout", type=float, default=240)
    args = ap.parse_args()
    results = []
    for n in args.ns:
        url = "{}?n={}&bench={}&render={}{}".format(args.base, n, args.steps, args.render, args.extra)
        res, logs = run_page(url, args.timeout)
        res["url"] = url
        results.append(res)
        if "error" in res:
            print(n, "ERROR", res, logs[-5:])
            continue
        print("N={:3d}  obs {:6.2f}  policy {:6.2f}  apply {:5.2f}  physics {:6.2f}  | control step {:6.2f} ms (p95 {:6.2f})"
              "  -> {:6.2f} ms per 60 Hz frame   x{:.1f} real time, down {:.1%}".format(
                  n, res["obs"]["mean"], res["infer"]["mean"], res["apply"]["mean"], res["physics"]["mean"],
                  res["control_step"]["mean"], res["control_step"]["p95"], res["ms_per_60hz_frame"],
                  res["realtime_factor"], res["down_fraction"]) + ("  cmd {} m/s -> {:.2f} m/s".format(
                      res.get("commanded_speed"), res.get("mean_speed", float("nan"))) if res.get("commanded_speed") is not None else ""), flush=True)
    if args.out:
        with open(args.out, "w") as f:
            json.dump(results, f, indent=1)


if __name__ == "__main__":
    main()
