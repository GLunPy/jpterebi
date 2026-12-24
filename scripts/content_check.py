#!/usr/bin/env python3
"""Content liveness check: audio level + frame motion (YDIF/YAVG) over N seconds."""
import json, os, re, subprocess, sys, time, argparse
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "scripts"))
import deep_test as dt

def content_check(url, referer, seconds=12):
    cmd = [dt.FFMPEG, "-hide_banner", "-nostdin", "-v", "info"] + dt.FF_FLAGS
    if referer:
        cmd += ["-referer", referer]
    cmd += ["-user_agent", dt.UA, "-rw_timeout", "10000000", "-live_start_index", "-1", "-i", url,
            "-t", str(seconds), "-vf", "fps=1,signalstats,metadata=print:file=-", "-af", "volumedetect",
            "-f", "null", "-"]
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=seconds + 40, text=True, errors="replace")
        yavg = [float(x) for x in re.findall(r"signalstats\.YAVG=([\d.]+)", p.stdout)]
        ydif = [float(x) for x in re.findall(r"signalstats\.YDIF=([\d.]+)", p.stdout)]
        mv = re.search(r"mean_volume:\s*(-?[\d.]+) dB", p.stderr)
        xv = re.search(r"max_volume:\s*(-?[\d.]+) dB", p.stderr)
        mean_vol = float(mv.group(1)) if mv else None
        max_vol = float(xv.group(1)) if xv else None
        if len(yavg) >= 2:
            spread = round(max(yavg) - min(yavg), 3)
            mean_dif = round(sum(ydif) / len(ydif), 3) if ydif else None
        else:
            spread, mean_dif = None, None
        static = (mean_dif is not None and mean_dif < 0.8 and (spread is not None and spread < 1.0))
        silent = (max_vol is not None and max_vol < -60)
        return {"samples": len(yavg), "yavg_min": min(yavg) if yavg else None, "yavg_max": max(yavg) if yavg else None,
                "yavg_spread": spread, "ydif_mean": mean_dif, "mean_vol": mean_vol, "max_vol": max_vol,
                "static": static, "silent": silent}
    except subprocess.TimeoutExpired:
        return {"error": "timeout"}
    except Exception as e:
        return {"error": str(e)[:200]}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=int, default=12)
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--out", default="content.json")
    args = ap.parse_args()
    db = json.load(open(os.path.join(BASE, "tests.json"), encoding="utf-8"))
    st = json.load(open(os.path.join(BASE, "stability.json"), encoding="utf-8")) if os.path.exists(os.path.join(BASE, "stability.json")) else {}
    out_path = os.path.join(BASE, args.out)
    out = json.load(open(out_path, encoding="utf-8")) if os.path.exists(out_path) else {}
    sel = []
    for i, v in db.items():
        if v.get("status") in ("WORKING", "WORKING BUT UNSTABLE"):
            if i in out and "error" not in out[i]:
                continue
            sel.append(v)
    print(f"content check: {len(sel)}", flush=True)
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(content_check, v["url"], dt.referer_for(v["url"]), args.seconds): v for v in sel}
        for f in as_completed(futs):
            v = futs[f]
            try: r = f.result()
            except Exception as e: r = {"error": str(e)}
            out[v["id"]] = r
            print(f"  {v['name'][:30]:30s} vol={r.get('max_vol')} ydif={r.get('ydif_mean')} spread={r.get('yavg_spread')} static={r.get('static')} silent={r.get('silent')}", flush=True)
            json.dump(out, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(out, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
