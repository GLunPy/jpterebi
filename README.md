# Japanese-IPTV — Televisión japonesa en VLC (verificado)

Actualizado: 2026-12-24 (hora local Paraguay, UTC-3)
Probado en: esta PC (Windows 11, conexión directa sin VPN) + VLC 3.0.24

## 1. Cómo mirar (lo único que tenés que hacer)

1. Abrí VLC Media Player.
2. Arrastrá el archivo `Japan-Best.m3u` a la ventana de VLC
   (o: VLC > Media > Abrir archivo > `Japan-Best.m3u`).
3. En "Lista de reproducción" (Ctrl+L) elegí el canal:

En el nombre de cada canal de `Japan-Best.m3u` dice la fuente:
`[地デジ]` = señal terrestre real (emisión completa, con publicidad y
programas locales); `[TVer]` = simulcast de TVer (puede mostrar pantalla
de espera según el horario); `[inestable]` = funciona pero puede fallar.

| Canal | Resolución | Fuente (25/12/2026, 08:15–09:15 JST) |
|---|---|---|
| NHK G (Tokyo) | 1440x1080 HEVC | 地デジ 山形 (daydreamer-json, JOJG-DTV) |
| NTV (Nippon TV) | 960x540 | 地デジ Tokio (mov3.co, ntv5) |
| TV Asahi | 1080p HEVC | 地デジ (linxei/Zhen, inestable) — mov3.co tvasahi cuando está arriba |
| TBS TV | 1280x720 | TVer (mov3 tbs5 y linxei intermitentes) |
| Fuji TV | 1080p HEVC | 地デジ (linxei/Zhen, inestable) — mov3.co fujitv4 con ~45 min de retraso |
| TV Tokyo | 1280x720 | TVer (promo) — mov3.co tvtokyo a ratos |

Y debajo: Sakuranbo TV / TV-U Yamagata / YTS (regionales 地デジ de
Yamagata), 関西テレビ, 読売テレビ, MBS, ABC, テレビ大阪, KBS京都, NHK Eテレ,
TOKYO MX2 (linxei, inestables), 日テレNEWS24, 日テレNEWS, TBS NEWS DIG,
MBSニュース, NHK World Premium, NHK WORLD-JAPAN, Weathernews LiVE, QVC,
Shop Channel y canales FAST.

**Si buscás solo 地上波/地デジ:** abrí `Japan-Terrestrial.m3u` (sin TVer).

### Archivos

| Archivo | Qué es |
|---|---|
| `Japan-Best.m3u` | 1 mejor stream por canal (44 canales), priorizando 地デジ sobre TVer. |
| `Japan-Terrestrial.m3u` | solo feeds 地上波/地デジ reales, sin TVer (19 streams). |
| `Japan-Backup.m3u` | fuentes alternativas (11 streams). |
| `Japan-All.m3u` | todos los streams que funcionan (55), con estado en la etiqueta (`[WORKING BUT UNSTABLE]`, etc.). |
| `Japan-Smarters.m3u` | espejo de `Japan-Best.m3u` para IPTV Smarters Pro (ver nota abajo). |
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
  08:17–08:56 JST. Por eso ya no son la fuente principal.
- `Japan-Terrestrial.m3u` y las entradas `[地デジ]` usan relays reales:
  - `tv-stream-test.daydreamer-json.cc` (山形 ISDB-T, 1440×1080): NHK G
    JOJG, YTS (ANN), テレビユー山形 (JNN), さくらんぼテレビ (FNN). Verificado
    contra la EPG de JCOM (あさイチ con cartel L de 東北後発地震注意情報,
    モーニングショー, ラヴィット!, めざましテレビ, noticias locales).
  - `mov3.co` (Tokio, 960×540, necesita Referer; ya viene en el M3U):
    NHK G, NTV, TV Asahi, TBS, Fuji, TV Tokyo. A veces queda congelado y
    silencioso (placeholder) unos minutos y vuelve; algunos canales
    (NHK G, Fuji) van con ~45 min de retraso, TV Asahi y NTV en directo.
  - `coffee.linxei.biz.id` («Zhen Streamer», 1080p HEVC): NHK G/E, NTV,
    TV Asahi, Fuji, 読売テレビ, MBS, 関西テレビ, テレビ大阪, サンテレビ, ABC,
    KBS京都, TOKYO MX2. El manifiesto devuelve 404 al azar (~50 %): si no
    abre, probá de nuevo o usá otra fuente.
  - `tv2.jptv.live` = YTS 山形テレビ (no TV Tokyo ni TBS: su fotograma era
    idéntico al YTS de daydreamer-json).
- NHK G (1440x1080) viene de una captura ISDB-T de Yamagata (JOJG-DTV,
  misma programación nacional que NHK G Tokio con desconexiones locales).
  Es HEVC 59.94fps: si tu PC no puede con 1080p60, usá la versión
  960x540 de `Japan-Backup.m3u` (nhk4.mov3.co).
- El link de `Japan-Backup.m3u` que apunta a tv2.jptv.live es YTS 山形テレビ.
- ntv5.mov3.co (日本テレビ) funciona de día (ZIP! y publicidad a las 9:05)
  pero a las 22:47 del 24/12 estaba congelado y silencioso: por eso puede
  aparecer como `[inestable]`.
- IPTV Smarters Pro (Android / Fire Stick): cargá `Japan-Smarters.m3u`, no
  `Japan-Best.m3u`. Es el mismo listado (44 canales, mismas URLs) pero con
  el formato que Smarters acepta: BOM UTF-8, sin línea de comentario
  después de `#EXTM3U`, nombres y grupos solo en ASCII, sin `&` ni
  entidades HTML (`&amp;`), sin atributos vacíos, y la URL de GSTV con
  paréntesis codificados (`%28format%3Dm3u8-cmaf%29`) porque Smarters la
  corta en el primer `(`. Se regenera junto con los demás al correr el
  actualizador.
  En Smarters los canales de `Japan-Backup.m3u` que dependen de Referer
  (mov3.co) no van a arrancar: para eso están los `#EXTVLCOPT`, que
  Smarters ignora. `Japan-Best.m3u` no usa ninguno de esos streams.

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
(Android 16, Smarters 5.0): agrega los 44 canales y reproduce TBS NEWS DIG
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
python Update-Playlist.py --retest   # re-testea todo de nuevo, ~10 min
python Update-Playlist.py --long     # agrega prueba de estabilidad 300 s
python Update-Playlist.py --quick    # solo descarga y sondea fuentes
```

Qué hace el actualizador:

1. Descarga 23 listas públicas de Japón (Free-TV, dbghelp, gaofeng,
   iptv-org, skinred78, MrKagesan, rloim024, Jsan, iptvNippon, Dima,
   ytpit, takelab, wanghailing, abema, yuncheng, TvJapan, mareku,
   vbskycn, etc.) en `sources/`.
2. Extrae y deduplica URLs (`candidates.json`).
3. Sondeo HTTP rápido de todas (`probe_quick.json`).
4. Prueba real de cada stream alcanzable: manifest HLS, segmento,
   chequeo de "en vivo" (avance del media-sequence), ffprobe,
   decodificación ffmpeg 10 s (`tests.json`).
5. Chequeo de contenido: movimiento de imagen (YDIF/YAVG) y volumen
   de audio para detectar placeholders congelados/silenciosos
   (`content.json`).
6. Estabilidad 60 s de todos los que funcionan (`stability.json`).
7. Regenera `Japan-Best.m3u`, `Japan-Backup.m3u`, `Japan-All.m3u` y
   `Stream-Report.html`.

Requisitos para actualizar: Python 3.9+, curl, ffmpeg/ffprobe en el PATH
(esta PC ya los tiene). VLC no es necesario para actualizar.
Tiempo típico: 2-4 minutos si no hay que re-testear todo.

## 3. Resultado de la verificación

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
| `sources/` | copias de las listas públicas descargadas |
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
