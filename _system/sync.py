"""Sucht über die ORCID nach neuen Artikeln und hängt sie oben an publications.bib an.

Vorhandene Einträge werden nie verändert. Quellen: ORCID (Liste der DOIs) und
Crossref (Titel, Autor:innen, Zeitschrift).
"""
import difflib, html, json, re, sys, unicodedata, urllib.parse, urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
BIB = ROOT / "publications.bib"
ARTICLES = {"journal-article": "article", "proceedings-article": "inproceedings",
            "book-chapter": "incollection", "book": "book", "monograph": "book"}
NOTICES = re.compile(r"^(author |publisher )?(correction|corrigendum|erratum|retraction)\b", re.I)


def get(url):
    req = urllib.request.Request(url, headers={
        "Accept": "application/json", "User-Agent": "academic-website/1.0 (https://github.com/martinwss)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def clean(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html.unescape(text or ""))).strip()


def norm(title):
    t = unicodedata.normalize("NFKD", clean(title).lower())
    return "".join(c for c in t if c.isalnum())


def base(doi):
    """F1000Research & Co. vergeben pro Version eine DOI (.1, .2 ...): als ein Artikel zählen."""
    doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi.strip().lower())
    return re.sub(r"\.\d+$", "", doi) if doi.startswith("10.12688/") else doi


def known(bib):
    dois = {base(d) for d in re.findall(r"^\s*doi\s*=\s*[{\"]([^}\"]+)", bib, re.M | re.I)}
    titles = [norm(re.sub(r"[{}\\]", "", t)) for t in re.findall(r"^\s*title\s*=\s*[{\"](.+?)[}\"],?\s*$", bib, re.M | re.I)]
    return dois, titles


def tex(s):
    return re.sub(r"(?<!\\)([&%#_$])", r"\\\1", clean(s).replace("{", "").replace("}", ""))


def entry(w):
    people = [f"{clean(a['family'])}, {clean(a.get('given'))}".rstrip(", ") if a.get("family") else "{" + clean(a.get("name")) + "}"
              for a in w.get("author", [])]
    date = (w.get("issued", {}).get("date-parts") or [[None]])[0]
    title = clean((w.get("title") or [""])[0])
    first = (w.get("author") or [{}])[0].get("family", "anon")
    ascii_ = lambda s: re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", s.lower().replace("ß", "ss")).encode("ascii", "ignore").decode())
    word = next((ascii_(x) for x in title.split() if len(ascii_(x)) > 3), "paper")
    key = f"{ascii_(first)}_{word}_{date[0]}"
    fields = {"title": "{" + tex(title) + "}", "author": " and ".join(people),
              "booktitle" if w["type"] in ("book-chapter", "proceedings-article") else "journal": tex((w.get("container-title") or ["Preprint"])[0]),
              "year": date[0], "month": date[1] if len(date) > 1 else None,
              "volume": w.get("volume"), "number": w.get("issue"),
              "pages": (w.get("article-number") or w.get("page") or "").replace("-", "--") or None,
              "doi": w["DOI"]}
    body = "".join(f"\t{k} = {{{v}}},\n" for k, v in fields.items() if v)
    return f"@{ARTICLES.get(w['type'], 'misc')}{{{key},\n{body}}}\n"


def new_entries(works, bib, preprints=False, ignore=()):
    dois, titles = known(bib)
    dois |= {base(d) for d in ignore}
    types = set(ARTICLES) | ({"posted-content"} if preprints else set())
    out = []
    # neueste Version zuerst, Zeitschriftenartikel vor Preprints
    for w in sorted(works, key=lambda w: (w["type"] == "posted-content", [-int(x) for x in re.findall(r"\d+$", w["DOI"])])):
        title = clean((w.get("title") or [""])[0])
        year = (w.get("issued", {}).get("date-parts") or [[None]])[0][0]
        if w["type"] not in types or not title or not year or NOTICES.match(title) or base(w["DOI"]) in dois:
            continue
        if any(difflib.SequenceMatcher(None, norm(title), t).ratio() > .92 for t in titles):
            continue
        dois.add(base(w["DOI"])); titles.append(norm(title)); out.append(w)
    return sorted(out, key=lambda w: (w["issued"]["date-parts"][0] + [0, 0])[:3], reverse=True)


def fetch(orcid, bib, ignore):
    works = {w["DOI"].lower(): w for w in get(
        f"https://api.crossref.org/works?filter=orcid:{orcid}&rows=1000")["message"]["items"]}
    # Artikel, die nur im ORCID-Profil stehen, einzeln nachschlagen
    seen = known(bib)[0] | {base(d) for d in works} | {base(d) for d in ignore}
    try:
        groups = get(f"https://pub.orcid.org/v3.0/{orcid}/works").get("group", [])
    except Exception as e:
        print("ORCID nicht erreichbar, weiter mit Crossref:", e); groups = []
    for g in groups:
        for x in (g.get("external-ids") or {}).get("external-id", []):
            doi = x.get("external-id-value", "")
            if x.get("external-id-type") == "doi" and x.get("external-id-relationship") == "self" and base(doi) not in seen:
                seen.add(base(doi))
                doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi.strip())
                try:
                    works[doi.lower()] = get("https://api.crossref.org/works/" + urllib.parse.quote(doi))["message"]
                except Exception as e:
                    print("übersprungen:", doi, e)
    return list(works.values())


def main():
    p = yaml.safe_load((ROOT / "settings.yaml").read_text("utf-8")).get("publications") or {}
    if not p.get("auto_update"):
        return print("Automatische Suche ist in settings.yaml ausgeschaltet.")
    bib = BIB.read_text("utf-8")
    ignore = [str(d) for d in p.get("ignore") or []]
    new = new_entries(fetch(p["orcid"], bib, ignore), bib, p.get("include_preprints"), ignore)
    for w in new:
        print("neu:", clean(w["title"][0]))
    if new:
        BIB.write_text("\n".join(map(entry, new)) + "\n" + bib, "utf-8")
    print(len(new), "neue Publikation(en)")


if __name__ == "__main__":
    main()
