# Website von Martin Weiß

Online unter https://martinwss.github.io

## So änderst du etwas

1. Unten auf die Datei klicken, sie öffnet sich im Browser zum Bearbeiten.
2. Text ändern, oben rechts auf **Commit changes** klicken.
3. Nach ein bis zwei Minuten ist die Änderung online.

| Was | Datei |
|---|---|
| Über mich | [content/home.md](https://github.com/martinwss/martinwss.github.io/edit/main/content/home.md) |
| Forschungsthemen | [content/research.md](https://github.com/martinwss/martinwss.github.io/edit/main/content/research.md) |
| VIBE Group, Mitglieder | [content/group.md](https://github.com/martinwss/martinwss.github.io/edit/main/content/group.md) |
| Lebenslauf | [content/cv.md](https://github.com/martinwss/martinwss.github.io/edit/main/content/cv.md) |
| Word-Cloud, Position, Foto, Kontakt, Links, Farben | [settings.yaml](https://github.com/martinwss/martinwss.github.io/edit/main/settings.yaml) |
| Publikationen | [publications.bib](https://github.com/martinwss/martinwss.github.io/edit/main/publications.bib) |
| Projekte (Entwurf, noch nicht online) | [content/projects.md](https://github.com/martinwss/martinwss.github.io/edit/main/content/projects.md) |
| Vorträge (Entwurf, noch nicht online) | [content/talks.md](https://github.com/martinwss/martinwss.github.io/edit/main/content/talks.md) |

Fotos und PDFs lädst du über **Add file → Upload files** in die Ordner `images` und `files`.

## Markdown in Kurzform

```markdown
## Überschrift

Normaler Text, **fett**, *kursiv*, [Linktext](https://example.org).

- 2026: **Neue Stelle**, Universität
- 01/2021 - 03/2025: Zeiträume und Monate gehen auch
- since 04/2024: ebenso

[Lebenslauf als PDF](files/cv.pdf)
![Bildbeschreibung](images/bild.jpg)
```

Listenpunkte, die mit einem Jahr und Doppelpunkt beginnen, werden zu Zeilen mit dem Datum links.

**Neue Seite:** Datei `content/teaching.md` anlegen, mit diesem Kopf. Der Menüpunkt entsteht von selbst.

```markdown
---
title: Teaching
order: 7
---
```

Mit `draft: true` im Kopf bleibt eine Seite offline. Der Text ist im öffentlichen Repository trotzdem lesbar.

## Word-Cloud

Die Begriffe stehen in `settings.yaml` unter `themes`, pro Zeile einer:

```yaml
  - {word: trust, size: 3, search: [trust, reputation, cooperation]}
```

`size` geht von 1 (klein) bis 5 (groß). `search` legt fest, welche Artikel beim Klick erscheinen: alle, bei denen ein Wort im Titel oder im Feld `keywords` mit einem dieser Wortanfänge beginnt. Gehört ein Artikel zu einem Thema, wird aber nicht gefunden, ergänze in `publications.bib` ein passendes `keywords = {trust}`.

## Publikationen

Jeden Montag sucht die Website über deine ORCID nach neuen Artikeln und trägt sie oben in `publications.bib` ein. Bestehende Einträge bleiben unverändert. Sofort suchen: **Actions → Website → Run workflow**.

Von Hand geht es auch: BibTeX aus Zotero oder von der Verlagsseite in `publications.bib` einfügen.

Zusätzliche Felder in einem Eintrag:

```bibtex
	selected = {true},                    % erscheint auf der Startseite unter "Selected publications"
	pdf = {files/weiss_2026.pdf},
	preprint = {https://osf.io/...},
	osf = {https://osf.io/...},           % ebenso: data, code
```

Taucht ein Artikel auf, den du nicht willst: Eintrag löschen und die DOI in `settings.yaml` bei `ignore` eintragen.

## Wenn etwas schiefgeht

Bei einem Tippfehler bleibt die alte Version online und GitHub schickt dir eine E-Mail. Unter **Actions** steht beim roten Eintrag, welche Datei und welche Stelle es ist. Frühere Fassungen findest du bei jeder Datei unter **History**.

GitHub pausiert die wöchentliche Suche, wenn 60 Tage lang nichts am Repository geändert wurde. Unter **Actions → Website** schaltest du sie mit einem Klick wieder ein. Das Bearbeiten funktioniert davon unabhängig.

## Technik

Der Ordner `_system` enthält den Generator und das Design. Für Inhalte brauchst du ihn nicht. Vorschau auf dem eigenen Rechner: `pip install -r _system/requirements.txt`, dann `python _system/build.py` und `_site/index.html` öffnen.
