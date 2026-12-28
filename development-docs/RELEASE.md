# Release-Ablauf

Wie ein Release entsteht, von der Versionsnummer bis zur CTAN-Einreichung.
Hintergrund der Aufteilung und aller Namen: `CTAN-SPLIT.md`.

## Release-Einheiten

Es gibt zwölf Einheiten, die CTAN einzeln erhält:

- das **Bundle** `osglecture`: Klasse `osglecture`, Build-Manager `osgdocmk`
  und das Handbuch aus `manual-src` (eine Einreichung);
- elf **eigenständige Pakete**: `osgmodes`, `tagpax`, `tagdirtree`,
  `langselect`, `osgstyler`, `lttalk-themeengine`, `lttalk-theme-tuc-2019`,
  `ansiterm`, `osglistings`, `semcat`, `osgdoc`.

`texlua tools/make-ctan-metadata.lua --list` nennt sie; die Quelle ist das
Register `tools/packages.lua`.

## Versionen

| Was | Versionsschema | Wo gepflegt |
|---|---|---|
| eigenständiges Paket | `vX.Y.Z` | `\ProvidesExplPackage{…}{Datum}{vX.Y.Z}` in der `.dtx` |
| Klasse `osglecture` | `vX.Y.Z` | `osglecture/*.dtx` |
| `osgdocmk` | `vX.Y.Z` | `$VERSION` in `osgdocmk/scripts/lib/OLLM/Version.pm` |
| Bundle als Ganzes | Datum `YYYY-MM-DD` | HTML-Kommentar `BUNDLE RELEASE DATE` in `README.md` |

Für CTAN wird die Paketversion als `vX.Y.Z YYYY-MM-DD` aus den Quellen
übernommen. Beim Bundle steht nur das Release-Datum im Versionsfeld.
`make-ctan-metadata.lua --show <einheit>` zeigt das Ergebnis.

## Ablauf

1. **Änderungen fertigstellen und testen** (`l3build check` im Modul, bei
   Änderungen am Build-Manager `prove` in `osgdocmk/`).
2. **Version setzen**
   - Paket oder Modul: im Modulverzeichnis `l3build tag vX.Y.Z`. Das setzt
     Version und Datum in den Quellen und erneuert danach die
     Modultabelle in `README.md` und die Abhängigkeitsabschnitte der
     Paket-READMEs.
   - Bundle: im Wurzelverzeichnis `l3build tag` (Datum heute) oder
     `l3build tag --date=YYYY-MM-DD`. Das Bundle wird nur getaggt, wenn sich
     Klasse, `osgdocmk` oder Handbuch geändert haben.
3. **Committen.** Ein Commit darf mehrere Module weiterstufen.
4. **Git-Tags setzen:** im Wurzelverzeichnis `l3build gittag`
   (`--dry-run` zeigt nur, was fehlt), danach `git push --follow-tags`.
   Tags entstehen aus den Quellen (`<modul>/vX.Y.Z`, Bundle: `YYYY-MM-DD`),
   nie umgekehrt. Der Hook `.githooks/pre-push` warnt, wenn Tags fehlen.
5. **CTAN-Daten prüfen:** `texlua tools/make-ctan-metadata.lua --check`
   (alle Einheiten) meldet fehlende Texte in `ctan/<paket>/`, überschrittene
   Feldlängen, Abweichungen zwischen Register und `build.lua` und
   Unstimmigkeiten der Abhängigkeitsmatrix. `--show <einheit>` zeigt die
   Felder, wie sie hochgeladen werden.
6. **ZIP bauen**
   - eine Einheit: im Modulverzeichnis `l3build ctan`; für das Bundle im
     Wurzelverzeichnis `l3build ctan`;
   - alle: im Wurzelverzeichnis `l3build ctanall`.
   Jeder Lauf führt zuerst die Tests aus und bricht ab, wenn sie scheitern
   oder ein generierter Abhängigkeitsabschnitt einer Paket-README
   nicht zum Stand passt.
   `python3 tools/check-ctan-archive.py <archiv>...` prüft die Paketstruktur;
   `--check` und `--doc` prüfen zusätzlich das entpackte Paket in einem
   temporären Verzeichnis. Die jeweils benötigten Pakete müssen installiert sein.
   Für eine manuelle Installation der gesamten Sammlung erzeugt
   `l3build tdscollection` im Wurzelverzeichnis zusätzlich
   `ctan/osglecture-collection.tds.zip`. Das Ziel baut die Dokumentation und
   enthält Laufzeitdateien, Quellen und Dokumentation im TDS-Baum.
7. **Hochladen:** `l3build upload --email=<adresse> --dry-run` lässt CTAN nur
   validieren, ohne `--dry-run` wird eingereicht (im Modulverzeichnis für ein
   Paket, im Wurzelverzeichnis für das Bundle). Ein Versionsargument
   ersetzt das gesamte Feld, etwa mit `l3build upload "v0.6.1 2026-12-28"`.
   Die GitHub-Adresse steht im Feld `Repository`. Das Feld `Home` bleibt leer.
8. **Nach der Annahme** den Eintrag in `ctan/released.lua` ergänzen. Danach ist
   die Einheit ein Update (`update = true`).

## Wo was steht

| Datei | Inhalt |
|---|---|
| `tools/packages.lua` | Register: Module, Versionsquellen, Abhängigkeitsmatrix, Lizenz, Themen, Beispiele |
| `ctan/<paket>/` | handgeschriebene Texte: `summary.txt`, `description.html`, `announcement.txt`, `note.txt` |
| `ctan/fragments/` | ergänzende Hinweise für CTAN, etwa zu visuellen Tests |
| `ctan/released.lua` | bereits akzeptierte Pakete |
| `ctan/upload.lua` | setzt die `uploadconfig` einer Einheit aus Register und Texten zusammen |
| `<paket>/README.md` | Paket-README mit generiertem Abschnitt „Dependencies“ |

Generiert, nicht von Hand zu pflegen: Abhängigkeitsabsatz in der CTAN-Beschreibung,
Dokumentations-Absatz der Notiz, Abschnitt „Dependencies“ der
Paket-READMEs und Modultabelle in `README.md`.

## Neue Abhängigkeit oder neues Paket

- **Abhängigkeit:** eine Zeile in `dependencies` (Module dieses Repositories)
  oder `external_dependencies` (Fremdpakete) in `tools/packages.lua`; danach
  `texlua tools/make-package-readmes.lua` und `make-ctan-metadata.lua --check`.
  `texlua tools/make-ctan-metadata.lua --matrix` zeigt das Ergebnis.
- **Paket:** Eintrag im Register, `bundle = ""` und `tdsroot` in der
  `build.lua` des Moduls passend zum `lua`-Marker (wird geprüft), Texte in
  `ctan/<paket>/`.
