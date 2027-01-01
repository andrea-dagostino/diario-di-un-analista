# TOC `#anchor` con id percent-encoded — test Chrome, scelta, fix

Contesto: 19 link `href="#slug"` nella card «Indice», 19 heading con `id` di Ghost; 4 `id`
con accenti percent-encoded (`cos%C3%A8-…`, `ppi%C3%B9`, `c%C3%A8`, `%C3%A8-pi%C3%B9`).
Test fatti con Chrome headless (`/opt/hermes/tools/chromium-1254`), file locali:
pagina minima per i casi (a/b/c) e il corpo del post salvato (`ghost_post_html.html`,
19 heading e 19 link) in versione «originale» e «rotta» (4 href traslitterati ASCII).

## Test browser: come si comporta Chrome

| caso | id heading | href | click → salta? | scrollY (atteso 2519) |
|---|---|---|---|---|
| **a** | `cos%C3%A8-un-runtime` | `#cos%C3%A8-un-runtime` | **SÌ** | 2519 (heading in cima, top 0) |
| **b** | `cos%C3%A8-un-runtime` | `#cose-un-runtime` | **NO** | 0 |
| **c** | `cosè-un-runtime` (unicode) | `#cos%C3%A8-un-runtime` | **SÌ** | 2519 |
| d | `cose-un-runtime` | `#cose-un-runtime` | SÌ | 2519 |
| e | `cosè-un-runtime` | `#cosè-un-runtime` | SÌ | 2519 |

Chrome confronta il frammento **decodificato** con l'`id` decodificato (e accetta anche il
match letterale): `(a)` e `(c)` funzionano, **solo `(b)` — id percent-encoded e href
traslitterato/diverso — fallisce**. Sulla pagina del post salvata (19/19 id = href) i 19
link saltano tutti (18 con heading in cima, l'ultimo `#conclusioni` al fondo pagina:
`scrollY` massimo, top 119). Quindi sul GET attuale di Ghost **non riproduce** il difetto
in Chrome: non è l'encoding in sé a rompere `(a)`. Il modo in cui si rompe (visto dal
vivo in preview/editor o dopo un tentativo di ASCII: `ghost_slug` traslitterava
`cos%C3%A8` → `cose`, cioè il caso `(b)`) è **mismatch tra i due slug**.

## Scelta

`toc-fix.js` (2031 byte, zero dipendenze, nessun `innerHTML`) iniettato nel
`codeinjection_head` dal blocco `ddua-tocfix:start/end` di `seo_jsonld.py`; nessun
cambiamento a `mk_ghost_html.py`, agli id o al testo:

- al click su `a[href^="#"]` se `document.getElementById(rawFrag)` esiste → **non fa
  nulla**, lascia il salto nativo (i 15/19 e i 4 percent-encoded in Chrome restano
  intatti);
- altrimenti cerca l'heading confrontando `decodeURIComponent(id)` e una chiave
  normalizzata (minuscole, accenti tolti via NFD, non alfanumerici → `-`) e fa
  `scrollIntoView()` + `history.replaceState(null, '', '#' + rawFrag)`;
- al caricamento con hash fa lo stesso se `getElementById` fallisce;
- `try/catch` su `decodeURIComponent` e `replaceState` (file://, browser vecchi).

Perché questo: dopo il test `(a)` il difetto reale osservato è un mismatch di slug, non
l'encoding; lo script copre `(b)` qualunque lato sia traslitterato (href ASCII o id
ASCII) e lascia intatto il comportamento nativo quando già funziona. Costo: 2,3 KB in
`codeinjection_head`. Le altre strade (slug ASCII in `mk_ghost_html.py`, `<span id>`,
ecc.) le ha già scartate Ghost, che riscrive gli `id` degli heading.

## Test dopo la correzione (stesso Chrome headless)

- pagina «rotta» (4 href ASCII, id percent-encoded) **senza** fix: 4 link non saltano
  (`scrollY` 0);
- stessa pagina **con** `toc-fix.js` in `<head>`: i 4 link saltano alle posizioni dei
  rispettivi heading (scrollY **1107 / 5940 / 10817 / 11226**, hash aggiornato), i 15
  altri restano identici (17/19 top 0, `#conclusioni` al fondo);
- pagina «originale» (19/19 coerenti) **con** il fix: invariata (18 top 0 + conclusioni
  al fondo);
- apertura diretta con hash ASCII `#cose-un-runtime-…` sulla pagina rotta: senza fix
  `scrollY 0`; con fix `scrollY 1107`, heading in cima (`top 0`).

## Per applicarlo alla bozza (non fatto: Ghost è di coordinatore/regia)

`seo_jsonld.py` ora scrive nel `codeinjection_head` il blocco JSON-LD e, subito dopo,
`<!-- ddua-tocfix:start --> … <script id="ddua-toc-fix">…</script> … <!-- ddua-tocfix:end -->`
(idempotente: rimpiazza i marcatori, `--dry` verificato: 4265 char JSON-LD + 2287 di
toc-fix, nessuna PUT fatta). Comando: `python3 /workspace/hermes/opt/seo_jsonld.py
ollama-vs-llama-cpp` (poi ricontrollo dei 4 link in preview/live e publish).
