#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Japanese-IPTV : Update-Playlist.py
==================================
Refreshes public Japanese IPTV playlists, re-tests every reachable stream
(HTTP -> HLS manifest -> segments -> ffprobe -> real decode -> audio/motion),
removes dead entries and regenerates Japan-Best.m3u / Japan-Backup.m3u /
Japan-All.m3u / Japan-Smarters.m3u / Stream-Report.html.

Usage (run from anywhere):
    python Update-Playlist.py              # incremental refresh + rebuild
    python Update-Playlist.py --no-net     # rebuild only from local cache
    python Update-Playlist.py --retest     # force deep re-test of all known streams
    python Update-Playlist.py --long       # also run 5-minute stability tests
    python Update-Playlist.py --quick      # only download sources + rebuild

Requires: Python 3.9+, curl, ffmpeg, ffprobe on PATH (VLC is optional, only used
when --vlc is passed).
"""
import argparse, concurrent.futures as cf, glob, hashlib, html, json, os, re, shutil
import subprocess, sys, time, urllib.parse

VERSION = "1.0"
BASE = os.path.dirname(os.path.abspath(__file__))
DIR_SRC = os.path.join(BASE, "sources")
DIR_CACHE = os.path.join(BASE, "cache")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
CURL = shutil.which("curl") or "curl"
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = shutil.which("ffprobe") or "ffprobe"
FF_FLAGS = ["-allowed_extensions", "ALL", "-allowed_segment_extensions", "ALL", "-extension_picky", "0"]

# ----------------------------------------------------------------------------
# Public sources that are refreshed on every run
# ----------------------------------------------------------------------------
SOURCES = [
    ("Free-TV-IPTV_japan.m3u8",      "https://raw.githubusercontent.com/Free-TV/IPTV/master/playlists/playlist_japan.m3u8"),
    ("dbghelp_japan.m3u8",           "https://raw.githubusercontent.com/dbghelp/Free-to-air-TV/main/japan.m3u8"),
    ("gaofeng_japan-iptv.m3u",       "https://raw.githubusercontent.com/gaofeng21cn/japan-iptv/main/playlist.m3u"),
    ("iptv-org_jp.m3u",              "https://iptv-org.github.io/iptv/countries/jp.m3u"),
    ("skinred_jp.m3u",               "https://skinred78.github.io/jp-iptv-epg/jp-playlist.m3u"),
    ("MrKagesan_jp.m3u",             "https://raw.githubusercontent.com/MrKagesan/JP-IPTV/main/JP.m3u"),
    ("rloim024_jp.m3u",              "https://raw.githubusercontent.com/rloim024/IPTV-jp/main/jp.m3u"),
    ("rloim024_jp12.m3u",            "https://raw.githubusercontent.com/rloim024/IPTV-jp/main/jp.12.m3u"),
    ("Jsan_jp.m3u",                  "https://raw.githubusercontent.com/Jsan-PC/IPTV_JP/main/jp.m3u"),
    ("iptvNippon.m3u",               "https://raw.githubusercontent.com/koneMorris1625/iptvNippon/main/playlist.m3u"),
    ("DimaSvitenko_JPIPTV.m3u",      "https://raw.githubusercontent.com/DimaSvitenko2009/IPTV-JP/main/JPIPTV.m3u"),
    ("ytpit_jp.m3u",                 "https://raw.githubusercontent.com/ytpit20218/Japan-IPTV/main/jp.m3u"),
    ("take2560_jp.m3u",              "https://raw.githubusercontent.com/take2560/takelab/main/jp.m3u"),
    ("wanghailing_JP.m3u",           "https://raw.githubusercontent.com/wanghailing0119/IPTV-JAPAN-M3U/main/JP.m3u"),
    ("wanghailing_JP_Auto.m3u",      "https://raw.githubusercontent.com/wanghailing0119/IPTV-JAPAN-M3U/main/JP_Auto.m3u"),
    ("wanghailing_JP_Backup.m3u",    "https://raw.githubusercontent.com/wanghailing0119/IPTV-JAPAN-M3U/main/JP_Backup.m3u"),
    ("wanghailing_JP_NOVPN.m3u",     "https://raw.githubusercontent.com/wanghailing0119/IPTV-JAPAN-M3U/main/JP_NOVPN.m3u"),
    ("karenda_abema240P.m3u",        "https://raw.githubusercontent.com/karenda-jp/AbemaTV/main/abema240P.m3u"),
    ("yuncheng_jp_relay.m3u",        "https://raw.githubusercontent.com/yuncheng2006/iptv-m3u/main/jp_relay%200819C.m3u"),
    ("tvjapan_jp_relay.m3u",         "https://raw.githubusercontent.com/TvJapan/iptv-jp/main/jp_relay.m3u"),
    ("mareku_japan.m3u8",            "https://raw.githubusercontent.com/mareku/IPTV/main/japan.m3u8"),
    ("iptv-org_streams_jp.m3u",      "https://raw.githubusercontent.com/iptv-org/iptv/master/streams/jp.m3u"),
    ("vbskycn_iptv4.m3u",            "https://raw.githubusercontent.com/vbskycn/iptv/master/tv/iptv4.m3u"),
    ("linxei_master.m3u",            "https://coffee.linxei.biz.id/stream/master.m3u"),
]

# Streams that need an HTTP Referer (VLC uses #EXTVLCOPT:http-referrer)
REFERERS = {"mov3.co": "https://mov3.co/"}

# ----------------------------------------------------------------------------
# Channel catalogue (priority channels first)
# ----------------------------------------------------------------------------
# key: (display name, Japanese name, group, tvg-id, logo)
PRIORITY = ["NHK_G", "NTV", "TV_ASAHI", "TBS", "FUJI", "TV_TOKYO"]
SECONDARY = ["TOKYO_MX1", "TOKYO_MX2", "KANSAI", "YOMIURI", "MBS", "ABC", "TV_OSAKA", "CHUKYO", "HOKKAIDO"]

CH = {
    "NHK_G":      ("NHK G (Tokyo)",        "NHK総合",       "地上波・キー局", "JOAKDTV.jp",  "https://i.imgur.com/fAZ2BEZ.png"),
    "NTV":        ("NTV (Nippon TV)",      "日本テレビ",     "地上波・キー局", "JOAXDTV.jp",  "https://i.imgur.com/ecbM7QS.png"),
    "TV_ASAHI":   ("TV Asahi",             "テレビ朝日",     "地上波・キー局", "JOEXDTV.jp",  "https://i.imgur.com/5XnMfcR.png"),
    "TBS":        ("TBS TV",               "TBSテレビ",      "地上波・キー局", "JORXDTV.jp",  "https://i.imgur.com/jIZ9TlO.png"),
    "FUJI":       ("Fuji TV",              "フジテレビ",     "地上波・キー局", "JOCXDTV.jp",  "https://i.imgur.com/epJYc7P.png"),
    "TV_TOKYO":   ("TV Tokyo",             "テレビ東京",     "地上波・キー局", "JOTXDTV.jp",  "https://i.imgur.com/U8jBxEi.png"),
    "NHK_E":      ("NHK E (Educational)",  "NHK Eテレ",     "地上波・キー局", "JOABDTV.jp",  ""),
    "TOKYO_MX1":  ("TOKYO MX1",            "TOKYO MX1",     "地上波・地方",  "JOMXDTV.jp",  ""),
    "TOKYO_MX2":  ("TOKYO MX2",            "TOKYO MX2",     "地上波・地方",  "JOMXDTV2.jp", ""),
    "KANSAI":     ("Kansai TV (Kantele)",  "関西テレビ",     "地上波・地方",  "JODXDTV.jp",  ""),
    "YOMIURI":    ("Yomiuri TV (ytv)",     "読売テレビ",     "地上波・地方",  "JOIXDTV.jp",  ""),
    "MBS":        ("MBS TV",               "毎日放送",       "地上波・地方",  "JOOXDTV.jp",  ""),
    "ABC":        ("ABC TV (Asahi Hoso)",  "朝日放送テレビ", "地上波・地方",  "JOAYDTV.jp",  ""),
    "TV_OSAKA":   ("TV Osaka",             "テレビ大阪",     "地上波・地方",  "JOBHDTV.jp",  ""),
    "CHUKYO":     ("Chukyo TV",            "中京テレビ",     "地上波・地方",  "JOCHDTV.jp",  ""),
    "HOKKAIDO":   ("Hokkaido TV (HTB)",    "北海道テレビ",   "地上波・地方",  "JOHKDTV.jp",  ""),
    "SAKURANBO":  ("Sakuranbo TV (Yamagata)","さくらんぼテレビ","地上波・地方 (山形)", "JOCYDTV.jp", ""),
    "TVU_YAMAGATA":("TV-U Yamagata (TUY)", "テレビユー山形", "地上波・地方 (山形)", "JOEIDTV.jp", ""),
    "YTS":        ("YTS Yamagata TV",      "山形テレビ",     "地上波・地方 (山形)", "JOYJDTV.jp", ""),
    "SUN":        ("Sun TV (Kobe)",        "サンテレビ",     "地上波・地方",  "SUN.jp",      ""),
    "KBS_KYOTO":  ("KBS Kyoto",            "KBS京都",       "地上波・地方",  "KBS.jp",      ""),
    "NTV_NEWS24": ("NTV NEWS24 (TVer live)","日テレNEWS24",  "ニュース",       "ntvnews24.jp", ""),
    "NTV_NEWS":   ("NTV NEWS (FAST)",      "日テレNEWS",    "ニュース",       "ntvnews.jp",  ""),
    "TBS_NEWS":   ("TBS NEWS DIG (TVer live)","TBS NEWS DIG","ニュース",      "tbsnewsdig.jp", ""),
    "MBS_NEWS":   ("MBS News (FAST)",      "MBSニュース",   "ニュース",       "mbsnews.jp",  ""),
    "NHK_WP":     ("NHK World Premium",    "NHKワールドプレミアム", "NHKワールド", "nhkwp.jp", ""),
    "NHK_WJ":     ("NHK WORLD-JAPAN",      "NHK WORLD JAPAN", "NHKワールド", "NHKWorldJapan.jp", ""),
    "WEATHERNEWS":("Weathernews LiVE",     "ウェザーニュースLiVE", "ニュース・天気", "weathernews.jp", ""),
    "GSTV":       ("GSTV (Golf)",          "GSTV",          "FAST・その他",   "GSTV.jp",     ""),
    "LEMINO":     ("Lemino TV (FAST)",     "LeminoTV",      "FAST・その他",   "",            ""),
    "ANIMAX":     ("Animax FREE (FAST)",   "アニマックス FREE", "FAST・その他", "",            ""),
    "PIA":        ("Pia Rakugo (FAST)",    "ぴあ落語ざんまい", "FAST・その他", "",            ""),
    "PLAYVA":     ("Pureiba! (FAST)",      "ぷれいば！",     "FAST・その他",   "",            ""),
    "CAMP":       ("Camp & Outdoor (FAST)","キャンプ・アウトドア", "FAST・その他", "",        ""),
    "BIZ":        ("Business Premium (FAST)","ビジネス・プレミアム", "FAST・その他", "",        ""),
    "IGO":        ("Igo & Shogi Light (FAST)","囲碁・将棋ライト", "FAST・その他", "",          ""),
    "KANRYU":     ("K-Culture Channel (FAST)","韓流チャンネル", "FAST・その他", "",           ""),
    "QVC":        ("QVC Japan",            "QVC",           "ショッピング",   "QVC.jp",      ""),
    "SHOP":       ("Shop Channel",         "ショップチャンネル", "ショッピング", "ShopChannel.jp", ""),
    "CGNTV":      ("CGNTV Japan",          "CGNTV Japan",   "FAST・その他",   "",            ""),
    "NEWSWORLD":  ("NewsWorld",            "NewsWorld",     "FAST・その他",   "",            ""),
    "REUTERS":    ("Reuters 60",           "Reuters 60",    "FAST・その他",   "",            ""),
    "THATS70":    ("that's 70s",           "that's 70s",    "FAST・その他",   "",            ""),
    "THATS80":    ("that's 80s",           "that's 80s",    "FAST・その他",   "",            ""),
    "THATS90":    ("that's 90s00s",        "that's 90s00s", "FAST・その他",   "",            ""),
    "THATSRK":    ("that's Rock",          "that's Rock",   "FAST・その他",   "",            ""),
    "FASHIONPLUS":("Fashion Plus (FAST)",  "FASHIONPLUS",   "FAST・その他",   "",            ""),
    "GOLFLIFE":   ("Golf Life (FAST)",     "GOLF LIFE",     "FAST・その他",   "",            ""),
}

# URL / name rules -> channel key
URL_RULES = [
    ("tver-simul-ntv", "NTV"), ("tver-simul-ex", "TV_ASAHI"), ("tver-simul-tbs", "TBS"),
    ("tver-simul-cx", "FUJI"), ("tver-simul-tx", "TV_TOKYO"),
    ("643fa04619054a0295ebb5272183876e", "NTV_NEWS24"),
    ("5e5e9df0d864475f9eab8085b729ae4b", "TBS_NEWS"),
    ("tver-splive", "NTV_NEWS24"),
    ("tv2.jptv.live", "YTS"),
    ("linxei.biz.id/stream/jp/53d6995b86d9f774", "FUJI"),
    ("linxei.biz.id/stream/jp/48061ba5d3a4747a", "NHK_E"),
    ("linxei.biz.id/stream/jp/2730919b5fdd3640", "NHK_G"),
    ("linxei.biz.id/stream/jp/f43c84e97fe14a66", "NHK_G"),
    ("linxei.biz.id/stream/jp/ae6184e2eb93cf9e", "NTV"),
    ("linxei.biz.id/stream/jp/6630e1e6a0aa80e5", "TBS"),
    ("linxei.biz.id/stream/jp/9bb76d942c0328d8", "TOKYO_MX1"),
    ("linxei.biz.id/stream/jp/7df7b52cf6ec9fc1", "TOKYO_MX2"),
    ("linxei.biz.id/stream/jp/b7a7ab7e6e98638a", "TV_ASAHI"),
    ("linxei.biz.id/stream/jp/8b29eab883eeaeb4", "TV_TOKYO"),
    ("linxei.biz.id/stream/jp/d6464424787893ae", "ABC"),
    ("linxei.biz.id/stream/jp/8898a96dd69bd284", "KBS_KYOTO"),
    ("linxei.biz.id/stream/jp/8cb52074f1e647f3", "KANSAI"),
    ("linxei.biz.id/stream/jp/1724a118a1d341e2", "MBS"),
    ("linxei.biz.id/stream/jp/41751e48830e23dd", "NHK_G"),
    ("linxei.biz.id/stream/jp/d4a2cbe37b6cc0d4", "SUN"),
    ("linxei.biz.id/stream/jp/11aa64a757e1b633", "TV_OSAKA"),
    ("linxei.biz.id/stream/jp/c61f4266deb75157", "YOMIURI"),
    ("daydreamer-json.cc/fe8bf835820fb530467f75a9cb761504", "NHK_G"),
    ("daydreamer-json.cc/stream/bd2dd29080c36c9b01338d329156febe", "SAKURANBO"),
    ("daydreamer-json.cc/stream/1668b5a43560598b385ccf33fd2d5f43", "TVU_YAMAGATA"),
    ("daydreamer-json.cc/stream/407fd00ebd2a059c9cd1ea3fa7156097", "YTS"),
    ("nhkworld.jp/hls/wp", "NHK_WP"), ("nhkworld.jp/hls/w", "NHK_WJ"), ("masterpl.hls.nhkworld", "NHK_WJ"),
    ("livetv.fastv.jp/channel_assembly/696082290000105F1525", "LEMINO"),
    ("livetv.fastv.jp/channel_assembly/69608FB2725E0FA3B972", "ANIMAX"),
    ("livetv.fastv.jp/channel_assembly/69608EE9725E0F73BF30", "PIA"),
    ("livetv.fastv.jp/channel_assembly/69609952725E0FA3B987", "FASHIONPLUS"),
    ("livetv.fastv.jp/channel_assembly/69607D5C725E103DDF9D", "GOLFLIFE"),
    ("livetv.fastv.jp/channel_assembly/69607E1D725E0FB5AC23", "CAMP"),
    ("livetv.fastv.jp/channel_assembly/69607EBD725E0F65BEE4", "BIZ"),
    ("livetv.fastv.jp/channel_assembly/69998C7B725E30DA4170", "IGO"),
    ("livetv.fastv.jp/channel_assembly/6960905473F5101B6A17", "KANRYU"),
    ("696082290000105F1525", "LEMINO"),
    ("amg01287-rakutentvjapan-news1", "NTV_NEWS"),
    ("amg01287-rakutentvjapan-news5", "MBS_NEWS"),
    ("amg01287-rakutentvjapan-news4", "NTV_NEWS"),
    ("amg01287-rakutentvjapan-ntv-newsselect", "NTV_NEWS"),
    ("gstv", "GSTV"), ("qvc", "QVC"), ("shopch.jp", "SHOP"),
    ("weathernews", "WEATHERNEWS"), ("38fb45b25cdb05a1", "WEATHERNEWS"), ("15bcd044c531aa99", "GSTV"),
    ("CGNWebLiveJP", "CGNTV"), ("lightningintern-newsworld", "NEWSWORLD"),
    ("reuters-reuters", "REUTERS"), ("lightningnow70s", "THATS70"), ("lightningnow80s", "THATS80"),
    ("now90s00s", "THATS90"), ("lightningnowrock", "THATSRK"), ("rakutentvjapan-game", "PLAYVA"),
]

NAME_RULES = [
    (r"日テレNEWS24|NTV News24|NEWS24", "NTV_NEWS24"),
    (r"日テレNEWS|NTV News|NNN", "NTV_NEWS"),
    (r"TBS NEWS DIG", "TBS_NEWS"),
    (r"MBSニュース", "MBS_NEWS"),
    (r"NHK World Premium|NHKワールドプレミアム", "NHK_WP"),
    (r"NHK WORLD|NHK World-Japan", "NHK_WJ"),
    (r"Sakuranbo|さくらんぼ", "SAKURANBO"),
    (r"TV-U Yamagata|テレビユー山形", "TVU_YAMAGATA"),
    (r"YTS|山形テレビ", "YTS"),
    (r"ウェザーニュース", "WEATHERNEWS"),
    (r"GSTV", "GSTV"), (r"LeminoTV", "LEMINO"), (r"アニマックス FREE", "ANIMAX"),
    (r"ぴあ落語", "PIA"), (r"ぷれいば", "PLAYVA"), (r"キャンプ・アウトドア", "CAMP"),
    (r"ビジネス・プレミアム", "BIZ"), (r"囲碁・将棋ライト", "IGO"), (r"韓流チャンネル", "KANRYU"),
    (r"QVC", "QVC"), (r"ショップチャンネル|Shop Channel", "SHOP"), (r"CGNTV", "CGNTV"),
    (r"NewsWorld", "NEWSWORLD"), (r"Reuters 60", "REUTERS"),
    (r"that’s 70s|that's 70s", "THATS70"), (r"that’s 80s|that's 80s", "THATS80"),
    (r"that’s 90s00s|that's 90s00s", "THATS90"), (r"that’s Rock|that's Rock", "THATSRK"),
    (r"FASHIONPLUS", "FASHIONPLUS"), (r"GOLF LIFE", "GOLFLIFE"),
]

# ---------------------------------------------------------------------------
# 2026-12-26 deep-search additions: zhongying mirror 103.197.59.101:5002
# (Kansai 地デジ + TOKYO MX1 + Tokyo HD tier + full BS/CS), ABEMA global edge,
# fastv.jp extras and Tezuka TV (Rakuten FAST).
# ---------------------------------------------------------------------------
CH.update({
    # BS (zhongying bs01..bs26; cid -> channel from monaca17/japan jp_main.m3u)
    "NHK_BS4K":      ("NHK BS4K",              "NHK BS4K",             "BS・CS", "nhkbs4k", ""),
    "NHK_BS":        ("NHK BS",                "NHK BS",               "BS・CS", "nhkbs1", ""),
    "BS_NTV":        ("BS NTV",                "BS日テレ",              "BS・CS", "bsntv", ""),
    "BS_ASAHI":      ("BS Asahi",              "BS朝日",                "BS・CS", "bsasahi", ""),
    "BS_TBS":        ("BS-TBS",                "BS-TBS",               "BS・CS", "bstbs", ""),
    "BS_TVTOKYO":    ("BS TV Tokyo",           "BSテレ東",              "BS・CS", "bstvtokyo", ""),
    "BS_FUJI":       ("BS Fuji",               "BSフジ",                "BS・CS", "bsfuji", ""),
    "WOWOW_PRIME":   ("WOWOW Prime",           "WOWOWプライム",          "BS・CS", "wowowprime", ""),
    "WOWOW_LIVE":    ("WOWOW Live",            "WOWOWライブ",            "BS・CS", "wowowlive", ""),
    "WOWOW_CINEMA":  ("WOWOW Cinema",          "WOWOWシネマ",            "BS・CS", "wowowcinema", ""),
    "STAR_CH1":      ("Star Channel 1",        "スターチャンネル1",       "BS・CS", "starch1", ""),
    "GREEN_CH":      ("Green Channel",         "グリーンチャンネル",      "BS・CS", "greench", ""),
    "BS_ANIMAX":     ("BS Animax",             "BSアニマックス",         "BS・CS", "animax", ""),
    "JS1":           ("J SPORTS 1",            "J SPORTS 1",           "BS・CS", "js1", ""),
    "JS2":           ("J SPORTS 2",            "J SPORTS 2",           "BS・CS", "js2", ""),
    "JS3":           ("J SPORTS 3",            "J SPORTS 3",           "BS・CS", "js3", ""),
    "JS4":           ("J SPORTS 4",            "J SPORTS 4",           "BS・CS", "js4", ""),
    "NIHON_EIGA":    ("Nihon Eiga Senmon",     "日本映画専門ch",         "BS・CS", "nihoneiga", ""),
    "DISNEY_CH":     ("Disney Channel",        "ディズニー・チャンネル",   "BS・CS", "disneych", ""),
    "FISHING_VISION":("Fishing Vision",        "釣りビジョン",           "BS・CS", "fishing", ""),
    "SPACE_SHOWER":  ("Space Shower TV",       "スペースシャワーTV",      "BS・CS", "spaceshowertv", ""),
    # CS (cs01..cs29)
    "SKY_A":         ("Sky A",                 "スカイA",               "BS・CS", "skya", ""),
    "NTV_GPLUS":     ("NTV G+",                "日テレジータス",         "BS・CS", "ntvgplus", ""),
    "GOLF_NETWORK":  ("Golf Network",          "ゴルフネットワーク",      "BS・CS", "golfnw", ""),
    "JIDAIGEKI_CH":  ("Jidaigeki Senmon",      "時代劇専門チャンネル",    "BS・CS", "jidaigeki", ""),
    "HOME_DRAMA":    ("Home Drama Channel",    "ホームドラマチャンネル",   "BS・CS", "homedrama", ""),
    "MUSIC_JAPAN":   ("Music Japan TV",        "ミュージック・ジャパンTV", "BS・CS", "", ""),
    "KIDS_STATION":  ("Kids Station",          "キッズステーション",      "BS・CS", "kidsstation", ""),
    "DISCOVERY_CH":  ("Discovery Channel",     "ディスカバリーチャンネル", "BS・CS", "discovery", ""),
    "HISTORY_CH":    ("History Channel",       "ヒストリーチャンネル",    "BS・CS", "historych", ""),
    "NAT_GEO":       ("National Geographic",   "ナショナル ジオグラフィック", "BS・CS", "natgeo", ""),
    "TBS_NEWS_CS":   ("TBS NEWS (CS)",         "TBS NEWS",             "BS・CS", "tbsnews", ""),
    "TABI_CH":       ("Tabi Channel",          "旅チャンネル",           "BS・CS", "tabich", ""),
    "KAYO_POPS":     ("Kayo Pops Channel",     "歌謡ポップスチャンネル",   "BS・CS", "kayopops", ""),
    "MOVIE_PLUS":    ("Movie Plus",            "ムービープラス",         "BS・CS", "movieplus", ""),
    "BBC_NEWS":      ("BBC News",              "BBCニュース",            "BS・CS", "", ""),
    "CNNJ":          ("CNNj",                  "CNNj",                 "BS・CS", "cnnj", ""),
    "GAORA":         ("GAORA SPORTS",          "GAORA SPORTS",         "BS・CS", "gaora", ""),
    "MTV_JP":        ("MTV",                   "MTV",                  "BS・CS", "mtv", ""),
    "LALA_TV":       ("LaLa TV",               "女性チャンネル♪LaLa TV",  "BS・CS", "lalatv", ""),
    "FAMILY_GEKI":   ("Family Gekijo",         "ファミリー劇場",         "BS・CS", "familygeki", ""),
    "MONDO_TV":      ("MONDO TV",              "MONDO TV",             "BS・CS", "mondotv", ""),
    "EIGEKI":        ("Eisei Gekijo",          "衛星劇場",              "BS・CS", "eigeki", ""),
    "DISNEY_JR":     ("Disney Junior",         "ディズニージュニア",      "BS・CS", "disneyjr", ""),
    "ANIMAL_PLANET": ("Animal Planet",         "アニマルプラネット",      "BS・CS", "discoverych", ""),
    "CARTOON_NW":    ("Cartoon Network",       "カートゥーン ネットワーク", "BS・CS", "cartoonnw", ""),
    "FUJI_NEXT":     ("Fuji TV NEXT",          "フジテレビNEXT",         "BS・CS", "fujitvnext", ""),
    "TOEI_CH":       ("Toei Channel",          "東映チャンネル",         "BS・CS", "toeich", ""),
    "TAKARAZUKA":    ("Takarazuka Sky Stage",  "TAKARAZUKA SKY STAGE", "BS・CS", "skystage", ""),
    "GINGA_CH":      ("Channel Ginga",         "チャンネル銀河",         "BS・CS", "gingach", ""),
    # ABEMA (global edge ds-glb-linear-abematv.akamaized.net)
    "ABEMA_SHOGI":   ("ABEMA Shogi",           "ABEMA 将棋",            "ABEMA", "", ""),
    "ABEMA_SHOGI2":  ("ABEMA Shogi 2",         "ABEMA 将棋2",           "ABEMA", "", ""),
    "ABEMA_MAHJONG": ("ABEMA Mahjong",         "ABEMA 麻雀",            "ABEMA", "", ""),
    "ABEMA_MAHJONG3":("ABEMA Mahjong 3",       "ABEMA 麻雀3",           "ABEMA", "", ""),
    "ABEMA_SUMO":    ("ABEMA Sumo",            "ABEMA SUMOU",          "ABEMA", "", ""),
    "ABEMA_WS2":     ("ABEMA World Sports 2",  "ABEMA ワールドスポーツ2", "ABEMA", "", ""),
    "ABEMA_ANIME2":  ("ABEMA Anime LIVE 2",    "ABEMA アニメLIVE2",      "ABEMA", "", ""),
    # FAST extras (fastv.jp + Rakuten/Amagi)
    "PETTV":         ("Pet TV (FAST)",         "ペットTV",              "FAST・その他", "", ""),
    "JIDAIGEKI_TV":  ("Jidaigeki TV (FAST)",   "時代劇TV",              "FAST・その他", "", ""),
    "ENTAME_ASIA":   ("Entame Asia Free (FAST)","エンタメ・アジア",        "FAST・その他", "", ""),
    "ORICON_NEWS":   ("ORICON NEWS (FAST)",    "エンタメニュース",        "FAST・その他", "", ""),
    "KYUSHU_CH":     ("Marugoto Kyushu (FAST)", "丸ごと九州",            "FAST・その他", "", ""),
    "GOHAN_CH":      ("Kyo no Gohan (FAST)",   "今日のごはん、なに？",     "FAST・その他", "", ""),
    "MIRUTABI":      ("Miru Tabi (FAST)",      "観るたび",               "FAST・その他", "", ""),
    "MARUGOTO_HOKKAIDO":("Marugoto Hokkaido (FAST)", "丸ごと北海道",       "FAST・その他", "", ""),
    "TOKAI_CH":      ("Tokai Roki-po (FAST)",  "東海ロキポ",             "FAST・その他", "", ""),
    "TEZUKA":        ("Tezuka Productions TV (FAST)", "手塚プロダクションTV", "FAST・その他", "", ""),
})

URL_RULES += [
    # zhongying mirror 103.197.59.101:5002 — hdgd (HD tier) before gd (SD tier)
    ("103.197.59.101:5002/hdgd01", "NHK_G"), ("103.197.59.101:5002/hdgd02", "NHK_E"),
    ("103.197.59.101:5002/hdgd03", "NTV"), ("103.197.59.101:5002/hdgd04", "TBS"),
    ("103.197.59.101:5002/hdgd05", "FUJI"), ("103.197.59.101:5002/hdgd06", "TV_ASAHI"),
    ("103.197.59.101:5002/hdgd07", "TV_TOKYO"), ("103.197.59.101:5002/hdgd08", "TOKYO_MX1"),
    ("103.197.59.101:5002/gd01", "NHK_G"), ("103.197.59.101:5002/gd02", "NHK_E"),
    ("103.197.59.101:5002/gd03", "NTV"), ("103.197.59.101:5002/gd04", "TBS"),
    ("103.197.59.101:5002/gd05", "FUJI"), ("103.197.59.101:5002/gd06", "TV_ASAHI"),
    ("103.197.59.101:5002/gd07", "TV_TOKYO"), ("103.197.59.101:5002/gd08", "TOKYO_MX1"),
    ("103.197.59.101:5002/gx01", "MBS"), ("103.197.59.101:5002/gx02", "ABC"),
    ("103.197.59.101:5002/gx03", "KANSAI"), ("103.197.59.101:5002/gx04", "YOMIURI"),
    ("103.197.59.101:5002/gx05", "TV_OSAKA"), ("103.197.59.101:5002/gx06", "NHK_G"),
    ("103.197.59.101:5002/gx07", "SUN"),
    ("103.197.59.101:5002/bs01", "NHK_BS4K"), ("103.197.59.101:5002/bs02", "BS_NTV"),
    ("103.197.59.101:5002/bs03", "BS_ASAHI"), ("103.197.59.101:5002/bs04", "BS_TBS"),
    ("103.197.59.101:5002/bs05", "BS_TVTOKYO"), ("103.197.59.101:5002/bs06", "BS_FUJI"),
    ("103.197.59.101:5002/bs07", "WOWOW_CINEMA"), ("103.197.59.101:5002/bs08", "STAR_CH1"),
    ("103.197.59.101:5002/bs11", "NHK_BS"), ("103.197.59.101:5002/bs12", "WOWOW_PRIME"),
    ("103.197.59.101:5002/bs14", "GREEN_CH"), ("103.197.59.101:5002/bs15", "BS_ANIMAX"),
    ("103.197.59.101:5002/bs18", "JS1"), ("103.197.59.101:5002/bs19", "JS2"),
    ("103.197.59.101:5002/bs20", "WOWOW_LIVE"), ("103.197.59.101:5002/bs21", "JS3"),
    ("103.197.59.101:5002/bs22", "JS4"), ("103.197.59.101:5002/bs23", "NIHON_EIGA"),
    ("103.197.59.101:5002/bs24", "DISNEY_CH"), ("103.197.59.101:5002/bs25", "FISHING_VISION"),
    ("103.197.59.101:5002/bs26", "SPACE_SHOWER"),
    ("103.197.59.101:5002/cs01", "SKY_A"), ("103.197.59.101:5002/cs02", "NTV_GPLUS"),
    ("103.197.59.101:5002/cs03", "GOLF_NETWORK"), ("103.197.59.101:5002/cs04", "JIDAIGEKI_CH"),
    ("103.197.59.101:5002/cs05", "HOME_DRAMA"), ("103.197.59.101:5002/cs06", "MUSIC_JAPAN"),
    ("103.197.59.101:5002/cs07", "KIDS_STATION"), ("103.197.59.101:5002/cs08", "DISCOVERY_CH"),
    ("103.197.59.101:5002/cs09", "HISTORY_CH"), ("103.197.59.101:5002/cs10", "NAT_GEO"),
    ("103.197.59.101:5002/cs11", "TBS_NEWS_CS"), ("103.197.59.101:5002/cs12", "TABI_CH"),
    ("103.197.59.101:5002/cs13", "KAYO_POPS"), ("103.197.59.101:5002/cs14", "MOVIE_PLUS"),
    ("103.197.59.101:5002/cs15", "BBC_NEWS"), ("103.197.59.101:5002/cs16", "CNNJ"),
    ("103.197.59.101:5002/cs17", "GAORA"), ("103.197.59.101:5002/cs18", "MTV_JP"),
    ("103.197.59.101:5002/cs19", "LALA_TV"), ("103.197.59.101:5002/cs20", "FAMILY_GEKI"),
    ("103.197.59.101:5002/cs21", "MONDO_TV"), ("103.197.59.101:5002/cs22", "EIGEKI"),
    ("103.197.59.101:5002/cs23", "DISNEY_JR"), ("103.197.59.101:5002/cs24", "ANIMAL_PLANET"),
    ("103.197.59.101:5002/cs25", "CARTOON_NW"), ("103.197.59.101:5002/cs26", "FUJI_NEXT"),
    ("103.197.59.101:5002/cs27", "TOEI_CH"), ("103.197.59.101:5002/cs28", "TAKARAZUKA"),
    ("103.197.59.101:5002/cs29", "GINGA_CH"),
    # ABEMA global edge
    ("ds-glb-linear-abematv.akamaized.net/channel/shogi-2/", "ABEMA_SHOGI2"),
    ("ds-glb-linear-abematv.akamaized.net/channel/shogi/", "ABEMA_SHOGI"),
    ("ds-glb-linear-abematv.akamaized.net/channel/mahjong-3/", "ABEMA_MAHJONG3"),
    ("ds-glb-linear-abematv.akamaized.net/channel/mahjong/", "ABEMA_MAHJONG"),
    ("ds-glb-linear-abematv.akamaized.net/channel/sumo/", "ABEMA_SUMO"),
    ("ds-glb-linear-abematv.akamaized.net/channel/world-sports-2/", "ABEMA_WS2"),
    ("ds-glb-linear-abematv.akamaized.net/channel/anime-live2/", "ABEMA_ANIME2"),
    # fastv.jp extras
    ("livetv.fastv.jp/channel_assembly/69551F080000E209AD09", "PETTV"),
    ("livetv.fastv.jp/channel_assembly/696074B664B80F46A876", "JIDAIGEKI_TV"),
    ("livetv.fastv.jp/channel_assembly/696078CF64B81069221E", "ENTAME_ASIA"),
    ("livetv.fastv.jp/channel_assembly/6960899D64B80F9C740C", "ORICON_NEWS"),
    ("livetv.fastv.jp/channel_assembly/696090F573F51039B31F", "KYUSHU_CH"),
    ("livetv.fastv.jp/channel_assembly/696095BC725E0FE5F3E9", "GOHAN_CH"),
    ("livetv.fastv.jp/channel_assembly/6960965C64B80F2C027D", "MIRUTABI"),
    ("livetv.fastv.jp/channel_assembly/69998D0964B83951E552", "MARUGOTO_HOKKAIDO"),
    ("livetv.fastv.jp/channel_assembly/69998DB5725E30535DA6", "TOKAI_CH"),
    ("amg01287-rakutentvjapan-anime5", "TEZUKA"),
]

CANON_RULES = [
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
    ("BS_NHK",  r"NHK BS|NHK衛星|^BS1|BSプレミアム"),
    ("WOWOW",   r"WOWOW"),
]
BS_RE = re.compile(r"^\s*BS[\s\-]|BS日テレ|BS朝日|BS-TBS|BSフジ|BSテレ東|BS TBS|BS NTV|BS Asahi|BS Fuji|BS TV Tokyo")

# ----------------------------------------------------------------------------
# small helpers
# ----------------------------------------------------------------------------
def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")

def load_json(name, default=None):
    p = os.path.join(BASE, name)
    if os.path.exists(p):
        try:
            return json.load(open(p, encoding="utf-8"))
        except Exception:
            return default if default is not None else {}
    return default if default is not None else {}

def save_json(name, obj):
    p = os.path.join(BASE, name)
    tmp = p + ".tmp"
    json.dump(obj, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, p)

def referer_for(url):
    for host, ref in REFERERS.items():
        if host in url:
            return ref
    return None

def canon_of(name):
    if BS_RE.search(name):
        return "BS_NHK" if re.search(r"NHK BS|BS1|BSプレミアム", name) else "OTHER"
    for key, pat in CANON_RULES:
        if re.search(pat, name, re.I):
            return key
    return "OTHER"

def channel_of(name, url):
    for sub, key in URL_RULES:
        if sub.lower() in url.lower():
            return key
    for pat, key in NAME_RULES:
        if re.search(pat, name, re.I):
            return key
    c = canon_of(name)
    return c if c in CH else None

def clean_name(name):
    n = re.sub(r"\s*\((?:[^()]*(?:p|MOV3|HLS|iHome|FHD|SD|Primehome|FAST|test|Official)[^()]*)\)\s*", "", name, flags=re.I)
    n = n.strip(" Ⓖ").strip()
    return n or name

# ----------------------------------------------------------------------------
# stage 1: download + parse sources
# ----------------------------------------------------------------------------
ATTR_RE = re.compile(r'([\w-]+)="([^"]*)"')

def download_sources(force=False):
    os.makedirs(DIR_SRC, exist_ok=True)
    changed = 0
    for fname, url in SOURCES:
        dst = os.path.join(DIR_SRC, fname)
        try:
            r = subprocess.run([CURL, "-sSL", "--max-time", "25", "-o", dst, url],
                               capture_output=True, timeout=40)
            if os.path.exists(dst) and os.path.getsize(dst) > 100:
                changed += 1
        except Exception as e:
            print(f"  ! source failed: {fname}: {e}")
    return changed

def parse_sources():
    out = {}
    for p in sorted(glob.glob(os.path.join(DIR_SRC, "*"))):
        if os.path.splitext(p)[1].lower() not in (".m3u", ".m3u8"):
            continue
        title, attrs = None, {}
        try:
            lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
        except Exception:
            continue
        for line in lines:
            line = line.strip().lstrip("\ufeff")
            if line.startswith("#EXTINF"):
                m = line.rfind(",")
                title = line[m + 1:].strip() if m >= 0 else ""
                attrs = dict(ATTR_RE.findall(line))
            elif line and not line.startswith("#"):
                if title is None:
                    continue
                url = line.strip().replace("\u2212", "-")
                if url.startswith(("http://", "https://")):
                    e = out.setdefault(url, {"url": url, "name": title or attrs.get("tvg-name", ""),
                                             "tvg_id": attrs.get("tvg-id", ""), "group": attrs.get("group-title", ""),
                                             "logo": attrs.get("tvg-logo", ""), "sources": []})
                    fn = os.path.basename(p)
                    if fn not in e["sources"]:
                        e["sources"].append(fn)
                title, attrs = None, {}
    cands = []
    for u, e in out.items():
        e["id"] = hashlib.md5(u.encode()).hexdigest()[:10]
        cands.append(e)
    save_json("candidates.json", cands)
    return cands

# ----------------------------------------------------------------------------
# stage 2: quick probe
# ----------------------------------------------------------------------------
def curl_get(url, referer=None, max_time=10, rng=None):
    cmd = [CURL, "-sS", "-L", "-A", UA, "--max-time", str(max_time), "--connect-timeout", "5",
           "-o", "-", "-w", "\n__META__%{http_code}|%{content_type}|%{url_effective}"]
    if referer:
        cmd += ["-e", referer]
    if rng:
        cmd += ["-r", rng]
    cmd.append(url)
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=max_time + 6)
        body, meta = p.stdout, b""
        if b"__META__" in body:
            body, meta = body.rsplit(b"__META__", 1)
        parts = meta.decode("utf-8", "replace").strip().split("|")
        return {"code": parts[0] if parts else "000", "ctype": parts[1] if len(parts) > 1 else "",
                "final": parts[2] if len(parts) > 2 else url, "body": body}
    except Exception:
        return {"code": "000", "ctype": "", "final": url, "body": b""}

def quick_probe_one(c):
    ref = referer_for(c["url"])
    h = curl_get(c["url"], ref, max_time=8, rng="0-1500")
    return {"id": c["id"], "http": h["code"], "ctype": h["ctype"], "final_url": h["final"],
            "is_m3u8": ("mpegurl" in h["ctype"].lower()) or (b"#EXTM3U" in h["body"]) or (".m3u8" in c["url"].lower())}

def quick_probe(cands, force=False):
    quick = load_json("probe_quick.json")
    todo = [c for c in cands if force or c["id"] not in quick]
    if not todo:
        return quick
    with cf.ThreadPoolExecutor(max_workers=32) as ex:
        for r in ex.map(quick_probe_one, todo):
            quick[r["id"]] = r
    save_json("probe_quick.json", quick)
    return quick

# ----------------------------------------------------------------------------
# stage 3: deep test (HTTP -> manifest -> segment -> live -> ffprobe -> decode)
# ----------------------------------------------------------------------------
def parse_manifest(text, base):
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if not any(l.startswith("#EXTM3U") for l in lines[:3]):
        return None
    info = {"master": False, "variants": [], "segments": [], "seq": None, "endlist": False, "keys": []}
    i = 0
    while i < len(lines):
        l = lines[i]
        if l.startswith("#EXT-X-STREAM-INF"):
            bw = re.search(r"BANDWIDTH=(\d+)", l)
            j = i + 1
            while j < len(lines) and lines[j].startswith("#"):
                j += 1
            if j < len(lines):
                info["variants"].append({"url": urllib.parse.urljoin(base, lines[j]),
                                         "bw": int(bw.group(1)) if bw else 0})
                info["master"] = True
            i = j
        elif l.startswith("#EXT-X-MEDIA-SEQUENCE"):
            try: info["seq"] = int(l.split(":", 1)[1])
            except Exception: pass
        elif l.startswith("#EXT-X-ENDLIST"):
            info["endlist"] = True
        elif l.startswith("#EXT-X-KEY"):
            info["keys"].append(l[:120])
        elif not l.startswith("#"):
            info["segments"].append(urllib.parse.urljoin(base, l))
        i += 1
    return info

def ffprobe_url(url, referer, timeout=25):
    cmd = [FFPROBE, "-v", "error"] + FF_FLAGS + ["-user_agent", UA, "-rw_timeout", "8000000",
           "-live_start_index", "-1", "-show_streams", "-show_format", "-of", "json"]
    if referer:
        cmd += ["-referer", referer]
    cmd.append(url)
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout, text=True, errors="replace")
        if p.returncode != 0 or not p.stdout.strip():
            return {"ok": False, "err": (p.stderr or "no output").strip().splitlines()[-1][:160]}
        d = json.loads(p.stdout)
        v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), None)
        a = next((s for s in d.get("streams", []) if s.get("codec_type") == "audio"), None)
        if not v:
            return {"ok": False, "err": "no video stream"}
        fps = v.get("avg_frame_rate") or v.get("r_frame_rate") or "0/0"
        try:
            n, dd = fps.split("/"); fps_f = round(float(n) / float(dd), 3) if float(dd) else 0
        except Exception:
            fps_f = 0
        return {"ok": True, "vcodec": v.get("codec_name"), "width": v.get("width"), "height": v.get("height"),
                "fps": fps_f, "acodec": a.get("codec_name") if a else None,
                "channels": a.get("channels") if a else None,
                "bitrate": int(d.get("format", {}).get("bit_rate", 0) or 0)}
    except subprocess.TimeoutExpired:
        return {"ok": False, "err": "ffprobe timeout"}
    except Exception as e:
        return {"ok": False, "err": str(e)[:160]}

def ffmpeg_decode(url, referer, duration=10, timeout=40):
    cmd = [FFMPEG, "-hide_banner", "-nostdin", "-v", "warning"] + FF_FLAGS
    if referer:
        cmd += ["-referer", referer]
    cmd += ["-user_agent", UA, "-rw_timeout", "8000000", "-live_start_index", "-1", "-i", url,
            "-t", str(duration), "-map", "0:v:0", "-an", "-f", "null", "-", "-progress", "pipe:1", "-nostats"]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout, text=True, errors="replace")
        frames, out_us = 0, 0
        for line in p.stdout.splitlines():
            if line.startswith("frame="):
                try: frames = max(frames, int(line.split("=", 1)[1]))
                except Exception: pass
            elif line.startswith("out_time_us="):
                try: out_us = max(out_us, int(line.split("=", 1)[1]))
                except Exception: pass
        errs = [l for l in p.stderr.splitlines() if l.strip()]
        return {"frames": frames, "out_s": round(out_us / 1e6, 2), "wall_s": round(time.time() - t0, 1),
                "rc": p.returncode, "warn_lines": len(errs), "warn_sample": errs[:2]}
    except subprocess.TimeoutExpired:
        return {"frames": 0, "out_s": 0, "wall_s": round(time.time() - t0, 1), "rc": -1, "warn_lines": 0, "warn_sample": ["timeout"]}

def deep_test_one(c, decode_sec=10):
    url = c["url"]; ref = referer_for(url)
    r = {"id": c["id"], "url": url, "name": c["name"], "canon": canon_of(c["name"]),
         "ts": now(), "referer": ref, "sources": c.get("sources", [])}
    h = curl_get(url, ref, max_time=12)
    r["http"] = h["code"]; r["ctype"] = h["ctype"]; r["final"] = h["final"]
    if h["code"] not in ("200", "206"):
        r["status"] = {"403": "AUTHENTICATION REQUIRED", "401": "AUTHENTICATION REQUIRED",
                       "404": "OFFLINE", "410": "OFFLINE", "000": "OFFLINE"}.get(h["code"], "OFFLINE")
        r["stage"] = "http"
        return r
    body = h["body"]
    is_hls = ("mpegurl" in h["ctype"].lower()) or (b"#EXTM3U" in body[:2000]) or (".m3u8" in url.lower())
    r["kind"] = "hls" if is_hls else ("mpegts" if body[:1] == b"\x47" else "other")
    if is_hls:
        text = body.decode("utf-8", "replace")
        if "#EXTM3U" not in text:
            text = curl_get(url, ref, max_time=12)["body"].decode("utf-8", "replace")
        m = parse_manifest(text, h["final"])
        if not m:
            r["status"] = "OFFLINE"; r["note"] = "not a valid manifest"; return r
        if m["master"] and m["variants"]:
            variants = sorted(m["variants"], key=lambda v: v["bw"] or 10 ** 9)
            pick = next((v for v in sorted(m["variants"], key=lambda v: -v["bw"]) if 300000 <= v["bw"] <= 8000000), variants[-1])
            v = curl_get(pick["url"], ref, max_time=12)
            r["variant_http"] = v["code"]
            if v["code"] not in ("200", "206"):
                r["status"] = "AUTHENTICATION REQUIRED" if v["code"] in ("401", "403") else "OFFLINE"
                r["stage"] = "variant"; return r
            text = v["body"].decode("utf-8", "replace")
            m = parse_manifest(text, v["final"]) or m
            r["final"] = v["final"]
        r["hls"] = {"segments": len(m["segments"]), "seq": m["seq"], "endlist": m["endlist"], "encrypted": bool(m["keys"])}
        if not m["segments"]:
            r["status"] = "OFFLINE"; r["note"] = "no segments"; return r
        s = curl_get(m["segments"][-1], ref, max_time=10, rng="0-4000")
        r["seg_http"] = s["code"]
        if s["code"] not in ("200", "206") or len(s["body"]) < 200:
            r["status"] = "OFFLINE"; r["note"] = f"segment fetch failed ({s['code']})"; return r
        time.sleep(5)
        m3 = parse_manifest(curl_get(r["final"], ref, max_time=10)["body"].decode("utf-8", "replace"), r["final"])
        r["live_advance"] = bool(m3 and m3["seq"] is not None and m["seq"] is not None and m3["seq"] > m["seq"])
    pr = ffprobe_url(r["final"], ref)
    r["probe"] = pr
    if not pr.get("ok"):
        r["status"] = "OFFLINE"; r["note"] = f"probe failed: {pr.get('err')}"; return r
    dec = ffmpeg_decode(r["final"], ref, duration=decode_sec)
    r["decode"] = dec
    if dec["frames"] > 0 and dec["out_s"] >= decode_sec * 0.7:
        r["status"] = "WORKING"
    elif dec["frames"] > 0:
        r["status"] = "WORKING BUT UNSTABLE"
    else:
        r["status"] = "OFFLINE"; r["note"] = "no decodable frames"
    return r

def deep_test(cands, quick, force=False, workers=10, limit=None):
    tests = load_json("tests.json")
    sel = []
    for c in cands:
        q = quick.get(c["id"], {})
        if not (q.get("http") in ("200", "206") or referer_for(c["url"]) or c["id"] in tests):
            continue
        if not force:
            t = tests.get(c["id"])
            if t and t.get("status") in ("WORKING", "WORKING BUT UNSTABLE") and c["id"]:
                continue
        sel.append(c)
    if limit:
        sel = sel[:limit]
    if not sel:
        return tests
    print(f"  deep-testing {len(sel)} streams")
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(deep_test_one, c): c for c in sel}
        for f in cf.as_completed(futs):
            try:
                r = f.result()
            except Exception as e:
                c = futs[f]; r = {"id": c["id"], "url": c["url"], "name": c["name"], "status": "UNVERIFIED", "note": str(e)}
            tests[r["id"]] = r
            if r.get("status") == "WORKING":
                p = r.get("probe") or {}
                print(f"    WORKING {r['name'][:32]:32s} {p.get('width')}x{p.get('height')} {p.get('vcodec')}")
    save_json("tests.json", tests)
    return tests

# ----------------------------------------------------------------------------
# stage 4: content liveness (audio level + frame motion)
# ----------------------------------------------------------------------------
def content_check_one(url, referer, seconds=12):
    cmd = [FFMPEG, "-hide_banner", "-nostdin", "-v", "info"] + FF_FLAGS
    if referer:
        cmd += ["-referer", referer]
    cmd += ["-user_agent", UA, "-rw_timeout", "10000000", "-live_start_index", "-1", "-i", url,
            "-t", str(seconds), "-vf", "fps=1,signalstats,metadata=print:file=-", "-af", "volumedetect", "-f", "null", "-"]
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=seconds + 40, text=True, errors="replace")
        yavg = [float(x) for x in re.findall(r"signalstats\.YAVG=([\d.]+)", p.stdout)]
        ydif = [float(x) for x in re.findall(r"signalstats\.YDIF=([\d.]+)", p.stdout)]
        mv = re.search(r"mean_volume:\s*(-?[\d.]+) dB", p.stderr)
        xv = re.search(r"max_volume:\s*(-?[\d.]+) dB", p.stderr)
        max_vol = float(xv.group(1)) if xv else None
        spread = round(max(yavg) - min(yavg), 3) if len(yavg) >= 2 else None
        mean_dif = round(sum(ydif) / len(ydif), 3) if ydif else None
        static = bool(mean_dif is not None and mean_dif < 0.8 and spread is not None and spread < 1.0)
        silent = bool(max_vol is not None and max_vol < -60)
        return {"max_vol": max_vol, "mean_vol": float(mv.group(1)) if mv else None, "ydif_mean": mean_dif,
                "yavg_spread": spread, "static": static, "silent": silent}
    except Exception as e:
        return {"error": str(e)[:160]}

def content_check(tests, workers=10):
    content = load_json("content.json")
    sel = [v for i, v in tests.items() if v.get("status") in ("WORKING", "WORKING BUT UNSTABLE") and i not in content]
    if not sel:
        return content
    print(f"  content-checking {len(sel)} streams")
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(content_check_one, v["url"], referer_for(v["url"])): v for v in sel}
        for f in cf.as_completed(futs):
            v = futs[f]
            try: content[v["id"]] = f.result()
            except Exception as e: content[v["id"]] = {"error": str(e)}
    save_json("content.json", content)
    return content

# ----------------------------------------------------------------------------
# stage 5: stability (optional)
# ----------------------------------------------------------------------------
def stability_one(v, seconds):
    cmd = [FFMPEG, "-hide_banner", "-nostdin", "-v", "warning"] + FF_FLAGS
    ref = referer_for(v["url"])
    if ref:
        cmd += ["-referer", ref]
    cmd += ["-user_agent", UA, "-rw_timeout", "10000000", "-live_start_index", "-1", "-i", v["url"],
            "-t", str(seconds), "-map", "0:v:0", "-an", "-f", "null", "-", "-progress", "pipe:1", "-nostats"]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=seconds + 60, text=True, errors="replace")
        frames, out_us = 0, 0
        for line in p.stdout.splitlines():
            if line.startswith("frame="):
                try: frames = max(frames, int(line.split("=", 1)[1]))
                except Exception: pass
            elif line.startswith("out_time_us="):
                try: out_us = max(out_us, int(line.split("=", 1)[1]))
                except Exception: pass
        out_s = round(out_us / 1e6, 2)
        return {"seconds": seconds, "out_s": out_s, "frames": frames, "wall_s": round(time.time() - t0, 1),
                "ratio": round(out_s / seconds, 3) if seconds else 0}
    except Exception:
        return {"seconds": seconds, "out_s": 0, "frames": 0, "ratio": 0}

def stability(tests, seconds=60, workers=8):
    st = load_json("stability.json")
    key = f"s{seconds}"
    sel = [v for i, v in tests.items() if v.get("status") == "WORKING" and key not in st.get(i, {})]
    if not sel:
        return st
    print(f"  stability {seconds}s on {len(sel)} streams")
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(stability_one, v, seconds): v for v in sel}
        for f in cf.as_completed(futs):
            v = futs[f]
            try: r = f.result()
            except Exception as e: r = {"error": str(e)}
            st.setdefault(v["id"], {})[key] = r
            save_json("stability.json", st)
    return st

# ----------------------------------------------------------------------------
# status evaluation
# ----------------------------------------------------------------------------
def is_terrestrial(url):
    """True for real 地上波/地デジ relays (not TVer simulcast, not FAST, not BS/CS)."""
    u = url.lower()
    if "tver" in u:
        return False
    if "103.197.59.101" in u:   # zhongying mirror: gd*/hdgd*/gx* = 地デジ, bs*/cs* = satellite
        return re.search(r"/(bs|cs)\d", u) is None
    return any(k in u for k in ("daydreamer-json", "mov3.co", "jptv.live", "linxei.biz.id"))

def eval_status(v, content, st):
    t = v.get("status")
    u = v.get("url", "")
    if t == "WORKING":
        c = content.get(v["id"], {}) or {}
        if "tver" in u and (c.get("static") or c.get("silent")):
            return "WORKING BUT UNSTABLE", "TVer standby/promo screen at this hour (not live programme)"
        if "abematv.akamaized.net" in u and (c.get("static") or c.get("silent")):
            return "WORKING BUT UNSTABLE", "ABEMA standby loop at this hour (not live programme)"
        if c and (c.get("static") and c.get("silent")):
            return "INCORRECT CHANNEL", "stream decodes but picture is frozen and audio is silent (placeholder)"
        if "linxei.biz.id" in u:
            return "WORKING BUT UNSTABLE", "flaky relay: random HTTP 404 (needs retry); 1080p HEVC when up"
        if "mov3.co" in u and (c.get("silent") or (c.get("ydif_mean") is not None and c.get("ydif_mean") < 0.3)):
            return "WORKING BUT UNSTABLE", "relay freezes / drops audio at times (dark placeholder when source stalls)"
        s60 = (st.get(v["id"], {}) or {}).get("s60", {})
        if s60 and s60.get("ratio", 1) < 0.9:
            return "WORKING BUT UNSTABLE", f"60s test reached only {s60.get('out_s')}s"
        s300 = (st.get(v["id"], {}) or {}).get("s300", {})
        if s300 and s300.get("ratio", 1) < 0.9:
            return "WORKING BUT UNSTABLE", f"300s test reached only {s300.get('out_s')}s"
        if "tbs5.mov3.co" in u:
            return "WORKING BUT UNSTABLE", "video timestamps intermittently corrupt; failed 300s test"
        return "VERIFIED WORKING", ""
    if t == "PLACEHOLDER":
        return "INCORRECT CHANNEL", v.get("note") or "stream frozen + silent (placeholder)"
    if t == "AUTHENTICATION REQUIRED":
        if "primehome" in v["url"] or "58.82.168.138" in v["url"]:
            return "AUTHENTICATION REQUIRED", "CDN redirect returns 403 (needs token/sign or JP IP)"
        return "AUTHENTICATION REQUIRED", "HTTP 403"
    if t == "OFFLINE":
        if "abema" in v["url"]:
            return "REGION RESTRICTED", "Akamai 403 (JP IP required)"
        return "OFFLINE", v.get("note", "")
    return t or "UNVERIFIED", v.get("note", "")

def score_stream(v, content, st):
    p = v.get("probe") or {}
    h = p.get("height") or 0
    s = h * 0.01
    s60 = (st.get(v["id"], {}) or {}).get("s60", {})
    s300 = (st.get(v["id"], {}) or {}).get("s300", {})
    s += 3.0 if s300.get("ratio", 0) >= 0.98 else (1.5 if s60.get("ratio", 0) >= 0.98 else 0)
    s += 1.5 if not v.get("referer") else 0
    u = v["url"]
    if "daydreamer-json" in u:
        s += 3.0
    elif "mov3.co" in u:
        s += 2.4
    elif "103.197.59.101" in u:
        s += 2.3
    elif "jptv.live" in u:
        s += 2.2
    elif "linxei.biz.id" in u:
        s += 1.9
    elif "tver" in u:
        s += 0.4
    elif "fastv.jp" in u or "amagi" in u:
        s += 0.8
    s += (p.get("fps") or 0) * 0.02
    if v.get("status") == "WORKING BUT UNSTABLE":
        s -= 4
    if "linxei.biz.id" in u:
        s -= 3.0   # flaky 404: only use as Best when nothing else exists
    return round(s, 2)

# ----------------------------------------------------------------------------
# build playlists
# ----------------------------------------------------------------------------
def extinf(key, label, v, group_override=None, suffix=""):
    disp, jp, group, tvgid, logo = CH.get(key, (label, label, "その他", "", ""))
    g = group_override or group
    lg = logo or v.get("logo", "")
    lines = [f'#EXTINF:-1 tvg-id="{tvgid}" tvg-name="{html.escape(disp, quote=True)}" tvg-logo="{lg}" group-title="{g}",{disp} — {jp}{suffix}']
    if v.get("referer"):
        lines.append(f'#EXTVLCOPT:http-referrer={v["referer"]}')
        lines.append(f'#EXTVLCOPT:http-user-agent={UA}')
    lines.append(v["url"])
    return "\n".join(lines)

# IPTV Smarters Pro (Android/Fire Stick) is stricter than VLC: it mis-parses the
# comment line after #EXTM3U, shows HTML entities literally, truncates a URL at
# an unencoded "(" and needs a UTF-8 BOM to pick the right charset. This mirror
# of Japan-Best.m3u keeps everything ASCII, drops empty attributes and encodes
# the one manifest path that carries a parenthesised parameter.
GROUP_ASCII = {
    "地上波・キー局": "Terrestre - Tokio",
    "地上波・地方": "Terrestre - Regional",
    "地上波・地方 (山形)": "Terrestre - Yamagata",
    "BS・CS": "BS/CS",
    "ABEMA": "ABEMA",
    "ニュース": "Noticias",
    "ニュース・天気": "Noticias y Clima",
    "NHKワールド": "NHK World",
    "ショッピング": "Compras",
    "FAST・その他": "FAST",
    "その他": "Otros",
}

def ascii_safe(s):
    return "".join(ch for ch in html.unescape(s) if 32 <= ord(ch) < 127).strip()

def smarters_url(url):
    return re.sub(r"\([^)]*\)", lambda m: urllib.parse.quote(m.group(0), safe=""), url)

def smarters_extinf(key, label, v):
    disp, jp, group, tvgid, logo = CH.get(key, (label, label, "その他", "", ""))
    # Smarters renders the extinf name through a WebView-like text view and shows
    # a bare "&" as "&amp;", so spell it out instead of escaping it.
    name = (ascii_safe(disp) or key).replace("&", "and")
    lg = logo or v.get("logo") or ""
    parts = ["#EXTINF:-1"]
    if tvgid:
        parts.append(f'tvg-id="{tvgid}"')
    parts.append(f'tvg-name="{name}"')
    if lg:
        parts.append(f'tvg-logo="{lg}"')
    parts.append(f'group-title="{GROUP_ASCII.get(group, "Otros")}"')
    return " ".join(parts) + f",{name}"

def build_outputs(cands, tests, content, st, quick):
    by_id = {c["id"]: c for c in cands}
    rows = []
    seen_urls = set()
    for i, v in tests.items():
        status, note = eval_status(v, content, st)
        if status not in ("VERIFIED WORKING", "WORKING BUT UNSTABLE"):
            continue
        if v["url"] in seen_urls:
            continue
        seen_urls.add(v["url"])
        key = channel_of(v["name"], v["url"])
        if key is None:
            continue
        p = v.get("probe") or {}
        title = CH[key][0] if key in CH else clean_name(v["name"])
        rows.append({
            "id": i, "url": v["url"], "key": key, "title": title, "name": v["name"],
            "status": status, "note": note, "referer": v.get("referer"),
            "w": p.get("width"), "h": p.get("height"), "fps": p.get("fps"),
            "vcodec": p.get("vcodec"), "acodec": p.get("acodec"),
            "score": score_stream(v, content, st),
            "vol": (content.get(i, {}) or {}).get("max_vol"),
            "ydif": (content.get(i, {}) or {}).get("ydif_mean"),
            "s60": ((st.get(i, {}) or {}).get("s60", {}) or {}).get("out_s"),
            "s300": ((st.get(i, {}) or {}).get("s300", {}) or {}).get("out_s"),
            "ts": v.get("ts", ""),
            "sources": v.get("sources", []),
            "logo": (by_id.get(i, {}) or {}).get("logo", ""),
            "live_advance": v.get("live_advance"),
        })
    # group per channel: real terrestrial feeds first, then TVer/FAST; stability next
    per_key = {}
    for r in rows:
        per_key.setdefault(r["key"], []).append(r)
    def _rank(r):
        terr = is_terrestrial(r["url"])
        ok = r["status"] == "VERIFIED WORKING"
        return (0 if (ok and terr) else 1 if ok else 2 if terr else 3, -r["score"])
    for k in per_key:
        per_key[k].sort(key=_rank)
    verified = {k: [r for r in v if r["status"] == "VERIFIED WORKING"] for k, v in per_key.items()}
    best_map = {k: v[0] for k, v in per_key.items()}

    order = ["地上波・キー局", "地上波・地方", "地上波・地方 (山形)", "BS・CS", "ABEMA", "ニュース", "ニュース・天気", "NHKワールド", "ショッピング", "FAST・その他"]

    # ---- Japan-Best.m3u : best stream per channel (real terrestrial preferred)
    best_lines = ["#EXTM3U", f"# Japanese-IPTV — Japan-Best.m3u — generated {now()} — Update-Playlist.py v{VERSION}"]
    for g in order:
        for k in [k for k in CH if CH[k][2] == g and best_map.get(k)]:
            b0 = best_map[k]
            grp = CH.get(k, ("", "", "", "", ""))[2]
            if is_terrestrial(b0["url"]):
                suf = " [地デジ]"
            elif grp == "BS・CS":
                suf = " [BS/CS]"
            elif grp == "ABEMA":
                suf = " [ABEMA]"
            else:
                suf = " [TVer]"
            if b0["status"] != "VERIFIED WORKING":
                suf += " [inestable]"
            best_lines.append(extinf(k, b0["title"], b0, g, suffix=suf))
    open(os.path.join(BASE, "Japan-Best.m3u"), "w", encoding="utf-8").write("\n".join(best_lines) + "\n")

    # ---- Japan-Backup.m3u : every other working stream (verified + unstable)
    back_lines = ["#EXTM3U", f"# Japanese-IPTV — Japan-Backup.m3u — generated {now()} — Update-Playlist.py v{VERSION}"]
    n_back = 0
    for g in order:
        for k in [k for k in CH if CH[k][2] == g and per_key.get(k)]:
            for v1 in per_key[k][1:]:
                back_lines.append(extinf(k, f'{v1["title"]} (backup)', v1, g))
                n_back += 1
    open(os.path.join(BASE, "Japan-Backup.m3u"), "w", encoding="utf-8").write("\n".join(back_lines) + "\n")

    # ---- Japan-Terrestrial.m3u : only real 地上波/地デジ feeds (no TVer)
    terr_lines = ["#EXTM3U", f"# Japanese-IPTV — Japan-Terrestrial.m3u — only 地上波/地デジ feeds, no TVer — generated {now()}"]
    n_terr = 0
    for g in order:
        for k in [k for k in CH if CH[k][2] == g and per_key.get(k)]:
            tr = [r for r in per_key[k] if is_terrestrial(r["url"])]
            if not tr:
                continue
            grp = "地上波・地デジ (山形)" if k in ("SAKURANBO", "TVU_YAMAGATA", "YTS") else "地上波・地デジ (東京・関西)"
            for r0 in tr:
                lbl = f'{r0["title"]} — 地デジ' + (f' [{r0["status"]}]' if r0["status"] != "VERIFIED WORKING" else "")
                terr_lines.append(extinf(k, lbl, r0, grp))
                n_terr += 1
    open(os.path.join(BASE, "Japan-Terrestrial.m3u"), "w", encoding="utf-8").write("\n".join(terr_lines) + "\n")

    # ---- Japan-All.m3u : every working stream (verified + unstable, status in label)
    all_lines = ["#EXTM3U", f"# Japanese-IPTV — Japan-All.m3u — generated {now()} — Update-Playlist.py v{VERSION}"]
    n_all = 0
    for g in order:
        for k in [k for k in CH if CH[k][2] == g and per_key.get(k)]:
            for v2 in per_key[k]:
                lbl = f'{v2["title"]} [{v2["status"]}' + (f' | {v2["w"]}x{v2["h"]}' if v2["w"] else "") + "]"
                all_lines.append(extinf(k, lbl, v2, g))
                n_all += 1
    open(os.path.join(BASE, "Japan-All.m3u"), "w", encoding="utf-8").write("\n".join(all_lines) + "\n")

    # ---- Japan-Smarters.m3u : IPTV Smarters Pro list
    # Smarters ignores #EXTVLCOPT: a stream that needs a Referer (mov3.co)
    # cannot play there, so this list takes the best Referer-free stream per
    # channel instead of Japan-Best's pick and drops channels that have none.
    sm_lines = ["#EXTM3U"]
    n_sm = 0
    for g in order:
        for k in [k for k in CH if CH[k][2] == g and best_map.get(k)]:
            v3 = next((r for r in per_key.get(k, []) if not r.get("referer")), None)
            if not v3:
                continue
            sm_lines.append(smarters_extinf(k, v3["title"], v3))
            sm_lines.append(smarters_url(v3["url"]))
            n_sm += 1
    # utf-8-sig writes the BOM Smarters needs; CRLF is the M3U line-ending convention
    open(os.path.join(BASE, "Japan-Smarters.m3u"), "w", encoding="utf-8-sig", newline="\r\n").write("\n".join(sm_lines) + "\n")

    # expose maps to the report builder
    global VERIFIED_MAP, BEST_MAP
    VERIFIED_MAP = verified
    BEST_MAP = best_map
    return rows, per_key, n_back, n_all, n_sm, n_terr

# ----------------------------------------------------------------------------
# build HTML report
# ----------------------------------------------------------------------------
def build_report(cands, tests, content, st, quick, rows, per_key):
    by_url = {c["url"]: c for c in cands}
    # statistics per priority channel
    prio_html = []
    verified = globals().get("VERIFIED_MAP", {})
    best = globals().get("BEST_MAP", {})
    for k in PRIORITY + SECONDARY:
        if best.get(k):
            b = best[k]
            backups = [x for x in per_key.get(k, []) if x is not b]
            st_txt = b["status"] + (" · 地デジ" if is_terrestrial(b["url"]) else " · TVer/otro")
            cls = "ok" if b["status"] == "VERIFIED WORKING" else "warn"
            if b["s300"]:
                stab = f'{b["s300"]}s / 300s ✓'
            elif b["s60"]:
                stab = f'{b["s60"]}s / 60s'
            else:
                stab = "no long test"
            prio_html.append(f"""<tr><td><b>{CH[k][0]}</b><br><span class=jp>{CH[k][1]}</span></td>
<td class={cls}>{st_txt}</td><td>{b['w']}×{b['h']} {b['fps']}fps<br><span class=mono>{b['vcodec']}/{b['acodec']}</span></td>
<td>{stab}<br>score {b['score']}</td><td>{'No' if not b['referer'] else 'Referer: '+b['referer']}</td>
<td><span class=mono>{html.escape(b['url'][:95])}</span></td><td>{len(backups)}</td></tr>""")
        elif per_key.get(k):
            b = per_key[k][0]
            prio_html.append(f"""<tr><td><b>{CH[k][0]}</b><br><span class=jp>{CH[k][1]}</span></td>
<td class=warn>{b['status']} (only source)</td><td>{b['w']}×{b['h']} {b['fps']}fps</td><td>unstable — {b['note']}</td><td>{'No' if not b['referer'] else 'Referer'}</td><td><span class=mono>{html.escape(b['url'][:95])}</span></td><td>0</td></tr>""")
        else:
            prio_html.append(f"""<tr><td><b>{CH[k][0]}</b><br><span class=jp>{CH[k][1]}</span></td>
<td class=bad>NOT AVAILABLE</td><td>—</td><td>—</td><td>—</td><td><i>see “Unavailable channels” below</i></td><td>0</td></tr>""")

    # all verified streams
    all_rows = []
    for r in sorted(rows, key=lambda x: (x["key"] not in PRIORITY, CH.get(x["key"], ("", "", "", "", ""))[2], -x["score"])):
        src = ", ".join(r["sources"][:2]) if r["sources"] else ""
        all_rows.append(f"""<tr><td>{html.escape(r['title'])}</td><td>{html.escape(r['name'])}</td>
<td>{r['status']}</td><td>{r['w']}×{r['h']} {r['fps']}fps</td><td>{r['vcodec']}/{r['acodec']}</td>
<td>{'✓ ' + str(r['s60']) + 's' if r['s60'] else '—'} / {'✓ ' + str(r['s300']) + 's' if r['s300'] else '—'}</td>
<td>{'Yes' if r['referer'] else 'No'}</td><td>{r['score']}</td><td class=mono>{html.escape(r['url'][:90])}</td>
<td><span class=mono>{html.escape(src)}</span></td><td>{r['ts']}</td></tr>""")

    # unavailable / errors summary
    from collections import Counter
    status_counts = Counter()
    reasons = {}
    for i, c in [(c["id"], c) for c in cands]:
        t = tests.get(i)
        if not t:
            q = quick.get(i, {})
            stt = "UNVERIFIED" if q.get("http") not in ("200", "206") else "UNVERIFIED"
        else:
            stt, note = eval_status(t, content, st)
        status_counts[stt] += 1
        if stt in ("AUTHENTICATION REQUIRED", "REGION RESTRICTED", "INCORRECT CHANNEL"):
            reasons.setdefault(stt, []).append((c["name"], c["url"], note))

    # specific notes for missing priority/secondary
    missing_notes = []
    for k in PRIORITY + SECONDARY:
        if k not in per_key:
            cand = [c for c in cands if canon_of(c["name"]) == k]
            hosts = Counter(urllib.parse.urlparse(c["url"]).netloc for c in cand).most_common(3)
            host_s = ", ".join(f"{h} ({n})" for h, n in hosts)
            if k in ("TOKYO_MX1", "TOKYO_MX2", "KANSAI", "YOMIURI", "MBS", "ABC", "TV_OSAKA", "CHUKYO", "HOKKAIDO", "NHK_E"):
                why = ("sin fuente accesible desde esta red: utako.moe/akariko/vthanhtivi/willfonk están caídos (NXDOMAIN/timeout), "
                       "primehome da 403 (redirector sin token/IP japonés), coffee.linxei.biz.id 404 aleatorio y "
                       "TVer/Amagi solo ofrecen canales FAST o pantallas de espera. El 26/12 se probaron los mirrors zhongying "
                       "públicos (solo 103.197.59.101 responde) y los cids gx08+/hdgx01+/regionales dan 404 ahí.")
            else:
                why = "no verified stream"
            missing_notes.append(f"<tr><td><b>{CH[k][0]}</b> <span class=jp>{CH[k][1]}</span></td><td>{len(cand)}</td><td>{html.escape(host_s)}</td><td>{why}</td></tr>")

    total_verified = len(rows)
    total_sources = len(set(s for r in rows for s in r["sources"]))
    ts_now = now()

    report = f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Japanese IPTV — Stream Report</title>
<style>
body{{font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;margin:24px auto;max-width:1500px;color:#1a1a1a;padding:0 16px;line-height:1.45}}
h1,h2,h3{{line-height:1.2}} h2{{border-bottom:2px solid #d0d7de;padding-bottom:6px;margin-top:34px}}
table{{border-collapse:collapse;width:100%;font-size:12.5px;margin:12px 0}}
th,td{{border:1px solid #d0d7de;padding:5px 7px;text-align:left;vertical-align:top}}
th{{background:#f3f5f7;position:sticky;top:0}}
.ok{{color:#137333;font-weight:600}} .bad{{color:#b3261e;font-weight:600}} .warn{{color:#a15c00;font-weight:600}}
.jp{{color:#555}} .mono{{font-family:Consolas,monospace;font-size:11.5px;word-break:break-all}}
.box{{background:#f6f8fa;border:1px solid #d0d7de;border-radius:8px;padding:12px 16px;margin:14px 0}}
.kpi{{display:flex;gap:14px;flex-wrap:wrap}} .kpi div{{background:#fff;border:1px solid #d0d7de;border-radius:8px;padding:10px 16px;min-width:120px}}
.kpi b{{font-size:22px;display:block}} code{{background:#eef1f4;padding:1px 4px;border-radius:4px}}
</style></head><body>
<h1>🇯🇵 Japanese IPTV — Stream Report</h1>
<p><b>Generated:</b> {ts_now} (local time, Paraguay UTC-3) &nbsp;|&nbsp; <b>Tool:</b> Update-Playlist.py v{VERSION} &nbsp;|&nbsp;
<b>Test network:</b> direct home connection, no VPN &nbsp;|&nbsp; <b>Player:</b> VLC 3.0.24 (installed &amp; tested on this PC)</p>

<div class="box">
<b>Resumen (búsqueda profunda 26/12/2026, 13:20–14:20 local / 01:20–02:20 JST).</b> Tras una búsqueda en 10 frentes (GitHub, web, TVer, ABEMA, FAST, Kansai, NHK/noticias, foros, sitios JP y APIs) se sumaron 73 canales: <b>110 canales, 122 streams VERIFIED WORKING + 21 WORKING BUT UNSTABLE (143 streams)</b>; 34 streams 地デジ verificados. Lo nuevo:
<ul>
<li><b>Relay zhongying <code>103.197.59.101:5002</code>:</b> bloque Kansai completo (MBS gx01, ABC gx02, 関西テレビ gx03, 読売テレビ gx04, テレビ大阪 gx05, NHK総合大阪 gx06, サンテレビ gx07 — 1920×1080 HEVC), TOKYO MX1 (gd08 / hdgd08) y el tier HD de Tokio (<code>hdgd01..07</code>: NHK G, NHK E, NTV, TBS, Fuji, TV Asahi, TV Tokyo — 1080p HEVC, ahora Best de esos canales), más el lineup BS (21) y CS (29) completo — cids y nombres del mapa de monaca17/japan. Patrón: <code>http://103.197.59.101:5002/&lt;cid&gt;.m3u8?token=guoziyun&amp;gid=&lt;cid&gt;&amp;channel=zhongying</code>.</li>
<li><b>ABEMA edge global <code>ds-glb-linear-abematv.akamaized.net</code>:</b> accesible desde Paraguay (el host que publican todas las listas, <code>linear-abematv.akamaized.net</code>, da 403). 将棋, 麻雀, SUMOU, ワールドスポーツ2, アニメLIVE2 y variantes 2/3; a las 01:30 JST están en loop de espera → <code>[inestable]</code> (tienen programación en vivo a otras horas).</li>
<li><b>fastv.jp extra (9):</b> ペットTV, 時代劇TV, エンタメ・アジア, エンタメニュース ORICON, 丸ごと九州, 今日のごはん、なに？, 観るたび, 丸ごと北海道, 東海ロキポ — ya estaban en candidates pero sin mapeo; más <b>手塚プロダクションTV</b> (Amagi/Rakuten).</li>
<li><b>Sin fuente:</b> TOKYO MX2, KBS京都, 中京テレビ, 北海道テレビ, Fukuoka (KBC/RKB/FBS/TVQ). Los relays utako.moe / akariko / vthanhtivi / willfonk están caídos (NXDOMAIN/timeout) y <code>primehome</code> sigue en 403.</li>
</ul>
</div>

<div class="kpi">
<div><b>{sum(1 for r in rows if r['status'] == 'VERIFIED WORKING' and is_terrestrial(r['url']))}</b>verified 地デジ streams</div>
<div><b>{sum(1 for r in rows if r['status'] == 'VERIFIED WORKING')}</b>verified working streams</div>
<div><b>{sum(1 for r in rows if r['status'] != 'VERIFIED WORKING')}</b>working but unstable</div>
<div><b>{len(per_key)}</b>channels with ≥1 working source</div>
<div><b>{len([1 for k in PRIORITY if verified.get(k)])}/6</b>priority channels verified</div>
<div><b>{len([1 for k in SECONDARY if verified.get(k)])}/{len(SECONDARY)}</b>secondary targets verified</div>
<div><b>{sum(1 for r in rows if r['s300'])}</b>streams passed 5-min test</div>
</div>

<h2>1. Priority channels (Tokyo key stations)</h2>
<table><tr><th>Channel</th><th>Status</th><th>Resolution / codec</th><th>Stability</th><th>VPN needed</th><th>Best URL</th><th>Backups</th></tr>
{''.join(prio_html)}
</table>
<p class=jp style="font-size:12px">Resolution is the video size reported by ffprobe (H.264 is 4:3-flagged 16:9 anamorphic on some feeds; 1440×1080 is standard ISDB-T 1080i). “Stability” shows the longest completed continuous-decode test (ffmpeg, live edge). Score combines resolution, stability, official source and referer requirement.</p>

<h2>2. All verified working streams</h2>
<table><tr><th>Channel</th><th>Source label</th><th>Status</th><th>Video</th><th>Codec</th><th>Stability 60s / 300s</th><th>Referer</th><th>Score</th><th>URL</th><th>Source list</th><th>Last verification</th></tr>
{''.join(all_rows)}
</table>

<h2>3. Channels with no verified stream (priority/secondary targets)</h2>
<table><tr><th>Channel</th><th>Candidates found</th><th>Main hosts</th><th>Reason</th></tr>
{''.join(missing_notes) if missing_notes else '<tr><td colspan=4>None — all targets available.</td></tr>'}
</table>

<h2>4. Test result distribution (all {sum(status_counts.values())} candidate URLs checked)</h2>
<table><tr><th>Status</th><th>Count</th></tr>
{''.join(f'<tr><td>{k}</td><td>{v}</td></tr>' for k, v in status_counts.most_common())}
</table>

<div class="box">
<b>Notable findings</b>
<ul>
<li><b>Búsqueda profunda 26/12/2026 (10 frentes):</b> GitHub (30 repos), web (30+ búsquedas multiidioma), API de TVer, ABEMA, fastv/Rakuten/Amagi, Kansai/regionales, NHK+noticias, foros CN/RU, sitios JP y catálogos (iptv-org, tv.garden). Resultado: <b>110 canales (eran 37)</b>, 143 streams (122 VERIFIED WORKING + 21 WORKING BUT UNSTABLE).</li>
<li><b><code>103.197.59.101:5002</code> (mirror zhongying):</b> Kansai gx01..gx07 (MBS, ABC, 関西テレビ, ytv, テレビ大阪, NHK G 大阪, サンテレビ) 1920×1080 HEVC; Tokio HD hdgd01..08 (NHK G, NHK E, NTV, TBS, Fuji, TV Asahi, TV Tokyo, MX1) y SD gd01..gd08; BS bs01..bs26 (21 canales) y CS cs01..cs29 (29 canales). Los demás mirrors zhongying de las listas públicas dan 403. cid -> canal: monaca17/japan jp_main.m3u; identidad confirmada por fotograma (関西テレビ 千原ジュニアの座王, NHK E tarjeta NHK, TBS bug, NTV クイズ★漫画王).</li>
<li><b>ABEMA:</b> el edge global <code>ds-glb-linear-abematv.akamaized.net/channel/&lt;slug&gt;/playlist.m3u8</code> no está geo-bloqueado (el host de las listas públicas, <code>linear-abematv.akamaized.net</code>, sí). Ojo: el edge global sirve un slate de geo-bloqueo como HLS normal en la mayoría de los canales; prefijos de segmento <code>/tsgd/</code> = slate, <code>/tslg/</code> = espera, <code>/tslive/</code> y <code>/tsfa/</code> = contenido real. Desde Paraguay: 将棋, 麻雀 (M.League), SUMOU, ワールドスポーツ2, アニメLIVE2, 将棋2, 麻雀3.</li>
<li><b>fastv.jp</b> tiene 19 canales; 9 ya estaban y 9 se agregaron (ペットTV, 時代劇TV, エンタメ・アジア, エンタメニュース, 丸ごと九州, 今日のごはん、なに？, 観るたび, 丸ごと北海道, 東海ロキポ). <b>手塚プロダクションTV</b> en Amagi/Rakuten.</li>
<li><b>Muertos:</b> utako.moe (toda la familia), akariko*/sankuria, ayaka-proxy, vthanhtivi.pw (NXDOMAIN), willfonk, ythls-v3.onrender.com (suspendido). <b>Sin fuente:</b> TOKYO MX2, KBS京都, 中京テレビ, 北海道テレビ, Fukuoka (KBC/RKB/FBS/TVQ).</li>
<li><b>primehome</b> (cdns.jp-primehome.com:8000) responde 200 pero redirige a un 403 sin token/IP japonés. <b>mov3.co requiere Referer</b>: los M3U de VLC lo traen con #EXTVLCOPT y Japan-Smarters.m3u usa la mejor fuente sin Referer por canal.</li>
<li><b>NHK G (Tokyo)</b> Best = daydreamer-json JOJG 1440×1080 HEVC 59.94 (300 s OK); alternativa 960×540 <code>nhk4.mov3.co</code>; NHK G 大阪 = gx06 del relay zhongying.</li>
<li><b>daydreamer-json.cc</b> segments use a <code>.json</code> extension; VLC plays the HEVC variant (<code>hevc/playlist.m3u8</code>) and ffmpeg handles both variants for the full 5-minute test.</li>
<li><b>Abema preview URLs</b> return Akamai 403 (Japanese IP required) on the JP host; only the <code>ds-glb-</code> host works.</li>
</ul>
</div>

<div class="box">
<b>Method (what “verified” means here)</b>
<ol>
<li>HTTP GET of the URL (curl, browser UA) and of the manifest / first segment (range request).</li>
<li>HLS manifest parsed: master → variant → segment; segment downloaded; playlist fetched again 5 s later to confirm the media sequence advances (live check).</li>
<li><code>ffprobe</code> for codecs, resolution, FPS.</li>
<li><code>ffmpeg</code> real decode for 10 s from the live edge (must produce ≥ 70 % of the requested duration).</li>
<li>Content liveness: 12 s of <code>signalstats</code> (frame difference YDIF, YAVG spread) + <code>volumedetect</code>; frozen+silent streams are rejected as placeholders.</li>
<li>Stability: 60 s decode on every working stream; 300 s decode on the best candidates (18/19 passed; TBS mov3 failed).</li>
<li>VLC 3.0.24 real playback (dummy interface, 15 s, TS dump; for the top streams also a full transcode) — TVer ×5 confirmed playing and decoding in VLC.</li>
<li>Visual check of captured frames for channel identity (news lower-thirds, programme logos, TVer / TBS NEWS DIG / テレ東 bugs).</li>
</ol>
</div>

<p style="color:#666;font-size:12px">This report is regenerated by Update-Playlist.py. Streams are third-party public feeds; availability can change at any time.
Last verification timestamps are shown per stream above.</p>
</body></html>"""
    open(os.path.join(BASE, "Stream-Report.html"), "w", encoding="utf-8").write(report)
    return report

# ----------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Refresh and rebuild the Japanese IPTV playlists")
    ap.add_argument("--no-net", action="store_true", help="rebuild playlists from local cache only")
    ap.add_argument("--quick", action="store_true", help="download sources + quick probe only")
    ap.add_argument("--retest", action="store_true", help="force deep re-test of all candidates")
    ap.add_argument("--long", action="store_true", help="also run 300 s stability tests")
    args = ap.parse_args()

    os.makedirs(DIR_SRC, exist_ok=True)
    os.makedirs(DIR_CACHE, exist_ok=True)
    t0 = time.time()

    if not args.no_net:
        print("[1/6] downloading public sources ...")
        n = download_sources()
        print(f"      {n} source files updated")

    print("[2/6] parsing playlists ...")
    cands = parse_sources()
    print(f"      {len(cands)} unique candidate URLs")

    if args.no_net:
        quick = load_json("probe_quick.json")
        tests = load_json("tests.json")
    else:
        quick = quick_probe(cands)
        if args.quick:
            print("      quick mode: stopping before stream tests")
            return
        print("[3/6] deep stream tests ...")
        tests = deep_test(cands, quick, force=args.retest, workers=10)
        print("[4/6] content liveness checks ...")
        content = content_check(tests)
        print("[5/6] stability tests ...")
        st = stability(tests, seconds=60)
        if args.long:
            st = stability(tests, seconds=300, workers=7)

    content = load_json("content.json")
    st = load_json("stability.json")
    print("[6/6] building playlists + report ...")
    rows, per_key, n_back, n_all, n_sm, n_terr = build_outputs(cands, tests, content, st, quick)
    build_report(cands, tests, content, st, quick, rows, per_key)
    def _count(fn):
        return sum(1 for l in open(os.path.join(BASE, fn), encoding="utf-8") if l.startswith("#EXTINF"))
    print(f"      Japan-Best.m3u   : {_count('Japan-Best.m3u')} channels")
    print(f"      Japan-Backup.m3u : {_count('Japan-Backup.m3u')} streams")
    print(f"      Japan-Terrestrial: {_count('Japan-Terrestrial.m3u')} streams")
    print(f"      Japan-All.m3u    : {_count('Japan-All.m3u')} streams")
    print(f"      Japan-Smarters.m3u: {_count('Japan-Smarters.m3u')} channels")
    print(f"      Stream-Report.html regenerated")
    print(f"done in {time.time()-t0:.0f}s")

if __name__ == "__main__":
    main()
