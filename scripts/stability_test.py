#!/usr/bin/env python3
"""Long-run stability test: decodes N seconds from live edge and reports continuity."""
import json, os, re, subprocess, sys, time, shutil, argparse
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "scripts"))
import deep_test as dt

def run_stability(url, referer, seconds):
    cmd = [dt.FFMPEG, "-hide_banner", "-nostdin", "-v", "warning"] + dt.FF_FLAGS
    if referer:
        cmd += ["-referer", referer]
    cmd += ["-user_agent", dt.UA, "-rw_timeout", "10000000", "-live_start_index", "-1", "-i", url,
            "-t", str(seconds), "-map", "0:v:0", "-an", "-f", "null", "-", "-progress", "pipe:1", "-nostats"]
    t0 = time.time()
    frames, out_us, last_progress = 0, 0, time.time()
    stalls, max_gap = 0, 0.0
    warn = []
    try:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors="replace")
        import threading
        def read_err():
            for line in p.stderr:
                if line.strip():
                    warn.append(line.strip())
        th = threading.Thread(target=read_err, daemon=True); th.start()
        hard_deadline = time.time() + seconds + 45
        for line in p.stdout:
            now = time.time()
            gap = now - last_progress
            if gap > 3.0 and out_us > 0:
                stalls += 1
                max_gap = max(max_gap, gap)
            last_progress = now
            if line.startswith("frame="):
                try: frames = max(frames, int(line.split("=", 1)[1]))
                except Exception: pass
            elif line.startswith("out_time_us="):
                try: out_us = max(out_us, int(line.split("=", 1)[1]))
                except Exception: pass
            if now > hard_deadline:
                p.kill(); break
        try:
            p.wait(timeout=10)
        except Exception:
            p.kill()
        rc = p.returncode
        wall = time.time() - t0
        out_s = round(out_us / 1e6, 2)
        return {"seconds_requested": seconds, "frames": frames, "out_s": out_s, "wall_s": round(wall, 1),
                "rc": rc, "stalls": stalls, "max_gap_s": round(max_gap, 1),
                "warn_lines": len(warn), "warn_sample": warn[:3],
                "ratio": round(out_s / seconds, 3) if seconds else 0}
    except Exception as e:
        return {"seconds_requested": seconds, "frames": 0, "out_s": 0, "wall_s": round(time.time()-t0, 1),
                "rc": -2, "stalls": 0, "max_gap_s": 0, "warn_lines": 0, "warn_sample": [str(e)[:200]], "ratio": 0}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=int, default=60)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--only", default="", help="comma separated ids")
    ap.add_argument("--status", default="WORKING,WORKING BUT UNSTABLE,UNVERIFIED")
    ap.add_argument("--out", default="stability.json")
    args = ap.parse_args()
    db = json.load(open(os.path.join(BASE, "tests.json"), encoding="utf-8"))
    st_path = os.path.join(BASE, args.out)
    st = json.load(open(st_path, encoding="utf-8")) if os.path.exists(st_path) else {}
    keys = set(args.only.split(",")) if args.only else None
    statuses = set(args.status.split(","))
    sel = [v for v in db.values() if (keys and v["id"] in keys) or (not keys and v.get("status") in statuses)]
    key = f"s{args.seconds}"
    todo = [v for v in sel if key not in st.get(v["id"], {})]
    print(f"stability {args.seconds}s: {len(todo)} streams, {args.workers} workers", flush=True)
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(run_stability, v["url"], dt.referer_for(v["url"]), args.seconds): v for v in todo}
        for f in as_completed(futs):
            v = futs[f]
            try: r = f.result()
            except Exception as e: r = {"error": str(e)}
            st.setdefault(v["id"], {})[key] = r
            if r.get("out_s", 0) > 0:
                print(f"  {v['name'][:30]:30s} out={r['out_s']}s frames={r['frames']} stalls={r['stalls']} warn={r['warn_lines']}", flush=True)
            json.dump(st, open(st_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(st, open(st_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("done", round(time.time()-t0), "s")

if __name__ == "__main__":
    main()
