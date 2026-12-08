# -*- coding: utf-8 -*-
"""用 CDP 从原图 HTML 截取真实聚焦局部（不重画、不编造）。
启动本地 Edge(headless, 调试端口) -> 打开带 focus 参数的原图 -> 等布局收敛 -> captureScreenshot。
"""
import sys, time, json, base64, subprocess, urllib.request, pathlib

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = 9347
D = pathlib.Path(__file__).parent.parent  # 06-graph

def get_json(url):
    return json.load(urllib.request.urlopen(url, timeout=10))

def capture(html_name, focus, out_name, wait_sec=12, win=(1600, 1000)):
    wid, hei = win
    url = f"file:///{D.as_posix()}/{html_name}?focus={focus}"
    proc = subprocess.Popen([
        EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars",
        f"--remote-debugging-port={PORT}", f"--window-size={wid},{hei}",
        "--user-data-dir=" + str(pathlib.Path(__file__).parent / f".cdp-{PORT}"),
        "about:blank",
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        # 等调试端口就绪
        tabs = None
        for _ in range(60):
            try:
                tabs = get_json(f"http://127.0.0.1:{PORT}/json")
                if tabs: break
            except Exception:
                time.sleep(0.5)
        if not tabs:
            raise RuntimeError("CDP 端口未就绪")
        ws_url = next(t["webSocketDebuggerUrl"] for t in tabs if t["type"] == "page")
        import websocket
        ws = websocket.create_connection(ws_url, timeout=180)
        seq = [0]
        events = []
        def cmd(method, params=None):
            seq[0] += 1
            ws.send(json.dumps({"id": seq[0], "method": method, "params": params or {}}))
            while True:
                msg = json.loads(ws.recv())
                if msg.get("id") == seq[0]:
                    return msg
                elif "method" in msg:
                    events.append(msg)  # 缓存异步事件，不丢弃
        cmd("Page.enable")
        cmd("Emulation.setDeviceMetricsOverride", {
            "width": wid, "height": hei, "deviceScaleFactor": 1, "mobile": False})
        cmd("Page.navigate", {"url": url})
        # 等 loadEventFired（从缓存事件或新消息里找）
        deadline = time.time() + 90
        while not any(e.get("method") == "Page.loadEventFired" for e in events):
            if time.time() > deadline: break
            try:
                msg = json.loads(ws.recv())
                if "method" in msg: events.append(msg)
            except Exception:
                break
        # 等力导布局收敛（focus 的 follow 有动画），给足时间
        time.sleep(wait_sec)
        # 再触发一次 focus 逻辑兜底（部分图 load 后布局才完成）
        cmd("Runtime.evaluate", {"expression": "window.dispatchEvent(new Event('resize'))"})
        time.sleep(2)
        shot = cmd("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False})
        data = shot.get("result", {}).get("data")
        if not data:
            raise RuntimeError("截图失败: " + str(shot)[:300])
        out = pathlib.Path(__file__).parent / out_name
        out.write_bytes(base64.b64decode(data))
        print("OK", out.name, f"{out.stat().st_size:,} bytes", "|", url)
        ws.close()
        return out
    finally:
        proc.terminate()
        try: proc.wait(timeout=10)
        except Exception: proc.kill()

if __name__ == "__main__":
    html, focus, out = sys.argv[1], sys.argv[2], sys.argv[3]
    wait = int(sys.argv[4]) if len(sys.argv) > 4 else 12
    capture(html, focus, out, wait)
