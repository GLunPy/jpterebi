# Japanese-IPTV — Televisión japonesa en VLC (verificado)

Actualizado: 2026-12-25 14:40 (Paraguay, UTC-3) / 2026-12-26 02:40 JST
Probado en: esta PC (Windows 11, conexión directa sin VPN) + VLC 3.0.24

## 1. Cómo mirar (lo único que tenés que hacer)

1. Abrí VLC Media Player.
2. Arrastrá el archivo `Japan-Best.m3u` a la ventana de VLC
   (o: VLC > Media > Abrir archivo > `Japan-Best.m3u`).
3. En "Lista de reproducción" (Ctrl+L) elegí el canal:

En el nombre de cada canal de `Japan-Best.m3u` dice la fuente:
`[地デジ]` = señal terrestre real (emisión completa, con publicidad y
programas locales); `[BS/CS]` = TV satelital; `[ABEMA]` = canal de ABEMA
(edge global); `[TVer]` = simulcast de TVer o canal FAST (puede mostrar
pantalla de espera según el horario); `[inestable]` = funciona pero puede
fallar.

| Canal | Resolución | Fuente (26/12/2026, 01:20–02:20 JST, búsqueda profunda) |
|---|---|---|
| NHK G (Tokyo) | 1440x1080 HEVC | 地デジ 山形 (daydreamer-json, JOJG-DTV) |
| NTV (Nippon TV) | 1920x1080 HEVC | relay zhongying `hdgd03` (antes mov3.co ntv5) |
| TV Asahi | 1920x1080 HEVC | relay zhongying `hdgd06` (antes mov3.co tvasahi) |
| TBS TV | 1920x1080 HEVC | relay zhongying `hdgd04` (antes mov3 tbs5 inestable) |
| Fuji TV | 1920x1080 HEVC | relay zhongying `hdgd05` (antes mov3.co fujitv4) |
| TV Tokyo | 1920x1080 HEVC | relay zhongying `hdgd07` (antes mov3.co tvtokyo) |
| NHK Eテレ | 1920x1080 HEVC | relay zhongying `hdgd02` |
| TOKYO MX1 | 1920x1080 HEVC | relay zhongying `hdgd08` |
| 関西テレビ・読売テレビ・MBS・ABC・テレビ大阪・サンテレビ | 1920x1080 HEVC | relay zhongying `gx03/gx04/gx01/gx02/gx05/gx07` (bloque Kansai completo, nuevo) |
| NHK総合・大阪 | 1920x1080 HEVC | relay zhongying `gx06` (entra en la entrada NHK G) |

Y debajo: Sakuranbo TV / TV-U Yamagata / YTS (regionales 地デジ de
Yamagata), 日テレNEWS24, 日テレNEWS, TBS NEWS DIG, MBSニュース, NHK World
Premium, NHK WORLD-JAPAN, Weathernews LiVE, QVC, Shop Channel, los 50
canales **BS/CS** (NHK BS, NHK BS4K, BS日テレ, BS朝日, BS-TBS, BSテレ東,
BSフジ, WOWOW×3, スターチャンネル, J SPORTS×4, 日テレジータス, フジテレビNEXT,
ディズニー×2, カートゥーン, キッズステーション, MTV, CNNj, BBCニュース,
ナショジオ, ディスカバリー, ヒストリー, 時代劇専門, 釣りビジョン,
スペースシャワーTV, 東映, タカラヅカ, スカイA, GAORA, MONDO TV…), **ABEMA**
(将棋, 麻雀, SUMOU, ワールドスポーツ2, アニメLIVE2) y canales **FAST**
(ペットTV, 時代劇TV, 手塚プロダクションTV, エンタメニュース, 丸ごと九州,
観るたび, 丸ごと北海道, 東海ロキポ…).

**Si buscás solo 地上波/地デジ:** abrí `Japan-Terrestrial.m3u` (sin TVer).

### Archivos

| Archivo | Qué es |
|---|---|
| `Japan-Best.m3u` | 1 mejor stream por canal (110 canales), priorizando 地デジ sobre TVer/BS-CS. |
| `Japan-Terrestrial.m3u` | solo feeds 地上波/地デジ reales, sin TVer ni BS/CS (37 streams). |
| `Japan-Backup.m3u` | fuentes alternativas (33 streams). |
| `Japan-All.m3u` | todos los streams que funcionan (143), con estado en la etiqueta (`[WORKING BUT UNSTABLE]`, etc.). |
| `Japan-Smarters.m3u` | versión para IPTV Smarters Pro: los mismos 110 canales, con el mejor stream sin Referer de cada uno (ver nota abajo). |
| `Stream-Report.html` | informe completo (resolución, codecs, pruebas, estabilidad, timestamp de verificación, etc.). |
| `Update-Playlist.py` | script que refresca todo. |
| `Update-Playlist.bat` | doble clic para actualizar (necesita Python 3). |

### Notas de reproducción

- Los canales que necesitan Referer (mov3.co) ya traen la línea
  `#EXTVLCOPT:http-referrer=https://mov3.co/` dentro del M3U:
  VLC la aplica solo, no tenés que configurar nada.
- No hace falta VPN para los canales de `Japan-Best.m3u`.
- Si un canal no arranca a la primera, esperá 5-10 segundos o
  cambiá a la fuente de `Japan-Backup.m3u`.
- Los feeds TVer son la emisión simultánea oficial y gratuita, pero
  **fuera del horario de simultáneo muestran pantallas de espera** (NTV:
  tarjeta de 日テレNEWS24; TV Asahi: «次の番組開始までお待ちください»; Fuji:
  sello de emisora; TV Tokyo: promo). Medido el 25/12/2026 a las
  08:17–08:56 JST y otra vez el 26/12 a las 00:22–00:30 JST (NTV, TV Asahi,
  TBS y TV Tokyo en pantalla fija; Fuji con señal). Por eso ya no son la
  fuente principal.
- `Japan-Terrestrial.m3u` y las entradas `[地デジ]` usan relays reales:
  - **`103.197.59.101:5002` (relay «zhongying», nuevo el 26/12):** todo el
    **bloque Kansai** (`gx01` MBS, `gx02` ABC, `gx03` 関西テレビ, `gx04`
    読売テレビ, `gx05` テレビ大阪, `gx06` NHK総合大阪, `gx07` サンテレビ),
    **TOKYO MX1** (`gd08`/`hdgd08`) y el **tier HD de Tokio** (`hdgd01..07`:
    NHK G, NHK E, NTV, TBS, Fuji, TV Asahi, TV Tokyo) en 1920×1080 HEVC,
    más `gd01..07` (SD 960×544) de respaldo. URL:
    `http://103.197.59.101:5002/<cid>.m3u8?token=guoziyun&gid=<cid>&channel=zhongying`.
    Todos los demás mirrors zhongying de las listas públicas dan 403; este
    responde con UA de Chrome y sin Referer. Si este IP cae, los canales
    Kansai y MX1 vuelven a quedar sin fuente.
  - **`103.197.59.101:5002/bs..` y `/cs..`:** lineup **BS** (`bs01..bs26`,
    21 canales: NHK BS, NHK BS4K, BS日テレ, BS朝日, BS-TBS, BSテレ東, BSフジ,
    WOWOW×3, スターチャンネル1, グリーンチャンネル, BSアニマックス, J SPORTS×4,
    日本映画専門ch, ディズニー・チャンネル, 釣りビジョン, スペースシャワーTV) y
    **CS** (`cs01..cs29`: スカイA, 日テレジータス, ゴルフネットワーク,
    時代劇専門, ホームドラマ, ミュージック・ジャパンTV, キッズステーション,
    ディスカバリー, ヒストリー, ナショジオ, TBS NEWS, 旅チャンネル,
    歌謡ポップス, ムービープラス, BBCニュース, CNNj, GAORA, MTV, LaLa TV,
    ファミリー劇場, MONDO TV, 衛星劇場, ディズニージュニア, アニマルプラネット,
    カートゥーン, フジテレビNEXT, 東映チャンネル, TAKARAZUKA SKY STAGE,
    チャンネル銀河). Nombres y cids: `monaca17/japan` `jp_main.m3u`.
  - **`ds-glb-linear-abematv.akamaized.net` (ABEMA, nuevo el 26/12):**
    `https://ds-glb-linear-abematv.akamaized.net/channel/<slug>/playlist.m3u8`
    para 将棋, 麻雀, SUMOU, ワールドスポーツ2, アニメLIVE2, 将棋2, 麻雀3. El host
    que usan las listas públicas (`linear-abematv.akamaized.net`) da 403
    desde Paraguay; el edge `ds-glb-` (global) no. Cuidado: en la mayoría de
    los demás slugs el edge global devuelve un **slate de geo-bloqueo** como
    HLS normal — el prefijo de segmento lo delata (`/tsgd/` slate, `/tslg/`
    espera, `/tslive/` y `/tsfa/` contenido real).
  - `tv-stream-test.daydreamer-json.cc` (山形 ISDB-T, 1440×1080): NHK G
    JOJG (HEVC 59.94), テレビユー山形 (JNN), さくらんぼテレビ (FNN) y YTS
    (ANN, 320×180). Verificado el 25/12 contra la EPG de JCOM (あさイチ con
    cartel L de 東北後発地震注意情報, モーニングショー, ラヴィット!,
    めざましテレビ, noticias locales).
  - `mov3.co` (Tokio, 960×540, necesita Referer; ya viene en el M3U):
    NHK G (nhk4), NTV (ntv5), TV Asahi (tvasahi), TBS (tbs5), Fuji
    (fujitv4), TV Tokyo (tvtokyo). Desde el 26/12 quedan como **backup**
    (el Best de Tokio pasó al tier HD de zhongying). A veces queda
    congelado y silencioso (placeholder) unos minutos y vuelve.
  - `coffee.linxei.biz.id` («Zhen Streamer», 1080p HEVC): NHK E, Fuji,
    読売テレビ, MBS, 関西テレビ, テレビ大阪, サンテレビ, ABC, KBS京都 y
    TOKYO MX2 cuando responde. El manifiesto devuelve 404 al azar: el
    26/12 conectaron 2 de 18 URLs. Si no abre, probá de nuevo o usá otra
    fuente.
  - `tv2.jptv.live` = YTS 山形テレビ (no TV Tokyo ni TBS: su fotograma era
    idéntico al YTS de daydreamer-json). Desde el 26/12 es el Best de YTS
    (1280×720, 300 s OK).
- NHK G (1440x1080) viene de una captura ISDB-T de Yamagata (JOJG-DTV,
  misma programación nacional que NHK G Tokio con desconexiones locales).
  Es HEVC 59.94fps: si tu PC no puede con 1080p60, usá la versión
  960x540 de `Japan-Backup.m3u` (nhk4.mov3.co).
- ntv5.mov3.co (日本テレビ) pasó 60 s y 300 s el 26/12 a las 00:30 JST;
  a las 22:47 del 24/12 estaba congelado y silencioso, así que puede
  aparecer como `[inestable]` a ratos.
- IPTV Smarters Pro (Android / Fire Stick): cargá `Japan-Smarters.m3u`, no
  `Japan-Best.m3u`. Tiene los mismos 110 canales y, como ahora el Best de
  Tokio sale del relay zhongying (sin Referer), coincide con `Japan-Best.m3u`;
  la regla sigue siendo: por canal elige el mejor stream **sin Referer**
  (Smarters ignora los `#EXTVLCOPT`, así que los streams de mov3.co no
  pueden vivir ahí; quedan como backup en los otros `.m3u`). Formato que
  Smarters acepta: BOM UTF-8, sin línea de comentario después de `#EXTM3U`,
  nombres y grupos solo en ASCII, sin `&` ni entidades HTML (`&amp;`), sin
  atributos vacíos, y la URL de GSTV con paréntesis codificados
  (`%28format%3Dm3u8-cmaf%29`) porque Smarters la corta en el primer `(`.
  Se regenera junto con los demás al correr el actualizador.

### URL para IPTV Smarters Pro

Smarters valida la URL **por el Content-Type de la respuesta**: si no es
`audio/x-mpegurl` (o similar), muestra "File/URL is Not valid." y no agrega
nada. Por eso fallan:

| URL | Respuesta | Resultado en Smarters |
|---|---|---|
| `https://github.com/GLunPy/jpterebi/blob/main/Japan-Smarters.m3u` | HTML de la página de GitHub | rechazada |
| `https://raw.githubusercontent.com/GLunPy/jpterebi/main/Japan-Smarters.m3u` | `text/plain; charset=utf-8` | rechazada |

La que sí sirve es la copia de jsDelivr, que devuelve el mismo archivo con
`Content-Type: audio/x-mpegurl`:

```
https://cdn.jsdelivr.net/gh/GLunPy/jpterebi@main/Japan-Smarters.m3u
```

En Smarters: **Add Playlist → M3U PLAYLIST → PLAYLIST NAME (cualquiera) →
M3U URL → pegá esa URL → ADD PLAYLIST**. Probado en un Redmi Note 13 Pro 5G
(Android 16, Smarters 5.0): agrega los 110 canales y reproduce TBS NEWS DIG
en vivo.

La app guarda una copia local al agregar. Para pasar a una versión nueva de
la lista hay que **borrar la playlist (long press → Delete → YES) y volver a
agregarla**; `Edit → SAVE CHANGES` no re-descarga, y agregar una segunda
entrada sin borrar la anterior deja la vieja (34 canales) como la que abre
la app. Para fijar una versión exacta del commit actual:
`https://cdn.jsdelivr.net/gh/GLunPy/jpterebi@a134fea/Japan-Smarters.m3u`.

Tras subir cambios al repo, forzá la recarga de la copia de jsDelivr con
`https://purge.jsdelivr.net/gh/GLunPy/jpterebi@main/Japan-Smarters.m3u`.
Alternativa propia sin CDN de terceros: activar GitHub Pages en el repo y
usar `https://glunpy.github.io/jpterebi/Japan-Smarters.m3u` (también se
sirve como `audio/x-mpegurl`).

## 2. Cómo actualizar

Opción A (doble clic): `Update-Playlist.bat`
Opción B (terminal): `python Update-Playlist.py`

Opciones útiles:

```bash
python Update-Playlist.py --no-net   # solo reconstruye desde cache
python Update-Playlist.py --retest   # re-testea todo de nuevo (~45 min con las fuentes actuales)
python Update-Playlist.py --long     # agrega prueba de estabilidad 300 s
python Update-Playlist.py --quick    # solo descarga y sondea fuentes
```

Qué hace el actualizador:

1. Descarga 24 listas públicas de Japón (Free-TV, dbghelp, gaofeng,
   iptv-org, skinred78, MrKagesan, rloim024, Jsan, iptvNippon, Dima,
   ytpit, takelab, wanghailing, abema, yuncheng, TvJapan, mareku,
   vbskycn, linxei_master, etc.) en `sources/` y lee también
   `sources/discovered-20261226.m3u` (cids zhongying 103.197.59.101,
   ABEMA edge global y FAST extra de la búsqueda del 26/12).
2. Extrae y deduplica URLs (`candidates.json`).
3. Sondeo HTTP rápido de todas (`probe_quick.json`).
4. Prueba real de cada stream alcanzable: manifest HLS, segmento,
   chequeo de "en vivo" (avance del media-sequence), ffprobe,
   decodificación ffmpeg 10 s (`tests.json`).
5. Chequeo de contenido: movimiento de imagen (YDIF/YAVG) y volumen
   de audio para detectar placeholders congelados/silenciosos
   (`content.json`).
6. Estabilidad 60 s de todos los que funcionan (`stability.json`).
7. Regenera `Japan-Best.m3u`, `Japan-Backup.m3u`, `Japan-Terrestrial.m3u`,
   `Japan-All.m3u`, `Japan-Smarters.m3u` y `Stream-Report.html`.

Requisitos para actualizar: Python 3.9+, curl, ffmpeg/ffprobe en el PATH
(esta PC ya los tiene). VLC no es necesario para actualizar.
Tiempo típico: 2-4 minutos si no hay que re-testear todo; un run incremental
con ~570 streams tardó ~30 min el 26/12 y un `--retest` completo ~45 min.

## 3. Resultado de la verificación

### 26/12/2026, 01:20–02:20 JST — búsqueda profunda (10 frentes) → 110 canales

Búsqueda con 10 subagentes en paralelo (GitHub, web/pastebins, API de TVer,
ABEMA, FAST, Kansai/regionales, NHK+noticias, foros CN/RU, sitios JP y
catálogos/APIs), cada uno sondeando con curl lo que encontraba. Después se
probó todo con el pipeline del proyecto (deep test + contenido + 60 s).
**122 VERIFIED WORKING + 21 WORKING BUT UNSTABLE = 143 streams en 110 canales**
(antes 43+11 en 37). Lo nuevo:

- **Relay zhongying `103.197.59.101:5002`** (único mirror de 20 probados que
  responde desde Paraguay; los demás 403):
  `http://103.197.59.101:5002/<cid>.m3u8?token=guoziyun&gid=<cid>&channel=zhongying`
  - **Kansai completo (6 canales nuevos):** gx01 MBS, gx02 ABC, gx03 関西テレビ,
    gx04 読売テレビ, gx05 テレビ大阪, gx07 サンテレビ + gx06 NHK総合大阪 → 1920×1080 HEVC.
  - **TOKYO MX1:** gd08 / hdgd08 (960×544 / 1920×1080 HEVC).
  - **Tier HD de Tokio (hdgd01..07, 1920×1080 HEVC):** NHK G, NHK E, NTV, TBS,
    Fuji, TV Asahi, TV Tokyo — pasaron a ser el **Best** de esos canales
    (TBS y NHK E dejan de estar `[inestable]`; mov3.co queda de backup).
  - **BS/CS (50 canales):** bs01..bs26 y cs01..cs29 (NHK BS, NHK BS4K,
    BS日テレ/朝日/TBS/テレ東/フジ, WOWOW×3, スターチャンネル, J SPORTS×4, 日テレジータス,
    フジテレビNEXT, ディズニー×2, カートゥーン, キッズステーション, CNNj, BBCニュース,
    ナショジオ, ディスカバリー, ヒストリー, 時代劇専門, 釣りビジョン, スペースシャワーTV,
    東映, タカラヅカ, スカイA, GAORA, MONDO TV, 歌謡ポップス, ムービープラス,
    LaLa TV, ファミリー劇場, 衛星劇場, アニマルプラネット, TBS NEWS, 旅チャンネル…).
- **ABEMA edge global** `ds-glb-linear-abematv.akamaized.net` (el host público
  `linear-abematv.akamaized.net` da 403): 将棋, 麻雀, SUMOU, ワールドスポーツ2,
  アニメLIVE2, 将棋2, 麻雀3 → a las 01:30 JST en loop de espera → `[inestable]`.
- **fastv.jp:** 9 canales más (ペットTV, 時代劇TV, エンタメ・アジア, エンタメニュース,
  丸ごと九州, 今日のごはん、なに？, 観るたび, 丸ごと北海道, 東海ロキポ — ya estaban en
  `candidates.json` sin mapeo) + **手塚プロダクションTV** (Amagi/Rakuten).
- **Muertos confirmados:** utako.moe (familia entera), akariko*, ayaka-proxy,
  vthanhtivi.pw, willfonk.com, ythls-v3.onrender.com (suspendido).
- **Sigue sin fuente:** TOKYO MX2, KBS京都, 中京テレビ, 北海道テレビ, Fukuoka.
- Fuente nueva en `sources/`: `discovered-20261226.m3u` (cids zhongying, ABEMA
  y FAST encontrados). Nombres y cids: `monaca17/japan` `jp_main.m3u`.
- Identidad verificada por fotograma: 関西テレビ (千原ジュニアの座王, @ktv_zao),
  NHK E (tarjeta NHK), TBS (bug TBS), NTV (クイズ★漫画王2026).

### 26/12/2026, 00:06–00:52 JST (madrugada en Japón) — re-verificación completa

Corrida completa con `python Update-Playlist.py --retest`: 24 listas públicas
re-descargadas → 1701 URLs candidatas → 641 streams probados a fondo
(manifiesto, segmento, avance en vivo, ffprobe, decode 10 s) → 162 chequeos de
contenido → 161 pruebas de estabilidad de 60 s.
**43 streams VERIFIED WORKING + 11 WORKING BUT UNSTABLE en 37 canales.**

- **De 44 a 37 canales en `Japan-Best.m3u`.** Quedaron fuera TOKYO MX2,
  関西テレビ, 読売テレビ, MBS, ABC, テレビ大阪 y KBS京都: dependían del relay
  `coffee.linxei.biz.id`, que en esta corrida conectó solo 2 de 18 URLs (404
  aleatorio). Los candidatos siguen en `candidates.json`.
- **東京キー局 por mov3.co:** los seis conectaron. NHK G (nhk4), NTV (ntv5),
  TV Asahi (tvasahi), Fuji (fujitv4) y TV Tokyo (tvtokyo) pasaron 60 s y
  300 s → VERIFIED WORKING. TBS (tbs5) cortó en la prueba de 300 s →
  `[inestable]`.
- **NHK G** sigue por daydreamer-json (JOJG, 1440×1080 HEVC, 300 s OK);
  `nhk4.mov3.co` (960×540, 300 s OK) queda de backup.
- **YTS cambió de Best:** el feed de daydreamer salió en 320×180;
  `tv2.jptv.live` (1280×720, 300 s OK) es ahora el Best. Sakuranbo y TUY
  (1440×1080 mpeg2, 300 s OK) siguen por daydreamer.
- **TVer en madrugada (00:22–00:30 JST):** NTV y TV Tokyo en pantalla fija y
  silenciosa, TBS pantalla fija con audio, TV Asahi sin audio → `[inestable]`;
  Fuji con movimiento y audio → VERIFIED WORKING (respaldo). 日テレNEWS24 y
  TBS NEWS DIG en vivo (300 s OK).
- **FAST:** FASHIONPLUS y GOLF LIFE pasaron los 60 s (antes cortaban a los
  ~20 s) → VERIFIED WORKING. Lemino TV (32 s), ぴあ落語 (0 s), キャンプ・アウトドア
  (0 s) y that's 70s (0 s) → `[inestable]`.
- **NHK E** sigue `[inestable]` por linxei (de 60 s solo decodificó 10 s).
- `Japan-Smarters.m3u` se regenera con el mejor stream **sin Referer** por
  canal: los cinco canales de Tokio que en Best van por mov3 usan su TVer.
  Sigue con 37 canales.

### 25/12/2026, 08:15–09:15 JST (fuera de prime time) — foco 地上波/地デジ

- **TVer mostró pantallas de espera** en la mayoría de los canales a esa
  hora (NTV→tarjeta 日テレNEWS24; TV Asahi→«次の番組開始までお待ちください»;
  Fuji→sello emisora; TV Tokyo→promo ガイアの夜明け; TBS alternó entre
  ラヴィット! y «配信再開までしばらくお待ちください»). Se conservan como respaldo.
- **Nuevos feeds 地デジ verificados contra la EPG japonesa (JCOM, 25/12/2026
  08:15–09:15 JST):**
  - `daydreamer-json.cc` (山形, 1440×1080 mpeg2/HEVC): NHK G JOJG (あさイチ +
    cartel L 東北後発地震注意情報), さくらんぼテレビ (めざましテレビ),
    テレビユー山形 (ラヴィット!), YTS (モーニングショー / noticias locales).
  - `mov3.co` (960×540): NHK G, NTV (ZIP! + CM 小林製薬 9:05), TV Asahi
    (モーニングショー, reloj 9:05 en directo), TBS (ラヴィット!), Fuji (~45 min
    de retraso), TV Tokyo (a ratos). Se congelan/silencian por momentos.
  - `coffee.linxei.biz.id` («Zhen Streamer», 1080p HEVC, 10 s/segmento):
    NHK G, NHK E, NTV, TV Asahi, Fuji, 関西テレビ, 読売テレビ, MBS, ABC,
    テレビ大阪, サンテレビ, KBS京都, TOKYO MX2 — en directo (reloj 8:49),
    pero con 404 aleatorio en el manifiesto (~50 %: hay que reintentar).
  - `tv2.jptv.live` = YTS 山形テレビ (mismo fotograma que YTS de daydreamer).
- **24/12/2026, 22:47–23:20 JST (noche):** mov3 NTV estaba congelado y
  silencioso; TVer NTV/Asahi/Fuji/Tokyo en pantalla de espera; TBS TVer vivo.
- **Sin 地デジ estable:** TV Tokyo (solo mov3 intermitente), TOKYO MX1,
  中京テレビ, 北海道テレビ. primehome sigue en 403.
- Fuente de EPG usada: `dbghelp/JCOM-TV-EPG` (`jcom.xml`); ojo que sus
  horarios vienen en **UTC+0** (hay que sumar 9 h para JST).

### 24/12/2026 (verificación original)

- 6/6 canales prioritarios de Tokio funcionando sin VPN:
  NHK G (1080i, 1440x1080, mpeg2/HEVC) y NTV, TV Asahi, TBS, Fuji,
  TV Tokyo (720p H.264) desde el CDN oficial de TVer.
- 30 canales adicionales con al menos una fuente verificada: 3 regionales
  de Yamagata (Sakuranbo TV, TUY, YTS), 4 de noticias (日テレNEWS24,
  日テレNEWS, TBS NEWS DIG, MBSニュース), NHK World Premium, NHK WORLD-JAPAN,
  Weathernews LiVE, QVC, Shop Channel y canales FAST (Lemino TV, Animax
  FREE, ぴあ落語, ぷれいば！, etc.).
- 5 minutos (300 s) de decodificación continua superados por 18 de 19
  streams probados; el único fallo fue tbs5.mov3.co (inestable: a veces
  ni siquiera decodifica video).
- FASHIONPLUS y GOLF LIFE (FAST) decodifican pero se cortan a los ~20 s:
  están solo en `Japan-All.m3u` marcados como `[WORKING BUT UNSTABLE]`.
- VLC 3.0.24: reproducidos y transcodificados OK los 5 streams TVer y
  NHK G HEVC.
- No disponibles desde esta red (documentados en `Stream-Report.html`):
  TOKYO MX1/MX2, Kansai TV, Yomiuri TV (ytv), MBS TV, ABC TV,
  TV Osaka, Chukyo TV, Hokkaido TV (HTB), NHK Eテレ.
  Motivo principal: el relay primehome (cdns.jp-primehome.com) responde
  en el master pero redirige a un servidor que devuelve 403 sin token
  válido/IP de Japón; el resto de las fuentes está caída (DNS inexistente
  o conexión rechazada).
- Canales descartados por contenido incorrecto:
  ntv5.mov3.co (placeholder congelado/silencioso),
  tv2.jptv.live etiquetado "TV Tokyo" pero es TBS (se conserva como
  backup de TBS).

## 4. Estructura de la carpeta

| Ruta | Contenido |
|---|---|
| `Japan-Best.m3u` | listas listas para VLC |
| `Japan-Terrestrial.m3u` | solo 地デジ (sin TVer) |
| `Japan-Backup.m3u` | |
| `Japan-All.m3u` | |
| `Japan-Smarters.m3u` | mismo contenido que `Japan-Best.m3u` en formato IPTV Smarters Pro |
| `Stream-Report.html` | informe con todas las pruebas |
| `Update-Playlist.py` | actualizador (código abierto, sin dependencias raras) |
| `Update-Playlist.bat` | lanzador Windows |
| `README.md` | este archivo |
| `sources/` | copias de las listas públicas descargadas + `discovered-20261226.m3u` (cids zhongying, ABEMA y FAST de la búsqueda profunda) |
| `candidates.json` | URLs únicas extraídas de las fuentes |
| `probe_quick.json` | resultado del sondeo HTTP rápido |
| `tests.json` | resultado de las pruebas profundas por URL |
| `content.json` | chequeo de audio/movimiento (placeholders) |
| `stability.json` | pruebas de estabilidad 60 s / 300 s |
| `scripts/` | scripts auxiliares usados durante la investigación (probe_quick, deep_test, content_check, stability, vlc_test) por si querés correr pruebas sueltas. |

(Los `.json` de estado se pueden borrar para empezar de cero; la próxima
actualización tardará bastante más porque re-testea todo.)

## 5. Aviso

Los streams son emisiones públicas de terceros; pueden cambiar sin aviso.
Este proyecto no aloja contenido: solo enlaza fuentes públicas y verifica
que funcionen en el momento del test. Respetá las condiciones de cada
servicio y usalo para práctica de idioma / uso personal.
