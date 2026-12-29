"""Baut aus settings.yaml, content/*.md und publications.bib die fertige Website in _site/.

Aufruf:  python _system/build.py
"""
import html, re, shutil, sys
from collections import Counter
from pathlib import Path

import bibtexparser
import jinja2
import markdown
import yaml
from bibtexparser.bparser import BibTexParser
from bibtexparser.latexenc import latex_to_unicode
from markupsafe import Markup

ROOT = Path(__file__).resolve().parent.parent
SYS, OUT = ROOT / "_system", ROOT / "_site"
DATE = r"(?:(?:\d{1,2}/|[A-Z][a-z]+ )?\d{4}|today|now)"
WHEN = rf"(?:since {DATE}|{DATE}(?:\s?(?:-|–|&ndash;)\s?{DATE})?|(?:January|February|March|April|May|June|July|August|September|October|November|December))"
MONTHS = "january february march april may june july august september october november december".split()


def stop(where, msg):
    sys.exit(f"\n::error file={where}::{msg}\n\nFEHLER in {where}: {msg}\nDie bisherige Website bleibt online, bis das behoben ist.\n")


def read_yaml(text, where):
    try:
        return yaml.safe_load(text) or {}
    except yaml.YAMLError as e:
        line = getattr(getattr(e, "problem_mark", None), "line", None)
        stop(where, f"Schreibweise nicht lesbar{f', etwa Zeile {line + 1}' if line is not None else ''}. "
                    "Häufigste Ursache: ein Doppelpunkt im Text, dann den Text in \"Anführungszeichen\" setzen.")


# ---------- Publikationen ----------

def person(raw):
    last, _, first = raw.partition(",")
    if not first and " " in raw and not raw.startswith("{"):
        first, _, last = raw.rpartition(" ")
    last, first = (latex_to_unicode(x).strip() for x in (last, first))
    initials = " ".join("-".join(p[0] + "." for p in w.split("-") if p) for w in first.replace(".", ". ").split())
    return {"last": last, "first": first, "short": f"{last}, {initials}" if initials else last,
            "id": slug(last + "-" + first[:1])}


def slug(s):
    s = s.lower()
    for a, b in {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}.items():
        s = s.replace(a, b)
    return re.sub(r"[^\w]+", "-", s).strip("-")


def read_publications(me):
    where = "publications.bib"
    text = (ROOT / where).read_text("utf-8")
    parser = BibTexParser(common_strings=True, ignore_nonstandard_types=False)
    try:
        entries = bibtexparser.loads(text, parser).entries
    except Exception as e:
        stop(where, f"BibTeX nicht lesbar ({e}).")
    keys = re.findall(r"^\s*@(?!comment|string|preamble)\w+\s*\{\s*([^,\s]+)\s*,", text, re.M | re.I)
    lost = [k for k in keys if k not in {e["ID"] for e in entries}]
    if lost:
        stop(where, f"Eintrag nicht lesbar: {', '.join(lost)}. Meist fehlt eine Klammer }} oder ein Komma, dort oder im Eintrag davor.")
    twice = [k for k, n in Counter(keys).items() if n > 1]
    if twice:
        stop(where, f"Kürzel doppelt vergeben: {', '.join(twice)}.")
    pubs = []
    for e in entries:
        missing = [f for f in ("title", "author", "year") if not e.get(f)]
        if missing:
            stop(where, f"Im Eintrag {e['ID']} fehlt: {', '.join(missing)}.")
        year = re.search(r"\d{4}", e["year"])
        raw = [a.strip() for a in re.split(r"\s+and\s+", e["author"])]
        people = [person(a) for a in raw if a != "others"]
        mine = [p for p in people if p["id"] == me["id"]]
        for p in mine:
            p["me"] = True
        g = lambda k: latex_to_unicode(e.get(k, "")).replace("--", "–").strip()
        month = e.get("month", "").lower()
        month = int(month) if month.isdigit() else next((i + 1 for i, m in enumerate(MONTHS) if month and m.startswith(month[:3])), 0)
        doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", e.get("doi", "").replace("\\", ""))
        links = [(n, e[k]) for k, n in (("pdf", "PDF"), ("preprint", "Preprint"), ("osf", "OSF"), ("data", "Data"), ("code", "Code")) if e.get(k)]
        cite = "".join(f"  {k} = {{{re.sub(chr(10), ' ', e[k])}}},\n" for k in
                       ("title", "author", "journal", "booktitle", "year", "volume", "number", "pages", "doi") if e.get(k))
        pubs.append({
            "key": e["ID"], "title": g("title"), "year": int(year[0]) if year else 0, "month": month,
            "people": people, "authors": author_line(people, raw[-1] == "others", bool(mine), me),
            "first": bool(people[0].get("me")), "venue": g("journal") or g("booktitle") or g("publisher") or g("howpublished"),
            "volume": g("volume"), "number": g("number"), "pages": g("pages"), "doi": doi,
            "url": f"https://doi.org/{doi}" if doi else e.get("url", ""), "links": links,
            "themes": [], "search": g("title") + " | " + g("keywords"),
            "selected": e.get("selected", "").lower() in ("true", "yes", "ja", "1"),
            "bibtex": f"@{e['ENTRYTYPE']}{{{e['ID']},\n{cite}}}",
        })
    return sorted(pubs, key=lambda p: (-p["year"], -p["month"]))


def author_line(people, more, listed, me):
    show = lambda p: f"<b>{html.escape(p['short'])}</b>" if p.get("me") else html.escape(p["short"])
    names = [show(p) for p in people]
    if more or len(people) > 10:
        head = names[:3]
        if not any(p.get("me") for p in people[:3]):
            head += ["…", f"<b>{html.escape(me['short'])}</b>"]
        return Markup(", ".join(head).replace("…,", "…") + ", et al.")
    if len(names) < 3:
        return Markup(" &amp; ".join(names))
    return Markup(", ".join(names[:-1]) + ", &amp; " + names[-1])


def read_themes(cfg, pubs):
    """Themen der Word-Cloud; jeder Artikel bekommt die Kürzel der Themen, zu denen er passt."""
    themes = []
    for t in cfg.get("themes") or []:
        if not isinstance(t, dict) or not t.get("word"):
            stop("settings.yaml", f"Im Bereich themes fehlt bei einem Eintrag das Feld word: {t}")
        try:
            size = min(5, max(1, int(t.get("size", 2))))
        except (TypeError, ValueError):
            stop("settings.yaml", f"Beim Thema {t['word']} muss size eine Zahl von 1 bis 5 sein.")
        terms = t.get("search") or [t["word"]]
        terms = [terms] if isinstance(terms, str) else terms
        find = re.compile("|".join(r"\b" + re.escape(str(x)) for x in terms), re.I)
        key, n = slug(str(t["word"])), 0
        for p in pubs:
            if find.search(p["search"]):
                p["themes"].append(key); n += 1
        themes.append({"id": key, "word": t["word"], "size": size, "n": n})
    return sorted(themes, key=lambda t: -t["size"])


# ---------- Seiten ----------

def read_page(path):
    where = f"content/{path.name}"
    m = re.match(r"^\ufeff?---\s*\n(.*?)\n---\s*(?:\n|$)(.*)", path.read_text("utf-8"), re.S)
    if not m:
        stop(where, "Oben fehlt der Kopf zwischen zwei Zeilen mit ---.")
    page = {"title": path.stem.capitalize(), "order": 50, "menu": True, "draft": False} | read_yaml(m[1], where)
    body = markdown.markdown(m[2], extensions=["extra", "sane_lists", "smarty"])
    # Listenpunkte "2020: Text" werden zu Zeilen mit Datum links
    body = re.sub(rf"<li>\s*(?:<p>)?({WHEN}):\s+(.*?)(?:</p>)?\s*</li>",
                  r'<li class="dated"><span>\1</span><div>\2</div></li>', body, flags=re.S)
    if page.get("layout") == "grid":   # jeder Abschnitt wird ein Feld im Raster
        intro, *parts = re.split(r"(?=<h2)", body)
        body = intro + '<div class="grid">' + "".join(f"<section>{x}</section>" for x in parts) + "</div>"
    return page | {"slug": "index" if path.stem == "home" else path.stem, "body": Markup(body)}


def main():
    cfg = read_yaml((ROOT / "settings.yaml").read_text("utf-8"), "settings.yaml")
    for k in ("name", "url", "photo"):
        if not cfg.get(k):
            stop("settings.yaml", f"Die Angabe \"{k}\" fehlt.")
    if not (ROOT / cfg["photo"]).is_file():
        stop("settings.yaml", f"Das Foto {cfg['photo']} gibt es nicht. Groß- und Kleinschreibung zählt.")
    first, _, last = cfg["name"].rpartition(" ")
    me = person(f"{last}, {first}")
    opt = cfg.get("publications") or {}
    pubs = read_publications(me)
    themes = read_themes(cfg, pubs)
    pages = sorted((read_page(p) for p in (ROOT / "content").glob("*.md")), key=lambda p: (p["order"], p["title"]))
    pages = [p for p in pages if not p["draft"]]
    if not any(p["slug"] == "index" for p in pages):
        stop("content/home.md", "Die Startseite fehlt oder ist als Entwurf markiert.")

    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir()
    for d in ("images", "files"):
        if (ROOT / d).is_dir():
            shutil.copytree(ROOT / d, OUT / d)
    shutil.copytree(SYS / "fonts", OUT / "fonts")
    for f in ("style.css", "script.js"):
        shutil.copy(SYS / f, OUT)
    (OUT / ".nojekyll").touch()

    env = jinja2.Environment(loader=jinja2.FileSystemLoader(SYS), autoescape=True, trim_blocks=True, lstrip_blocks=True)
    tpl = env.get_template("template.html")
    picked = [p for p in pubs if p["selected"]]
    common = {"cfg": cfg, "menu": [p for p in pages if p["menu"]], "pubs": pubs, "picked": picked,
              "recent": pubs[: opt.get("on_homepage", 5)], "themes": themes}
    for page in pages:
        (OUT / f"{page['slug']}.html").write_text(tpl.render(page=page, **common), "utf-8")

    # Tote Verweise auf eigene Dateien früh melden
    for f in OUT.glob("*.html"):
        for ref in re.findall(r'(?:href|src)="([^"#:]+)(?:#[^"]*)?"', f.read_text("utf-8")):
            if not (OUT / ref).exists():
                src = "home" if f.stem == "index" else f.stem
                print(f"::warning file=content/{src}.md::Verweis ins Leere: {ref}")
    print(f"Fertig: {len(pages)} Seiten, {len(pubs)} Publikationen in _site/")


if __name__ == "__main__":
    main()
