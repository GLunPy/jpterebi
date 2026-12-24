#!/usr/bin/env python3
"""Quick TCP/HTTP reachability probe for all candidate URLs (concurrent, curl-based)."""
import json, os, subprocess, sys, shutil, time
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CURL = shutil.which("curl") or "curl"

def probe(c):
    url = c["url"]
    cmd = [CURL, "-sS", "-L", "-o", os.devnull, "-D", "-", "--max-time", "8",
           "--connect-timeout", "5", "-A",
           "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
           "-r", "0-1500", "-w", "\n__META__%{http_code}|%{content_type}|%{time_total}|%{url_effective}", url]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=15, errors="replace")
        out = p.stdout
        meta = ""
        body = out
        if "__META__" in out:
            body, meta = out.rsplit("__META__", 1)
        parts = meta.strip().split("|")
        code = parts[0] if parts else "000"
        ctype = parts[1] if len(parts) > 1 else ""
        t = parts[2] if len(parts) > 2 else ""
        eff = parts[3] if len(parts) > 3 else url
        head = body.split("\r\n\r\n", 1)[0] if "\r\n\r\n" in body else body
        return {
            "id": c["id"], "http": code, "ctype": ctype, "time": t,
            "final_url": eff, "err": p.stderr.strip()[:200],
            "is_m3u8": ("mpegurl" in ctype.lower()) or ("#EXTM3U" in body) or (".m3u8" in eff.lower()),
            "rc": p.returncode,
        }
    except subprocess.TimeoutExpired:
        return {"id": c["id"], "http": "000", "ctype": "", "time": "", "final_url": url, "err": "timeout", "is_m3u8": False, "rc": -1}
    except Exception as e:
        return {"id": c["id"], "http": "000", "ctype": "", "time": "", "final_url": url, "err": str(e)[:200], "is_m3u8": False, "rc": -2}

def main():
    cands = json.load(open(os.path.join(BASE, "candidates.json"), encoding="utf-8"))
    out_path = os.path.join(BASE, "probe_quick.json")
    done = {}
    if os.path.exists(out_path):
        done = json.load(open(out_path, encoding="utf-8"))
    todo = [c for c in cands if c["id"] not in done]
    print(f"total {len(cands)}, cached {len(done)}, probing {len(todo)}", flush=True)
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=32) as ex:
        futs = {ex.submit(probe, c): c for c in todo}
        n = 0
        for f in as_completed(futs):
            r = f.result()
            done[r["id"]] = r
            n += 1
            if n % 100 == 0:
                json.dump(done, open(out_path, "w", encoding="utf-8"))
                print(f"  {n}/{len(todo)} {time.time()-t0:.0f}s", flush=True)
    json.dump(done, open(out_path, "w", encoding="utf-8"))
    ok = [r for r in done.values() if r["http"] in ("200", "206")]
    print(f"done in {time.time()-t0:.0f}s; http 200/206: {len(ok)}/{len(done)}")
    from collections import Counter
    print(Counter(r["http"] for r in done.values()).most_common(12))

if __name__ == "__main__":
    main()
