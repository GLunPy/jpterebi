#!/usr/bin/env python3
"""Test real VLC playback: play URL for N seconds, save stream to TS, verify decoded frames."""
import json, os, subprocess, sys, time, argparse
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "scripts"))
import deep_test as dt

VLC = r"C:\Program Files\VideoLAN\VLC\vlc.exe"
OUT = os.path.join(BASE, "vlctest")

def vlc_test(item, seconds=15):
    vlc_url = item["url"]
    if item.get("referer"):
        vlc_url = f":http-referrer={item['referer']}:{vlc_url}"
    tag = "".join(ch for ch in item["id"] if ch.isalnum())[:8]
    out = os.path.join(OUT, f"{tag}.ts")
    if os.path.exists(out):
        try: os.remove(out)
        except Exception: pass
    cmd = [VLC, "-I", "dummy", "--no-video-title-show", "--quiet", f"--run-time={seconds}",
           f"--sout=file/ts:{out}", "--play-and-exit", vlc_url]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=seconds + 35, text=True, errors="replace")
        err = p.stderr[-300:]
    except subprocess.TimeoutExpired:
        err = "timeout"
    size = os.path.getsize(out) if os.path.exists(out) else 0
    frames, dur = 0, 0.0
    if size > 10000:
        try:
            pr = subprocess.run([dt.FFPROBE, "-v", "error", "-count_frames", "-select_streams", "v:0",
                                 "-show_entries", "stream=nb_read_frames,width,height:format=duration",
                                 "-of", "json", out], capture_output=True, text=True, timeout=60)
            d = json.loads(pr.stdout or "{}")
            s = (d.get("streams") or [{}])[0]
            frames = int(s.get("nb_read_frames", 0) or 0)
            dur = float(d.get("format", {}).get("duration", 0) or 0)
        except Exception:
            pass
    ok = frames > 0 and dur >= seconds * 0.5
    return {"id": item["id"], "name": item["name"], "vlc_seconds": seconds, "out_bytes": size,
            "frames": frames, "duration_s": round(dur, 2), "ok": ok, "wall_s": round(time.time()-t0, 1),
            "err": err if not ok else ""}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=int, default=15)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--only", default="")
    ap.add_argument("--out", default="vlc_tests.json")
    args = ap.parse_args()
    db = json.load(open(os.path.join(BASE, "tests.json"), encoding="utf-8"))
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(BASE, args.out)
    res = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    ids = set(args.only.split(",")) if args.only else None
    sel = [v for v in db.values() if (ids and v["id"] in ids) or (not ids and v.get("status") in ("WORKING","WORKING BUT UNSTABLE"))]
    sel = [v for v in sel if v["id"] not in res]
    print(f"VLC test {args.seconds}s on {len(sel)} streams", flush=True)
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(vlc_test, {"id": v["id"], "name": v["name"], "url": v["url"],
                                     "referer": dt.referer_for(v["url"])}, args.seconds): v for v in sel}
        for f in as_completed(futs):
            try: r = f.result()
            except Exception as e: r = {"id": futs[f]["id"], "ok": False, "err": str(e)}
            res[r["id"]] = r
            print(f"  {'OK ' if r.get('ok') else 'FAIL'} {r.get('name','')[:30]:30s} frames={r.get('frames')} dur={r.get('duration_s')} bytes={r.get('out_bytes')}", flush=True)
            json.dump(res, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(res, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
