#!/usr/bin/env python3
"""Deep stream validation: manifest check, live check, ffprobe metadata, ffmpeg decode test."""
import json, os, re, subprocess, sys, time, shutil, argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CURL = shutil.which("curl") or "curl"
FFPROBE = shutil.which("ffprobe") or "ffprobe"
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
FF_FLAGS = ["-allowed_extensions", "ALL", "-allowed_segment_extensions", "ALL", "-extension_picky", "0"]

def referer_for(url):
    if "mov3.co" in url:
        return "https://mov3.co/"
    return None

def curl(url, referer=None, max_time=12, rng=None, extra=None):
    cmd = [CURL, "-sS", "-L", "-A", UA, "--max-time", str(max_time), "--connect-timeout", "6",
           "-o", "-", "-w", "\n__META__%{http_code}|%{content_type}|%{url_effective}"]
    if referer:
        cmd += ["-e", referer]
    if rng:
        cmd += ["-r", rng]
    if extra:
        cmd += extra
    cmd.append(url)
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=max_time + 6)
        out = p.stdout
        meta = b""
        if b"__META__" in out:
            out, meta = out.rsplit(b"__META__", 1)
        parts = meta.decode("utf-8", "replace").strip().split("|")
        return {
            "code": parts[0] if parts else "000",
            "ctype": parts[1] if len(parts) > 1 else "",
            "final": parts[2] if len(parts) > 2 else url,
            "body": out,
            "err": p.stderr.decode("utf-8", "replace")[:200],
        }
    except subprocess.TimeoutExpired:
        return {"code": "000", "ctype": "", "final": url, "body": b"", "err": "timeout"}
    except Exception as e:
        return {"code": "000", "ctype": "", "final": url, "body": b"", "err": str(e)[:200]}

def parse_manifest(text, base):
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if not any(l.startswith("#EXTM3U") for l in lines[:3]):
        return None
    info = {"master": False, "variants": [], "segments": [], "seq": None, "endlist": False,
            "target": None, "keys": [], "map": None}
    i = 0
    while i < len(lines):
        l = lines[i]
        if l.startswith("#EXT-X-STREAM-INF"):
            bw = re.search(r"BANDWIDTH=(\d+)", l)
            res = re.search(r"RESOLUTION=(\d+x\d+)", l)
            j = i + 1
            while j < len(lines) and lines[j].startswith("#"):
                j += 1
            if j < len(lines):
                info["variants"].append({"url": urljoin(base, lines[j]), "bw": int(bw.group(1)) if bw else 0,
                                         "res": res.group(1) if res else ""})
                info["master"] = True
            i = j
        elif l.startswith("#EXT-X-MEDIA-SEQUENCE"):
            try: info["seq"] = int(l.split(":", 1)[1])
            except Exception: pass
        elif l.startswith("#EXT-X-TARGETDURATION"):
            try: info["target"] = float(l.split(":", 1)[1])
            except Exception: pass
        elif l.startswith("#EXT-X-ENDLIST"):
            info["endlist"] = True
        elif l.startswith("#EXT-X-KEY"):
            info["keys"].append(l[:160])
        elif l.startswith("#EXT-X-MAP"):
            info["map"] = l[:200]
        elif not l.startswith("#"):
            info["segments"].append(urljoin(base, l))
        i += 1
    return info

def ffprobe(url, referer, timeout=25):
    cmd = [FFPROBE, "-v", "error"] + FF_FLAGS + ["-user_agent", UA, "-rw_timeout", "8000000", "-live_start_index", "-1",
           "-show_streams", "-show_format", "-of", "json"]
    if referer:
        cmd += ["-referer", referer]
    cmd.append(url)
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout, text=True, errors="replace")
        if p.returncode != 0 or not p.stdout.strip():
            return {"ok": False, "err": (p.stderr or "").strip().splitlines()[-1][:200] if p.stderr else "no output"}
        d = json.loads(p.stdout)
        v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), None)
        a = next((s for s in d.get("streams", []) if s.get("codec_type") == "audio"), None)
        if not v:
            return {"ok": False, "err": "no video stream", "streams": len(d.get("streams", []))}
        fps = v.get("avg_frame_rate") or v.get("r_frame_rate") or "0/0"
        try:
            n, dd = fps.split("/"); fps_f = round(float(n) / float(dd), 3) if float(dd) else 0
        except Exception:
            fps_f = 0
        return {"ok": True, "vcodec": v.get("codec_name"), "width": v.get("width"), "height": v.get("height"),
                "fps": fps_f, "acodec": a.get("codec_name") if a else None,
                "channels": a.get("channels") if a else None,
                "bitrate": int(d.get("format", {}).get("bit_rate", 0) or 0),
                "profile": v.get("profile"), "pix_fmt": v.get("pix_fmt")}
    except subprocess.TimeoutExpired:
        return {"ok": False, "err": "ffprobe timeout"}
    except Exception as e:
        return {"ok": False, "err": str(e)[:200]}

def ffmpeg_decode(url, referer, duration=10, timeout=40):
    cmd = [FFMPEG, "-hide_banner", "-nostdin", "-v", "warning"] + FF_FLAGS
    if referer:
        cmd += ["-referer", referer]
    cmd += ["-user_agent", UA, "-rw_timeout", "8000000", "-live_start_index", "-1", "-i", url,
            "-t", str(duration), "-map", "0:v:0", "-an", "-f", "null", "-", "-progress", "pipe:1", "-nostats"]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout, text=True, errors="replace")
        wall = time.time() - t0
        frames, out_us = 0, 0
        for line in p.stdout.splitlines():
            if line.startswith("frame="):
                try: frames = max(frames, int(line.split("=", 1)[1]))
                except Exception: pass
            elif line.startswith("out_time_us="):
                try: out_us = max(out_us, int(line.split("=", 1)[1]))
                except Exception: pass
        errs = [l for l in p.stderr.splitlines() if l.strip()]
        return {"frames": frames, "out_s": round(out_us / 1e6, 2), "wall_s": round(wall, 1),
                "rc": p.returncode, "warn_lines": len(errs), "warn_sample": errs[:2]}
    except subprocess.TimeoutExpired:
        return {"frames": 0, "out_s": 0, "wall_s": round(time.time() - t0, 1), "rc": -1,
                "warn_lines": 0, "warn_sample": ["decode timeout"]}
    except Exception as e:
        return {"frames": 0, "out_s": 0, "wall_s": 0, "rc": -2, "warn_lines": 0, "warn_sample": [str(e)[:150]]}

def test_one(c, do_decode=True, decode_sec=10):
    url = c["url"]
    ref = referer_for(url)
    r = {"id": c["id"], "url": url, "name": c["name"], "canon": c["canon"], "source": c.get("sources", []),
         "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "referer": ref}
    h = curl(url, ref, max_time=12)
    r["http"] = h["code"]; r["ctype"] = h["ctype"]; r["final"] = h["final"]
    body = h["body"]
    if h["code"] not in ("200", "206"):
        r["status"] = {"403": "AUTHENTICATION REQUIRED", "401": "AUTHENTICATION REQUIRED",
                       "404": "OFFLINE", "410": "OFFLINE", "000": "OFFLINE"}.get(h["code"], "OFFLINE")
        r["stage"] = "http"
        return r
    is_hls = ("mpegurl" in h["ctype"].lower()) or (b"#EXTM3U" in body[:2000]) or (".m3u8" in url.lower())
    r["kind"] = "hls" if is_hls else ("mpegts" if body[:1] == b"\x47" else "other")
    if is_hls:
        text = body.decode("utf-8", "replace")
        if "#EXTM3U" not in text:
            h2 = curl(url, ref, max_time=12)
            text = h2["body"].decode("utf-8", "replace")
        m = parse_manifest(text, h["final"])
        if not m:
            r["status"] = "OFFLINE"; r["note"] = "not a valid manifest"
            return r
        if m["master"] and m["variants"]:
            variants = sorted(m["variants"], key=lambda v: v["bw"] or 10**9)
            r["variants"] = [{"bw": v["bw"], "res": v["res"]} for v in m["variants"]]
            # prefer highest bw <= 6 Mbps for readability; fall back to lowest
            pick = next((v for v in sorted(m["variants"], key=lambda v: -v["bw"]) if 300000 <= v["bw"] <= 8000000), variants[-1])
            v = curl(pick["url"], ref, max_time=12)
            r["variant_http"] = v["code"]; r["variant_url"] = pick["url"]
            if v["code"] not in ("200", "206"):
                r["status"] = "AUTHENTICATION REQUIRED" if v["code"] in ("401", "403") else "OFFLINE"
                r["stage"] = "variant"
                return r
            text = v["body"].decode("utf-8", "replace")
            m = parse_manifest(text, v["final"]) or m
            r["final"] = v["final"]
        r["hls"] = {"segments": len(m["segments"]), "seq": m["seq"], "endlist": m["endlist"],
                    "target": m["target"], "encrypted": bool(m["keys"])}
        if not m["segments"]:
            r["status"] = "OFFLINE"; r["note"] = "no segments in manifest"
            return r
        # segment fetch check
        s = curl(m["segments"][-1], ref, max_time=10, rng="0-4000")
        r["seg_http"] = s["code"]; r["seg_bytes"] = len(s["body"])
        if s["code"] not in ("200", "206") or len(s["body"]) < 200:
            r["status"] = "OFFLINE"; r["note"] = f"segment fetch failed ({s['code']})"
            return r
        # live check: manifest should advance
        time.sleep(5)
        h3 = curl(r["final"], ref, max_time=10)
        m3 = parse_manifest(h3["body"].decode("utf-8", "replace"), h3["final"])
        if m3 and m3["seq"] is not None and m["seq"] is not None:
            r["hls"]["seq_after_5s"] = m3["seq"]; r["live_advance"] = m3["seq"] > m["seq"]
            r["hls"]["segments_after_5s"] = len(m3["segments"])
        else:
            r["live_advance"] = None
    else:
        r["first_bytes"] = body[:16].hex()
    # ffprobe
    pr = ffprobe(r["final"], ref)
    r["probe"] = pr
    if not pr.get("ok"):
        r["status"] = "OFFLINE"; r["note"] = f"probe failed: {pr.get('err')}"
        return r
    if do_decode:
        dec = ffmpeg_decode(r["final"], ref, duration=decode_sec)
        r["decode"] = dec
        if dec["frames"] > 0 and dec["out_s"] >= decode_sec * 0.7:
            r["status"] = "WORKING"
        elif dec["frames"] > 0:
            r["status"] = "WORKING BUT UNSTABLE"
        else:
            r["status"] = "OFFLINE"
            r["note"] = "no decodable frames"
    else:
        r["status"] = "PROBED"
    r.pop("source", None)
    return r

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--filter", default="reachable", choices=["reachable", "all", "canon"])
    ap.add_argument("--canon", default="")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--no-decode", action="store_true")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    cands = json.load(open(os.path.join(BASE, "candidates.json"), encoding="utf-8"))
    quick = json.load(open(os.path.join(BASE, "probe_quick.json"), encoding="utf-8"))
    db_path = os.path.join(BASE, "tests.json")
    db = json.load(open(db_path, encoding="utf-8")) if os.path.exists(db_path) else {}
    sel = []
    want_canon = set(args.canon.split(",")) if args.canon else None
    for c in cands:
        q = quick.get(c["id"], {})
        if args.filter == "reachable":
            if q.get("http") not in ("200", "206") and "mov3.co" not in c["url"]:
                continue
        if want_canon and c["canon"] not in want_canon:
            continue
        if not args.force and c["id"] in db and db[c["id"]].get("status") in ("WORKING", "WORKING BUT UNSTABLE"):
            continue
        sel.append(c)
    if args.limit:
        sel = sel[:args.limit]
    print(f"testing {len(sel)} candidates with {args.workers} workers", flush=True)
    t0 = time.time(); done_n = 0
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(test_one, c, not args.no_decode): c for c in sel}
        for f in as_completed(futs):
            try:
                r = f.result()
            except Exception as e:
                c = futs[f]; r = {"id": c["id"], "url": c["url"], "name": c["name"], "canon": c["canon"], "status": "UNVERIFIED", "note": str(e)}
            db[r["id"]] = r
            done_n += 1
            if done_n % 5 == 0 or r.get("status") == "WORKING":
                json.dump(db, open(db_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            if r.get("status") == "WORKING":
                p = r.get("probe", {})
                print(f"  [WORKING] {r.get('canon')} | {r['name']} | {p.get('width')}x{p.get('height')} {p.get('fps')}fps {p.get('vcodec')} | {r.get('decode',{}).get('out_s')}s | {r['url'][:70]}", flush=True)
    json.dump(db, open(db_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    from collections import Counter
    print(f"\ndone {len(sel)} in {time.time()-t0:.0f}s")
    print(Counter(v.get("status") for v in db.values()).most_common())

if __name__ == "__main__":
    main()
