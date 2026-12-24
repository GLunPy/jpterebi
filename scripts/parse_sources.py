#!/usr/bin/env python3
"""Parse local M3U snapshots into a normalized candidate database."""
import json, os, re, sys, glob, hashlib

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, "sources")

CANON = [
    ("NHK_E",   r"NHK[ _-]?E(テレ)?\b|NHK教育|NHK東京・教育|Eテレ|NHK Educational"),
    ("NHK_G",   r"NHK[ _-]?G\b|NHK総合|NHK東京・総合|NHK General|総合テレビ"),
    ("NTV",     r"日本テレビ|日テレ|Nippon TV|Nippon Television|^NTV\b|^NTV$|日本TV|Nittele"),
    ("TV_ASAHI",r"テレビ朝日|TV Asahi|朝日放送テレビ|テレ朝|^EX\b"),
    ("TBS",     r"TBSテレビ|^TBS\b|^TBS$|Tokyo Broadcasting"),
    ("FUJI",    r"フジテレビ|Fuji TV|FujiTV|^フジテレビ"),
    ("TV_TOKYO",r"テレビ東京|TV Tokyo|テレ東"),
    ("TOKYO_MX1", r"TOKYO[ _・]?MX[ _]?1|TOKYO MX1|東京MX1|MX1"),
    ("TOKYO_MX2", r"TOKYO[ _・]?MX[ _]?2|TOKYO MX2|東京MX2|MX2"),
    ("TOKYO_MX",  r"TOKYO[ _・]?MX|東京MX|Tokyo MX"),
    ("KANSAI",  r"関西テレビ|Kansai TV|カンテレ"),
    ("YOMIURI", r"読売テレビ|Yomiuri TV|^ytv"),
    ("MBS",     r"毎日放送|MBSテレビ|^MBS"),
    ("ABC",     r"朝日放送テレビ|ABC TV|ABCテレビ|^ABC\b"),
    ("TV_OSAKA",r"テレビ大阪|TV Osaka"),
    ("CHUKYO",  r"中京テレビ|Chukyo TV"),
    ("HOKKAIDO",r"北海道テレビ|Hokkaido TV|^HTB|札幌テレビ|^STV|北海道放送|^HBC"),
    ("ABEMA",   r"ABEMA|アベマ"),
    ("BS_NHK",  r"NHK BS|NHK衛星|^BS1|BSプレミアム|BSプレミアム4K"),
    ("WOWOW",   r"WOWOW"),
    ("OTHER",   r""),
]

BS_RE = re.compile(r"^\s*BS[\s\-]|BS日テレ|BS朝日|BS-TBS|BSフジ|BSテレ東|BS-TBS|BS TBS|BS NTV|BS Asahi|BS Fuji|BS TV Tokyo")

def canon(name, group, tvg_id):
    s = f"{name}"
    if BS_RE.search(name):
        if re.search(r"NHK BS|BS1|BSプレミアム", s):
            return "BS_NHK"
        return "OTHER"
    for key, pat in CANON:
        if pat and re.search(pat, s, re.I):
            return key
    return "OTHER"

ATTR_RE = re.compile(r'([\w-]+)="([^"]*)"')

def parse_m3u(path, source_name):
    out = []
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    title, attrs = None, {}
    for line in lines:
        line = line.strip().lstrip("\ufeff")
        if line.startswith("#EXTINF"):
            m = line.rfind(",")
            title = line[m+1:].strip() if m >= 0 else ""
            attrs = dict(ATTR_RE.findall(line))
        elif line and not line.startswith("#"):
            if title is None:
                continue
            url = line.strip().replace("\u2212", "-")
            if url.startswith(("http://", "https://", "rtmp://", "rtsp://")):
                out.append({
                    "name": title or attrs.get("tvg-name", ""),
                    "tvg_id": attrs.get("tvg-id", ""),
                    "group": attrs.get("group-title", ""),
                    "logo": attrs.get("tvg-logo", ""),
                    "url": url,
                    "source": source_name,
                })
            title, attrs = None, {}
    return out

def main():
    src_dir = os.path.join(BASE, "sources")
    allc = []
    for p in sorted(glob.glob(os.path.join(src_dir, "*"))):
        if os.path.splitext(p)[1].lower() not in (".m3u", ".m3u8"):
            continue
        entries = parse_m3u(p, os.path.basename(p))
        print(f"{os.path.basename(p):28s} {len(entries):4d} entries")
        allc.extend(entries)
    # dedupe by url, merge source names
    by_url = {}
    for c in allc:
        u = c["url"]
        if u not in by_url:
            by_url[u] = dict(c)
            by_url[u]["sources"] = [c["source"]]
            by_url[u]["canon"] = canon(c["name"], c["group"], c["tvg_id"])
            by_url[u]["id"] = hashlib.md5(u.encode()).hexdigest()[:10]
        else:
            if c["source"] not in by_url[u]["sources"]:
                by_url[u]["sources"].append(c["source"])
    cands = list(by_url.values())
    cands.sort(key=lambda x: (x["canon"] == "OTHER", x["canon"], x["name"]))
    json.dump(cands, open(os.path.join(BASE, "candidates.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\nTOTAL entries {len(allc)}, unique URLs {len(cands)}")
    from collections import Counter
    c = Counter(x["canon"] for x in cands)
    for k, v in c.most_common():
        print(f"  {k:12s} {v}")
    print("\nPriority channel sample names:")
    seen = {}
    for x in cands:
        if x["canon"] in ("NTV","TV_ASAHI","TBS","FUJI","TV_TOKYO","NHK_G"):
            seen.setdefault(x["canon"], set()).add(x["name"])
    for k, names in seen.items():
        print(" ", k, sorted(names)[:8])

if __name__ == "__main__":
    main()
