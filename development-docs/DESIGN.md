# osgdocmk – Design

**Status:** Entwurf  
**Gegenstand:** Neuentwurf des OSG Lecture Document Maker  
**Ausgangsbasis:** osgdocmk 0.11.1 und `osglecture` 0.6.0

Dieses Dokument beschreibt das Zieldesign. Wo die heutige Implementierung
davon abweicht, steht das gesammelt in [`HISTORY.md`](./HISTORY.md); dieses
Dokument wiederholt das nicht an jeder betroffenen Stelle.

## 1. Zweck dieses Dokuments

Dieses Dokument spezifiziert die geplante Verantwortung, die öffentliche
Schnittstelle und die Dateiverträge von osgdocmk. Es konsolidiert die bisher
getroffenen Designentscheidungen und hält verbleibende Detailfragen sichtbar.

Die bundleweit verbindlichen Kurzdefinitionen stehen im
[`GLOSSARY.md`](./GLOSSARY.md). Dieses Dokument verwendet die dort
festgelegten Begriffe und ergänzt ihre Rationales.

osgdocmk ist Teil des `osglecture`-Bundles, aber nicht dessen Dokumentklasse. Die
Grenze ist bewusst:

- `osglecture` bestimmt Dokumentsemantik, Serienstruktur, Nummerierung,
  Darstellung und Referenzverhalten.
- osgdocmk wählt und orchestriert konkrete Builds.
- `latexmk` führt jeden einzelnen LaTeX-Build bis zum stabilen Ergebnis aus.
- osgdocmk's getrennte Deploymentphase kopiert geprüfte Artefakte an Projektziele.

Dieses Dokument beschreibt die Schnittstellen zu diesen Komponenten, nicht
deren vollständige interne Implementierung.

## 2. Ziele

osgdocmk soll:

1. die gewohnte kurze Bedienung der bisherigen Version bewahren;
2. LuaLaTeX-Builds zuverlässig über `latexmk` ausführen;
3. mehrere Dokumenttypen und Sprachvarianten eines Kapitels verwalten;
4. parallele Builds durch eindeutige Identitäten und getrennte
   Buildverzeichnisse ermöglichen;
5. einen minimalen, normalisierten Buildauftrag für `osglecture` erzeugen --
   nur den für die Auftragsentscheidung nötigen Ausschnitt, nicht den
   vollständigen Projektinhalt (siehe Abschnitt 4.2);
6. Ergebnisse und dokumentübergreifende Inkonsistenzen auswerten;
7. Diagnose, Checks, Clean und Prune anbieten;
8. unter Unix, macOS und Windows installierbar sein;
9. mit `l3build` getestet und CTAN-/TeX-Live-tauglich paketiert werden können.

### 2.1 Implementierungsstatus und TODO

Der neue Executor implementiert derzeit normale und kontinuierliche Builds,
`build --all`, `build --resolve`, `build --dry-run`, Standalone-Builds sowie
die grundlegende Werkzeugprüfung durch `doctor`. Native Clean- und
Informationsaktionen von `latexmk` können für einen aufgelösten Build
durchgereicht werden.

Implementiert sind inzwischen der LaTeX-nahe Ergebnisrückkanal, atomare
Resultat-/Referenzpromotion und der jobgebundene Snapshot der zuletzt
promotierten Referenzexports sowie deren Auswertung durch `check`, `report`
und Fixpunktrunden. TODO bleiben die vollständigen projekt- und
backendabhängigen `doctor`-Prüfungen.

Abschnitt 25 legt die Verlagerung der Dokumentprofilwahl ins Manifest,
doctype-adressierte Klassenoptionen und die Schema-2-Restrukturierung von
`osgdocmkconfig.toml` fest; umgesetzt ist davon noch nichts.

## 3. Nichtziele

osgdocmk soll nicht:

- die Wiederholungsläufe von LaTeX selbst steuern;
- Biber, Indexer oder ähnliche Werkzeuge an `latexmk` vorbei orchestrieren;
- eine eigene, von `osglecture` unabhängige Implementierung der
  Verzeichnisgrammatik oder der Serientopologie führen; beide werden von dem
  in Abschnitt 4.2 beschriebenen gemeinsamen Modul gelesen;
- TeX-Quellen nach Referenzen durchsuchen;
- Themes, Backends oder Nummerierung selbst interpretieren;
- die interne Datenbank `.fdb_latexmk` lesen oder erweitern;
- Deployment und Build dauerhaft in einer monolithischen Implementierung
  vermischen.

## 4. Systemgrenzen

```text
osgdocmkconfig.toml
      |
      | Auftragsentscheidung: Targets, Profile, Buildmatrix
      v
     osgdocmk
      |
      | <jobname>.osgbuild.tex
      | jobname, Build- und Aux-Verzeichnis
      v
   latexmk
      |
      | LuaLaTeX, Biber, Indexer, Wiederholungsläufe
      v
  osglecture
      |
      | Dokumentsemantik, Referenzen
      | <jobname>.osgresult.aux
      | Referenzexporte
      v
     osgdocmk
      |
      | Check, Report, Status
      v
osgdocmk-Deploymentphase
```

Serientopologie, verfügbare Sprachen und Bundle-Preset-Inhalt fließen nicht
über die Auftragsdatei, sondern über ein gemeinsames Lua-Modul, das
`osgdocmkconfig.toml` direkt liest:

```text
osgdocmkconfig.toml
      |
      | Projektinhalt: Serie, Sprachen, Preset, Verzeichnisgrammatik
      v
gemeinsames Lua-Modul
      ^                                    ^
      | \directlua (Kompilierlauf)         | texlua (eigenständig)
      |                                    |
  osglecture                     osgdocmk (Discovery, check, doctor)
```

### 4.1 osgdocmk und latexmk

`latexmk` bleibt die Buildengine. Es besitzt insbesondere:

- die Analyse von `.log`, `.aux` und `.fls`;
- die interne Zustandsdatei `.fdb_latexmk`;
- die Entscheidung über weitere LaTeX-Läufe;
- Regeln für Biber, BibTeX, MakeIndex, Xindy oder spätere Lua-basierte
  Indexlösungen;
- Custom Dependencies;
- den kontinuierlichen Vorschaumodus;
- die gewöhnliche Bereinigung von Hilfsdateien.

**Rationale:** Die alte osgdocmk-Version wurde gerade deshalb als `latexmk`-RC-Datei
implementiert. Eine eigene Buildengine würde ausgereifte Funktionalität
duplizieren und wäre schlechter wartbar.

### 4.2 osgdocmk und osglecture

osgdocmk wählt einen Build aus; `osglecture` interpretiert ihn. osgdocmk übergibt
target, doctype und Sprache als Teil der Auftragsentscheidung; die Bedeutung
konkreter Themes, Referenzbefehle oder Kapitelzähler kennt es nicht.

Projektinhalt, der nicht selbst Teil der Auftragsentscheidung ist --
Serienstruktur, verfügbare Sprachen, Bundle-Preset-Inhalt, Verzeichnisgrammatik
-- liest die Klasse selbst, über ein gemeinsames Lua-Modul, das sowohl aus
einem echten Kompilierlauf per `\directlua` als auch eigenständig über
`texlua` aufrufbar ist. osgdocmk nutzt für eigene Zwecke -- Serien-Discovery für
`build --all`, `osgdocmk check`/`osgdocmk doctor` ohne vollständigen Kompilierlauf --
denselben `texlua`-Zugriff auf dieselbe Implementierung, statt eine zweite,
unabhängige Interpretation in Perl zu pflegen.

Für den schmalen, tatsächlich zur Auftragsentscheidung gehörenden
Manifestausschnitt bleibt der in osgdocmk vendorierte `TOML::Tiny`-Parser
maßgeblich; Abschnitt 7.7 beschreibt beide Parser.

**Rationale:** Es gibt weiterhin genau eine Implementierung pro
Manifestausschnitt, nicht unterschiedliche Merge-, Validierungs- und
Prioritätsregeln in Perl und Lua. Für Projektinhalt liegt diese eine
Implementierung im gemeinsamen Lua-Modul: Die Klasse ist dessen primärer und
häufigster Verbraucher, und osgdocmk erreicht dieselbe Logik über `texlua`, ohne
sie zu duplizieren.

### 4.3 osgdocmk und Nachbarpakete

- [`osgmodes`](../osgmodes/osgmodes.dtx) stellt
  portable hierarchische
  Dokumentmodi bereit. Der kanonische Dokumenttyp ist zugleich der aktive
  Blattmodus. osgdocmk transportiert diesen Blattmodus, aber keine Modusmatrix.
  Dokumentprofile registrieren den Graphen auf der TeX-Seite; seine
  Validierung, transitive Auswertung und die bedingte Verarbeitung bleiben
  Aufgabe von `osglecture` und `osgmodes`.
- [`lttalk-themeengine`](../lttalk-themeengine/README.md) entwickelt Themes für `ltx-talk`.
  osgdocmk behandelt Beamer und `ltx-talk` normalerweise gleich, solange beide mit
  demselben LuaLaTeX-/latexmk-Verfahren gebaut werden.
- [`tagpax`](../tagpax/doc/ARCHITECTURE.md) ermöglicht die semantische
  Integration bereits erzeugter, getaggter PDFs. Ein Integrationsdokument
  kombiniert ausschließlich solche fertigen Kapitelartefakte; osgdocmk verfolgt
  nur deren gemeldete Buildabhängigkeiten.
- [`langselect`](../langselect/README.md) implementiert sprachabhängigen Inhalt.
  osgdocmk wählt die konkrete Sprachvariante, während `langselect` und
  `osglecture` den Inhalt umsetzen.

## 5. Kontexte und Begriffe

### 5.1 Kontext

Der Kontext ist unabhängig vom Dokumenttyp:

```text
series
standalone
```

Im Serienkontext ist Verzeichnis-Discovery aktiviert. Im Standalone-Kontext
werden keine Annahmen über Eltern- oder Nachbarverzeichnisse getroffen. Der
neue Executor baut dort standardmäßig `main.tex` im Quellverzeichnis, erzeugt
keine Auftragsdatei und erzwingt weder Serienjobnamen noch osgdocmk-Ausgabepfade.
Normale latexmk-Optionen für `outdir`, `auxdir` und `out2dir` bleiben zulässig;
Dokumenttyp, Sprache und Dokumentprofil werden ausschließlich als
Klassenoptionen angegeben.

### 5.2 Dokumenttyp

Dokumenttypen sind offen und registrierbar. Beispiele:

```text
slides
handout
script
book
web
```

Stabil ist der Registrierungs- und Adaptervertrag, nicht eine geschlossene
Liste von Typen.

### 5.3 Target, Dokumenttyp, Modus und Backend

Target und Dokumenttyp beschreiben dieselbe fachliche Auswahl an zwei
Systemgrenzen:

- `target` ist die Buildperspektive und wird von CLI, Manifest und osgdocmk
  verwendet;
- `doctype` ist die Dokumentperspektive und wird von `osglecture` verwendet.

Für einen normalisierten konkreten Build gilt:

```text
target = doctype = aktiver Blattmodus
```

CLI-Aliase wie `presentation`, `beamer` oder `article` werden vor der
BuildSpec-Erzeugung auf den kanonischen Targetnamen normalisiert und erscheinen
nicht als abweichende Dokumenttypen im Auftrag. Targetdefinitionen führen
`name` und `doctype` weiterhin explizit, damit beide Schnittstellen prüfbar
bleiben; eine Abweichung benötigt einen ausdrücklich versionierten
Adaptervertrag und ist kein gewöhnlicher Alias.

Der Modus ist keine weitere unabhängige Builddimension. Er ergänzt den aktiven
Dokumenttyp um dessen transitive Zugehörigkeit zu allgemeineren Modi. Die
Modusmatrix ist ein gerichteter azyklischer Graph und darf mehrere Eltern
enthalten:

```text
slides  -> presentation
handout -> presentation, print
script  -> longform, print
article -> longform, print
```

Damit ist bei `doctype = handout` sowohl `handout` als auch `presentation` und
`print` aktiv. Die Matrix darf abstrakte Modi enthalten, die selbst kein
baubares Target sind. Namen, Elternbeziehungen und Aliase werden strukturell
validiert; unbekannte Knoten, unbekannte Eltern, Aliaszyklen und
Hierarchiezyklen sind Fehler.

Das Backend ist die technische Realisierung eines Dokumenttyps und wird aus
dem Dokumenttyp sowie der effektiven Dokumentprofil-/Projektpolicy gewählt:

```text
backend = adapter(doctype, document-profile, project-policy)
```

So darf beispielsweise `slides` durch `beamer` oder `ltx-talk` realisiert
werden, ohne Target, Dokumenttyp oder Autorenmodus zu ändern. osgdocmk übergibt
Dokumenttyp und effektives Dokumentprofil. Dessen Deskriptor registriert vor
der Aktivierung des Blattmodus die benötigte Modusmatrix und deklariert den
Backendadapter. `osglecture` prüft, dass der gewählte Adapter den Dokumenttyp
unterstützt, und lädt ihn. Autorenquellen wählen Inhalte nach Dokumenttyp oder
Obermodus, nicht nach Backendnamen.

### 5.4 Buildidentität

Vor dem ersten erfolgreichen LaTeX-Lauf wird ein konkreter Buildauftrag durch
folgende bereits auflösbare Werte identifiziert:

```text
context
series-id, falls vorhanden
physische Einheitenkennung
doctype
language
```

Der veröffentlichte Dokument- und Referenzzustand verwendet dagegen die von
`\lecture` deklarierte logische `unit-id`:

```text
series-id
unit-id
doctype
language
```

Die physische Einheitenkennung bleibt Eigentümer von Buildverzeichnis und
Lock, ist aber kein Bestandteil einer externen Referenz. Die logische
Kapitelnummer gehört zu keiner der beiden stabilen Identitäten. Sie ist ein
Ergebnis der für den konkreten Dokumenttyp gefilterten Serienfolge.

**Rationale:** Dieselbe Einheit kann in den Folien Kapitel 3, im Skript aber
Kapitel 2 sein. Außerdem soll eine Änderung der Reihenfolge Referenzen nicht als
Umbenennung der fachlichen Einheit erscheinen lassen.

## 6. Verzeichnisgrammatik

Die folgende Grammatik ist ein bundleweiter Vertrag, kein internes
osgdocmk-Datenformat. Interpretiert wird sie an genau einer Stelle: dem in
Abschnitt 4.2 beschriebenen gemeinsamen Lua-Modul. `osglecture` nutzt es
kompilierzeitseitig, osgdocmk über `texlua` für Discovery und Diagnose.

### 6.1 Form

```text
<nummer><profil>-<slug>
<nummer><profil>-<rolle>-<slug>
```

Dabei gilt:

- `nummer`: genau drei Dezimalziffern;
- `profil`: optional, ein oder zwei registrierte Buchstaben;
- `rolle`: optional, genau ein reserviertes Rollenzeichen;
- `slug`: nichtleer; er darf aus mehreren durch Bindestriche getrennten
  Wörtern bestehen.

Beispiele:

```text
020-processes
020a-processes
020as-detailed-processes
090a-a-posix-reference
015as-e-process-exercises
000a-i-script
```

### 6.2 Nummer

Die dreistellige Nummer ist ein Sortierschlüssel, keine sichtbare
Kapitelnummer.

**Rationale:** Umbenennen von `020-processes` nach `040-processes` ändert die
Reihenfolge, ohne die fachliche Identität `processes` zu ändern. Nach Filterung
für einen Dokumenttyp wird die logische Nummer neu berechnet.

### 6.3 Unit-Scopes

Die bestehenden Scope-Codes bleiben kompatibel:

```text
leer   alle Dokumenttypen
a      Artikel-/Longform-Familie
b      Präsentationsfamilie
```

Ein zweites Zeichen darf einen engeren Subscope bilden, beispielsweise:

```text
a
|- as  Skript
`- ab  Buch

b
|- bs  Vortragsfolien
`- bh  Handout
```

Die konkreten zweiten Zeichen werden mit der Dokumenttypenregistry
festgelegt. Subscopes müssen eine Teilmenge ihres übergeordneten Scopes
auswählen.

### 6.4 Rollen

Standardrollen:

```text
keine   content
a       appendix
e       excursus
i       integration
```

`content` ist der interne Default und wird im Verzeichnisnamen nicht als `c`
geschrieben.

Ein `excursus` ist geordnetes ergänzendes Material, erzeugt aber keine neue
Kapitelnummer. Er wird nach Filterung standardmäßig der vorhergehenden
sichtbaren Content-Einheit zugeordnet. Ohne vorhergehende Content-Einheit ist
er ungültig. Seine logische Ordnungskennung hängt `e` und eine lokale
Exkursnummer an die reguläre Vorgängerkennung an, beispielsweise `3e1` und
`3e2`.

Ein `integration`-Verzeichnis baut ein Gesamtprodukt und ist selbst kein
nummeriertes Kapitel. Für osgdocmk ist es dennoch eine gewöhnlich aufgelöste und
durch `latexmk` übersetzte Unit mit Rolle `i` (`integration`): Target, Doctype,
Sprache, Buildverzeichnis, Buildauftrag und Artefakt folgen demselben Vertrag
wie bei anderen Units. osgdocmk interpretiert weder `\includeunit(s)` noch
komponiert es PDFs selbst. Die Rolle bewirkt lediglich die festgelegten
Abweichungen im Resultatvertrag, insbesondere keine obligatorische
`\lecture`-Deklaration und zunächst keinen Reexport von Unitreferenzen.

Ein `appendix` gehört in einen eigenen strukturellen Abschnitt und verwendet
die Appendix-Nummerierung des jeweiligen Backends. Für die logische
Ordnungskennung läuft der reguläre Zähler weiter; zusätzlich wird `ap` mit
einer lokalen Anhangsnummer angehängt, beispielsweise `4ap1` und `5ap2`.
Bei einer Auffüllung wie `{ordinal:02}` wird nur der reguläre numerische
Präfix aufgefüllt (`04ap1`).

Weitere Rollen benötigen eine Schemaänderung und eine Kollisionsprüfung, da ein
einbuchstabiges Segment nach dem ersten Bindestrich als Rolle interpretiert
wird.

### 6.5 Identität bei Umbenennung

Der Verzeichnisslug ist keine logische `unit-id`. Die kanonische ID wird
ausdrücklich durch die Lecture-/Kapitelstruktur in der Quelle deklariert. Eine
Umbenennung oder Umordnung des Verzeichnisses verändert daher die öffentliche
Dokument- und Referenzidentität nicht.

Der physische Buildzustand darf nach einer Verzeichnisumbenennung neu angelegt
werden; `prune` entfernt den verwaisten alten physischen Zustand. osgdocmk versucht
keine heuristische Zuordnung alter und neuer Verzeichnisse. Der letzte
promotete logische Referenzzustand bleibt davon getrennt und wird durch einen
erfolgreichen Build derselben logischen Unit-ID ersetzt.

Eine logische Unit-ID, für die noch kein erfolgreich promotierter Zustand
existiert, wird nicht ersatzweise aus Slug, physischer Nummer, Jobname oder
Verzeichnisnachbarschaft abgeleitet. osgdocmk durchsucht auch keine TeX-Quelle nach
`\lecture`. Die Zuordnung wird erst durch einen erfolgreichen LaTeX-Lauf der
betreffenden Unit bekannt.

osgdocmk darf komfortable, Cargo-artige Verwaltungsbefehle wie `init`,
`unit new`, `unit move` und `unit remove` später ergänzen. Sie können Gerüste
erzeugen, Manifest- und Integrationsangaben konsistent ändern sowie gezielte
Neubauten oder Prune-Schritte anbieten. Diese Befehle sind reine
Komfortfunktionen: Umbenennen und Verschieben mit gewöhnlichen
Dateisystemwerkzeugen muss korrekt bleiben. Eine physische UUID-Markierung
kann später ergänzt werden, ist aber weder Bestandteil der logischen
Unit-ID noch Voraussetzung der ersten Version.

## 7. Projektmanifest

### 7.1 Name und Ort

Das Projektmanifest heißt:

```text
osgdocmkconfig.toml
```

und liegt in der Serienwurzel. Es ist zugleich deren expliziter Marker.

Ohne explizite Auswahl sucht osgdocmk vom Arbeitsverzeichnis aufwärts. `--config`
bezeichnet ausschließlich eine TOML-Datei; `--project-root` bezeichnet ein
Verzeichnis, das `osgdocmkconfig.toml` enthalten muss. Explizite Angaben werden
nicht durch eine weitere Suche ergänzt.

Während der Migration dürfen `osgdocmkconfig.toml` und `ollmconfig.pl` in derselben
Projektwurzel liegen. Im normalen Betrieb wird ausschließlich TOML gewählt.
Die Perl-Konfiguration wird nur mit `--legacy` wirksam; dann wählt auch
`--config` ausdrücklich eine `.pl`-Datei. Eine allein gefundene Perl-Datei
wird ohne `--legacy` niemals ausgeführt, sondern führt zu einer Diagnose mit
Hinweis auf `convertproject`.

### 7.2 Konfigurationsstufen

```text
eingebaute sichere Defaults und ausgewähltes Bundle-Preset
        <
Nutzerdefaults
        <
Projektmanifest
        <
konkrete CLI-Buildauswahl
```

Lokale Klassenoptionen werden erst in LaTeX verarbeitet. TeX-Policy wird in
`projectconfig.tex` mit `\LectureProjectSetup` festgelegt; ausgewählte Werte
können dort mit `\LectureProjectEnforce` erzwungen werden. Die Profilwahl
selbst gehört ins Manifest (siehe Abschnitt 25) und wird über die
Buildauftragsdatei durchgereicht; `\LectureProjectSetup{presentation-profile=…}`
gilt nur noch für Standalone. Für TeX-Konfiguration gilt:

```text
eingebauter Fallback (0)
        < Profil-Setup (10)
        < projectconfig.tex (20)
        < Unit-Quelle/Klassenoption (30)
        < erzwungene Projektkonfiguration (40)
```

Der BuildSpec transportiert `profile-class` und den aufgelösten `profile`. Eine
explizite Klassenoption `profile=…` wählt das Profil für ein Standalone-Dokument;
für einen osgdocmk-Build kommt es aus dem Manifest.

### 7.3 Bundle-Preset

Das Manifest kann ein wiederverwendbares, versioniertes Bundle-Preset wählen:

```toml
schema = 1
bundle_preset = "OSG lecture/1"
```

Presetnamen sind deskriptive, nicht auf kurze technische Bezeichner beschränkte
Zeichenketten. Leerzeichen, Bindestriche und Schrägstriche sind zulässig. Name
und Hauptversion bilden zusammen die registrierte Identität eines Presets; osgdocmk
behandelt die Angabe als opake Kennung und leitet keine Semantik aus ihrer
Schreibweise ab.

Bundle-Presets enthalten selten geänderte Defaults, etwa:

- Backendzuordnung;
- Corporate-Identity- und Themezuordnung;
- portable Projektpfade;
- Standardfeatures.

Bundle-Presets werden zunächst mit dem Bundle ausgeliefert. Zusätzliche Suchpfade
können in der lokalen Konfiguration angegeben werden. Dort eingetragene relative
Pfade werden relativ zur Projektwurzel aufgelöst; absolute Pfade bleiben
zulässig. Die aufgelöste Presetdefinition und ihre Version gehen in die
Konfigurationssignatur ein.

Das Projektmanifest enthält die tatsächlich projektspezifischen Angaben:

```toml
schema = 2
bundle_preset = "OSG lecture/1"

[project]
id = "bs"
tex_directory = "Include"
tex_config = "projectconfig.tex"

[targets.defaults]
languages = ["de", "en"]
default_language = "de"
presentation_profile = "ltx-talk"
longform_profile = "scrbook"

[targets.slides]
languages = ["de"]

[targets.handout]
languages = ["de"]
profile = "beamer"

[targets.script]
document_metadata = "enabled"

[security]
shell_escape = "restricted"
overwrite = "explicit"
```

`[targets.defaults]` sammelt, was jedes Target erbt: `languages` (feste
Reihenfolge, zugleich Prüfanker -- Target-`languages` müssen eine Teilmenge
sein), `default_language`, die Profilwahl und `document_metadata`. Ein leeres
`[targets.<name>]` erbt alles; ein weggelassenes Target existiert nicht. Die
auswählbaren Sprachen verwenden die kurzen BCP-47-Kennungen, die auch
`langselect` verwendet, beispielsweise `de`, `en` oder `ru`. osgdocmk prüft deren
Konsistenz und Eindeutigkeit für die Buildmatrix. Die Abbildung auf
LaTeX-Sprachvarianten wie `ngerman` oder `british` gehört dagegen ausschließlich
in die TeX-Konfiguration, typischerweise als `map`-Option von `langselect` in
`projectconfig.tex`; die Sprachliste selbst wird dort nicht wiederholt, osgdocmk
reicht sie aus der Buildauftragsdatei an `langselect` weiter.

Das Dokumentprofil wird ebenfalls im Manifest gewählt: `[targets.<name>].profile`
für ein einzelnes Target, `presentation_profile`/`longform_profile` in
`[targets.defaults]` je nach Profilklasse, sonst die Defaults des
Bundle-Presets. Der `\DocumentMetadata`-Vertrag muss feststehen, bevor die
Klasse läuft, weshalb die Wahl nicht in `projectconfig.tex` gehören kann. osgdocmk
leitet die Metadatenpolicy aus der Profilfähigkeit (`required`/`supported`/
`forbidden`) plus dem optionalen `document_metadata`-Schlüssel
(`enabled`/`disabled`) ab; ein Widerspruch wird vor dem Build abgewiesen.

Auch der fachliche Projekttitel ist ausschließlich LaTeX-Metadatum und wird mit
`\title` in `projectconfig.tex` gesetzt. `[project]` enthält nur die technische
Serien-ID sowie optional `tex_directory` und `tex_config`. Auch überschreibbare
und verbindliche TeX-Policy liegt in `projectconfig.tex`; das Manifest bleibt
auf den Buildvertrag beschränkt.

Projektweit gemeinsam genutztes TeX-Material liegt nicht lose im
Projektroot, sondern standardmäßig in `Include`. `[project].tex_directory` und
`[project].tex_config` ändern dieses projekt-root-relative Verzeichnis bzw. den
darin liegenden Namen der Projektkonfiguration. Der Verzeichnisname muss ein
einfacher relativer Pfad ohne Leerzeichen, Anführungszeichen, Backslash oder
relativer Pfad ohne Leerzeichen, Anführungszeichen, Backslash oder
Windows-Sonderzeichen sein; solche Namen überstehen die TeX-Dateisuche und
Windows-Pfadkomponenten nicht zuverlässig. `convertproject` verwirft einen
nicht portablen `shared_source_dir` zugunsten von `Include` (mit Warnung). osgdocmk setzt das aufgelöste Verzeichnis hinter
dem isolierten Buildverzeichnis an den Anfang von `TEXINPUTS`; damit gilt es
für `projectconfig.tex` ebenso wie für projektlokale Pakete. Eine vorhandene
Projektkonfiguration wird in die Konfigurationssignatur einbezogen.

Die jobgebundene Builddatei transportiert den absoluten Verzeichnispfad und
den Dateinamen getrennt. `osglecture` liest `projectconfig.tex` vor
`\LoadClass` mit der basisklassenunabhängigen Schicht `osglecture-project`.
Die Datei wird nur einmal eingelesen: frühe Angaben wie `class-options` werden
vor dem Laden der Basisklasse zusammengeführt; Metadatenaufrufe werden als
Feld, Modusselektor, Kurz- und Langwert sowie Herkunftspriorität gespeichert.
`osglecture-metadata` wertet sie nach Finalisierung des Modusgraphen aus und
bindet sie an den Backendadapter. Dadurch sind beispielsweise
`\author<presentation>[M.~M.]{Max Mustermann}` und entsprechende Langformwerte
zulässig, ohne eine noch unbekannte Basisklasse aufzurufen.

Mit `\DeclareOsgLectureMetadataField{<name>}` können Projektcode und spätere
Pakete weitere Befehle derselben Form registrieren. Werte sind generisch über
`\OsgLectureMetadataValue{<name>}` und
`\OsgLectureMetadataShortValue{<name>}` zugänglich. Die implementierte
Priorität lautet `Profil < projectconfig.tex < Unit`; ein später gelesener
Profilwert kann daher keinen bereits gespeicherten Projektwert verdrängen.

Targetnamen sind ebenfalls registrierte, erweiterbare Kennungen. osgdocmk besitzt
keine abgeschlossene Liste von Dokumenttypen. Ein Target wird durch das
gewählte Bundle-Preset oder durch eine gefundene Targetdefinition registriert.
Zusätzliche Targetdefinitionen verwenden denselben Suchraum wie Bundle-Presets.
Unbekannte Targetnamen sind ein Konfigurationsfehler.

Alle Targets einer Einheit verwenden dieselbe Quelldatei. Inhaltlich
auseinanderlaufende Fassungen werden durch getrennte Verzeichnisse und deren
Scope-/Rollenfilter modelliert, nicht durch unterschiedliche `source`-Angaben
im Projektmanifest.

Bundle-Preset- und Targetdefinitionen besitzen zunächst nur eine kleine gemeinsame
Hülle:

```toml
schema = 1
kind = "bundle-preset"
name = "OSG lecture"
version = "1"
presentation_profile = "beamer"
longform_profile = "scrbook"
```

beziehungsweise:

```toml
schema = 1
kind = "target"
name = "slides"
version = "1.0"
doctype = "slides"
profile_class = "presentation"
unit_scopes = ["b", "bs"]
```

Ein drittes `kind` ist `profile`: die von osgdocmk vor dem Lauf benötigte
Projektion von `\DeclareOsgLectureProfile` (`document_metadata`,
`doctypes`, `profile_class`). Sie liegt neben der `.def` bzw. unter
`definitions/profiles/`; ein Test bewacht, dass beide nicht auseinanderlaufen.

Weitere fachliche Tabellen werden bei Bedarf ergänzt. Stabil sind zunächst
Schema, Art, registrierter Name, Version und die eindeutige Auflösung.
Definitionen gleichen Namens an mehreren Suchorten sind ein Fehler und werden
nicht stillschweigend überschrieben.

Targetdefinitionen nennen mit `unit_scopes` die ein- oder zweibuchstabigen
Unit-Scopes, auf die das Target eingeschränkt ist. Einheiten ohne Scope-Code
bleiben für alle konfigurierten Targets gültig. Damit bleibt die Filterung von
`--all` erweiterbar und wird nicht aus Targetnamen abgeleitet.

`profile_class` (`presentation` oder `longform`) bestimmt, welcher
Profilschlüssel des Manifests greift: `presentation_profile` bzw.
`longform_profile` in `[targets.defaults]`, oder ein `profile` direkt am
Target. Der Wert ist keine Moduskante und aktiviert keinen Autorenmodus.
osgdocmk prüft, dass das aufgelöste Profil dieselbe Profilklasse hat und den
Doctype des Targets unterstützt.

Die Modusmatrix ist kein Bestandteil einer Targetdefinition oder des
BuildSpec. Sie gehört zum TeX-Integrationsvertrag des ausgewählten
Dokumentprofils. Dessen `mode-setup-file` deklariert Blattmodus, Elternkanten
und abstrakte Modi, bevor `osglecture` den kanonischen Dokumenttyp aktiviert
und den Graphen finalisiert -- und zwar vor `\LoadClass`, damit
modus-adressierte Klassenoptionen (`class/<mode>` in `\OsgLectureSetup`) gegen
den fertigen Graphen aufgelöst werden können. Damit existiert für die
Modussemantik nur eine Quelle und osgdocmk muss weder Graphen zusammenführen noch
interpretieren.

### 7.4 Lokale Konfiguration

Maschinenabhängige Angaben gehören nicht in das versionierte Projektmanifest.
Eine optionale lokale Konfiguration darf insbesondere enthalten:

- Vieweradapter;
- lokale Such- und Installationspfade;
- UI-Defaults;
- private Deploymentziele oder Zugangsdaten.

Sie darf Projektsemantik wie Sprache, Dokumenttyp oder Nummerierung nicht
unbemerkt verändern.

Die projektlokale Datei heißt:

```text
.osgdocmkconfig.local.toml
```

Der versteckte, eindeutige Name vermeidet zusätzliches Rauschen und
unterschiedliche Aliasnamen für dieselbe Konfigurationsstufe. Eine spätere
benutzerspezifische Konfiguration verwendet dasselbe Format an einem
plattformüblichen Konfigurationsort. Falls beide Ebenen vorhanden sind, wird
zuerst die benutzerspezifische und danach die projektspezifische lokale
Konfiguration angewandt.

Suchpfade für Bundle-Presets und Targetdefinitionen dürfen relativ oder absolut sein.
Relative Pfade beziehen sich unabhängig vom Fundort der lokalen
Konfigurationsdatei immer auf die Projektwurzel. Damit bleibt eine lokale
Konfiguration zwischen Arbeitsrechnern verständlich und ein Projekt kann
portable, aber bewusst nicht global installierte Erweiterungen verwenden.

Der erste unterstützte Ausschnitt lautet:

```toml
schema = 1

[definitions]
paths = ["configuration", "/opt/osglecture/definitions"]
```

Lokale Suchpfade dürfen die Bedeutung eines Builds nicht unsichtbar machen:
Identität, Version und Inhalt der tatsächlich aufgelösten Bundle-Preset- und
Targetdefinitionen gehen in Bericht und Konfigurationssignatur ein.

### 7.5 Strikte Schlüssel und Erweiterungen

Unbekannte Standardschlüssel, nicht auflösbare Bundle-Presets oder Targets sowie
unbekannte Erweiterungsnamensräume sind Fehler. Diagnosen nennen mindestens
Datei, Quellzeile, betroffenen Schlüssel, tatsächliche Anforderung und die von
der installierten Fassung unterstützte Erwartung. Dazu führt der osgdocmk-Parser-
Wrapper zusätzlich zum TOML-Wertebaum einen Quellindex von Tabellenpfaden und
Schlüsseln.

Technische `schema`-Werte versionieren ausschließlich das jeweilige
Dateiformat. Sie sind nicht an die Bundle- oder osgdocmk-Version gekoppelt und
werden in normalen Ausgaben nicht hervorgehoben. Bei einem Konflikt nennt die
Fehlermeldung sowohl das gefundene als auch das unterstützte Schema. Profil-
und Targetversionen versionieren dagegen den fachlichen Inhalt der jeweiligen
Definition.

### 7.6 TeX-Projektpolicy und Enforcement

```tex
\LectureProjectSetup{
  numbering = chapter,
  references = external-on-demand
}
\LectureProjectEnforce{theme=osg-accessible}
```

Die Schnittstelle liegt in `projectconfig.tex`. Die Profilwahl gehört dagegen
ins Manifest (`[targets.<name>].profile` bzw.
`presentation_profile`/`longform_profile` in `[targets.defaults]`);
`presentation-profile`/`longform-profile` in `\LectureProjectSetup` gelten nur
noch für Standalone. Registriert sind außerdem `identity-profile`, `theme`,
`numbering` und `references`; ihre Anbindung an die jeweiligen Subsysteme ist
noch TODO.

Metadatenbefehle lassen sich generisch erzwingen:

```tex
\EnforceLectureProjectConfiguration{
  \author<longform>[M. Mustermann]{Max Mustermann}
}
```

Ein späterer Wert geringerer Priorität darf einen erzwungenen Wert nicht
verändern; ein solcher Versuch ist ein Fehler. Eine Darstellung aktiver
Enforcement-Werte in Log und Report ist noch TODO.

Eine Ausnahme ist die zeitlich vor `\documentclass` benötigte
LaTeX-Kernel-Metadateninitialisierung. Ihre Policy leitet osgdocmk aus der
Fähigkeit des aufgelösten Profils ab (`required` → `enabled`, `forbidden` →
`disabled`, `supported` → der optionale Schlüssel `document_metadata` am Target
oder in `[targets.defaults]`, Werte `enabled`/`disabled`, Default `disabled`).
Ein Widerspruch (`enabled` gegen ein `forbidden`-Profil, `disabled` gegen ein
`required`-Profil) wird vor dem Build abgewiesen. Bei `enabled` verlangt und
liest osgdocmk die feste, nutzereditierbare Datei `documentmetadata.tex` über
latexmks kontrollierten PreTeX-Mechanismus. Die Datei enthält selbst den
sichtbaren `\DocumentMetadata{...}`-Aufruf.
osgdocmk nimmt ihren Inhalt in die Konfigurationssignatur auf und definiert zuvor
Symbole für Target, Doctype, Profilklasse, Policy und Sprache. Dadurch
kann `langselect` die erst für den konkreten Auftrag bekannte Zielsprache
einsetzen und Konflikte diagnostizieren. osgdocmk untersucht `main.tex` nicht; ein
zweiter `\DocumentMetadata`-Aufruf ist bewusst ein vom Nutzer aufzulösender
LaTeX-Fehler. Benutzerseitige `-pretex`- und `-usepretex`-Optionen bleiben
reserviert.

### 7.7 TOML-Parser

Es gibt zwei TOML-Leser, für zwei unterschiedliche Ausschnitte desselben
Manifests, nicht zwei konkurrierende Implementierungen desselben Inhalts:

- osgdocmk liest den schmalen, zur Auftragsentscheidung gehörenden Ausschnitt
  (siehe Abschnitt 4.2) mit dem vendorierten Parserteil von `TOML::Tiny` 0.22
  (`Parser`, `Tokenizer`, `Grammar`) in unveränderter Form samt
  Upstream-Lizenz. osgdocmk verwendet den strikten Lesemodus und benötigt weder
  den TOML-Writer noch dessen zusätzliche Formatierungsabhängigkeiten.
- Das gemeinsame Lua-Modul (Abschnitt 4.2) liest den übrigen Projektinhalt mit
  einem ebenso vendorierten, reinen Lua-TOML-Leser -- aus einem echten
  Kompilierlauf über `\directlua`, eigenständig über `texlua`.

Beide Parser unterstützen TOML 1.0. Name, Version und Herkunft beider
Implementierungen erscheinen in `osgdocmk doctor`.

**Rationale:** TeX Live empfiehlt, Abhängigkeiten von Sprachmodulen für
ausgelieferte Skripte möglichst zu vermeiden, und garantiert insbesondere im
minimalen Windows-Perl keine CPAN-Drittmodule und in LuaLaTeX keine
zusätzlich installierten Lua-Bibliotheken. Eine zwingende Abhängigkeit von
einer lokal installierten Bibliothek würde daher in beiden Fällen das
Portabilitätsziel verletzen. Ein eigener Teilparser wäre dagegen semantisch
gefährlich. Die gebündelten, versionierten Upstream-Implementierungen
vermeiden beide Probleme -- auf der Perl- wie auf der Lua-Seite.

Separat per CPAN oder LuaRocks installierte Fassungen sind nur für
Entwicklung und Vergleich vorgesehen; im Betrieb werden ausschließlich die
mitgelieferten, getesteten Versionen verwendet.

## 8. BuildRequest und BuildSpec

### 8.1 BuildRequest

Der CLI-Parser normalisiert alte und neue Aufrufsyntax zunächst in einen
`BuildRequest`, beispielsweise:

```text
action      = build
context     = series
target      = script
language    = en
source      = main.tex
all         = false
resolve     = false
rebuild     = false
watch       = false
```

### 8.2 BuildSpec

Nach Manifest-, Bundle-Preset- und Pfadauflösung entsteht pro konkretem Ziel ein
`BuildSpec`:

```text
job-id
context
project-root
series-id
physical-unit
unit-scope
unit-id, sobald vorab aus einem validierten Zustand bekannt
target
doctype
profile class
bundle preset
document profile
language
source
build-directory
aux-directory
artifact
effective LaTeX configuration
enforced LaTeX configuration
shell-escape policy
config-signature
```

Der BuildSpec ist osgdocmk's interne Repräsentation und umfasst mehr als die in
Abschnitt 10 beschriebene Auftragsdatei: Für `--all` und die eigene
Zustandsführung braucht osgdocmk `physical-unit` und `unit-scope` auch dann, wenn
die Klasse sie nicht mehr über die Auftragsdatei erhält. osgdocmk bezieht diese
Werte über `texlua` aus demselben gemeinsamen Modul, das auch die Klasse
nutzt (Abschnitt 4.2), statt sie unabhängig zu parsen.

`--all` erzeugt ausschließlich im Projektmanifest vorgesehene Builds innerhalb
des gewählten Build-Scopes, zusätzlich gefiltert durch Unit-Scopes und Rolle.

Der BuildSpec enthält Target, Dokumenttyp, Profilklasse und die effektive
DocumentMetadata-Policy, aber nicht das konkrete Dokumentprofil. Modusmatrix
und Backendadapter sind bewusst keine
osgdocmk-Builddimensionen: Beide werden durch den installierten
Profildeskriptor auf der TeX-Seite festgelegt und dort gegen den Dokumenttyp
validiert.

Der Schema-1-Auftrag enthält `unit-id` nur, wenn sie bereits aus einem
validierten, promotierten Zustand bekannt ist. Beim ersten Build wird sie nicht
aus dem Verzeichnisslug erfunden. Die Klasse meldet die durch `\lecture`
deklarierte ID im Ergebnis zurück; nachfolgende Builds erhalten den bekannten
Wert zur Konsistenzprüfung.

## 9. Jobname und Verzeichnisse

### 9.1 Grammatik

```text
<series>-<physical-number>-<doctype>-<language>-<slug>
```

Beispiele:

```text
bs-020-script-de-processes
bs-090-script-de-a-posix-reference
```

Die ersten vier mit `-` getrennten Felder werden von links gelesen. Der
gesamte verbleibende Rest ist der Slug; Bindestriche innerhalb des Slugs sind
daher eindeutig.

`physical-number` ist die dreistellige Ordnungsnummer des Verzeichnisses.
Profil und Rolle werden nicht nochmals im Jobnamen codiert. Sie stehen
zusammen mit dem vollständigen physischen Verzeichnisnamen im zugehörigen
Buildauftrag. Falls zwei ausgewählte Einheiten dadurch denselben Jobnamen
erhielten, ist das ein Konfigurationsfehler; osgdocmk muss die Kollision vor dem
Start von `latexmk` melden.

**Rationale:** Die Anordnung entspricht dem bisherigen osgdocmk-Modell mit dem
Thema am Ende. Sie erlaubt das Rücklesen von Dokumenttyp, Sprache und Slug von
links, ohne eine Suche von hinten oder Wissen über registrierte
Dokumenttypen zu verlangen. Die Zuordnung des Auftrags bleibt trotzdem durch
den Jobnamen abgesichert.

Serienkennung, Dokumenttyp und Sprache verwenden für den ersten Executor
ausschließlich ASCII-Buchstaben, Ziffern, Punkt und Unterstrich. Der Slug darf
zusätzlich einzelne Bindestriche als Segmenttrenner enthalten. Leere Segmente,
Pfadtrenner, Leerzeichen und sonstige Sonderzeichen sind unzulässig. Eine
spätere Erweiterung benötigt ein stabiles, reversibles Escapingverfahren.

Im Standalone-Kontext ist der Jobname opak. Dokumenttyp und Sprache werden dort
über Klassenoptionen beziehungsweise einen expliziten Buildauftrag bestimmt,
nicht aus dem Namen gelesen.

### 9.2 Buildname und Deploymentname

Der technische Buildname verwendet die vorab bekannte physische
Einheitenkennung:

```text
bs-020-script-de-processes.pdf
```

Ein späterer Deploymentname darf die erst von `osglecture` berechnete logische
Kapitelnummer enthalten:

```text
bs-02-script-de-processes.pdf
```

**Rationale:** osgdocmk soll die fachliche Kapitelnummer nicht vorab unabhängig von
der Klasse berechnen. Der Rückkanal vermeidet doppelte Discoverylogik.

### 9.3 Isolierte Builds

Jeder Build besitzt ein eigenes Build- beziehungsweise Aux-Verzeichnis. Der
erste Executor verwendet für Serienbuilds:

```text
<project-root>/.osglecture/build/
`- 020-processes/
   |- slides/de/
   |- handout/de/
   |- script/de/
   `- script/en/
```

Build- und Aux-Verzeichnis sind in dieser Stufe identisch; alle privaten
`latexmk`-, Recorder- und TeX-Ausgaben eines Builds bleiben dadurch gemeinsam
isoliert. `latexmk` wechselt mit `-cd` in das Quellverzeichnis, erhält aber
absolute Ausgabewege. Das Buildverzeichnis wird für den Prozess zusätzlich
über `TEXINPUTS` sichtbar gemacht. osgdocmk definiert vor der Hauptdatei die festen
Symbole `\OSGLectureProjectManifestFile` und `\OSGLectureJobFile` mit den
konkreten, normalisierten Pfaden. Die Klasse prüft die Existenz des Manifests
und lädt genau diesen Auftrag; eine Dateisuche nach Jobname oder Zeitstempel
findet nicht statt. Damit bleiben parallele Builds eindeutig. SyncTeX bleibt
aktiviert. Ein später getrenntes
Artefaktverzeichnis darf diesen Vertrag erweitern, ohne die Buildidentität zu
ändern.

## 10. Buildauftragsdatei

### 10.1 Format

Die Auftragsdatei ist TeX:

```text
<jobname>.osgbuild.tex
```

Sie enthält ausschließlich generierte Konfigurationsanweisungen, weder
`\documentclass` noch das Hauptdokument.

Der Pfadzeiger darf absolut oder relativ sein, sofern TeX ihn im gestarteten
Prozess eindeutig auflösen kann. osgdocmk verwendet absolute Pfade als robuste
Ausführungsdarstellung; sie sind kein Bestandteil der portablen
Projektkonfiguration oder der Konfigurationssignatur.

Beispiel:

```tex
\OsgLectureBuildSetup{
  schema                    = 1,
  job-id                    = {bs-020-slides-de-processes},
  context                   = series,
  series-id                 = {bs},
  target                    = slides,
  doctype                   = slides,
  profile-class             = presentation,
  document-metadata-policy  = disabled,
  applicable-unit-scopes    = {b,bs},
  language                  = de,
  shell-escape              = restricted,
  structure-signature       = {...},
  config-signature          = {...}
}
```

Serienstruktur, verfügbare Sprachen, Bundle-Preset-Inhalt und die
Verzeichnisgrammatik der aktuellen Einheit stehen nicht in dieser Datei; die
Klasse liest sie bei Bedarf selbst über das gemeinsame Lua-Modul aus
`osgdocmkconfig.toml` (Abschnitt 4.2).

Die Klasse lädt im Serienmodus die durch `\jobname` bestimmte Datei. Sie prüft,
dass deren `job-id` mit `\jobname` übereinstimmt.

**Rationale:** Die Namensbindung verhindert, dass bei einem manuellen Aufruf
versehentlich der Jobname eines Builds mit dem Auftrag eines anderen kombiniert
wird.

Der Vertrag umfasst genau die in `ARCHITECTURE.md` Abschnitt 12 als „osgdocmk"
klassifizierten Schlüssel: Schema- und Jobidentität, Target, Dokumenttyp und
Sprache als Kern der Auftragsentscheidung, die davon abhängenden
Grenzfall-Schlüssel (`profile-class`, `document-metadata-policy`,
`applicable-unit-scopes`) sowie Engine- und Zustandsführungswerte
(`shell-escape`, die Signaturen). `unit-id` und `generation-id` treten hinzu,
sobald sie aus einem validierten Zustand bekannt sind. Der LaTeX-Leser liegt
getrennt in `osglecture-config.sty`, damit der Vertrag ohne die
Hauptklasse getestet werden kann. `osglecture.cls` lädt diesen Baustein und
bevorzugt eine passende Auftragsdatei gegenüber der Ableitung von Dokumenttyp
und Sprache aus dem Jobnamen.

Die Konfigurationssignatur ist SHA-256 über das normalisierte Manifest, die
aufgelösten Bundle-Preset- und Targetdefinitionen sowie die für den konkreten Build
relevante Einheit, Sprache und das Target. Rein lokale UI- oder
Deploymentwerte gehen nicht ein.

### 10.2 Aktualisierung

osgdocmk ersetzt die Auftragsdatei nur, wenn sich ihr effektiver Inhalt geändert
hat. Andernfalls würde ein reiner Zeitstempelwechsel unnötige Neubauten
auslösen.

## 11. Dateiabhängigkeiten und latexmk

### 11.1 `.fls`

LuaLaTeX erzeugt im Recorder-Modus eine `.fls`-Datei mit physischen Eingaben und
Ausgaben:

```text
PWD ...
INPUT .../main.tex
INPUT .../<jobname>.osgbuild.tex
OUTPUT .../<jobname>.aux
OUTPUT .../<jobname>.pdf
```

`.fls` bleibt autoritativ für konkrete Dateiabhängigkeiten. osgdocmk dupliziert
diese Liste nicht in eigenen JSON-Dateien.

### 11.2 `.fdb_latexmk`

`.fdb_latexmk` ist privater Zustand von `latexmk` und wird von osgdocmk weder
interpretiert noch erweitert.

### 11.3 Lua-gelesene und strukturelle Eingaben

Direkt durch Lua gelesene Dateien und Verzeichnisänderungen erscheinen nicht
zwangsläufig als normale Recorder-Eingaben. osgdocmk berechnet deshalb bei jeder
Serienauflösung eine kanonische Struktursignatur. Ihre Eingabe ist die nach
physischem Unit-Namen sortierte Liste der unmittelbar unter der Serienwurzel
erkannten Units mit:

```text
physical-unit
physical-number
unit-scope
unit-role
slug
```

Absolute Projektpfade, Zeitstempel und Dateisystem-Reihenfolge gehen nicht in
die Signatur ein. Nicht als Unit benannte Nachbarverzeichnisse werden
ignoriert. Die Signatur steht als `structure-signature` in jedem
Serien-BuildSpec und geht zusätzlich in dessen `config-signature` ein. Dadurch
verändert eine Umbenennung oder Umordnung die TeX-lesbare Buildauftragsdatei
und wird für `latexmk` zu einer gewöhnlichen Dateiänderung.

Nach einer Strukturänderung führt osgdocmk die Discovery vollständig neu aus.
Eine unbekannte Zuordnung wird nicht heuristisch rekonstruiert; im Zweifel
werden alle davon abhängigen Serienbuilds bei ihrem nächsten Auftrag
invalidiert. Der separat promotierte logische Zustand bleibt bis zu einem
erfolgreichen Ersatzbuild verfügbar. Ein Umzug der gesamten Serienwurzel bei
identischer relativer Struktur ändert die Struktursignatur nicht. Die
Behandlung weiterer direkt durch Lua gelesener Dateien bleibt separat
festzulegen.

## 12. Ergebnis- und Referenzdateien

### 12.1 Ergebnis

Für jeden Buildversuch erzeugt osgdocmk eine `generation-id` und übergibt sie in
der Auftragsdatei. Nach einem erfolgreichen LaTeX-Lauf erzeugt die Klasse einen
strikten, LaTeX-nahen Ergebnisumschlag:

```text
<jobname>.osgresult.aux
```

Er enthält in Schema 1:

```text
schema
generation-id
job-id
series-id
unit-id
physical-unit
unit-role
doctype
language
```

Die LaTeX-Datei ist der normative Rückkanal. osgdocmk validiert sie zusammen mit
Artefakt und Referenzexport und erzeugt daraus intern ein abgeleitetes
`result.json`. Dieses JSON ist Zustand für Check, Report und Debugging, aber
kein LaTeX-Laufzeitvertrag und keine zweite fachliche Quelle.

Normale Units der Rollen Inhalt, Anhang und Exkurs müssen genau ein
`\lecture[short]{title}{unit-id}` deklarieren. Integrationsunits (`unit-role =
i`) sind davon ausgenommen und veröffentlichen zunächst keinen eigenen
Referenzzustand.

### 12.2 LaTeX-naher Referenzexport

Der primäre Referenzexport ist eine dedizierte Aux-Datei im isolierten
Buildverzeichnis:

```text
<jobname>.osgref.aux
```

Sie enthält die öffentliche Referenzoberfläche des Dokuments sowie die für den
aktuellen Mode konfigurierten abschließenden Zählerstände. Labels können durch
`xr`/`hyperref`, Zählerstände durch die L3-basierte Continuation-Schicht gelesen
werden.

Die normale Build-`.aux` wird nicht veröffentlicht, da sie backend- und
paketabhängiger privater Zustand ist.

Der Export trägt einen Umschlag mit Schema, Generation und vollständiger
Dokumentidentität. Bei der Promotion wird er unverändert als
`reference.osgref.aux` in die Generation kopiert.

### 12.3 Jobgebundener Referenzsnapshot

Vor jedem Build erzeugt osgdocmk `<jobname>.osgrefs.tex`. Diese nur gelesene
Registry bildet alle aktuell promotierten logischen Dokumentidentitäten auf
ihren Referenzexport und ihr PDF ab. Sie ist ein Snapshot, keine gemeinsam
veränderte globale Datenbank. Noch nie gebaute Ziele fehlen und bleiben beim
Import als gewöhnliche nicht auflösbare Referenzen sichtbar.

### 12.4 Semantische Abhängigkeiten

Tatsächliche externe Imports schreibt LaTeX kontrolliert nach
`<jobname>.osgref-used.aux`. osgdocmk validiert die Generationskennung und
übernimmt die Records in das abgeleitete `result.json`. Ein externer
Referenzrecord enthält Konsumenten- und Zielgeneration, Unit-ID, Doctype,
Sprache, Label und die verwendete Property (`ref`, `page`, `name` oder
`autoref`). Dadurch kann `check` fehlende Labels und gegenüber einer neuen
Zielgeneration veraltete Konsumenten unterscheiden.

Continuation nutzt dieselbe physisch-logische Zuordnung und denselben
jobgebundenen Referenzsnapshot, benötigt aber keine zusätzliche Auflösung in
osgdocmk: Der Lua-Serienindex liefert die vorherige normale physische Unit
(Integrationsunits werden übersprungen), LaTeX löst deren bekannte logische
Identität auf und übernimmt den Zählerstand nach `\lecture`. Fehlt die
promotierte Projektion, bleibt das Ergebnis mit einer Warnung lokal nummeriert.
Der Exportzeitpunkt nach dem letzten Shipout ist für `page` beabsichtigt: Der
Counter bezeichnet dort die letzte ausgelieferte Seite, daher exportiert die
Continuation als nächste Seitennummer ausdrücklich `page + 1`. Andere
konfigurierte LaTeX-Counter werden mit ihrem abschließenden Wert übernommen und
anschließend durch ihre normalen Befehle weitergezählt.
Beispiele:

```text
external-reference
continuation
artifact-name
logical-number
```

Eine Abhängigkeit nennt ausschließlich tatsächlich verwendete Eigenschaften.
So erzeugt eine durchlaufende Seitennummerierung eine Abhängigkeit von
`previous.last-page`, eine kapitelweise Nummerierung dagegen nicht.

### 12.5 Granularität

Die erste Version darf externe Referenzexports dokumentweise importieren. Dann
führt jede Änderung des tatsächlich importierten Exportdokuments zu einem
Neubau des Konsumenten. Später sind eigenschafts- oder
konsumentenspezifische Projektionen möglich.

**Rationale:** Dokumentgenaue Discovery verhindert bereits die meisten
Pseudoabhängigkeiten. Eine eigenschaftsgenaue Importdatei wäre präziser, würde
die erste Implementierung aber deutlich verkomplizieren.

## 13. Zustandslebenszyklus und Atomarität

### 13.1 Eigentum

Ein Build schreibt:

- ausschließlich in sein isoliertes Buildverzeichnis;
- bei erfolgreicher Promotion zusätzlich nur in State-Dateien seiner stabilen
  Dokumentidentität.

Eine gemeinsam von mehreren Builds veränderte globale JSON-Registry ist
ausgeschlossen.

### 13.2 Promotion

osgdocmk:

1. wartet auf erfolgreichen Abschluss von `latexmk`;
2. validiert Ergebnisumschlag, Referenzumschlag, Schema, Identitäten und
   Generationskennung;
3. prüft das erwartete PDF-Artefakt;
4. schreibt eine unveränderliche Generation;
5. ersetzt ausschließlich den kleinen Zeiger `current.tex` atomar.

Der Zustand ist für jedes Tupel `(series-id, unit-id, doctype, language)`
getrennt. Generation und Zeiger liegen auf demselben Dateisystem. Damit kann
ein beschädigter oder abgebrochener Versuch die letzte gültige Generation
nicht teilweise überschreiben.

### 13.3 Fehlgeschlagene Builds

Ein fehlgeschlagener Build darf einen vorherigen gültigen Export nicht
überschreiben. Report und Check müssen jedoch sichtbar machen, dass der letzte
Versuch fehlgeschlagen ist oder der bestehende Export nicht zur aktuellen
Konfiguration gehört.

### 13.4 Sichtbarkeit und Recovery

`.osglecture` ist osgdocmk-eigener, nicht von Autoren zu editierender Zustand, aber
bewusst kein opakes Binärformat. Zeiger sind kleine TeX-Dateien, abgeleitete
Records lesbares JSON und Referenzexports lesbare Aux-Dateien.

Der gesamte Zustand ist aus Quellen und direkten Builds rekonstruierbar. Wenn
kein osgdocmk-/latexmk-Prozess läuft, ist deshalb das Löschen von `.osglecture` eine
unterstützte radikale Recovery-Maßnahme. Dabei gehen Buildcaches und alle
promotierten Zuordnungen verloren; Ziel-Units müssen zuerst direkt neu gebaut
werden, und bis dahin erscheinen externe Referenzen als `??` mit Warnung.
Normale Nutzerwege bleiben `check`, `clean`, `prune` und später eine gezielte
`doctor`-Reparatur.

### 13.5 Prune

`prune` entfernt Zustände, deren Dokumentidentität in der aktuellen
Projektstruktur nicht mehr existiert. Es unterstützt `--dry-run`.

## 14. Dokumentübergreifende Referenzen (TODO)

Lokale Referenzen verwenden die normale LaTeX-/Hyperref-API. Externe
Referenzen erhalten eine eigene sichtbare API und adressieren:

```text
series-id
unit-id
doctype
language
label
```

Kapitelnummer, Jobname und physischer Aux-Pfad sind keine Bestandteile einer
externen Referenz.

`osglecture` registriert nur tatsächlich angeforderte externe Ziele. osgdocmk
interpretiert keine TeX-Befehle, sondern vergleicht gemeldete Abhängigkeiten
mit aktuellen Referenzexports.

Zyklen sind zulässig. `build --resolve` arbeitet deshalb gegebenenfalls in
Runden bis zu einem Fixpunkt oder einer konfigurierten Obergrenze.

### 14.1 Festgelegter Autorenvertrag

Der Referenzdienst liegt in `osglecture-references.sty`. Sein kurzer
Kernbefehl ist `\olref`. Ohne Dokumentadresse verhält er sich wie `\ref`;
mit einer optionalen Adresse referenziert er ein Label einer anderen Unit
derselben Serie:

```tex
\olref{sec:scheduling}
\olref[processes]{sec:scheduling}
\olref[processes,type=script,lang=en]{sec:scheduling}
```

In der optionalen kommagetrennten Liste gilt ein Eintrag ohne Schlüssel
unabhängig von seiner Position als `unit`. Die gleichwertige explizite Form
lautet `unit=processes`. `type` und `lang` überschreiben Dokumenttyp und
Sprache; ohne Angabe gelten die Werte des aktuellen Builds. Die Reihenfolge ist
beliebig, bei Wiederholung zählt der letzte Wert. Leerzeichen, Komma,
Gleichheitszeichen und die für Integrationsbereiche reservierte Folge `...`
sind in logischen Unit-IDs unzulässig.

Die Befehlsfamilie umfasst zunächst `\olref`, `\olpageref`, `\olnameref` und
`\olautoref`. Ihre Sternvarianten besitzen genau die Hyperref-Semantik: Sie
erzeugen denselben Referenztext, aber keinen Hyperlink.

Die rein LaTeX-seitige Paketkonfiguration kennt:

```tex
\OsgLectureReferencesSetup{
  legacy = true,
  replace = {ref,pageref}
}
```

`legacy` ist boolesch, ohne Wert wahr und standardmäßig falsch. Es stellt den
alten Autorenbefehlssatz einschließlich `\xref`, `\xrefchap`, `\xrefsmart`,
`\xrefdist`, `\xarticleref` und `\xpresentationref` über Adapter bereit, nicht
dessen alte zref-/Lua-Implementierung. `replace` akzeptiert die Symbolmenge
`ref`, `pageref`, `nameref`, `autoref`, `all` und `none`; ohne Wert bedeutet
es `all`, Default ist `none`. Sternvarianten werden nicht gesondert genannt.
Dieselben Schlüssel stehen als Paketoptionen und für gemeinsamen Projektcode
zur Verfügung; osgdocmk und TOML interpretieren sie nicht.

Für positionsabhängige Seitenverweise lädt der Referenzdienst `varioref` mit
`nospace` und stellt dessen öffentliche API unverändert zur Verfügung. Ein
zusätzlicher osglecture-Wrapper ist nicht vorgesehen. Deutsch und Englisch
werden als `varioref`-Sprachen registriert; bei Babel-Sprachwechseln folgen die
Ausgabetexte der aktuellen Sprache. `\xrefdist` bleibt ausschließlich ein
optionaler Legacy-Adapter auf `\vpageref`.

Positionsabhängige Aussagen wie „auf der nächsten Seite“ sind nur für lokale
Labels zulässig. Zwischen Units oder Doctypes besitzen Seitenabstände keine
stabile Semantik und können insbesondere nach der PDF-Komposition nicht
nachträglich neu berechnet werden. Eine spätere semantische Referenz-API muss
Unit und Doctype ausdrücklich auswerten; `cleveref` beziehungsweise
`zref-clever` sind dafür zunächst keine Kernabhängigkeiten.

### 14.2 Logische Unit- und Labelidentität

Die kanonische gemeinsame Strukturform lautet:

```tex
\lecture[Kurztitel]{Langer Titel}{processes}
```

Der letzte Parameter ist eine obligatorische logische Unit-ID. Sie stammt aus
der Lecture-/Kapitelstruktur und wird weder aus Verzeichnisname, physischer
Nummer noch Jobname abgeleitet. Präsentation und Langform derselben Unit
verwenden dieselbe ID. Eine spätere optionale Longform-Kurzform darf
`\chapter` erkennen, wenn unmittelbar, abgesehen von Whitespace, ein `\label`
folgt. Sie ist nicht Teil der ersten Implementierungsstufe.

Gewöhnliche `\label`-Befehle werden ohne besondere Autorenmarkierung in den
dedizierten Referenzexport gespiegelt. Die normale Build-`.aux` bleibt privat.
Externe Dokumente werden dagegen dokumentweise und erst bei tatsächlicher
Anforderung importiert. Interne Importpräfixe und physische Exportpfade sind
keine Autorenoberfläche.

Lokale doppelte Labels bleiben gewöhnliche LaTeX-Warnungen. Mehrdeutige
logische Unit-IDs oder mehrere gültige Exporte derselben vollständigen
Dokumentidentität sind Serieninkonsistenzen und müssen spätestens durch
`osgdocmk check` erkannt werden.

### 14.3 Fehler-, Link- und Propertyvertrag

Ein fehlendes Dokument, Label oder nicht vorgesehener Doctype-/Sprachbuild
erzeugt `??` und eine Warnung; es gibt keinen automatischen Fallback auf eine
andere Sprache oder Projektion. Ein normaler Autorenbuild darf den letzten
erfolgreich promoteten Export verwenden und bei erkennbarer Veraltung warnen.
`osgdocmk check` bewertet fehlende, mehrdeutige oder nachweislich inkonsistente
Ziele streng.

Dies gilt ausdrücklich auch für das Bootstrap-Problem einer noch nie
erfolgreich gebauten Unit: Ist ihre explizite logische ID keinem physischen
Build bekannt, bleibt die Referenz im LaTeX-Dokument als `??` sichtbar und
erzeugt eine Warnung. `build --resolve` darf eine solche Zuordnung weder raten
noch durch Quelltextsuche herstellen. Erst ein erfolgreicher direkter Build
der Ziel-Unit veröffentlicht die Zuordnung. `osgdocmk check` listet alle
unbekannten logischen Units, fehlenden Doctype-/Sprachprojektionen und
fehlenden Labels vollständig als Inkonsistenzen auf.

Der Export führt mindestens Referenzwert, Name, physische PDF-Seite,
stabile PDF-Destination und die optionale Property `slide`. Dabei ist `slide`
in Präsentationsprodukten die Frame-Nummer, während `page` stets die physische
Seite des konkreten PDFs bezeichnet. Ein Handout behält damit die ursprüngliche
Foliennummer unabhängig von seiner Ausschießung.

Die Linkpolicy unterscheidet:

```text
external      Link auf ein auffindbares einzelnes PDF
internalized  Link auf die importierte Destination eines Gesamt-PDFs
none          Referenztext ohne externen Link
```

Der endgültige Deploymentname ist noch offen. Referenzen melden deshalb die
verwendete Property `artifact-name` als semantische Abhängigkeit. Langfristig
ist ein von der physischen Nummer unabhängiger stabiler Referenzartefaktname
anzustreben.

### 14.4 Auflösung und Integration

osgdocmk erzeugt aus den einzeln promoteten Resultat- und Referenzdateien einen
jobgebundenen, nur lesbaren Snapshot, der logische Dokumentidentitäten auf
validierte Exporte abbildet. Builds schreiben keine gemeinsame globale
Registry. `build --resolve` stabilisiert Referenz-, Continuation- und andere
semantische Abhängigkeiten in Runden. Die lokale Obergrenze lautet:

```toml
[build.resolve]
max_rounds = 8
```

Fehlt der Abschnitt, verwendet osgdocmk acht Runden. `max_rounds` muss eine
positive Ganzzahl sein. Eine Abhängigkeit gilt bei einer neueren Generation
nicht allein wegen der geänderten Generation-ID als veraltet: Bei
Referenzabhängigkeiten wird der tatsächlich benutzte `\\newlabel`-Datensatz,
bei Integrationsabhängigkeiten das PDF verglichen. Dadurch können auch Zyklen
einen Fixpunkt erreichen, solange sich die jeweils konsumierten Daten nicht
mehr ändern.

Der Name `max_rounds` bezeichnet bewusst Fixpunktrunden und nicht
Graphentiefe.

Integrationsverzeichnisse wählen die zu integrierenden, bereits gebauten
PDF-Artefakte auf der LaTeX-Ebene nach logischen Unit-IDs:

```tex
\includeunit{processes}
\includeunits{introduction,processes,appendix-posix}
\includeunits{introduction...scheduling,appendix-posix}
```

Implementiert ist zunächst `\includeunit`: Die Befehlsreihenfolge bestimmt
unmittelbar die Ausgabereihenfolge. Jede logische ID wird gegen den
jobgebundenen Snapshot aufgelöst, durch `tagpax` importiert und als verwendete
Integrationsgeneration protokolliert. Mehrere Imports erhalten getrennte
Namespaces für ihre externen Streams. Listen- und Bereichssyntax bleiben eine
Komforterweiterung; sie verändern das Ordnungsprinzip nicht.

`...` bezeichnet einen inklusiven Bereich in der logischen Serienreihenfolge.
Anhänge und andere Rollen können ausdrücklich genannt werden. Die vollständige
Integrationsmenge wird vor dem Schreiben der Seiten normalisiert. `tagpax`
importiert Struktur, Seiten, Destinationen und Linkannotation; serieninterne
`GoToR`-Aktionen zwischen enthaltenen Units werden auf namespacete interne
`GoTo`-Ziele umgeschrieben, ohne Annotation oder zugehörigen OBJR zu ersetzen.
Integrationsprodukte reexportieren in der ersten Version keine Unitreferenzen
und dürfen nicht rekursiv als Unitquelle dienen.

Aus osgdocmk-Sicht bleibt der Build des Integrationsprodukts ein normaler
Unit-Build. osgdocmk soll über den jobgebundenen Snapshot die promotierten PDFs,
Referenzexports, Rollen und die logische Serienreihenfolge bereitstellen und
verfolgt die vom LaTeX-Lauf gemeldeten Abhängigkeiten. Auswahl,
Bereichsauswertung, PDF-Komposition und tagpax-Integration sind Aufgaben von
`osglecture` beziehungsweise eines zugehörigen Integrationsmoduls. Dieses
Modul ersetzt fachlich das frühere `osgcombinescript`, ohne dessen Abhängigkeit
von physischen Verzeichnis- oder Dateinamen zu übernehmen.

Die künftige Implementierung von `\includeunit` und `\includeunits` muss jede
tatsächlich ausgewählte Unitprojektion in einer kontrollierten LaTeX-nahen
Abhängigkeitsdatei melden. Der Record enthält mindestens logische Unit-ID,
Doctype, Sprache und die beim Import verwendete Zielgeneration. Eine
Bereichsangabe wird vor dem Schreiben der Records gegen den jobgebundenen
Snapshot expandiert. osgdocmk durchsucht die TeX-Quelle nicht nach
Integrationsbefehlen.

Diese Records machen enthaltene Unitprojektionen für `check` und
`build --resolve` erforderlich. Eine lediglich physisch entdeckte, aber weder
referenzierte noch integrierte Unit erzeugt dagegen keine Buildpflicht.

### 14.5 Tagged PDF

`\DocumentMetadata` bleibt eine vor `\documentclass` auszuführende
Projektinitialisierung. Der Referenzdienst setzt keine eigene PDF-Version oder
Taggingpolicy. Sichtbare Links werden ausschließlich über Hyperref und LaTeX
PDF Management erzeugt. Dadurch besitzen sie im Tagged PDF ein reguläres
`Link`-Strukturelement samt OBJR. Sternvarianten und fehlende Ziele erzeugen
keine Linkannotation. `tagpax` erhält bei der Integration die vorhandene
Strukturzuordnung und ändert nur das Navigationsziel.

## 15. CLI

### 15.1 Grundform

```text
osgdocmk [globale Optionen] [Aktion] [Ziel] [Aktionsoptionen]
```

Aktionen:

```text
build      implementierte Defaultaktion
report     implementiert
check      implementiert
clean      implementiert
prune      implementiert
doctor     globale und projektbezogene Grundprüfung implementiert;
           Backendwerkzeuge und Mindestversionen TODO
convertproject  konservative Migration von ollmconfig.pl und lectdates.tex
newproject      neues Manifest plus projectconfig.tex oder Legacy-Migration
```

Ein eigener `plan`-Befehl ist nicht vorgesehen. Stattdessen:

```sh
osgdocmk build --dry-run
```

### 15.2 Kompatibilität

Folgende Formen bleiben gültig:

```sh
osgdocmk
osgdocmk slides
osgdocmk handout
osgdocmk script
osgdocmk lang=en script
osgdocmk +lang=en +script
osgdocmk debug slides
```

Aliase:

```text
beamer       -> slides
presentation -> slides
article      -> script
```

`debug` ohne Wert entspricht aus Kompatibilitätsgründen `debug=tex`.

### 15.3 Neue Optionen

Mindestens:

```text
--all
--target
--language
--source
--resolve
--rebuild
--dry-run
--debug
--warnings
--color
--format
--config
--project-root
--non-interactive
```

Builds kennen vier Scopes:

```text
current      genau die gewählte oder Defaultprojektion der aktuellen Unit
unit         alle nicht durch Unit-Scope, Target oder Sprache ausgeschlossenen
             Projektionen der aktuellen Unit
series       die gewählte oder Defaultprojektion aller passenden regulären
             Units; Integrationsunits sind ausgeschlossen
collection   die eindeutige, zum Doctype passende Integrationsunit
```

`current` ist der Default. `current` und `unit` benötigen eine aktuelle Unit.
`series` und `collection` dürfen von der Projektwurzel oder einer Unit aus
aufgerufen werden. Für `collection` wird die Eignung einer Rollen-`i`-Unit
über die `unit_scopes` des gewählten Targets bestimmt. Kein beziehungsweise
mehr als ein Kandidat pro Doctype ist ein Konfigurationsfehler.

`--all` bleibt dazu orthogonal: Es erweitert die Target-/Sprachauswahl im
gewählten Scope auf alle konfigurierten und für die jeweilige Unit zulässigen
Projektionen. Ohne `--scope` bleibt auch mit `--all` der Scope `current`.

`--resolve` gehört zu `build`; `check` bleibt im
spezifizierten Zielverhalten rein lesend.

### 15.4 osgdocmk- und latexmk-Argumente

Das historische `+`-Präfix für osgdocmk-Optionen bleibt unterstützt. Bekannte
nackte Wörter werden kompatibel als osgdocmk-Aktionen oder Dokumenttypen erkannt.
Normale unbekannte Minusoptionen werden an `latexmk` weitergereicht.

Auch Aktionen dürfen ein `+` tragen. `+enforce+` und `--enforce+` schalten
die historische Entschärfung von Dateinamenkollisionen ein: Aktionen und
Dokumenttargets werden dann nur mit vorangestelltem `+` erkannt. Die alte
Schreibweise `+force+` bleibt als veralteter Alias erhalten. Reguläre
Langoptionen mit `--` sind davon nicht betroffen.

Die Durchreichung endet an den von osgdocmk kontrollierten Verträgen. Zusätzliche
RC-Dateien oder Perl-Startcode (`-r`, `-e`), andere Engines als LuaLaTeX,
alternative Ausgabeformate, indirekte Engineoptionen und `-use-make` sind
Fehler. In Serienbuilds ist außerdem `-out2dir` unzulässig, weil osgdocmk den
Artefaktpfad besitzt. Nur im Standalone-Kontext bleiben `outdir`, `auxdir` und
`out2dir` normale latexmk-Optionen. osgdocmk besitzt im Serienkontext Engine,
Jobname, Recorder, Arbeits-/Ausgabepfade, Shell-Escape-Policy und die
Orchestration abhängiger Builds. Diagnosen nennen den verletzten Vertrag und,
soweit möglich, eine eindeutige Alternative.

Eigenständige `latexmk`-Aktionen wie Clean, Help, Version oder
Konfigurationsauskunft dürfen durchgereicht werden. Nach ihnen erwartet osgdocmk
kein Buildartefakt. Widersprechen zusätzliche osgdocmk-Optionen der Aktion, etwa
`--rebuild` zusammen mit `latexmk -C` oder `--all` zusammen mit einer reinen
Informationsausgabe, wird der Aufruf vor dem Prozessstart abgewiesen. Das
spätere `osgdocmk clean` darf die targetbezogene `latexmk`-Bereinigung in das
osgdocmk-Modell aus Level und Scope integrieren.

`--` behält seine Unix-Bedeutung als Ende der Optionsauswertung. Nachfolgende
Argumente sind Operanden, nicht pauschal `latexmk`-Optionen.

Bei tatsächlicher Mehrdeutigkeit warnt osgdocmk und nennt eine eindeutige
Schreibweise.

### 15.5 Quelle und Projekt

Defaultquelle:

```text
main.tex
```

Explizit:

```sh
osgdocmk slides --source=talk.tex
```

Für Konfiguration und Projektwurzel existiert ausschließlich die neue Syntax:

```sh
osgdocmk --config=/path/to/osgdocmkconfig.toml
osgdocmk --project-root=/path/to/project
```

Alte Spezialoptionen für alternative Konfigurationspfade werden nicht
weitergeführt.

### 15.6 Ausgabe

```text
--format=text
--format=json
```

`text` ist der menschenlesbare Default. Bei JSON-Ausgabe enthält `stdout`
ausschließlich versioniertes JSON; Diagnosen gehen nach `stderr`.

```text
--color=auto
--color=always
--color=never
```

`auto` aktiviert Farbe an einem geeigneten interaktiven Terminal und
deaktiviert sie bei Umleitung.

### 15.7 Debug und Warnungen

```text
--debug=tex
--debug=osgdocmk
--debug=tex+osgdocmk

--warnings=all
--warnings=important
--warnings=none
```

Integritätsfehler sind nicht unterdrückbar. Projektweite Checkpolicy und lokale
UI-Defaults werden getrennt konfiguriert.

### 15.8 Nichtinteraktiver Betrieb

```text
--non-interactive
```

verhindert Rückfragen, Viewerstarts und andere interaktive Aktionen. Explizit
vollständig beschriebene Clean-Aktionen benötigen dann keine zusätzliche
`--yes`-Option.

### 15.9 Exitcodes

Die stabile Grundmenge lautet:

```text
0    Erfolg
1    Build-, Check- oder Doctor-Fehler
2    ungültiger Aufruf oder ungültige Konfiguration
3    inkonsistente Dokumentabhängigkeiten (für den späteren Check reserviert)
69   fehlendes Werkzeug, nicht implementierte Aktion oder ungeeignete Umgebung
```

Signalbedingte Abbrüche verwenden auf Plattformen mit POSIX-Waitstatus
`128 + Signalnummer`, insbesondere `130` für Ctrl-C. Der vorläufige
Legacy-Execpfad bleibt hinsichtlich fremder Exitcodes kompatibel; der neue
Executor normalisiert dagegen einen von `latexmk` gemeldeten Buildfehler auf
Exitcode 1.

## 16. Report, Check und Doctor

### 16.1 Report

`report` beschreibt vorhandene Builds:

```text
Status
logische Kapitelnummer
Artefakt
Konfigurationsherkunft
aktive Enforcement-Werte
externe Abhängigkeiten
letzter gültiger Export
```

`report` beschreibt Befunde, bewertet sie aber nicht als Freigabegate.
Solange der Zustand lesbar ist, bleiben fehlende oder veraltete Projektionen
Teil der Ausgabe und führen nicht allein zu einem Fehlerstatus. `check`
verwendet dieselben Zustandsdaten, bewertet deren Integrität dagegen über
Diagnosen und Exitcode.

Für `report` und `check` hängt der Default-Scope vom Arbeitsverzeichnis ab:

```text
Projektroot                         series
Unit-Verzeichnis oder Nachfahre    current
```

`unit` muss immer ausdrücklich mit `--scope=unit` gewählt werden. Ein anderes,
nicht zu einer Unit gehörendes Unterverzeichnis ist ohne expliziten Scope ein
Fehler. Bei einem von außerhalb mit `--project-root` oder `--config`
ausgewählten Projekt gilt `series`. Beide Befehle nennen den effektiven Scope
in Text- und JSON-Ausgabe. Da sie rein lesend sind, verlangt `series` keine
Bestätigung.

### 16.2 Check

`check` baut nichts. Es prüft mindestens:

- Auftrag, Jobname und Ergebnis stimmen überein;
- Artefakt vorhanden;
- Unit-Scopes und Rollen gültig;
- Exkurs besitzt ein Vorgängerkapitel;
- externe Referenzen vorhanden und aktuell;
- Generationskennungen konsistent;
- erzwungene Optionen sichtbar;
- vorgesehene Sprach-/Zielkombination zulässig.

Für die Vollständigkeitsprüfung unterscheidet osgdocmk drei Mengen:

```text
discovered   physisch vorhandene Units
available    erfolgreich promotierte Projektionen
required     durch Auswahl oder semantische Abhängigkeiten benötigte Projektionen
```

Discovery allein erzeugt keine Buildpflicht. Eine Unit darf für eine mögliche
spätere Nutzung angelegt, testweise nur in einzelnen Projektionen gebaut und
ansonsten unreferenziert bleiben. Sie erscheint in `report` als ungebaut
beziehungsweise ruhend, verhindert aber keinen erfolgreichen Serien-Check.

Erforderlich wird eine Projektion durch eine explizite aktuelle Auswahl, eine
tatsächlich protokollierte externe Referenz, `\includeunit(s)` eines
Integrationsprodukts oder eine andere semantische Abhängigkeit wie
Continuation. `check` verlangt Vollständigkeit nur für diese erforderliche
Abhängigkeitshülle. Die Scopes wählen den untersuchten Ausgangsausschnitt,
nicht automatisch die vollständige theoretische Target-/Sprachmatrix:

```text
current   ausgewählte Projektion und ihre Abhängigkeitshülle
unit      vorhandene Projektionen der Unit und ihre Abhängigkeitshülle
series    vorhandene Projektionen der Serie und die serienweit erforderliche Hülle
```

Eine spätere Deploymentpolicy darf zusätzliche Wurzelprodukte ausdrücklich
als erforderlich markieren. Eine solche Manifestoberfläche gehört nicht zur
ersten Check-Implementierung.

Ein späteres Deployment ruft `check` auf. Qualitätsprobleme dürfen mit einer
expliziten Force-Option übergangen werden; Integritäts- und Sicherheitsfehler
nicht.

### 16.3 Doctor

`doctor` unterscheidet globale und projektbezogene Prüfungen. Global meldet
es Pfad und Version von Perl, `latexmk`, LuaLaTeX und `kpsewhich`, die
Verfügbarkeit zentraler beziehungsweise optionaler TeX-Pakete sowie Version
und Herkunft beider TOML-Parser (Abschnitt 7.7). Innerhalb eines Projekts
validiert es außerdem
Manifest und Definitionen, Projektkonfiguration, erforderliche
Dokumentmetadaten, Schreibrechte, Zustandslesbarkeit und die deklarierte
Shell-Escape-Policy. Noch nicht als harte Mindestanforderung implementiert
sind:

- konkrete Mindestversionen für LuaLaTeX und die TeX-Distribution;
- backendabhängige optionale Programme;
- der Abgleich benötigter Programme mit der Restricted-Shell-Escape-Allowlist.

Optionale Werkzeuge werden nur geprüft, wenn das effektive Projekt oder Backend
sie deklariert. Xindy ist daher keine feste Voraussetzung; eine Lua-basierte
Indexsortierung kann es ersetzen.

## 17. Clean und Prune

`clean` besitzt Level und Scope.

Level:

```text
aux      latexmk-Hilfsdateien
build    isoliertes Buildverzeichnis einschließlich lokalem Artefakt
state    veröffentlichte Resultat- und Referenzzustände
all      build + state
```

Scope:

```text
current
unit
series
```

Default:

```text
level = aux
scope = current
```

Deploymentartefakte werden nie durch osgdocmk-Clean entfernt.

`current` wählt genau die aktuelle physische Unit sowie ein Target und eine
Sprache. `unit` wählt alle vorhandenen Buildprojektionen beziehungsweise
promotierten Zustände der aktuellen Unit. `series` wählt die gesamte Serie.
Wird ein tatsächlich löschendes `--scope=series` innerhalb eines
Unit-Verzeichnisses statt vom Projektroot aufgerufen, verlangt osgdocmk eine
interaktive Bestätigung. Mit `--non-interactive` ist dieser Fall ein Fehler;
vom Projektroot aus und bei `--dry-run` ist keine Rückfrage nötig.

`--dry-run` gibt die konkreten Löschziele aus, ohne den Zustand zu verändern.
`aux` entfernt den privaten Inhalt ausgewählter Buildverzeichnisse mit Ausnahme
des lokalen PDF-Artefakts und des Build-Locks. `build` entfernt die
ausgewählten isolierten Buildverzeichnisse. `state` entfernt die ausgewählten
promotierten Projektionen. Vor einer wirklichen Bereinigung prüft osgdocmk die
betroffenen Build-Locks.

`prune` entfernt standardmäßig abgebrochene Pending-Verzeichnisse und
unveränderliche Generationen, auf die kein `current.tex` mehr zeigt. Ein
promotierter Zustand, dessen bisherige `physical-unit` nicht mehr in der
aktuellen Projektstruktur vorkommt, kann lediglich aus einer Umbenennung
stammen und wird deshalb standardmäßig nur gemeldet. Die ausdrückliche Option
`--stale-units` entfernt auch solche Projektionen. Beide Aktionen werden mit
der Resultat-Promotion durch einen projektweiten State-Lock serialisiert.

## 18. Sicherheit

Das Projektmanifest ist deklaratives TOML und führt keinen Konfigurationscode
aus.

Shell-Escape ist projektseitig:

```text
off
restricted
full
```

Der Default des neuen Executors ist `restricted`. Die Policies werden explizit
auf `--no-shell-escape`, `--shell-restricted` beziehungsweise
`--shell-escape` abgebildet. osgdocmk ändert keine globale Allowlist. `doctor` prüft, ob
erforderliche Programme in der jeweiligen TeX-Distribution zulässig sind.

Vollständiges Shell-Escape muss ausdrücklich aktiviert werden.

Projekt- und lokale Pfade werden normalisiert und hinsichtlich erlaubter
Schreibziele validiert. Zugangsdaten gehören nicht in das versionierte
Projektmanifest.

## 19. Watch und Viewer

`latexmk` bleibt Eigentümer des Watch-Modus. osgdocmk kann zusätzlich nach einem
erfolgreichen Build einen konfigurierbaren Vieweradapter benachrichtigen.

Der Adapter darf den Buildkern nicht voraussetzen und muss unter
`--non-interactive` deaktiviert sein.

Der erste Executor reicht die Watch- und Vieweroptionen von `latexmk` durch.
Kontinuierlicher Betrieb ist auf genau einen konkreten BuildSpec beschränkt;
mit `--all` wäre der erste dauerhafte Prozess andernfalls ein Blocker für alle
folgenden Builds. Unter `--non-interactive` sind Viewer- und Druckaktionen
unzulässig, während kontinuierliches Bauen mit `-view=none` zulässig bleibt.

Projektmanifest, lokale Konfiguration sowie Bundle-Preset- und Targetdefinitionen
werden vor dem Start von `latexmk` normalisiert. Änderungen an diesen Dateien
erfordern einen Neustart von osgdocmk. osgdocmk implementiert hierfür keinen zweiten
Dateiwächter neben `latexmk`.

Signalbedingte Prozessabbrüche werden von normalen Buildfehlern unterschieden.
Auf Systemen mit POSIX-Waitstatus wird insbesondere ein Abbruch mit Ctrl-C als
Exitcode 130 weitergegeben.

Getrennte Buildverzeichnisse müssen SyncTeX und Vorwärts-/Rückwärtssuche
erhalten. Dies ist ein Abnahmekriterium, kein optionales Komfortmerkmal.

## 20. Deployment

Deployment bedeutet ausschließlich die Weitergabe bereits erfolgreich
erzeugter und promotierter Dokumentartefakte, zunächst PDFs. Gemeinsame
Metadaten, LaTeX-Konfigurationen und projektspezifische Styles sind Eingaben
des Builds und keine Deploymentartefakte. Die Deploymentphase bleibt vom
Buildkern getrennt, wird aber durch `osgdocmk deploy` aufgerufen. Sie startet
keinen impliziten Build.

Pro Dokumenttyp enthält das Manifest eine geordnete Liste vorhandener
Zielverzeichnisse und eine Dateinamenschablone:

```toml
[deployment]
series = "both" # units | collection | both
paths = ["/srv/lecture"]                       # Default für alle Typen
filename = "{role}{chapter:02}-{doctype}-{unit}-{lang}.pdf"

[deployment.roles]
content = ""
appendix = "A"
excursus = "E"
integration = ""

[deployment.types.handout]
paths = ["/srv/lecture/handouts", "/srv/lecture/archive"]
filename = "{role}{chapter:02}-{unit}-{lang}.pdf"
series = "units"

[deployment.types.script]
paths = ["/srv/lecture/scripts"]
filename = "{ordinal:02}-{unit}-{lang}.pdf"
collection_filename = "{series}-{lang}.pdf"
series = "collection"

[deployment.types.script.units.processes]
filename = "{chapter:02}-processes-{lang}.pdf"

[security]
shell_escape = "restricted"
overwrite = "explicit" # explicit | automatic
```

`[deployment].paths` und `[deployment].filename` (sowie `collection_filename`)
sind Defaults, die jeder `[deployment.types.<type>]` erbt, solange er nichts
Eigenes setzt -- so wie `[targets.defaults]` bei den Targets. `overwrite`
liegt zusammen mit `shell_escape` in `[security]` (kein eigener
`[security.deployment]`-Abschnitt mehr).

Unit-Overrides dürfen ausschließlich `filename` ersetzen. Eine
Integrationsunit besitzt keine öffentliche Unit-ID; ihre doctypeweite
`collection_filename` ersetzt daher die normale Schablone. Pro Dokumenttyp
darf höchstens ein physisches Integrationsverzeichnis eine Collection
erzeugen; dieselbe Integration darf mehrere Dokumenttypen und Sprachen
bedienen. Collections werden niemals erneut integriert und exportieren keine
Unitreferenzen.

Deployment verwendet die Scopes `current`, `unit`, `series` und
`collection`. Im Projektverzeichnis ist `series` der Default, innerhalb jeder
Unit einschließlich eines Integrationsverzeichnisses `current`.
`collection` wählt die Integrationsdatei unabhängig vom Arbeitsverzeichnis.
Für `series` bestimmt der globale Wert `deployment.series`, doctypeweise durch
`deployment.types.<type>.series` überschreibbar, ob Einzel-Units, Collection
oder beide deployt werden. `--all` bleibt davon unabhängig die Auswahl aller
konfigurierten Dokumenttyp-/Sprachprojektionen.

Schablonen kennen `{series}`, `{unit}`, `{slug}`, `{ordinal}`, `{chapter}`,
`{doctype}`, `{lang}` und `{role}`. `slug` ist der beschreibende Teil des
physischen Unit-Verzeichnisnamens ohne Nummer, Scope-Code und Rollenkürzel;
er eignet sich, wenn die logische Unit-ID im Labelformat (`un:processes`)
geschrieben ist. `ordinal` ist die doctypegefilterte logische
Unit-Ordnungsnummer. `chapter` wird nach dem LaTeX-Lauf als tatsächliche kurze
Kapitelnummer gemeldet; Autoren können sie mit
`\OsgLectureDeploymentChapter{...}` ausdrücklich setzen. Rollen werden durch
`deployment.roles` in einen Dateinamensbestandteil übersetzt. Eine rein
dezimale Nummer kann mit beispielsweise `{chapter:02}` oder `{ordinal:03}`
links mit Nullen auf eine Mindestbreite aufgefüllt werden. Numerische
Formatierung eines nichtdezimalen Wertes ist ein Fehler.

osgdocmk mountet nichts und legt keinerlei Zielverzeichnisse an. Ein fehlender
Pfad erzeugt einen Fehlerstatus mit Mount-Hinweis; alle weiteren Versuche zum
gleichen normalisierten Pfad werden in diesem Lauf übersprungen, andere Ziele
aber weiter bearbeitet. Damit bleibt das Ergebnis für CI negativ, ohne an
demselben Netzpfad wiederholt zu hängen.

Identische vorhandene Dateien gelten als unverändert. Bei
`overwrite = "explicit"` benötigt eine abweichende vorhandene Datei
`--overwrite`; `automatic` erlaubt die regelmäßige Aktualisierung. osgdocmk
kopiert zunächst in eine temporäre Datei im Zielverzeichnis und installiert
sie bevorzugt atomar durch Umbenennen. Unterstützt das Zielsystem kein
atomares Ersetzen, darf osgdocmk zugunsten eines erfolgreichen Deployments auf
ein nichtatomares Ersetzen zurückfallen.

Deployte Kopien können eingeschränkte PDF-Rechte tragen. `[deployment.permissions]`
ist der Default für alle Dokumenttypen; eine eigene
`[deployment.types.<type>.permissions]`-Tabelle ersetzt ihn wie `paths` und
`filename` vollständig (`permissions = {}` hebt ihn auf). Nicht genannte Rechte
bleiben erlaubt:

```toml
[deployment.permissions]
print = "none"     # full | low | none
extract = false
modify = false
annotate = false
form = false
assemble = false
```

`--permissions=all|KEY=VALUE,...` ersetzt für einen Lauf die konfigurierten
Rechte aller Dokumenttypen. Unit-Overrides kennen weiterhin nur `filename`.
osgdocmk schränkt die Rechte über das externe `qpdf` ein (AES-256, leeres
Benutzerkennwort); das promovierte Artefakt bleibt unverändert. Das
Eigentümerkennwort ist zufällig und wird nicht gespeichert, sofern
`--owner-password` keines angibt; ein Manifestschlüssel dafür ist bewusst nicht
vorgesehen, damit kein Kennwort versioniert wird. Fehlt `qpdf`, fragt
`deploy` im Terminal vor dem ersten Kopieren, ob ohne Einschränkungen kopiert
werden soll; mit `--non-interactive` oder ohne Terminal (CI) bricht es mit
Exitcode 69 ab, statt still uneingeschränkte Kopien auszuliefern. Das Accessibility-Bit wird nicht angeboten, weil `qpdf` es bei
256-Bit-Verschlüsselung ignoriert.

**Rationale:** Die Rechte sind eine bewusste Hürde gegen gedankenloses Drucken,
keine Zugriffskontrolle; jeder verbreitete Viewer oder `qpdf --decrypt` hebt
sie auf. Ein gespeichertes Eigentümerkennwort brächte daher keinen Schutz,
wohl aber ein Geheimnis im Manifest. Weil Verschlüsselung zufällige Salts und
IVs verwendet, gilt eine eingeschränkte Kopie als unverändert, wenn
Verschlüsselungsparameter (`R`, `P`) und die entschlüsselte, mit `qpdf`
normalisierte Form übereinstimmen; mit `--owner-password` muss sich die
vorhandene Kopie zusätzlich mit diesem Kennwort als Eigentümer öffnen lassen. So bleibt der Vergleich zustandslos und
funktioniert auch, wenn mehrere Rechner auf dasselbe Ziel deployen.

`convertproject` übernimmt statisch erkennbare Legacylisten aus
`deploy_path` und Namensschablonen aus `deploy_file`; nicht sicher abbildbare
dynamische Regeln, PDF-Restriktionen und Kennwörter werden gemeldet.
`newproject` schreibt nur kommentierte Deploymentbeispiele, weil ein generisches
Werkzeug keinen gültigen externen Zielpfad annehmen kann.

## 21. Implementierung und Portabilität

osgdocmk bleibt aus Nutzersicht selbststartend:

```sh
osgdocmk slides
```

osgdocmk verwendet einen Perl-Launcher und eine getrennte `latexmk`-RC-Datei.
Unter Windows stellt ein dünner `osgdocmk.cmd`-Wrapper denselben Perl-Aufruf
bereit. Während der Migration kann der Launcher kompatible Builds an
`osgdocmk-legacy.rc` delegieren; neue Fachlogik gehört nicht in diese Legacy-Datei.

**Rationale:** Der Launcher kann CLI und Portabilität unabhängig von den
globalen Variablen einer `latexmk`-RC-Datei testen. Die RC-Datei bleibt ein
Buildadapter und muss nicht zugleich Unix-Programm, Windows-Einstieg und
Konfigurationsdatei sein.

Dabei gilt:

- eine gemeinsame CLI- und BuildSpec-Implementierung;
- keine duplizierte Fachlogik;
- Argumentlisten statt zusammengesetzter Shellbefehle;
- plattformneutrale Pfadbehandlung;
- keine Abhängigkeit von `tput` oder anderen Unix-Hilfsprogrammen.

Projektwurzel, Einheit und Quelle werden vor dem Build kanonisiert. Eine
Serieneinheit muss innerhalb ihrer Projektwurzel liegen. Vor dem Anlegen des
Buildverzeichnisses werden vorhandene Pfadvorfahren aufgelöst; insbesondere
darf ein symbolischer Link den `.osglecture`-Zustand nicht unbemerkt aus der
Projektwurzel herausleiten. Pfade mit Leerzeichen bleiben einzelne
Prozessargumente. Ein im Buildpfad enthaltener `TEXINPUTS`-Listentrenner ist
nicht eindeutig darstellbar und deshalb ein Fehler.

Identitäten und Buildpfade werden vorsorglich auch nach
case-insensitiver Faltung auf Kollisionen geprüft. Damit erzeugt ein unter Unix
gültiges Projekt beim späteren Wechsel auf ein verbreitetes Windows- oder
macOS-Dateisystem keinen überlappenden Zustand.

Jeder konkrete BuildSpec hält während der vollständigen `latexmk`-Laufzeit
eine exklusive `.osgdocmk.lock` in seinem Buildverzeichnis. Verschiedene Specs
besitzen keine gemeinsam beschriebene Registry und dürfen später parallel
ausgeführt werden; zwei Prozesse derselben Identität werden dagegen vor jedem
Schreibzugriff abgewiesen. Diese Eigentumsregel ist Voraussetzung für eine
spätere Parallelisierung, ohne sie bereits zu implementieren.

Unix und macOS sind die Referenzplattformen für Prozess- und
Dateisystemverhalten. Windows verwendet denselben argumentlistenbasierten
Vertrag, den `osgdocmk.cmd`-Einstieg, den plattformspezifischen `TEXINPUTS`-
Listentrenner und den gekapselten atomaren Dateiersatz. Wo eine Plattform den
vollen Vertrag nicht zuverlässig anbieten kann, wird die Einschränkung
diagnostiziert, statt das Unix-/macOS-Verhalten abzuschwächen.

### 21.1 Spätere Editionen

Eine künftig benötigte parallele Inhaltsausgabe desselben Targets, Doctypes
und Dokumentprofils wird **Edition** genannt, beispielsweise `student` und
`instructor`. Sie wäre eine orthogonale Builddimension und müsste daher in
Buildidentität, Job-ID, Verzeichnissen, `--all` und Artefaktnamen gemeinsam
eingeführt werden.

Der aktuelle Entwurf reserviert dafür bewusst weder den früher erwogenen Namen
`variant` noch ein CLI-, Schema-, BuildSpec- oder Auftragsdateifeld.
Dokumentprofile sind kein Ersatz für Editionen: Sie beschreiben die technische
TeX-Integration und werden projektweit gewählt, während mehrere Editionen
desselben Dokumentprofils gleichzeitig baubar sein müssten. Solange kein
konkreter Editionsbedarf vorliegt, bleibt diese Dimension unimplementiert.

## 22. Packaging

Das osglecture-Bundle und die eigenständigen Pakete der Sammlung sollen mit
`l3build` test-, dokumentier-, installier- und CTAN-paketierbar sein.

Für ausführbare Skripte gelten die TDS-/TeX-Live-Konventionen:

```text
scripts/osgdocmk/
```

Perl oder TeXLua sind bevorzugt, weil TeX Live sie auch unter Windows
bereitstellt. Benutzerkommandos benötigen global eindeutige Namen und werden
von der Distribution über Links beziehungsweise Windows-Wrapper exponiert.

CTAN-Aufnahme und TeX-Live-Aufnahme sind getrennte Schritte. Laufzeitabhängigkeiten
müssen eine kompatible Lizenz besitzen und in den Zieldistributionen verfügbar
oder zulässig mitgeliefert sein.

## 23. Tests

### 23.1 CLI

Parser-Tests normalisieren insbesondere:

- alte Syntax mit und ohne `+`;
- Aliase;
- Sprachen;
- registrierte Dokumenttypen;
- Mehrdeutigkeiten;
- Quell- und Projektpfade;
- Windows-Pfade mit Leerzeichen;
- unbekannte `latexmk`-Optionen.

### 23.2 Discovery

Tests decken ab:

- dreistellige Sortierung;
- Unit-Scopes und Subscopes;
- Rollen;
- unterschiedliche Folgen pro Dokumenttyp;
- Exkurse;
- Anhänge und Integrationsdokumente;
- Umbenennen und Prune.

### 23.3 Zustände

Tests decken ab:

- atomare Promotion;
- fehlgeschlagene Builds;
- parallele Schreiber unterschiedlicher Identitäten;
- beschädigte oder alte Schema-Versionen;
- veraltete Referenzen;
- zyklische Abhängigkeiten;
- Fixpunkt und Nichtkonvergenz.

### 23.4 Integration

Reale alte Vorlesungskapitel dienen als Akzeptanztests. Zusätzlich werden
Beamer- und später `ltx-talk`-Builds, Skript, Handout, Sprachen und
Standalone geprüft.

`lttalk-themeengine` besitzt bereits visuelle Regressionstests; `tagpax` verwendet
mehrphasige Roundtrip- und Semantiktests. Diese Nachbarpakete zeigen die
gewünschte Trennung zwischen schnellen Schnittstellentests und aufwendigeren
End-to-End-Tests.

## 24. Migration

Die häufige CLI bleibt kompatibel. Für alternative Konfigurationsorte und
Projektwurzeln gelten ausschließlich `--config` beziehungsweise
`--project-root`.

Ein `schema = 1`-Manifest wird abgewiesen (harter Schnitt); es gibt keinen
`1 → 2`-Migrationspfad, da noch keine Schema-1-Projekte existieren.

`osgdocmk convertproject` erzeugt neben einer gefundenen `ollmconfig.pl` eine
`osgdocmkconfig.toml` in Schema 2, ohne die Perl-Datei auszuführen, und legt bei
Bedarf `Include/projectconfig.tex` an. Statisch erkennbare, semantisch
abbildbare Werte werden übernommen, ebenso die von `osglecture` unterstützten
Metadatenbefehle aus `Include/lectdates.tex`. Dabei gilt: `\ldeenr` wird zu
`\ldeen` normalisiert (seit `langselect` ist `\ldeen` selbst robust); ein
`\input`-Fragment wird zu `\IncludeOsgLecturePreamble` mit erläuterndem Hinweis
auf das geänderte Zeitverhalten; die Sprachreihenfolge des Manifests wird als
`\LectureProjectSetup{languages={selectable=…}}` gespiegelt (Legacy hat kein
Profilkonzept -- es greifen die Preset-Defaults). Altbefehle ohne
`osglecture`-Entsprechung (`\tucurl`, `\logo`) werden auskommentiert
übernommen, nicht aktiv. Frei programmierte Logik sowie alte Deployment-,
Pfad- und Kapitelnummerierungswerte werden nicht geraten; die Konvertierung
nennt alle diese Punkte als nachzuarbeitende Warnungen. Eine vollständige,
lesbare `osgdocmkconfig.toml` wird niemals überschrieben — nur eine erkennbar
unvollständige Datei aus einem abgebrochenen Lauf wird ersetzt (mit Warnung).

`osgdocmk newproject` verlangt `--profiles=taggable|classic` (ohne die Option
erklärt es beide Varianten und schreibt nichts) und erzeugt bei fehlender
Konfiguration ein generisches Schema-2-Manifest, das Include-Verzeichnis und
eine `projectconfig.tex` mit Dummy-Metadaten. `taggable` stellt `ltx-talk` +
`book` mit `document_metadata = "enabled"` ein und legt
`documentmetadata.tex` an; `classic` stellt `beamer` + `scrbook` ein.
`convertproject` nimmt ohne die Option `classic`. Sprach- und Profilwahl stehen im Manifest; `projectconfig.tex`
verweist nur darauf.
Findet es beim Aufwärtssuchen eine alte Perl-Konfiguration, verhält es sich wie
`convertproject`. Sind Manifest und `projectconfig.tex` bereits vorhanden,
bricht es ab; fehlt nur die `projectconfig.tex`, wird diese passend zum
bestehenden Manifest ergänzt, das Manifest selbst bleibt unangetastet.
Die aus dem Verzeichnisnamen abgeleitete Projekt-ID ist nur ein Bootstrapwert
im neu erzeugten Manifest und keine Unit- oder Referenzidentität.

Alte Verzeichnisnamen bleiben gültig:

```text
NNN-slug
NNNa-slug
NNNb-slug
```

## 25. Architekturentscheidung: Dokumentprofil im Manifest, Doctype-Optionen, Schema 2

**Status: umgesetzt** (Manifest-Schema 2). Diese Entscheidung ersetzt Teile der
Abschnitte 5.3, 7.2, 7.6 und 18; jene sind entsprechend angepasst. Zwei
Abweichungen vom ursprünglichen Wortlaut unten:

- **Punkt 7:** `[languages]` wurde nicht als eigener Abschnitt behalten, sondern
  in `[targets.defaults]` gefaltet (`languages` + `default_language`). Damit ist
  die Sprachliste in *genau* einer Manifeststelle, in fester Reihenfolge, und
  dient zugleich als Prüfanker.
- **Punkt 6 (`class/<mode>`):** vorerst nur ein einzelner Modusname (gegen die
  aktiven Modi geprüft), keine booleschen Modusausdrücke -- der finalisierte
  Graph steht dafür bereit, die Anbindung an den Ausdrucksevaluator ist ein
  Folgeschritt. Kein Tippfehler-Diagnosefehler; ein unbekannter/inaktiver Modus
  wird stumm nicht angewandt.

### 25.1 Problem

Die Dokumentprofilwahl (`presentation-profile`, `longform-profile`) liegt in
`projectconfig.tex` und wird von der Schicht `osglecture-project` vor
`\LoadClass` gelesen. Der `\DocumentMetadata`-Vertrag eines Profils
(`forbidden`/`supported`/`required`) muss dagegen schon vor
`\documentclass{osglecture}` feststehen, also bevor irgendein Projektcode läuft.
Daher wird der Vertrag heute doppelt geführt: das Profil in TeX und
`document_metadata` je Target im Manifest. Das ist kein Single Point of Truth;
ein Widerspruch fällt erst spät auf und meldet sich mit der unspezifischen
`metadata-required` statt mit `metadata-policy-conflict`.

Beim Öffnen des Schemas werden weitere nutzerseitige Redundanzen sichtbar:
`[languages].available` neben einem `languages =` in jedem Target; die über
`[security]` und `[security.deployment]` verstreute Guardrail-Konfiguration.

### 25.2 Entscheidung

1. **Profilwahl wandert ins Manifest.** `[targets.<name>].profile` wählt das
   Dokumentprofil, `[targets.defaults]` liefert den Erbwert. Die
   Profildefinitionen (`backend`, `adapter`, `class`, `class-options`,
   `doctypes`, `document-metadata`) bleiben LaTeX-Bibliothek. osgdocmk konsumiert
   nur eine mitgelieferte Fähigkeitsprojektion unter
   `definitions/profiles/*.toml`; projektlokale Profile deklarieren ihr Snippet
   in `.osgdocmkconfig.local.toml` neben der `.def`-Datei.

2. **osgdocmk leitet den `document-metadata`-Vertrag aus dem aufgelösten Profil
   ab.** Der Schlüssel `document_metadata` je Target bleibt nur als Override.
   Der BuildSpec und die Buildauftragsdatei tragen künftig `profile` zusätzlich
   zu `profile-class`; die Klasse liest das Profil von dort statt aus
   `projectconfig.tex`.

3. **TeX-seitige Profilwahl wird eingeschränkt.**
   `\LectureProjectSetup{presentation-profile=…}` ist für osgdocmk-Builds
   abgekündigt. Für Standalone überlebt die Wahl als Klassenoption
   `\documentclass[profile=…]{osglecture}`. `\LectureTargetSetup{…}{profile=…}`
   bleibt ausschließlich Diagnose-Override und kann `\DocumentMetadata` nicht
   mehr beeinflussen; dieser Vorbehalt wird dokumentiert.

4. **Doctype-adressierte Klassenoptionen als Nutzerkanal.** Zwei Formen:
   - `class/<klassenname>={…}` wird unverändert nur an genau diese Basisklasse
     weitergereicht und greift nur, wenn sie geladen wird — der
     profilabhängige Escape-Hatch.
   - `<doctype>{…}` wird an die vom aktiven Profil für diesen Doctype
     verantwortliche Klasse weitergereicht — der profil-agnostische
     Standardweg. Zwei Auflösungszeitpunkte: Optionen für die Basisklasse
     werden vor `\LoadClass` aufgelöst (Profil und Doctype sind dann bekannt),
     modusabhängige Optionen nach Finalisierung des Modusgraphen.

5. **Dreiwertiger `\DocumentMetadata`-Vertrag.** `required` / `forbidden` /
   `tolerated`. Führt `beamer` künftig `tolerated` (abhängig von der aktuellen
   Verträglichkeit von beamer mit dem L3-PDF-Management), schaltet osgdocmk
   `documentmetadata.tex` bedingungslos vor, sofern vorhanden, und jede
   Vertragsspiegelung entfällt. Bis dahin bleibt `beamer = forbidden`; die
   Per-Target-Profilwahl macht den Vertrag ohne Zusatzschlüssel korrekt.

6. **Sofortfix unabhängig vom Schema-Bump.** In `osglecture.dtx` werden die
   Metadatenprüfungen so geordnet, dass bei geladener Buildauftragsdatei
   `metadata-policy-conflict` vor `metadata-required` greift; die Meldung nennt
   den Targetschlüssel und das Profil.

7. **Manifest Schema 2, nutzersichtzentriert.**
   - `[languages]` bleibt der Projektsprach-Vertrag (`available`, `default`)
     und dient als Validierungsanker gegen Tippfehler in Target-Sprachlisten.
   - `[targets.defaults]` plus `[targets.<name>]` mit Vererbung; `languages`,
     `profile` und `document_metadata` sind erbbar und überschreibbar.
   - `[security]` fasst alle Guardrails flach zusammen: `shell_escape` und
     `overwrite`. `[security.deployment]` entfällt; die Deploymentziele
     bleiben in `[deployment]`.
   - Der Serialisierer gibt Abschnitte in stabiler, gruppierter Reihenfolge
     aus.
   - Migrationspfad 1 → 2 durch Erweiterung von `convertproject` bzw. eine
     eigene `migrate`-Aktion.

8. **Sprachauswahl über die Buildauftragsdatei.** osgdocmk schreibt die
   selectable-Menge des Targets in die Datei; die Klasse übergibt sie an
   `langselect`. `\LectureProjectSetup{languages={selectable=…}}` entfällt in
   der Nutzerkonfiguration.

### 25.3 Konsequenzen

- Profil und Metadatenvertrag haben einen Single Point of Truth; Widersprüche
  werden von osgdocmk ohne TeX-Lauf erkannt.
- `projectconfig.tex` wird rein semantisch: Sprachvarianten-Mapping,
  Metadatenfelder, Doctype-Optionen, Präambelfragmente, Enforcement.
- osgdocmk erhält eine schmale Datenabhängigkeit von einer Profil-Fähigkeitstabelle,
  aber keine Kenntnis von TeX-Profilcode.
- Das Manifest und Teile der TeX-Schnittstelle brechen: Schema 2,
  Doku-Überarbeitung (u. a. entfallende explizite Sprachauswahl, neues
  `[security]`), Anpassung von `convertproject`.
- Standalone behält einen expliziten Profil- und `\DocumentMetadata`-Weg; für
  den dort üblichen Ein-Doctype-Fall genügt Handarbeit.

### 25.4 Betroffene Abschnitte

- 5.3: `backend = adapter(doctype, document-profile, project-policy)` bleibt;
  das Dokumentprofil stammt aus dem Manifest/BuildSpec statt aus TeX-Policy.
- 7.2: die TeX-Prioritätskette bleibt, `Profil-Setup (10)` speist sich aus dem
  Manifestwert; der BuildSpec trägt zusätzlich `profile`.
- 7.6: der `document_metadata`-Default wandert von der Targetdefinition zur
  Profilfähigkeit; der Targetschlüssel wird zum Override.
- 8.2 und 10: neues Feld `profile`, selectable-Sprachmenge in der
  Buildauftragsdatei.
- 18: `overwrite` unter `[security]`.

## 26. Offene Entscheidungen

Vor der Implementierung sind noch festzulegen:

1. konkrete zweiten Profilzeichen und eventuelle weitere Standardrollen;
2. genaue Profilfundorte;
3. restliches Schema von `osgdocmkconfig.toml` über den implementierten Kern und
   die in Abschnitt 25 festgelegte Schema-2-Struktur hinaus;
4. Behandlung weiterer direkt durch Lua gelesener Dateien;
5. JSON- und Aux-Schemata einschließlich Generationsmodell;
6. genaue Clean-Levelnamen;
7. Benutzerkonfiguration zusätzlich zur projektlokalen Konfiguration;
8. spätere Erweiterung des Deploymentvertrags über PDF-Artefakte hinaus.

Diese Punkte dürfen die in diesem Dokument festgelegten Verantwortungsgrenzen
und Invarianten nicht aufweichen.
