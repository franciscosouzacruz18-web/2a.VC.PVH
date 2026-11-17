#!/usr/bin/env python3
"""Convert case PDFs to one TXT with page markers and flag pages that need a visual look.

Deterministic (no LLM). Subcommands:

  ocr        (TJRO / gabinete — the default in this repository) Run on a workspace made
             by .claude/skills/leitura-autos-pdf-pje/scripts/mapear_autos.py
             (data/gabinete/<CNJ>/ with autos.pdf, mapa.json, docs/<ID>.txt,
             processo.txt). Same triage and OCR as "converter", but the confident OCR
             text and, later, the visual descriptions go into docs/<ID>.txt and
             processo.txt right after the "[pág. N | PDF p. X]" marker; pages are keyed
             by PDF page; citations are read as "ID <n>, pág. <p>" and "PDF p. <x>".

  converter  Join one or more PDFs (in order) into <WORKSPACE>/<NUMERO>.txt, one
             marker per page:  ===== [Parte P, pág. X | pág. global G] =====
             and triage every page for content the text layer does not carry:
               SEM_TEXTO          almost no text -> scanned page or image only
               IMAGEM_DOMINANTE   image covers >= 50% of the page with little text
                                  (photo, print, scanned document)
               IMAGEM_RELEVANTE   image covers >= 15% of the page (photo/print
                                  inside a text page)
             Small images (logos, coat of arms, QR codes), images repeated on 3+ pages
             (letterhead) and flat backgrounds (watermarks) are ignored; PJe stamp text
             (signature line, URL, hash) does not count as page text.
             Pages without text are OCR'd (tesseract, Portuguese) when available:
             confident OCR goes into the TXT, labelled, and clears the flag; weak OCR
             (handwriting, photos) is flagged OCR_FRACO for a visual look.
             Writes <NUMERO>-paginas-visuais.md (human list) and .json, and prints:
               PAGINAS_VISUAIS: <n>
               LER: <pdf path> | pages=<a-b,c>      (<= 20 pages per line, for Read)

  incorporar Insert the visual descriptions written in
             <WORKSPACE>/<NUMERO>-descricoes-visuais*.md (one or more files, e.g. one per
             parallel reviewer; sections "## pág. global G")
             into the TXT, right after each page marker, between
               [DESCRIÇÃO VISUAL (IA) — pág. global G] ... [FIM DA DESCRIÇÃO VISUAL]
             Idempotent: previous blocks are replaced. Exit 1 if a description points to
             a page that does not exist, or (with --completo) if a flagged page has none.

  pendentes  Report flagged pages that still have no visual description, with the
             LER lines to read them (used by evidence pipelines before they start):
               VISUAIS_PENDENTES: <n> de <total>

  citadas    Report flagged, still-unread pages that a generated document (analysis,
             draft, report) cites — by "pág. global N" or by document Id (mapped through
             the PJe stamp on each page). Used by every pipeline before drafting:
               CITADAS_PENDENTES: <n>     + LER lines
               EXTENSO: Id ...            (whole long document cited without a page)

Usage:
    python scripts/converter_autos.py citadas --workspace data/decisao/<numero> --doc <numero>-analise.md
    python scripts/converter_autos.py pendentes --workspace data/decisao/<numero>
    python scripts/converter_autos.py converter --workspace data/decisao/<numero> \
        parte-1.pdf parte-2.pdf ...
    python scripts/converter_autos.py incorporar --workspace data/decisao/<numero>
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Optional

NUMERO_RE = re.compile(r"\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}")
PART_RE = re.compile(r"[-_ ](\d+)\.pdf$", re.IGNORECASE)
MARKER_RE = re.compile(r"^===== \[Parte \d+, pág\. \d+ \| pág\. global (\d+)\] =====$", re.M)
BLOCK_RE = re.compile(r"\n\[DESCRIÇÃO VISUAL \(IA\) — (?:pág\. global|PDF p\.) \d+\]\n.*?\n\[FIM DA DESCRIÇÃO VISUAL\]\n",
                      re.S)
OCR_BLOCK_RE = re.compile(r"\n\[TEXTO POR OCR — [^\]\n]*\]\n.*?\n\[FIM DO OCR\]\n", re.S)
DESC_HEAD_RE = re.compile(r"^##\s*(?:p[áa]g\.?\s*global|PDF\s*p\.?)\s*(\d+)\s*$", re.I | re.M)
# Gabinete workspace (leitura-autos-pdf-pje / mapear_autos.py): docs/<ID>.txt and
# processo.txt mark every page as "[pág. N | PDF p. X]"; the page key is the PDF page.
GAB_MARKER_RE = re.compile(r"^\[pág\. [^|\]\n]*\| PDF p\. (\d+)\]$", re.M)
GAB_PAGE_RE = re.compile(r"^\[pág\. (\S+) \| PDF p\. (\d+)\]$", re.M)
GAB_CIT_RE = re.compile(r"\bIDs?\.?\s*(?:n[º°]\s*)?(\d{6,12})(?:\s*,\s*p[áa]gs?\.\s*((?:\d+(?:\s*[-–]\s*\d+)?(?:\s*(?:,|e)\s*)?)+))?",
                        re.I)
GAB_PDFP_RE = re.compile(r"PDF\s*p\.\s*(\d+)", re.I)

MIN_TEXT = 80            # non-space chars below this -> SEM_TEXTO
DOMINANT = 0.50          # image coverage for IMAGEM_DOMINANTE
DOMINANT_MAX_TEXT = 1500
RELEVANT = 0.15          # image coverage for IMAGEM_RELEVANTE
IGNORE_IMG = 0.03        # single images smaller than this fraction are ignored
READ_CHUNK = 20          # Read tool limit per call
OCR_DPI = 250
OCR_TIMEOUT = 90         # seconds per page; a page that times out goes to visual review
OCR_GOOD = 70            # mean tesseract confidence for OCR text to be trusted
OCR_KEEP = 50            # below this, weak OCR text is not inserted at all
OCR_MIN_CHARS = 150
REPEAT_PAGES = 3         # same image object on this many pages -> letterhead/logo, ignored
MIN_BYTES_PER_PIXEL = 0.01  # below this an image is a flat background/watermark, ignored

LABELS = {
    "SEM_TEXTO": "sem texto (escaneada ou só imagem)",
    "IMAGEM_DOMINANTE": "imagem ocupa a maior parte da página (foto, print ou documento escaneado)",
    "IMAGEM_RELEVANTE": "contém imagem relevante dentro de página de texto",
    "OCR_FRACO": "OCR de baixa confiança (manuscrito, foto ou digitalização ruim)",
}


def infer_numero(ws: Path, given: "Optional[str]") -> str:
    if given:
        return given
    m = NUMERO_RE.search(ws.name)
    if not m:
        sys.exit(f"ERRO: número CNJ não encontrado no nome da pasta {ws.name}; use --numero")
    return m.group(0)


def order_pdfs(paths):
    def key(p):
        m = PART_RE.search(p.name)
        return (int(m.group(1)) if m else 0, p.name)
    return sorted(paths, key=key)


def _objid(im):
    return getattr(im.get("stream"), "objid", None)


def _is_flat(im) -> bool:
    """Watermarks/letterhead backgrounds compress to almost nothing per pixel."""
    try:
        w, h = im["srcsize"]
        raw = len(im["stream"].rawdata or b"")
    except Exception:
        return False
    return w * h > 0 and raw / (w * h) < MIN_BYTES_PER_PIXEL


def repeated_images(doc) -> set:
    """Image objects reused on REPEAT_PAGES+ pages of a PDF (letterhead, logo, stamp)."""
    seen = {}
    for page in doc.pages:
        for oid in {_objid(im) for im in page.images if _objid(im) is not None}:
            seen[oid] = seen.get(oid, 0) + 1
    return {oid for oid, n in seen.items() if n >= REPEAT_PAGES}


def image_coverage(page, ignore_ids=frozenset()) -> float:
    area = float(page.width * page.height) or 1.0
    total = 0.0
    for im in page.images:
        if _objid(im) in ignore_ids or _is_flat(im):
            continue
        x0, x1 = max(0.0, float(im["x0"])), min(float(page.width), float(im["x1"]))
        top, bottom = max(0.0, float(im["top"])), min(float(page.height), float(im["bottom"]))
        a = max(0.0, x1 - x0) * max(0.0, bottom - top)
        if a / area >= IGNORE_IMG:
            total += a
    return min(1.0, total / area)


PJE_NOISE_RE = re.compile(
    r"^.*(Assinado eletronicamente|jus\.br|N[úu]mero do documento|Num\.\s*\d+\s*-\s*P[áa]g\.).*$|"
    r"^\W*[A-Za-z0-9+/=]{40,}\W*$",
    re.I | re.M)


def strip_pje(text: str) -> str:
    """Remove PJe stamp lines (signature, URL, document number, hash)."""
    return re.sub(r"\n{3,}", "\n\n", PJE_NOISE_RE.sub("", text)).strip()


def content_chars(text: str) -> int:
    """Non-space characters that are NOT PJe stamp boilerplate (signature line,
    URL, document number, hash). A scanned page carries only that boilerplate."""
    return len(re.sub(r"\s", "", strip_pje(text)))


def classify(chars: int, cov: float):
    if chars < MIN_TEXT:
        return "SEM_TEXTO"
    if cov >= DOMINANT and chars < DOMINANT_MAX_TEXT:
        return "IMAGEM_DOMINANTE"
    if cov >= RELEVANT:
        return "IMAGEM_RELEVANTE"
    return None


def ranges(nums):
    out, start, prev = [], None, None
    for n in nums:
        if start is None:
            start = prev = n
        elif n == prev + 1:
            prev = n
        else:
            out.append((start, prev))
            start = prev = n
    if start is not None:
        out.append((start, prev))
    return out


def read_lines(pdf: str, pages):
    """Group local page numbers into Read calls of <= READ_CHUNK pages."""
    lines, chunk = [], []
    for p in pages:
        chunk.append(p)
        if len(chunk) == READ_CHUNK:
            lines.append(chunk)
            chunk = []
    if chunk:
        lines.append(chunk)
    fmt = lambda c: ",".join(f"{a}" if a == b else f"{a}-{b}" for a, b in ranges(c))
    return [f"LER: {pdf} | pages={fmt(c)}" for c in lines]


def ocr_page(pdf: str, local: int):
    """Render one page and OCR it in Portuguese. Returns (text, mean confidence 0-100)."""
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "p"
        subprocess.run(["pdftoppm", "-f", str(local), "-l", str(local), "-r", str(OCR_DPI), "-gray",
                        "-png", "-singlefile", pdf, str(base)], check=True, capture_output=True)
        # One thread per tesseract: parallelism comes from --jobs; multithreaded tesseract
        # inside parallel jobs oversubscribes the CPU and can stall for minutes per page.
        env = dict(os.environ, OMP_THREAD_LIMIT="1")
        try:
            subprocess.run(["tesseract", f"{base}.png", str(base), "-l", "por", "txt", "tsv"],
                           check=True, capture_output=True, env=env, timeout=OCR_TIMEOUT)
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
            return "", 0.0
        text = Path(f"{base}.txt").read_text(encoding="utf-8", errors="replace")
        confs = []
        for row in Path(f"{base}.tsv").read_text(encoding="utf-8", errors="replace").splitlines()[1:]:
            cols = row.split("\t")
            if len(cols) == 12 and cols[11].strip():
                try:
                    c = float(cols[10])
                except ValueError:
                    continue
                if c >= 0:
                    confs.append(c)
    text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", text)  # tesseract ends pages with \f
    return text.strip(), (sum(confs) / len(confs) if confs else 0.0)


def run_ocr(pages, args):
    """OCR pages without a text layer (and image-dominant ones). Good OCR goes into the
    TXT and clears the flag; weak OCR (handwriting, photos) stays flagged as OCR_FRACO."""
    import shutil
    from concurrent.futures import ThreadPoolExecutor
    if not (shutil.which("tesseract") and shutil.which("pdftoppm")):
        print("AVISO: tesseract/pdftoppm ausentes — OCR não executado; páginas sem texto "
              "seguem para revisão visual", file=sys.stderr)
        return None
    todo = [pg for pg in pages if pg["tipo"] in ("SEM_TEXTO", "IMAGEM_DOMINANTE")]
    if not todo:
        return {"ocr": 0, "bom": 0, "fraco": 0}
    print(f"OCR: {len(todo)} páginas...", file=sys.stderr)
    import threading
    done = [0]
    lock = threading.Lock()

    def work(pg):
        r = ocr_page(pg["pdf"], pg["local"])
        with lock:
            done[0] += 1
            if done[0] % 25 == 0 or done[0] == len(todo):
                print(f"OCR: {done[0]}/{len(todo)}", file=sys.stderr, flush=True)
        return r

    with ThreadPoolExecutor(max_workers=args.jobs) as ex:
        results = list(ex.map(work, todo))
    good = weak = 0
    for pg, (text, conf) in zip(todo, results):
        text = strip_pje(text)
        n = len(re.sub(r"\s", "", text))
        pg["ocr_conf"] = round(conf)
        if n >= OCR_MIN_CHARS and conf >= OCR_GOOD:
            good += 1
            pg["ocr_block"] = (f"[TEXTO POR OCR — confiança {round(conf)}%]\n"
                               f"{text}\n[FIM DO OCR]")
            if pg["tipo"] == "SEM_TEXTO":
                pg["tipo"] = None
        else:
            weak += 1
            if n >= OCR_MIN_CHARS and conf >= OCR_KEEP:
                pg["ocr_block"] = (f"[TEXTO POR OCR — BAIXA CONFIANÇA {round(conf)}% — pode conter erros; "
                                   f"vale a leitura visual]\n{text}\n[FIM DO OCR]")
            pg["tipo"] = "OCR_FRACO"
    return {"ocr": len(todo), "bom": good, "fraco": weak}


def analyze_pdf(pdf: Path, part: int = 1, offset: int = 0):
    """Text, image coverage and triage class for every page of one PDF."""
    import pdfplumber
    pages = []
    with pdfplumber.open(pdf) as doc:
        ignore = repeated_images(doc)
        for local, page in enumerate(doc.pages, 1):
            text = (page.extract_text(layout=True) or "").rstrip()
            chars = content_chars(text)
            cov = image_coverage(page, ignore)
            pages.append({"global": offset + local, "parte": part, "pdf": str(pdf), "local": local,
                          "text": text, "chars": chars, "cobertura_imagem": round(cov, 2),
                          "tipo": classify(chars, cov)})
    return pages


def cmd_converter(args) -> int:

    ws = Path(args.workspace).resolve()
    ws.mkdir(parents=True, exist_ok=True)
    numero = infer_numero(ws, args.numero)
    pdfs = [Path(p).resolve() for p in args.pdfs]
    for p in pdfs:
        if not p.is_file():
            print(f"ERRO: PDF não encontrado: {p}", file=sys.stderr)
            return 1
    pdfs = pdfs if args.manter_ordem else order_pdfs(pdfs)
    # Keep the source PDFs inside the workspace: the visual review may run much later
    # (evidence pipelines), when an upload/download folder may no longer exist.
    import shutil
    keep = ws / "autos-pdf"
    kept = []
    for part, pdf in enumerate(pdfs, 1):
        if ws in pdf.parents:
            kept.append(pdf)
            continue
        keep.mkdir(exist_ok=True)
        dst = keep / f"parte-{part}.pdf"
        shutil.copy2(pdf, dst)
        kept.append(dst)
    pdfs = kept

    pages, total = [], 0
    for part, pdf in enumerate(pdfs, 1):
        got = analyze_pdf(pdf, part, total)
        pages += got
        total += len(got)
        print(f"parte {part}: {pdf.name} ok", file=sys.stderr)

    ocr_stats = run_ocr(pages, args) if not args.sem_ocr else None
    for pg in pages:
        if pg.get("ocr_block"):
            pg["text"] += "\n" + pg["ocr_block"]

    txt_parts, flagged = [], []
    for pg in pages:
        txt_parts.append(f"\n===== [Parte {pg['parte']}, pág. {pg['local']} | pág. global {pg['global']}] =====\n"
                         f"{pg['text']}\n")
        if pg["tipo"]:
            item = {k: pg[k] for k in ("global", "parte", "pdf", "local", "tipo", "chars", "cobertura_imagem")}
            if "ocr_conf" in pg:
                item["ocr_conf"] = pg["ocr_conf"]
            flagged.append(item)

    txt = ws / (args.txt_nome or f"{numero}.txt")
    txt.write_text("".join(txt_parts), encoding="utf-8")
    (ws / f"{numero}-paginas-visuais.json").write_text(
        json.dumps({"numero": numero, "txt": txt.name, "total_paginas": total, "paginas": flagged},
                   ensure_ascii=False, indent=2),
        encoding="utf-8")

    ocr_line = ("OCR não executado." if ocr_stats is None else
                f"OCR: {ocr_stats['ocr']} páginas processadas, {ocr_stats['bom']} com boa confiança "
                f"(texto incluído no TXT), {ocr_stats['fraco']} fracas.")
    md = [f"# Páginas para revisão visual — {numero}", "",
          f"Total de páginas: {total}. {ocr_line} Sinalizadas para leitura visual: {len(flagged)}.", ""]
    if flagged:
        md += ["| Pág. global | Parte | Pág. no PDF | Motivo | Texto | Imagem | OCR |",
               "|---|---|---|---|---|---|---|"]
        for f in flagged:
            conf = f"{f['ocr_conf']}%" if "ocr_conf" in f else "—"
            md.append(f"| {f['global']} | {f['parte']} | {f['local']} | {LABELS[f['tipo']]} | "
                      f"{f['chars']} | {int(f['cobertura_imagem'] * 100)}% | {conf} |")
    else:
        md.append("Nenhuma página exige revisão visual: todas têm texto e nenhuma imagem relevante.")
    (ws / f"{numero}-paginas-visuais.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    by_type = {}
    for f in flagged:
        by_type[f["tipo"]] = by_type.get(f["tipo"], 0) + 1
    print(f"TXT: {txt}")
    print(f"PAGINAS: {total}")
    if ocr_stats is not None:
        print(f"OCR: {ocr_stats['ocr']} (bom={ocr_stats['bom']}, fraco={ocr_stats['fraco']})")
    print(f"PAGINAS_VISUAIS: {len(flagged)}" + (f" ({', '.join(f'{k}={v}' for k, v in sorted(by_type.items()))})"
                                               if by_type else ""))
    per_pdf = {}
    for f in flagged:
        per_pdf.setdefault(f["pdf"], []).append(f["local"])
    for pdf, pages in per_pdf.items():
        for line in read_lines(pdf, pages):
            print(line)
    return 0


# ---------------------------------------------------------------- gabinete mode

def gab_targets(ws: Path):
    """Files of a gabinete workspace that carry the "[pág. N | PDF p. X]" page markers."""
    return [p for p in [ws / "processo.txt", *sorted((ws / "docs").glob("*.txt"))] if p.is_file()]


def insert_blocks(text: str, blocks: dict, strip_re) -> str:
    """Drop previous blocks of this kind, then put each block right after its page marker."""
    text = strip_re.sub("\n", text)
    for m in reversed(list(GAB_MARKER_RE.finditer(text))):
        g = int(m.group(1))
        if g in blocks:
            text = text[:m.end()] + "\n" + blocks[g] + "\n" + text[m.end():]
    return text


def gab_page_map(ws: Path) -> dict:
    """(ID, pág.) -> PDF page, and ID -> [PDF pages], from the docs/<ID>.txt markers."""
    by_id, by_id_pag = {}, {}
    for f in sorted((ws / "docs").glob("*.txt")):
        for pag, pdfp in GAB_PAGE_RE.findall(f.read_text(encoding="utf-8")):
            by_id.setdefault(f.stem, []).append(int(pdfp))
            if pag.isdigit():
                by_id_pag[(f.stem, int(pag))] = int(pdfp)
    return {"id": by_id, "id_pag": by_id_pag}


def cmd_ocr(args) -> int:
    """OCR + visual triage over a gabinete workspace made by mapear_autos.py."""
    ws = Path(args.workspace).resolve()
    mapa_p, pdf = ws / "mapa.json", ws / "autos.pdf"
    if not (mapa_p.is_file() and pdf.is_file()):
        print(f"ERRO: {ws} não é workspace do gabinete (falta mapa.json ou autos.pdf); "
              f"rode antes .claude/skills/leitura-autos-pdf-pje/scripts/mapear_autos.py", file=sys.stderr)
        return 1
    mapa = json.loads(mapa_p.read_text(encoding="utf-8"))
    numero = mapa.get("numero") or infer_numero(ws, args.numero)
    page_id = {p: d["id"] for d in mapa["documentos"] for p in d.get("paginas_pdf", [])}

    pages = analyze_pdf(pdf)
    capa = mapa.get("paginas_capa", 0)
    for pg in pages:            # PJe cover/index pages are generated text, never images
        if pg["global"] <= capa:
            pg["tipo"] = None
    ocr_stats = run_ocr(pages, args) if not args.sem_ocr else None

    blocks = {pg["global"]: pg["ocr_block"] for pg in pages if pg.get("ocr_block")}
    for t in gab_targets(ws):
        t.write_text(insert_blocks(t.read_text(encoding="utf-8"), blocks, OCR_BLOCK_RE), encoding="utf-8")

    flagged = []
    for pg in pages:
        if pg["tipo"]:
            item = {k: pg[k] for k in ("global", "pdf", "local", "tipo", "chars", "cobertura_imagem")}
            item["id"] = page_id.get(pg["global"])
            if "ocr_conf" in pg:
                item["ocr_conf"] = pg["ocr_conf"]
            flagged.append(item)
    (ws / f"{numero}-paginas-visuais.json").write_text(json.dumps(
        {"numero": numero, "modo": "gabinete", "txt": "processo.txt", "total_paginas": len(pages),
         "ocr": ocr_stats, "paginas": flagged}, ensure_ascii=False, indent=2), encoding="utf-8")

    ocr_line = ("OCR não executado." if ocr_stats is None else
                f"OCR: {ocr_stats['ocr']} páginas, {ocr_stats['bom']} com confiança alta (texto incluído em "
                f"docs/<ID>.txt e processo.txt), {ocr_stats['fraco']} fracas.")
    md = [f"# Páginas para leitura visual — {numero}", "",
          f"Total: {len(pages)} páginas. {ocr_line} Para leitura visual: {len(flagged)}.", ""]
    if flagged:
        md += ["| PDF p. | ID | Motivo | Texto | Imagem | OCR |", "|---|---|---|---|---|---|"]
        for f in flagged:
            conf = f"{f['ocr_conf']}%" if "ocr_conf" in f else "—"
            md.append(f"| {f['global']} | {f['id'] or '?'} | {LABELS[f['tipo']]} | {f['chars']} | "
                      f"{int(f['cobertura_imagem'] * 100)}% | {conf} |")
    (ws / f"{numero}-paginas-visuais.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"PAGINAS: {len(pages)}")
    if ocr_stats is not None:
        print(f"OCR: {ocr_stats['ocr']} (bom={ocr_stats['bom']}, fraco={ocr_stats['fraco']})")
    by_type = {}
    for f in flagged:
        by_type[f["tipo"]] = by_type.get(f["tipo"], 0) + 1
    print(f"PAGINAS_VISUAIS: {len(flagged)}" + (f" ({', '.join(f'{k}={v}' for k, v in sorted(by_type.items()))})"
                                               if by_type else ""))
    for line in read_lines(str(pdf), [f["local"] for f in flagged]):
        print(line)
    return 0


def load_flags(ws: Path, numero: str):
    p = ws / f"{numero}-paginas-visuais.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


def resolve_txt(ws: Path, numero: str, given: "Optional[str]") -> Path:
    if given:
        return ws / given
    flags = load_flags(ws, numero)
    if flags and flags.get("txt"):
        return ws / flags["txt"]
    for name in (f"{numero}.txt", "processo.txt"):
        if (ws / name).is_file():
            return ws / name
    return ws / f"{numero}.txt"


def described_pages(ws: Path, numero: str) -> set:
    pages = set()
    for p in ws.glob(f"{numero}-descricoes-visuais*.md"):
        raw = p.read_text(encoding="utf-8")
        heads = list(DESC_HEAD_RE.finditer(raw))
        for i, h in enumerate(heads):
            end = heads[i + 1].start() if i + 1 < len(heads) else len(raw)
            if raw[h.end():end].strip():
                pages.add(int(h.group(1)))
    return pages


def cmd_pendentes(args) -> int:
    """Report flagged pages still lacking a visual description (for evidence pipelines)."""
    ws = Path(args.workspace).resolve()
    numero = infer_numero(ws, args.numero)
    flags = load_flags(ws, numero)
    if flags is None:
        print("VISUAIS_PENDENTES: 0 (sem triagem visual — TXT gerado por outro conversor)")
        return 0
    done = described_pages(ws, numero)
    todo = [f for f in flags["paginas"] if f["global"] not in done]
    txt = resolve_txt(ws, numero, None)
    label = "PDF p." if flags.get("modo") == "gabinete" else "pág. global"
    incorporated = txt.is_file() and all(
        f"[DESCRIÇÃO VISUAL (IA) — {label} {g}]" in txt.read_text(encoding="utf-8") for g in done)
    print(f"VISUAIS_PENDENTES: {len(todo)} de {len(flags['paginas'])}")
    if done and not incorporated:
        print("INCORPORAR: sim (há descrições ainda não inseridas no TXT)")
    per_pdf = {}
    for f in todo:
        per_pdf.setdefault(f["pdf"], []).append(f["local"])
    for pdf, pages in per_pdf.items():
        for line in read_lines(pdf, pages):
            print(line)
    return 0


CIT_PAGE_RE = re.compile(r"p[áa]gs?\.?\s*globa(?:l|is)\s*((?:\d+(?:\s*[-–]\s*\d+)?(?:\s*(?:,|e)\s*)?)+)", re.I)
CIT_ID_RE = re.compile(r"\bIds?\.?\s*n?[º°]?\s*(\d{7,})", re.I)
FOOTER_ID_RE = re.compile(r"Num\.\s*(\d{6,})\s*-\s*P[áa]g", re.I)
MAX_ID_PAGES = 30   # a whole-document citation with more unread pages than this is reported, not read


def id_page_map(txt: str) -> dict:
    """Document Id -> global pages, from the PJe stamp printed on every page."""
    parts = re.split(r"^===== \[Parte \d+, pág\. \d+ \| pág\. global (\d+)\] =====$", txt, flags=re.M)
    out = {}
    for g, body in zip(parts[1::2], parts[2::2]):
        for i in set(FOOTER_ID_RE.findall(body)):
            out.setdefault(i, []).append(int(g))
    return out


def cited_pages(doc: str):
    pages = set()
    for m in CIT_PAGE_RE.finditer(doc):
        for a, b in re.findall(r"(\d+)(?:\s*[-–]\s*(\d+))?", m.group(1)):
            a = int(a)
            b = int(b) if b else a
            if 0 < a <= b and b - a < 200:
                pages.update(range(a, b + 1))
    return pages, set(CIT_ID_RE.findall(doc))


def cmd_citadas(args) -> int:
    """Flagged, still-unread pages that a generated document cites (by page or by Id)."""
    ws = Path(args.workspace).resolve()
    numero = infer_numero(ws, args.numero)
    flags = load_flags(ws, numero)
    if flags is None:
        print("CITADAS_PENDENTES: 0 (sem triagem visual)")
        return 0
    pending = {f["global"]: f for f in flags["paginas"]}
    for g in described_pages(ws, numero):
        pending.pop(g, None)
    txt = resolve_txt(ws, numero, None)
    gab = flags.get("modo") == "gabinete"
    if gab:
        gmap = gab_page_map(ws)
        ids = gmap["id"]
    else:
        ids = id_page_map(txt.read_text(encoding="utf-8")) if txt.is_file() else {}

    want, extensos = set(), []
    for d in args.doc:
        path = Path(d) if Path(d).is_absolute() else (ws / d if (ws / d).is_file() else Path(d))
        if not path.is_file():
            print(f"ERRO: documento não encontrado: {d}", file=sys.stderr)
            return 1
        doc_text = path.read_text(encoding="utf-8")
        pages, cited_ids = cited_pages(doc_text)
        if gab:
            pages = {int(x) for x in GAB_PDFP_RE.findall(doc_text)}
            cited_ids = set()
            for i, pags in GAB_CIT_RE.findall(doc_text):
                nums = set()
                for a, b in re.findall(r"(\d+)(?:\s*[-–]\s*(\d+))?", pags or ""):
                    a, b = int(a), int(b or a)
                    if 0 < a <= b and b - a < 200:
                        nums.update(range(a, b + 1))
                hit = {gmap["id_pag"][(i, n)] for n in nums if (i, n) in gmap["id_pag"]}
                if hit:
                    pages |= hit
                else:
                    cited_ids.add(i)
        want |= {g for g in pages if g in pending}
        for i in cited_ids:
            doc_pages = [g for g in ids.get(i, []) if g in pending]
            if not doc_pages or (not gab and any(g in pages for g in ids.get(i, []))):
                continue  # nothing unread, or the citation already pins specific pages
            if len(doc_pages) > MAX_ID_PAGES:
                extensos.append((i, len(doc_pages), doc_pages[0], doc_pages[-1]))
            else:
                want |= set(doc_pages)

    print(f"CITADAS_PENDENTES: {len(want)}")
    for i, n, a, b in extensos:
        print(f"EXTENSO: Id {i} — {n} páginas não lidas ({'PDF p.' if gab else 'pág. global'} {a}-{b}); citado sem página "
              f"específica — ler só se o usuário pedir")
    per_pdf = {}
    for g in sorted(want):
        f = pending[g]
        per_pdf.setdefault(f["pdf"], []).append(f["local"])
    for pdf, pages in per_pdf.items():
        for line in read_lines(pdf, pages):
            print(line)
    return 0


def incorporar_gabinete(ws: Path, flags: dict, descs: dict, args) -> int:
    targets = gab_targets(ws)
    existing = {int(m.group(1)) for t in targets for m in GAB_MARKER_RE.finditer(t.read_text(encoding="utf-8"))}
    problems = [f"descrição para PDF p. {g}, que não existe nos autos" for g in descs if g not in existing]
    missing = [f["global"] for f in flags.get("paginas", []) if f["global"] not in descs]
    if args.completo:
        problems += [f"PDF p. {g} sinalizada sem descrição" for g in missing]
    if problems:
        for p in problems:
            print(f"ERRO: {p}", file=sys.stderr)
        return 1
    blocks = {g: f"[DESCRIÇÃO VISUAL (IA) — PDF p. {g}]\n{d}\n[FIM DA DESCRIÇÃO VISUAL]" for g, d in descs.items()}
    for t in targets:
        t.write_text(insert_blocks(t.read_text(encoding="utf-8"), blocks, BLOCK_RE), encoding="utf-8")
    print(f"OK: {len(descs)} descrições incorporadas em processo.txt e docs/<ID>.txt")
    if missing:
        print(f"AINDA_NAO_LIDAS: {len(missing)} páginas sinalizadas sem descrição")
    return 0


def cmd_incorporar(args) -> int:
    ws = Path(args.workspace).resolve()
    numero = infer_numero(ws, args.numero)
    txt_path = resolve_txt(ws, numero, args.txt_nome)
    desc_paths = sorted(ws.glob(f"{numero}-descricoes-visuais*.md"))
    flags_path = ws / f"{numero}-paginas-visuais.json"
    if not txt_path.is_file():
        print(f"ERRO: arquivo ausente: {txt_path}", file=sys.stderr)
        return 1
    if not desc_paths:
        print(f"ERRO: nenhum {numero}-descricoes-visuais*.md em {ws}", file=sys.stderr)
        return 1

    descs = {}
    for desc_path in desc_paths:
        raw = desc_path.read_text(encoding="utf-8")
        heads = list(DESC_HEAD_RE.finditer(raw))
        for i, h in enumerate(heads):
            end = heads[i + 1].start() if i + 1 < len(heads) else len(raw)
            body = raw[h.end():end].strip()
            if body:
                descs[int(h.group(1))] = body

    flags = load_flags(ws, numero) or {}
    if flags.get("modo") == "gabinete":
        return incorporar_gabinete(ws, flags, descs, args)

    txt = BLOCK_RE.sub("\n", txt_path.read_text(encoding="utf-8"))
    markers = {int(m.group(1)): m for m in MARKER_RE.finditer(txt)}
    problems = [f"descrição para pág. global {g}, que não existe no TXT" for g in descs if g not in markers]
    missing = []
    if flags_path.is_file():
        flagged = [f["global"] for f in json.loads(flags_path.read_text(encoding="utf-8"))["paginas"]]
        missing = [g for g in flagged if g not in descs]
        if args.completo:
            problems += [f"pág. global {g} sinalizada sem descrição" for g in missing]
    if problems:
        for p in problems:
            print(f"ERRO: {p}", file=sys.stderr)
        return 1

    for g in sorted(descs, reverse=True):
        m = markers[g]
        block = f"\n[DESCRIÇÃO VISUAL (IA) — pág. global {g}]\n{descs[g]}\n[FIM DA DESCRIÇÃO VISUAL]\n"
        txt = txt[:m.end()] + block + txt[m.end():]
    txt_path.write_text(txt, encoding="utf-8")
    print(f"OK: {len(descs)} descrições incorporadas em {txt_path}")
    if missing:
        print(f"AINDA_NAO_LIDAS: {len(missing)} páginas sinalizadas sem descrição")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("converter", help="PDF(s) -> TXT com marcadores + triagem visual")
    c.add_argument("--workspace", required=True)
    c.add_argument("--numero")
    c.add_argument("--manter-ordem", action="store_true",
                   help="usar a ordem dada (padrão: ordena pelo número final do nome, ex. -1.pdf, -2.pdf)")
    c.add_argument("--txt-nome", help="nome do TXT de saída (padrão: <NUMERO>.txt)")
    c.add_argument("--sem-ocr", action="store_true", help="não rodar OCR nas páginas sem texto")
    c.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1),
                   help="páginas em OCR simultâneas (padrão: núcleos - 1)")
    c.add_argument("pdfs", nargs="+")
    i = sub.add_parser("incorporar", help="insere as descrições visuais no TXT")
    i.add_argument("--workspace", required=True)
    i.add_argument("--numero")
    i.add_argument("--txt-nome", help="nome do TXT (padrão: <NUMERO>.txt)")
    i.add_argument("--completo", action="store_true",
                   help="exigir descrição de TODAS as páginas sinalizadas (exit 1 se faltar)")
    pe = sub.add_parser("pendentes", help="lista páginas sinalizadas ainda sem descrição visual")
    pe.add_argument("--workspace", required=True)
    pe.add_argument("--numero")
    o = sub.add_parser("ocr", help="OCR + triagem visual sobre workspace do gabinete (mapear_autos.py)")
    o.add_argument("--workspace", required=True)
    o.add_argument("--numero")
    o.add_argument("--sem-ocr", action="store_true")
    o.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ci = sub.add_parser("citadas", help="páginas não lidas citadas por um documento gerado")
    ci.add_argument("--workspace", required=True)
    ci.add_argument("--numero")
    ci.add_argument("--doc", action="append", required=True, help="documento gerado (repetível)")
    args = ap.parse_args()
    return {"converter": cmd_converter, "incorporar": cmd_incorporar, "pendentes": cmd_pendentes,
            "citadas": cmd_citadas, "ocr": cmd_ocr}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
