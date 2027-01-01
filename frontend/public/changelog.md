# Changelog

Alle wichtigen Änderungen an OpenFolio werden in dieser Datei dokumentiert.

Das Format basiert auf [Keep a Changelog](https://keepachangelog.com/de/1.1.0/)
und dieses Projekt folgt [Semantic Versioning](https://semver.org/lang/de/).

## [Unreleased]

## [0.73.3] — 2027-01-01

### Behoben

- **Gold- und Silberkurs:** Die Kurse der Futures (`GC=F`, `SI=F`) werden wieder laufend aktualisiert, ebenso andere Futures in Depot und Watchlist. Yahoo liefert für Futures den Zeitraum von fünf Tagen nicht mehr. OpenFolio fragt sie jetzt mit einem Startdatum ab.
- **Ölpreis:** Die Tagesänderung von WTI und Brent in der Makro-Übersicht stimmt wieder. Zuletzt stand dort 0.00 %. Fehlt ein Vortageskurs, zeigt OpenFolio keine Änderung an.

## [0.73.2] — 2026-12-31

### Behoben

- **Import-Vorschau:** Das Ticker-Feld neuer Positionen ist breiter. Bisher war die Endung des Symbols (zum Beispiel `.SW`) neben dem Schild «NEU» abgeschnitten.
- **Import:** Tragen zwei neue Positionen denselben Ticker, behält jede ihren eigenen Typ. Bisher konnte zum Beispiel eine Aktie als ETF angelegt werden.
- **Aktienseite:** Die Dividendenrendite war hundertmal zu hoch, zum Beispiel 32 % statt 0.32 %.
- **Dividende erfassen:** Fehlt bei einer US-Aktie oder einem US-Fonds die ISIN, schlägt OpenFolio 15 % Quellensteuer vor statt des Standardsatzes. Beruht ein Satz nicht auf der ISIN, steht «geschätzt» dabei.
- **Drawdown-Kurve:** Die Kurve unter «Performance → Risiko» zeigt jetzt jeden Tag. Bisher fehlte oft der Tiefpunkt, und sie passte nicht zur Kennzahl «Max Drawdown».
- **Smart Money:** Die Details nennen die Fonds beim Namen statt «[object Object]».
- **Watchlist:** Der Seitentitel nennt keine feste Anzahl Kriterien mehr. Sie hängt von der Aktie ab.

## [0.73.1] — 2026-12-31

### Behoben

- **Import-Vorschau zeigt überall dasselbe Symbol.** Hat OpenFolio beim Import den Handelsplatz angepasst, stand das neue Symbol nur in der Liste der neuen Positionen. Die Tabelle mit den Transaktionen zeigte weiter das alte.

## [0.73.0] — 2026-12-31

### Hinzugefügt

- **Hinweis bei Positionen ohne passenden Kurs.** Die Portfolio-Seite nennt Titel, für deren Symbol es keinen aktuellen Kurs gibt oder deren Kurs in einer anderen Währung ist als die Position. OpenFolio schlägt andere Handelsplätze vor. Mit einem Klick übernimmst du einen davon, danach rechnet OpenFolio Depotwert und Verlauf neu. Findet sich keiner, pflegst du den Kurs selbst.
- **Der Import prüft die Kurse neuer Positionen.** Hat ein Symbol keinen aktuellen Kurs oder einen in der falschen Währung, sucht OpenFolio über die ISIN den passenden Handelsplatz und zeigt die Änderung in der Vorschau. Ohne ISIN schlägt es Alternativen vor, und du wählst. Dafür fragt es die ISIN bei OpenFIGI (`api.openfigi.com`) ab.
- **API:** `GET /portfolio/symbol-issues`, `GET /stock/{ticker}/alternatives` und `POST /import/resolve-symbols`.

### Geändert

- **Ticker-Suche:** Handelsplätze, für die es oft keine Kurse gibt, stehen am Schluss. Die Warnung beim Erfassen einer Transaktion schlägt gleich andere Handelsplätze vor.
- **Mail zu fehlenden Kursen:** Einen Titel ganz ohne Kurs meldet OpenFolio dem Betreiber nur noch einmal statt täglich. Veraltete Kurse und ein Ausfall des Kurs-Feeds stehen weiterhin jeden Tag in der Mail.

### Behoben

- **Swissquote-Import wählt bei Käufen in CHF die Schweizer Börse.** Bisher bestimmte das Land der ISIN die Börse. Ein irischer ETF, gekauft in CHF an der SIX, bekam so das Londoner Symbol. Dessen Kurs in Pfund zählte als Franken, oder es gab gar keinen Kurs. Bestehende Positionen ändert OpenFolio nicht von selbst, der Hinweis auf der Portfolio-Seite nennt sie.
- **Import verwechselt gleiche Kürzel nicht mehr.** Ein Kauf von `CFR` in USD wurde auf eine Position `CFR.SW` in CHF gebucht, obwohl es zwei verschiedene Unternehmen sind. Jetzt müssen ISIN oder Währung zusammenpassen, sonst entsteht eine neue Position.
- **Neues Symbol wirkt sofort.** Änderst du den Yahoo-Ticker einer Position, holt OpenFolio den Kurs gleich und rechnet auch den bisherigen Verlauf neu.

## [0.72.2] — 2026-12-30

### Behoben

- **Einstufung der Makro-Indikatoren am Desktop vollständig lesbar.** Die Spalte war zu schmal: «Stark überbewertet» wurde abgeschnitten, und der historische Durchschnitt daneben fehlte ganz.
- **Shiller PE erholt sich schneller von falschen Quelldaten.** Liefert die Quelle einen unsinnigen S&P-Stand, zeigt OpenFolio den letzten gespeicherten Wert. Nach einer Korrektur der Quelle konnte es bis zu 12 Stunden dauern, bis der neue Wert erschien. Jetzt sind es höchstens rund 15 Minuten.

## [0.72.1] — 2026-12-30

### Geändert

- **Shiller PE aus den Daten von Robert Shiller statt von multpl.com.** OpenFolio liest den Monatswert neu aus dem öffentlichen [Datensatz von DataHub](https://github.com/datasets/s-and-p-500) und rechnet ihn mit dem aktuellen S&P-Kurs um. Der Wert kann leicht vom früheren abweichen. Wer ausgehende Verbindungen einschränkt, gibt `raw.githubusercontent.com` frei.

### Behoben

- **Shiller PE bleibt bei einem Ausfall der Quelle sichtbar.** Bisher zeigte die Karte «Keine Daten», und die Bewertungsampel konnte eine Stufe zu mild ausfallen. Jetzt gilt bis zu 35 Tage lang der letzte gespeicherte Wert, mit Datum. Dasselbe gilt, wenn die Quelle unsinnige Zahlen liefert. In der API tragen Shiller-Werte dafür die Felder `as_of` und `is_fallback`.

## [0.72.0] — 2026-12-30

### Geändert

- **Uptime Kuma auf Version 2 (2.5.13).** Die Linie 1.x bekommt keine Fixes mehr; 1.23.17 war ihr letztes Release und schloss eine Lücke in den Benachrichtigungsvorlagen (GHSA-vffh-c9pq-4crh). Version 2 baut beim ersten Start die Datenbank von Kuma um. Das kann bei vielen Monitoren und langer Historie Minuten bis Stunden dauern und darf nicht unterbrochen werden. Ein Zurück auf 1.x ist nicht vorgesehen. **Wer Kuma mit eigenen Monitoren nutzt:** Vor dem Update Kuma stoppen (`docker compose stop uptime-kuma`) und das Volume `uptime_kuma_data` sichern. Danach `docker compose up -d uptime-kuma` und den Umbau mit `docker compose logs -f uptime-kuma` verfolgen. Details: [Migration From v1 To v2](https://github.com/louislam/uptime-kuma/wiki/Migration-From-v1-To-v2).

### Hinzugefügt

- **Warnung bei Titeln ohne aktuellen Kurs.** Die Ticker-Suche bietet auch Handelsplätze an, für die es kaum Kurse gibt. Wählst du beim Erfassen einer Transaktion ein solches Symbol, zeigt der Dialog jetzt eine Warnung. Die Prüfung steht auch in der API bereit: `GET /api/v1/external/stock/{ticker}/price-check`.

### Behoben

- **Sofort ein Kurs für neue Positionen aus Transaktionen und Orders.** Legte eine Transaktion oder eine ausgeführte Order eine neue Position an, blieb sie bis zum nächsten Abruf ohne Kurs, und die Kurshistorie fehlte. OpenFolio holt beides jetzt sofort.
- **«Testen» im Bearbeiten-Dialog erkennt Titel ohne aktuellen Kurs.** Der Knopf meldete auch dann Erfolg, wenn der letzte Kurs Wochen alt war. Er prüft jetzt dasselbe wie der laufende Abruf.
- **Pence-Kurse werden bei jeder Bewertung in Pfund umgerechnet.** Bisher galt das nur für Ticker mit der Endung .L und nicht für den Knopf «Testen». Er konnte deshalb für bis zu 15 Minuten einen 100-fach zu hohen Kurs ablegen, und Pence-Titel an anderen britischen Handelsplätzen wie SHELL.XC oder SHEP.AQ waren dauerhaft 100-fach zu hoch bewertet. Bereits gespeicherte Pence-Kurse solcher Titel rechnet der nächste Abruf um. Falsche Werte in der bisherigen Vermögenshistorie verschwinden erst nach einer Neuberechnung. Hast du für einen solchen Titel einen Alarm, einen Stop-Loss oder ein Limit in Pence gesetzt, trage den Wert neu in Pfund ein.
- **Kein Vorschlag mehr für Ticker, die schon eine Börsenendung haben.** Bei Titeln in GBP oder CAD hängte der Bearbeiten-Dialog .L oder .TO auch an Ticker wie SHELL.XC und schlug so ein Symbol vor, das es nicht gibt.
- **Mail zu Kursproblemen unterscheidet zwei Fälle.** Die Mail an den Betreiber trennt jetzt Titel mit veraltetem Kurs von Titeln, für die gar kein Kurs gespeichert ist.
- **SARON nicht mehr jede Woche als «veraltet» markiert.** Die SNB veröffentlicht den Satz einmal pro Woche mit Werten bis zum Freitag davor. Die Karte bei den Immobilien warnte schon nach 7 Tagen und zeigte den Hinweis deshalb jedes Wochenende. Sie warnt jetzt erst nach 14 Tagen, also wenn eine Veröffentlichung der SNB fehlt. Der Zinssatz selbst war nie betroffen.

## [0.71.3] — 2026-11-27

### Geändert

- **Hilfe-Link der App.** Der Link zum Hilfe-Center führt jetzt zu openfolio.ch/hilfe, denn die Website läuft auf openfolio.ch.
- **Dokumentation.** SECURITY.md und die API-Dokumentation nennen cloud.openfolio.ch als öffentliche Instanz.

### Behoben

- **Monats-Job nicht mehr fälschlich überfällig.** Der Worker leitete die Frist eines Jobs aus dem Abstand der nächsten zwei Läufe ab. Beim Monats-Job waren das im Januar 28 Tage, der Job ist aber erst nach 31 Tagen wieder fällig und galt darum Ende Januar zwei Tage lang als überfällig. Die Frist deckt jetzt den längsten Abstand zwischen zwei Läufen.

## [0.71.2] — 2026-11-27

### Hinzugefügt

- **Hilfe-Artikel zur Installation auf dem Smartphone.** Die Hilfe erklärt jetzt, wie du OpenFolio auf iPhone und Android als Web-App auf den Startbildschirm legst.

### Behoben

- **Aktionsmenü in der Administration.** Das Menü eines Nutzers öffnete immer nach unten. Bei Nutzern weit unten in der Liste lagen die letzten Einträge unter dem Bildschirmrand, auf dem Handy schon beim zweiten Nutzer. Das Menü öffnet jetzt nach oben, wenn es unten nicht passt.
- **Keine Fehlmeldung mehr für Jobs, die noch nicht fällig waren.** Der Worker meldete nach einer Stunde Laufzeit jeden Job ohne Lauf als «never_ran», auch Wochen- und Monats-Jobs. Die Frist richtet sich jetzt nach dem Intervall des Jobs.

## [0.71.1] — 2026-11-27

### Behoben

- **Makro-Indikatoren auf dem Handy.** Im Marktklima schnitt die Zeile eines Indikators den Durchschnittswert ab, zum Beispiel «(⌀ 120%)» beim Buffett Indicator. Unter 768 px stehen Status und Durchschnitt jetzt untereinander. Auf dem Desktop bleibt die Zeile gleich.

## [0.71.0] — 2026-11-27

### Hinzugefügt

- **Volle Funktionen auf dem Handy.** Unter 768 px Breite zeigen Portfolio, Performance, Marktklima, Watchlist und die Detailseite oben eine kompakte Übersicht. Alle weiteren Bereiche stehen darunter als aufklappbare Abschnitte. Ein Abschnitt lädt seine Daten erst, wenn du ihn öffnest. Das spart Datenvolumen und Ladezeit.
- **Tabellen als Kartenlisten.** Auf dem Handy erscheinen Tabellen als Karten, eine pro Zeile. Du musst nicht mehr seitlich wischen.
- **Positionen auf dem Handy verwalten.** Der Knopf mit den drei Punkten an jeder Positionskarte öffnet ein Aktionsblatt: Kaufen, Verkaufen, Dividende, Stop-Loss, Bearbeiten und Löschen.
- **Filter einklappen.** Die Filter von Smart Money und EPS-Scanner lassen sich einklappen. Die Liste bekommt so mehr Platz.
- **Suche über die Seite «Mehr».** Auf dem Handy erreichst du die Suche über die Seite «Mehr».

### Geändert

- **Dialoge passen auf den Bildschirm.** Dialoge sind auf die sichtbare Höhe begrenzt und scrollen selbst. Der Import öffnet auf dem Handy im Vollbild.
- **Eingabefelder und Tippziele.** Eingabefelder haben auf Touch-Geräten 16 px Schrift. Der Browser zoomt dann beim Tippen nicht mehr in die Seite. Tippziele sind mindestens 36 px hoch.

### Behoben

- **Handys im Querformat.** Die Regeln für kleine Bildschirme gelten jetzt auch, wenn du das Handy quer hältst.
- **Allokations-Diagramme auf Touch-Tablets.** Die Positionsliste der Diagramme bedient sich jetzt auch ohne Maus.
- **Nutzerliste in der Administration.** Die Liste lädt nur noch den Zweig, der zur Bildschirmgrösse passt.
- **Stop-Loss-Zustand auf dem Handy.** Der Zustand steht jetzt als Text da und nicht nur als Farbe.

## [0.70.0] — 2026-11-26

### Hinzugefügt

- **Neue Backup-Codes erzeugen.** Im Tab «Konto & Sicherheit» erzeugt der Button «Neue Backup-Codes erzeugen» 8 neue Codes. Die App verlangt dafür den Code aus der Authenticator-App. Die bisherigen Codes sind danach ungültig. Der Server bot die Funktion schon an, die Oberfläche nicht: Wer seine Codes verbraucht hatte, bekam keine neuen.

### Entfernt

- **Report-Vault und Trade-Journal entfallen.** Die Seite «Report-Vault» (Markdown-Briefe, Suche, PDF-Export) und die Karte «Trade-Journal» auf der Seite «Performance» sind weg, ebenso die automatische Verknüpfung geplanter Trades mit gebuchten Transaktionen. Das Hilfe-Kapitel «Report-Vault» entfällt. Die Tabelle `reports` bleibt in der Datenbank liegen und wird nicht mehr gelesen; es gibt dazu keine Migration. Das Backend braucht `weasyprint`, `pydyf`, `pillow`, `brotli`, `markdown` und die zugehörigen Systembibliotheken nicht mehr, das Frontend `react-markdown` und `remark-gfm` nicht mehr.
- **Bruch für API-Clients: die `/reports`-Endpunkte der externen API entfallen ersatzlos.** Betroffen sind `GET /reports`, `GET /reports/{report_id}`, `POST /reports`, `POST /reports/prune`, `PATCH /reports/{report_id}`, `DELETE /reports/{report_id}`, `POST /reports/{report_id}/archive` und `POST /reports/{report_id}/unarchive` sowie `GET /analysis/trade-journal`. Sie antworten mit 404. Der Pfad `/api/v1/external` bleibt gleich. Clients, die Briefe hochladen oder lesen, müssen diese Aufrufe entfernen. Die internen Routen `/api/reports` und `/api/analysis/trade-journal` der Oberfläche entfallen ebenfalls.

### Behoben

- **Kein Kursabruf mehr für Cash und Vorsorge.** Die Portfolio-Übersicht fragte den Kursanbieter auch nach Cash- und Vorsorge-Konten, deren Ticker ein Konto-Label ist (zum Beispiel `PENSION_3A`). Der Abruf schlug fehl und schrieb Fehlerzeilen ins Log. Die Übersicht lädt für diese Konten jetzt weder Kursreihe noch MA-Status und MRS. Die angezeigten Werte ändern sich nicht.
- **Einstellungen auf dem Handy.** Die Tab-Navigation der Einstellungen nahm auf schmalen Bildschirmen mehr als die Hälfte der Breite ein, für den Inhalt blieben rund 70 px. Unter 768 px steht sie jetzt als wischbare Zeile über dem Inhalt. Auf dem Desktop bleibt sie links.
- **Anmeldung mit Backup-Code.** Das Feld «Backup-Code» im Login nahm nur 9 Zeichen an, ein Code hat 17 (`XXXXXXXX-XXXXXXXX`). Die Anmeldung mit Backup-Code war deshalb nicht möglich. Das Feld nimmt jetzt den ganzen Code an und setzt den Bindestrich selbst. Der Server erkennt einen Backup-Code auch in Kleinbuchstaben, ohne Bindestrich oder mit Leerzeichen. Bestehende Codes bleiben gültig.
- **Passwortregeln auf «Passwort ändern» und «Neues Passwort setzen».** Die zwei Seiten zeigten 8 Zeichen, Grossbuchstabe und Zahl und gaben den Button danach frei. Der Server verlangt 12 Zeichen, Gross- und Kleinbuchstabe, Zahl und Sonderzeichen. Die Seiten zeigen jetzt dieselben Regeln wie die Registrierung.
- **Button «MFA neu einrichten» entfernt.** Der Button erschien bei aktiver Zwei-Faktor-Authentifizierung, der Server lehnte ihn mit «MFA bereits aktiviert» ab.
- **Text im Tab «API-Tokens».** Der Tab nannte die API «read-only» und beschrieb den Schreibzugriff als «Notizen und Alarme». Er beschreibt jetzt den Schreibzugriff wie `docs/EXTERNAL_API.md`.

## [0.69.0] — 2026-11-23

### Hinzugefügt

- **Betreiber verlinken ihre eigenen Rechtsseiten.** Die neuen Variablen `LEGAL_TERMS_URL`, `LEGAL_PRIVACY_URL` und `LEGAL_IMPRINT_URL` nehmen je eine `https://`-Adresse auf. Die Seiten `/nutzungsbedingungen`, `/datenschutz` und `/impressum` leiten dorthin weiter. Mit `LEGAL_TERMS_URL` verlangt die Registrierung die Zustimmung zu den AGB, auch im Backend.

### Geändert

- **Die App zeigt keine fremden AGB und kein fremdes Impressum mehr.** Bisher enthielt sie die AGB eines «Managed Hosting»-Angebots und dessen Betreiberdaten, auch auf selbst gehosteten Instanzen. Ohne die neuen Variablen zeigen die drei Seiten jetzt neutrale Texte.
- **Eine ungültige Adresse in `LEGAL_*_URL` bricht den Start ab.** Erlaubt sind nur `https://`-Adressen mit Host. Eine leere Variable ist erlaubt.

### Behoben

- **Ein Import ausserhalb der Handelszeiten zeigt sofort Kurse.** Wer abends oder am Wochenende importierte, sah bis zum nächsten Morgen ein Depot ohne Kurse, ohne Performance und mit dem Ticker statt des Namens. Der Import holt jetzt im Hintergrund Kurse, Namen und Kurshistorie der neuen Positionen, mit einem einzigen Sammelabruf.
- **Der wöchentliche Stale-Check der Branchen meldet nur noch echte Umbenennungen.** Einige Industries haben bei TradingView keine Aggregat-Zeile, zum Beispiel «General Government» für die TVA-Anleihen `TVE` und `TVC`. Der Check meldete sie jede Woche per Mail, obwohl niemand etwas tun konnte. Jetzt stehen sie nur im Log.

## [0.68.1] — 2026-11-21

### Behoben

- **Die Karte «Performance-Verlauf» zeichnet ihre Kurven wieder sofort.** Bisher blendete sie die Linien mit einer Animation ein. In manchen Browsern, zum Beispiel in einem Tab im Hintergrund, blieb die Karte dabei ohne Kurven und zeigte nur die Achsen.
- **Der Seitenkopf überlappt auf dem Handy nicht mehr.** Der Knopf «Neu berechnen» zeigt auf schmalen Bildschirmen nur sein Symbol. Ein langer Seitentitel wird gekürzt.
- **Der Portfolio-Export in den Einstellungen lädt wieder.** Der Knopf rief eine Adresse auf, die es nicht gibt, und meldete «Export fehlgeschlagen».
- **ETF-Durchsicht für `EIMI.L` und `SWDA.L` lädt wieder.** Die britische iShares-Seite liefert unter der bisherigen Adresse seit ihrem Umbau eine HTML-Seite statt der Holdings-Liste. Die Durchsicht blieb darum auf dem Stand vom Juni stehen. Beide Fonds laden jetzt über die Schweizer iShares-Seite (gleicher Fonds, gleiche ISIN).

## [0.68.0] — 2026-11-20

Ergebnis eines vollständigen Reviews mit Schwerpunkt Sicherheit und Performance (13.11.2026).
Die Befund-IDs in Klammern verweisen auf den internen Review-Bericht.

### Sicherheit

- **Kurse anderer Nutzer liessen sich überschreiben.** Eine Position mit `coingecko_id` und
  einem frei gewählten Ticker schrieb den Krypto-Kurs unter diesem Ticker in den gemeinsamen
  Kurs-Cache und in `current_price` aller Positionen mit demselben Ticker. Krypto-Kurse liegen
  jetzt unter `CG:<coingecko_id>`, eine `coingecko_id` ist nur noch beim Typ Krypto erlaubt, und
  das Kurs-Update trifft nur noch Positionen mit dem passenden Schlüssel (K019, K017, K101).
- **Rate-Limits zählten je URL statt je Route.** Jeder neue Wert eines Pfadparameters bekam ein
  eigenes Budget. Der Limiter zählt jetzt je Route, Routen ohne eigenes Limit erhalten ein
  Default-Limit, und die externe API zählt je Nutzer des API-Keys (X02, K032, K099).
- **Die Client-IP war über `X-Forwarded-For` wählbar**, wenn ein Proxy den Header nur anhängt.
  Das Backend nimmt jetzt den Eintrag des letzten vertrauten Proxys (`TRUSTED_PROXY_HOPS`) und
  kürzt IPv6-Adressen für das Limit auf /64 (K018, K103).
- **Unbekannte Pfade erzeugten unbegrenzt Prometheus-Zeitreihen.** Sie tragen jetzt das feste
  Label `unmatched` (K020).
- **Eingaben ohne Grenzen konnten einen Backend-Prozess anhalten.** Buchungsdaten gelten von
  01.01.1970 bis morgen, Kaufdaten ab 1900, das Enddatum der Historie wird auf heute geklemmt,
  Ticker folgen einem Muster, der Import ist auf 20 000 Zeilen und 10 Fremdwährungen je Datei
  begrenzt und hält die Limits je Nutzer ein (K006, K029, K023, K010, K025, K026, K014).
- **Abhängigkeiten mit bekannten Lücken angehoben:** `brotli` 1.2.1, `pillow` 13.0.0,
  `weasyprint` 70.0, `curl_cffi` 0.17.0, `urllib3` 2.8.0, `certifi` 2026.10.23, `pyjwt` 2.15.1,
  `cryptography` 50.0.2. Bestehende Tokens und verschlüsselte Werte bleiben gültig. Die ntfy-Antwort
  wird nicht mehr gelesen, der PDF-Export nimmt nur noch PNG- und JPEG-Bilder an und rendert in
  einem Kindprozess mit Zeit- und Speichergrenze (K030, K031, X06, X26, K027).
- **Zweiter Faktor:** fünf Fehlversuche sperren TOTP und Backup-Codes des Kontos 15 Minuten, ein
  TOTP-Code gilt nur einmal, Backup-Codes werden atomar entwertet (K089, K165).
- **Einladungscodes** haben 96 statt 16 Bit Zufall. Bestehende Codes gelten weiter, siehe
  «Betrieb» (K088).
- **Passwort-Reset** läuft immer über das SMTP des Betreibers und nicht mehr über ein vom Konto
  gesetztes SMTP (K090). SMTP-Server der Nutzer werden an die geprüfte IP gebunden; interne
  Ziele gibt der Betreiber über `SMTP_ALLOWED_PRIVATE_HOSTS` frei (K092, K003).
- **Der Start befördert kein bestehendes Konto mehr zum Admin.** Gehört `ADMIN_EMAIL` schon zu
  einem Konto, legt der Start nichts an und schreibt eine Warnung ins Log. Das letzte aktive
  Admin-Konto lässt sich nicht mehr löschen. Solange ein aktiver Admin existiert, wertet der
  Start `ADMIN_EMAIL` und `ADMIN_PASSWORD` nicht aus; der Weg bei verlorenem Admin-Zugang steht
  im README, «Admin-Zugang verloren». `init.sh` meldet, wenn es die Eingabe nicht verwendet hat
  (K091).
- Die Client-IP aus `X-Forwarded-For` trägt keine IPv6-Zone mehr. Eine lange Zone führte beim
  Login zu einem Fehler 500.
- **Daten anderer Nutzer in geteilten Antworten:** Sektor-Holdings markieren nur noch eigene
  Bestände und Watchlists (K093). Globale Jobs nutzen einen System-Key oder den Key eines
  Admin-Kontos statt den Key eines beliebigen Nutzers (K095). API-Keys werden in Logs maskiert
  (K096). Preis-Alarm-Mails gehen an den Nutzer statt an die Betreiber-Adresse (K035).
  HTML-Mails escapen Ticker und Namen (K102, K153, K170, K172).
- Weitere Härtungen: Logout widerruft die Sitzung auch mit abgelaufenem Access-Token (K151),
  Notizen zu Pending Orders werden verschlüsselt (K162), Anfragen mit `Transfer-Encoding`
  erhalten 411 (K164), die CSP erlaubt Bilder nur noch von bekannten Quellen (K168).

### Behoben

- **Eine Transaktion zu bearbeiten überschrieb FX-Kurs und Total.** Der Dialog lud beim Öffnen
  den Tageskurs und rechnete das Total neu, auch wenn nur eine Notiz geändert wurde. Er sendet
  jetzt nur geänderte Felder (GF01).
- **Der Kauf-Dialog im Portfolio buchte Fremdwährungen mit Kurs 1.0.** Er lädt jetzt den Kurs
  der Positionswährung (GF03).
- **Buchungen mit heutigem Datum fehlten als Cashflow in den Snapshots**, wenn der Tages-Snapshot
  schon geschrieben war. Der heutige Snapshot wird nach der Buchung neu geschrieben (K001).
- Der Snapshot-Regen bricht ab, statt die Historie mit Einstandswerten zu überschreiben, wenn
  Yahoo keine Kurse liefert (K079).
- **Der Worker überschrieb von Hand gepflegte Kurse.** Ein Kurs gilt als von Hand gepflegt, wenn
  `pricing_mode` und `price_source` beide `manual` sind. Der Worker lädt und schreibt ihn dann
  nicht mehr, und Snapshot und Summary bewerten die Position gleich. Wer den Modus auf `manual`
  stellt, erhält die Preisquelle `manual` dazu. Positionen mit Modus `manual` und einer anderen
  Preisquelle laden ihren Kurs weiter wie bisher: so stehen frühere Cash-Konten, die als Anleihe
  oder ETF geführt werden. Der Bearbeiten-Dialog zeigt dafür einen Hinweis. Edelmetall und
  Krypto mit `coingecko_id` behalten immer ihre eigene Kursquelle (K109).
- **Jahres- und YTD-Rendite zählten Buchungen an Tagen ohne Snapshot doppelt.** Der Snapshot des
  nächsten Tages trägt solche Buchungen nach (Kauf am Wochenende, ausgefallener Lauf). Die
  XIRR-Rechnung zählte sie am Buchungsdatum und ein zweites Mal im Snapshot. Sie zählen jetzt
  einmal. Die Definition der Rendite ändert sich nicht; betroffene Jahreswerte ändern sich auf
  den richtigen Wert.
- Import: Regeln mit Quelle greifen (K045), `is_active` stimmt nach dem Import (K043), Dateien
  mit UTF-8-BOM und cp1252 werden richtig gelesen (K113, X13), Dividenden in Fremdwährung behalten
  ihren Betrag (X15), paralleles Bestätigen verdoppelt keine Buchungen (K048), IBKR-Symbole mit
  Leerzeichen wie «BRK B» werden angenommen.
- Report-Filter nach Datum, Alarme mit Zeitzone und elf Schreibrouten der externen API
  antworteten mit 500 statt 422 (K122, K110, K111, K112, K149).
- Der Ticker-Lookup wirft kein 500 mehr, wenn derselbe Ticker in zwei Positionen liegt (K036).
  Dividenden lassen sich nicht mehr doppelt bestätigen (K037).
- JPY-Kurse verlieren keine Stellen mehr: `price_cache` speichert acht Nachkommastellen (K049).
- Alarme: Ablaufdatum wird ausgewertet (K114), der Regel-Digest enthält Warnungen (K047), die
  zweite Sammel-Push eines Tages geht durch (K046), Preis-Alarme lesen den Kurs der Position (X09).
- Datenquellen: Form-4-Abruf lädt das XML statt der Ansicht (X21), OpenFIGI-Ausfälle werden nicht
  mehr 30 Tage als «unauflösbar» gecacht (K055), ETF-Holdings mit mehr als 3640 Zeilen lassen sich
  speichern (K054), Börsen-Suffixe für Schweizer und europäische Titel in ETF-Holdings (GS03).
- Frontend: Seitenwechsel zeigt keine Daten des vorherigen Titels mehr (K050), die Sitzung endet
  nur noch bei 401 (K075), Transaktions-Kacheln summieren über den ganzen Filter (K119).

### Performance

- bcrypt, DNS-Auflösung, CSV-Parsing und die Tagesschleifen von Historie und Snapshot-Regen
  laufen nicht mehr im Event-Loop (K002, K003, K010, K007).
- Der EPS-Scanner lädt nur noch die jüngsten Quartale je Ticker statt der ganzen Tabelle (K004).
- Yahoo-Abrufe: eigener Thread-Pool, Negativ-Caches, geteilte Abrufe bei gleichzeitigen Anfragen,
  blockweiser Kursabruf im Worker mit Frist (K059, K009, K008, K058, K071).
- Die Portfolio-Summary kommt für lesende Routen aus dem Cache; Cache-Schlüssel tragen eine
  Versionsmarke, die jede Buchung erneuert (K060, K039). Kurs-Schlüssel werden gebündelt gelesen
  (K125).
- Frontend: geteilte Requests, kein Polling in versteckten Tabs, paginierte Import-Vorschau
  (K068, K067, K069, K066).

### Geändert

- Externe API: Lese-Routen mit Ticker oder ID im Pfad erlauben 120 Aufrufe je Minute, teure
  Aktionen die Werte der Oberfläche. `POST /screening/scan` und der Snapshot-Regen antworten mit
  409, wenn schon ein Lauf läuft. Die Transaktionsliste trägt das Feld `summary`. Einzelheiten in
  `docs/EXTERNAL_API.md`.
- Der nginx im Frontend-Container begrenzt `/api/` je Client-IP mit 300 Aufrufen je Minute statt
  mit 60 für alle gemeinsam (K097).
- Datenbank: Migrationen 100 bis 102 (breitere Spalten in `price_cache`, fehlende Indizes,
  CHECK-Constraints auch für Neuinstallationen, sechs neue Aktionen im Audit-Log) (K049, K127,
  K132, K078, K160).

### Betrieb

- **Vor dem Update prüfen:** Positionen mit `coingecko_id` und einem anderen Typ als `crypto`
  bepreist der Worker neu über Yahoo mit ihrem Ticker. Die Abfrage
  `SELECT id, ticker, type, coingecko_id FROM positions WHERE coingecko_id IS NOT NULL AND
  coingecko_id <> '' AND type <> 'crypto';` zeigt sie. Stelle Treffer auf den Typ `crypto` oder
  entferne die ID und prüfe den Yahoo-Ticker.
- **Vor dem Update prüfen:** Positionen, bei denen `pricing_mode` und `price_source` schon
  beide `manual` sind, verlieren den Kurs des Workers. Ihr Kurs bleibt auf dem letzten
  geladenen Wert stehen, und der nächste Snapshot-Regen bewertet ihre ganze Historie damit.
  Die Abfrage `SELECT id, user_id, ticker, type, current_price FROM positions WHERE is_active
  AND pricing_mode = 'manual' AND price_source = 'manual' AND gold_org = false AND type IN
  ('stock', 'etf', 'bond', 'crypto', 'commodity') AND NOT (type = 'crypto' AND coingecko_id IS
  NOT NULL AND coingecko_id <> '');` zeigt sie. Ist der Handkurs nicht gewollt, stelle
  `price_source` vor dem Update auf `yahoo`.
- **Nach dem Update prüfen:** Die Sitzungsliste in den Einstellungen zeigt die eigene IP. Steht
  dort `127.0.0.1` oder die Adresse eines Proxys, stimmt `X-Forwarded-For` nicht: siehe README,
  «Deployment hinter Reverse Proxy». Massgebend ist die Sitzungsliste. Das Backend warnt im Log
  nur in einem Fall: Loopback-Adresse bei direktem Weg zu Port 8000.
- **Nach dem Update prüfen:** `SELECT email, is_active, last_login_at FROM users WHERE is_admin;`
  Frühere Versionen legten bei jedem Start ein Admin-Konto mit `ADMIN_EMAIL` und
  `ADMIN_PASSWORD` an, sobald die Adresse frei war. Sperre oder lösche Admin-Konten, die du
  nicht kennst.
- **Einladungscodes im alten Format** `OPEN-FO-<Jahr>-<4 Hex>` lassen sich durchprobieren. Lösche
  offene alte Codes im Admin-Bereich und stelle neue aus.
- Neue Umgebungsvariablen, alle optional: `TRUSTED_PROXY_HOPS` (Default 1),
  `FMP_SYSTEM_API_KEY`, `FRED_SYSTEM_API_KEY`, `SMTP_ALLOWED_PRIVATE_HOSTS`,
  `LEGACY_NULL_KEY_ENABLED` (Default true), `DB_STATEMENT_TIMEOUT_MS` (Default 0).
- Nach dem Update einmal ausführen: `backend/scripts/vr11_cleanup_crypto_price_cache.py`
  (schlüsselt alte Krypto-Zeilen in `price_cache` um) und
  `backend/scripts/vr11_reencrypt_legacy_fields.py` (zählt Werte am alten Null-Schlüssel). Beide
  laufen ohne `--apply` als Dry-Run.
- Neues Volume `import_uploads` für Backend und Worker. `scripts/prod_deploy.sh` wartet auf den
  Healthcheck statt feste 8 Sekunden und hat einen funktionierenden Rollback-Befehl (K083, X24).
  Die Stage-Anonymisierung deckt alle Freitext-Spalten ab und bricht bei Fehlern ab (K106, K107).

## [0.67.2] — 2026-08-21

### Behoben

- **Der Kursverlauf von Kryptowährungen zeigte einen Spread statt den Kurs.** Ticker
  im yfinance-Format (`BTC-USD`) wurden unverändert an TradingView gereicht, das den
  Bindestrich als Subtraktion liest: gechartet wurde der Bitcoin-Trust **minus** dem
  Dollar-Index, weshalb die Preisskala negative Werte um −53 statt den BTC-Kurs
  anzeigte. Krypto-Paare werden jetzt auf ein explizites Börsensymbol abgebildet
  (`CRYPTO:BTCUSD`, Stablecoin- und Cross-Paare auf Binance, EUR/GBP auf Coinbase).
  Dieselbe Fehlklasse traf Klasse-B-Aktien (`BRK-B`), die nun als `BRK.B` gechartet
  werden; Konto-Label wie `CASH-CHF` bleiben unangetastet.

- **Fünf Erklär-Tooltips blieben still leer.** Die Kennzahlen Sharpe-, Sortino- und
  Calmar-Ratio werden in der UI mit Leerzeichen angefragt, im Glossar stehen sie mit
  Bindestrich — der Lookup verglich exakt und fand nichts, ohne Fehlermeldung. Der
  Lookup behandelt Bindestrich und Leerzeichen jetzt gleich. Zusätzlich fehlten die
  Einträge zu **Tracking Error** und **HHI** (Konzentrationsmass) ganz; beide sind
  nun erklärt. Ein Test prüft ab sofort, dass jeder in der Oberfläche verwendete
  Begriff im Glossar auflösbar ist.

### Geändert

- Dokumentation der ausgedünnten Verlaufsreihe präzisiert: die beiden
  Fehlerklassen sind spiegelbildlich. Beim Höchststand eines Teilzeitraums ist
  das **Datum** unbegrenzt falsch und der Wert fast richtig; an einer
  Stichtagsgrenze ist das Datum fast richtig und der **Wert** deutlich falsch —
  1.80 Prozentpunkte bei Q1 2026, obwohl beide Ränder nur je einen Tag
  danebenliegen, weil sich die Randfehler gleichgerichtet multiplizieren. Die
  frühere Formulierung legte nahe, der Fehler skaliere mit der Datumslücke.

## [0.67.1] — 2026-08-01

### Geändert

- **Genauer dokumentiert, was der ausgedünnte Verlauf leistet und was nicht.** Die
  bisherige Zusage „bis zu vier Tage daneben" galt nur für Stichtagswerte. Sucht
  man dagegen den Höchststand eines *Teilzeitraums*, ist der Datumsfehler nicht
  begrenzt: fällt der wahre Spitzentag zwischen zwei Rasterpunkte, gewinnt
  irgendein anderer Tag des Zeitraums. Über 14 Quartale gemessen weichen 9 ab,
  im schlimmsten Fall um 72 Tage — bei 0.76 Indexpunkten Wertunterschied. Die
  Höhe bleibt also plausibel, während das Datum frei wandert. Ausserdem
  dokumentiert: ein Höchststand-Datum ist ohne die Angabe, auf welcher Reihe es
  gemessen wurde, nicht verwendbar — der rohe Wert wächst mit jeder Einzahlung
  mit, der bereinigte Index nicht. Auf diesem Portfolio liegt das Allzeithoch
  je nach Reihe im Juli 2026 oder im August 2025.

## [0.67.0] — 2026-08-01

### Behoben

- **Der ausgedünnte Verlauf datierte Hoch- und Tiefpunkte falsch.** Bei
  Zeiträumen über einem Jahr wird der Verlauf auf ein Fünf-Tage-Raster
  ausgedünnt — und traf den tatsächlichen Höchststand damit nur zufällig. Der
  Fehler verteilte sich ungünstig: die Höhe überlebte (die Nachbartage liegen
  nah), das Datum nicht. Konkret wurde ein Allzeithoch vom 13.08.2025 als
  06.10.2025 ausgewiesen — 54 Tage daneben bei 0.01 % Wertunterschied, also
  ohne dass die Zahl daneben auffällig gewesen wäre. Wer damit einen
  Höchststand datiert (etwa für eine Drawdown-Bremse), las ein falsches Datum.
  Der höchste und der tiefste Punkt bleiben jetzt immer erhalten. Für einzelne Rückgangs-Episoden (Hoch bis Tief und zurück) gilt das nicht — dafür ist weiterhin die volle Tagesreihe nötig, die `/performance/drawdown` ohnehin serverseitig benutzt.

## [0.66.0] — 2026-08-01

### Behoben

- **Die „Max"-Ansicht des Verlaufs erfand 23 Jahre Geschichte.** `period=all`
  begann nicht beim ersten echten Geschäft, sondern im Jahr 2000 — davor lagen
  1713 Punkte mit einem konstanten Portfoliowert von CHF 139'719.13, weil
  Cash- und Vorsorge-Positionen ohne Transaktionshistorie mit ihrem Saldo
  rückwärts bis zum angefragten Startdatum fortgeschrieben wurden. Die
  ausgewiesene Rendite des Zeitraums (3.97 %) war dadurch bedeutungslos. Die
  Verankerung an der echten Inception existierte bereits, war aber an den
  Schalter für die Datenausdünnung gekoppelt und damit nur für den
  Auswertungs-Zugriff aktiv, nicht für die Oberfläche. Der Verlauf beginnt jetzt
  in jedem Fall beim ersten Geschäft — das gilt für **jeden** Zeitraum, dessen
  Start davor liegt, nicht nur „Max", und verschiebt dort auch den
  Benchmark-Vergleich auf denselben Startpunkt. Bei Konten ohne jede
  Transaktion (nur erfasste Salden) dient das Anlagedatum als Anker; liegt der
  angefragte Zeitraum vollständig vor dem ersten Geschäft, kommt eine leere
  Antwort statt einer erfundenen Kurve.

### Hinzugefügt

- `GET /performance/history` weist mit `downsampled` und
  `sample_interval_days` aus, ob die Reihe ausgedünnt ist (ab einem Jahr
  Zeitraum alle fünf Tage). Wer damit eine Quartals- oder Monatsgrenze
  ausrechnet, trifft den Stichtag sonst um bis zu vier Tage — für eine
  Quartalsgrenze ergab das −6.03 % statt −4.24 %.
- `GET /performance/monthly-returns` nennt die verwendeten Verfahren
  (`months_method`, `annual_totals_method`) und die Jahre, in denen ersatzweise
  die Monate verkettet wurden. Monatswerte sind zeitgewichtet, Jahres-Totale
  geldgewichtet — ihre Verkettung ergibt daher nicht das Jahres-Total. Das ist
  so gewollt, war aus der Antwort aber nicht erkennbar und sah nach einem Fehler
  aus.

## [0.65.0] — 2026-08-01

### Behoben

- **Bei kaltem Cache lud jede gleichzeitige Anfrage dieselbe Kursreihe erneut.**
  Ruft die Oberfläche mehrere Buckets parallel ab, traf jeder dieser Aufrufe
  denselben leeren Cache-Eintrag und löste einen eigenen Download aus. Seit der
  Währungsumstellung teilen sich noch mehr Aufrufer dieselben Reihen, weil
  zusätzlich Wechselkurse gezogen werden (`USDCHF=X` für vier der sechs
  Benchmarks). Das ist nicht nur Verschwendung: parallele Kursabfragen sind die
  bekannte Ursache stundenlanger Sperren durch den Datenanbieter. Jetzt lädt
  genau ein Aufruf, die übrigen warten auf dessen Ergebnis. Hängt der ladende
  Aufruf, laden die wartenden nach 30 Sekunden selbst — doppelt laden ist besser
  als hängen.

### Geändert

- `GET /performance/risk-metrics` weist die verwendete Annualisierungs-Frequenz
  jetzt aus (`periods_per_year`); das `method`-Feld behauptete weiterhin
  „252 Handelstage", obwohl die Frequenz seit v0.64.0 aus der Reihe abgeleitet
  wird.

## [0.64.0] — 2026-08-01

### Behoben

- **Risikokennzahlen rechneten ein Jahr als 1.45 Jahre.** Die zugrundeliegende
  Reihe hat Kalendertage (jeder Tag ein Punkt, Wochenenden fortgeschrieben),
  annualisiert wurde aber mit der Handelstags-Konvention 252. Der Exponent lag
  damit bei `252/365 = 0.690`, und jede annualisierte Grösse fiel zu niedrig aus:
  über ein Jahr wurden aus real +19.1 % Benchmark-Rendite gemeldete 12.83 %, aus
  −16.7 % Portfolio-Rendite −11.86 %, aus rund 27.5 % Volatilität 22.87 %.
  Betroffen waren `annualized_return_pct`, `benchmark_annualized_return_pct`,
  Volatilität, Downside-Volatilität, Sharpe, Sortino, Calmar, Information Ratio
  und Tracking Error gleichzeitig. Die Frequenz wird jetzt aus der Reihe
  abgeleitet statt gesetzt — das korrigiert sich auch bei ausgedünnten Reihen
  selbst. Beim Volatilitäts-Teil hebt sich der Wochenend-Effekt dadurch exakt
  auf. Ebenfalls korrigiert: die Trailing-Fenster der Rolling-Returns standen in
  Handelstagen, wurden aber als Index-Abstand in die Kalender-Reihe benutzt —
  „1 Jahr" griff gut acht Monate zurück.
- **Nach jedem Neuberechnen fehlte physisches Edelmetall im Portfolio-Wert.**
  Die Snapshot-Regeneration bewertete nur Positionen mit Transaktionshistorie,
  der tägliche Recorder dagegen alle. Positionen ohne Transaktion — physisches
  Gold aus der Bestandserfassung — fielen dadurch aus der gesamten
  neuberechneten Historie heraus (Prod: rund CHF 52'500, 13 % des Portfolios),
  und der nächste Tagesschnappschuss sprang zurück; beim Sprung-Schutz wurde das
  als Einzahlung verbucht und verfälschte Monatsrendite und XIRR. Beide Pfade
  zählen jetzt dieselben Positionen. **Wirkt erst nach einem Neuberechnen.**

## [0.63.0] — 2026-08-01

### Behoben

- **Physisches Edelmetall stand in der Bucket-Historie still.** Positionen ohne
  jede Transaktion — typisch physisches Gold, per Bestandserfassung angelegt —
  wurden mit ihrem **heutigen** Wert als Konstante über die gesamte Historie
  gelegt. Der betroffene Bucket zeigte damit über Monate exakt denselben Betrag
  (Prod: „Hard Money", 213 Tage lang CHF 52'523.19), obwohl der Goldpreis sich
  bewegte. Sie werden jetzt täglich zum historischen Kurs bewertet, wie jede
  andere Position auch; nur die Stückzahl bleibt konstant. Fällt der historische
  Kurs aus, greift weiterhin der heutige Marktwert — als Notnagel statt als
  Regel. **Wirkt erst nach einem Snapshot-Regenerate.**
- **Ein stillstehender Bucket meldete „keine Daten" statt 0 %.** Weil jeder
  Tages-Faktor einer flachen Reihe exakt 1.0 ist, konnte
  `GET /buckets/{id}/benchmark-comparison` „keine Bewegung" nicht von „keine
  Reihe" unterscheiden und lieferte `bucket_return_pct: null` — mitsamt `null`
  im Vergleich zum Benchmark. Ein Bucket ohne Bewegung hat jetzt Rendite 0 %;
  `null` bleibt dem Fall vorbehalten, in dem tatsächlich nichts messbar war
  (leerer Bucket, komplett re-labelte Historie).

## [0.62.0] — 2026-08-01

### Behoben

- **Benchmark-Vergleich verglich CHF gegen Fremdwährung.** Die Rendite eines
  Buckets ist in CHF, die des Benchmarks kam in Notierungswährung (USD für
  `URTH`/`MTUM`/`^GSPC`/`^IXIC`, EUR für `^STOXX50E`) — die Differenz
  `delta_pct` subtrahierte damit zwei verschiedene Währungen voneinander. Der
  Benchmark wird jetzt mit dem FX-Kurs des jeweiligen Stichtags nach CHF
  umgerechnet; das neue Feld `benchmark_return_currency` weist die Währung aus.
  Der Effekt ist nicht kosmetisch: im Fenster 16.05.–30.06.2026 stieg der Dollar
  um 2.99 %, wodurch das Satellite-Delta mit **+2.06 pp** ausgewiesen wurde statt
  mit real **−1.38 pp** — das Vorzeichen der Aussage kippt, aus „schlägt den
  Momentum-Index" wird „liegt dahinter". Beim Core-Bucket schrumpft der Vorsprung
  von +3.38 auf +0.33 pp. Ist die Notierungswährung oder der FX-Kurs nicht
  beschaffbar, liefert der Vergleich `null` statt einer währungsgemischten Zahl.
  **Wer den Effekt clientseitig kompensiert hat, muss die eigene Umrechnung
  entfernen** — sonst wird doppelt konvertiert.
- **Dieselbe Währungsmischung in den monatlichen Benchmark-Returns.**
  `GET /performance/benchmark-returns` lieferte die Monatsreihe in
  Notierungswährung, dargestellt wird sie aber neben den CHF-Monatsrenditen des
  Portfolios. Auch diese Reihe ist jetzt in CHF (neues Feld `currency`); beide
  Konsumenten teilen sich denselben Umrechnungspfad. Der Cache-Schlüssel wurde
  mitumbenannt, sonst hätte der Deploy bis zu 24 Stunden lang weiter die alten
  Zahlen aus dem Cache ausgeliefert.
- **Dieselbe Währungsmischung im Performance-Chart und in den Risikokennzahlen.**
  Die Benchmark-Kurve in `GET /performance/history` — im Chart als „vs. S&P 500"
  neben der CHF-Portfolio-Kurve — stand ebenfalls in Notierungswährung, und
  `GET /performance/risk-metrics` leitet Information Ratio, Tracking Error und
  `benchmark_annualized_return_pct` genau daraus ab. Bei ±3 % Währungsbewegung im
  Fenster verschiebt das die aktive Rendite um rund 3 Prozentpunkte; das
  Vorzeichen der Information Ratio kann kippen. Auch diese Reihe ist jetzt in
  CHF. Ist die Notierungswährung oder der FX-Kurs nicht beschaffbar, entfällt die
  Benchmark-Kurve sichtbar, statt währungsgemischt danebenzustehen. Auch hier
  wurde der Cache-Schlüssel mitumbenannt.

## [0.61.0] — 2026-08-01

### Behoben

- **Bucket-TWR: Verkaufs-Cashflow folgt dem Positionswert.** Die Snapshot-
  Regeneration ordnete Verkaufs-Abflüsse über `Transaction.bucket_id_at_sale`
  zu, den Positions*wert* aber über die aktuelle `Position.bucket_id`. Wichen
  die beiden ab, verrechnete der cashflow-bereinigte Sub-Return
  `(V_t − cf_t)/V_{t−1}` einen Abfluss gegen eine Wertreihe, die ihn nicht
  abbildet — und zerriss die TWR-Kette **beider** betroffener Buckets: der eine
  bekam einen Phantomgewinn, der andere einen spiegelbildlichen Phantomverlust.
  Beobachtet in Prod am 25.06.2026 (ein Verkauf über CHF 9'786): Satellite
  +38.3 %, Core −8.9 % an einem einzigen Tag; über 16.05.–30.06. hob das
  Satellite auf +55.6 % statt rund +15 % und drückte Core auf −4.4 % statt
  +5.4 % — beim Core kippt das Vorzeichen. Cashflow und Wert kommen jetzt aus
  derselben Quelle. Betrifft alle Konsumenten der Bucket-Snapshot-Reihe (Benchmark-
  Vergleich, Monatsrenditen, Drawdown, Perf-Card). `bucket_id_at_sale` bleibt
  unverändert für die Realized-Attribution (`/performance/realized-gains`).
  **Wirkt erst nach einem Snapshot-Regenerate** (Einstellungen → Neu berechnen):
  ein Deploy allein ändert nichts, die falschen Reihen liegen in der Datenbank.
  Der Regen läuft **pro Konto** — auf Mehrbenutzer-Instanzen braucht ihn jedes
  betroffene Konto einzeln, es gibt keinen instanzweiten Lauf.

### Hinzugefügt

- `GET /buckets/{id}/benchmark-comparison` liefert `flow_distorted` +
  `flow_distorted_days`: Selbstauskunft, wenn die Kette einen Tages-Sub-Return
  jenseits ±25 % enthält — dann ist die Zahl nicht belastbar und soll vom
  Konsumenten unterdrückt statt ausgewiesen werden. Netz für Fluss-/Wert-
  Inkonsistenzen jenseits der oben behobenen Ursache.

## [0.60.10] — 2026-07-31

### Behoben

- **Beim Anmelden erschien „Failed to fetch".** Ist der Server nicht erreichbar,
  bekommt der Browser gar keine Antwort — und reichte seinen eigenen englischen
  Text unverändert in die deutsche Oberfläche durch, ohne Hinweis, woran es
  liegt. Netzwerkfehler melden sich jetzt überall in der App verständlich:
  „Server nicht erreichbar. Bitte versuche es in einem Moment erneut."
  beziehungsweise „Keine Internetverbindung." Eine abgelehnte Anmeldung nennt
  weiterhin ihren eigenen Grund — die beiden Fälle werden nicht mehr vermischt.
- **Die Anmeldeseite sah auch ohne Verbindung voll funktionsfähig aus.**
  OpenFolio lässt sich als App installieren und hält die Oberfläche dafür im
  Browser-Cache — die Seite erscheint also selbst dann, wenn der Server gerade
  steht (etwa während eines Updates der eigenen Instanz). Fehlt die
  Internetverbindung, steht das jetzt sichtbar über dem Formular, statt dass die
  Anmeldung erst beim Absenden scheitert.
- **Ein kurzer Verbindungsabbruch meldete dauerhaft ab.** Liess sich die Sitzung
  nicht erneuern, wurde sie bisher auch dann verworfen, wenn der Server bloss
  nicht erreichbar war — ein Update der eigenen Instanz, ein WLAN-Wechsel oder
  Standby genügte für einen Rauswurf. Nur eine echte Absage des Servers beendet
  die Sitzung noch; bei einem Netzwerkfehler bleibt sie bestehen und trägt nach
  dem Reconnect weiter.

## [0.60.9] — 2026-07-30

### Behoben

- **Ein erneuter Import blieb wirkungslos, ohne zu sagen warum.** Wer nach einem
  fehlerhaften Import dieselbe Datei noch einmal einliest, sah nur „N Duplikate"
  — die bereits erfassten Zeilen werden übersprungen, auch wenn dort ein
  falscher Betrag steht. Die Vorschau vergleicht jetzt den Betrag der Datei mit
  dem bereits erfassten und meldet die Abweichung samt Ausweg: „N Zeile(n) sind
  bereits erfasst, dort aber mit einem anderen Betrag (z.B. CHF 0.00 statt
  CHF 500.00) — vermutlich aus einem fehlerhaften Import … zum Korrigieren die
  alten Zeilen löschen und danach neu importieren." Die betroffenen Zeilen sind
  zusätzlich mit „anderer Betrag" markiert.

## [0.60.8] — 2026-07-30

### Behoben

- **Importierte Käufe kamen ohne Betrag herein.** Wenn der Export eines Brokers
  seine Betragsspalte umbenennt, kommen Menge und Kurs an, der Betrag aber nicht
  — die Zeilen landeten mit 0 im Depot, was den Einstandswert der Position auf 0
  zieht und sie mit −100% ausweist. Aufgefallen bei Bitcoin-Käufen. Der Betrag
  wird jetzt aus Menge × Kurs berechnet, wenn er in der Datei fehlt (ein
  vorhandener Betrag des Brokers hat weiterhin Vorrang), und die Vorschau weist
  vor dem Import darauf hin. Das galt für jeden Broker, nicht nur einen.

### Neu

- **Mehrere Transaktionen auf einmal löschen.** In der Transaktionsliste lassen
  sich Zeilen einzeln oder seitenweise auswählen und in einem Zug löschen — mit
  einer Rückfrage für die ganze Auswahl statt einer pro Zeile. Wer einen Import
  zurückbauen musste, klickte sich bisher durch jede Zeile einzeln. Betroffene
  Positionen werden danach neu berechnet.

## [0.60.7] — 2026-07-30

### Behoben

- **Ein Eingabefenster schloss sich beim Markieren mit der Maus.** Wer in einem
  Formular einen Wert markierte — etwa den Saldo eines Cash-Kontos, um ihn zu
  ersetzen oder zu kopieren — und dabei mit der Maus über den Fensterrand
  hinauszog, schloss damit das Fenster und verlor die Eingabe. Ursache: ein
  Klick gilt technisch auch dann als Klick auf den Hintergrund, wenn die
  Maustaste im Formular gedrückt und erst draussen losgelassen wurde. Der
  Hintergrund schliesst jetzt nur noch, wenn der Klick auch dort begonnen hat —
  in allen 26 Dialogen und Auswahlfenstern der App. Klick daneben schliesst
  weiterhin wie gewohnt.

## [0.60.6] — 2026-07-30

### Behoben

- **Ein Konto ohne Stückzahl verschwand durch eine Buchung aus dem Portfolio.**
  Cash- und Vorsorge-Konten führen ihren Bestand als Saldo; die Stückzahl ist
  nur ein Platzhalter und ist bei Konten, die über die Schnittstelle oder ein
  Seed-Skript angelegt wurden, 0. Eine Ein- oder Auszahlung auf so einem Konto
  setzte es auf „inaktiv" — die Vermögensübersicht blendet inaktive Positionen
  aus, das Konto war damit samt Guthaben weg (in der Datenbank blieb der Saldo
  unberührt). Für Cash und Vorsorge entscheidet jetzt der Saldo über die
  Aktivität, nicht die Stückzahl; bei Wertschriften bleibt es dabei, dass ein
  vollständiger Verkauf die Position schliesst.

## [0.60.5] — 2026-07-30

Aus Beta-Feedback entstanden, an den gemeldeten Abläufen reproduziert und
verifiziert.

### Behoben

- **Eine Einzahlung auf ein Konto löschte dessen Saldo.** Wer über das
  Aktionsmenü eines Cash- oder Vorsorge-Kontos eine Einzahlung oder Entnahme
  erfasste, verlor den hinterlegten Saldo: die Buchung trägt keine Stückzahl,
  und die anschliessende Neuberechnung leitete Bestand und Saldo trotzdem aus
  dem Transaktions-Journal ab — Ergebnis 0. Das Konto verschwand damit auch aus
  der Vermögensübersicht. Dasselbe konnte „Neu berechnen" bei jedem Konto
  auslösen, das solche Buchungen trägt. Manuell gepflegte Salden werden jetzt
  nur noch von Käufen und Verkäufen berührt, nie von Ein-/Auszahlungen,
  Dividenden oder Zinsen. **Bitte prüfen, ob ein Konto auf 0 steht** — der Wert
  lässt sich nicht rekonstruieren und muss einmalig neu erfasst werden.
- **„Dividende erfassen" öffnete den Kauf-Dialog.** Bei Aktien, ETFs und
  Anleihen erschien inklusive Kauf-Checkliste und Stop-Loss-Feld der
  Kaufen-Dialog; gebucht wurde eine Dividende, bei der Quellensteuer und Spesen
  zum Betrag addiert statt abgezogen wurden. Der Dialog kennt jetzt alle
  Aktionen aus dem Aktionsmenü: Dividende (Anzahl × Dividende pro Aktie minus
  Quellensteuer ergibt den Nettobetrag), Einzahlung und Entnahme (nur Betrag,
  ohne Stückzahl-Felder).
- **Der Alert-Zähler in der Seitenleiste passte nicht zum Panel.** Beide holten
  die Alerts getrennt, und weggeklickte Meldungen zählte die Seitenleiste weiter
  mit — die Zahl am Portfolio-Eintrag stand damit dauerhaft höher als die Liste
  auf der Seite. Zähler und Panel teilen sich jetzt einen Stand.
- **„Wert aktualisieren" bei Vorsorge-Konten blieb ohne Wirkung.** Der Eintrag
  öffnet jetzt die Bearbeiten-Ansicht, in der der Betrag gepflegt wird.
- **„Fremdwährungs-Beträge korrigieren" hätte erfasste Dividenden verfälscht.**
  Die Korrektur rechnete jeden Fremdwährungs-Eintrag mit Stückzahl und Preis auf
  die Brutto-Konvention um — bei einer Dividende ist der gebuchte Betrag aber
  das Netto. Sie greift jetzt nur noch bei Käufen, Verkäufen und Lieferungen.
- Die Fehlerseite („Etwas ist schiefgelaufen") zeigt die Fehlermeldung jetzt
  ausklappbar an, damit ein Absturz ohne Umweg über die Browser-Konsole
  gemeldet werden kann.

## [0.60.4] — 2026-07-30

### Behoben

- **Der Pocket-Import erzeugte keine einzige Transaktion.** Pocket hat das
  Trennzeichen im CSV-Export von Semikolon auf Komma umgestellt, OpenFolio
  erwartete weiterhin Semikolon. Jede Zeile wurde dadurch zu einer einzigen
  Spalte und fiel als „unbekannt" heraus — gemeldet wurde nur „N unbekannte
  Zeile(n) übersprungen", ohne die Ursache zu nennen. Das Trennzeichen wird jetzt
  pro Datei bestimmt, beide Formate funktionieren. Passt keines von beiden,
  bricht der Import mit einer klaren Meldung ab, statt stillschweigend leer zu
  bleiben. Gefunden von einem Nutzer, der seinen Export zur Verfügung gestellt
  hat.
- **Bitcoin-Netzwerkgebühren aus Pocket-Abhebungen fehlten im Bestand.**
  Abhebungszeilen wurden vollständig verworfen, obwohl sie die Miner-Gebühr in
  BTC tragen. Diese Gebühr ist der einzige Teil einer Abhebung auf die eigene
  Wallet, der den Besitz wirklich verlässt — der Rest wechselt nur den
  Aufbewahrungsort. Ohne sie lag der Bestand in OpenFolio dauerhaft über dem
  tatsächlichen Wallet-Guthaben. Sie wird jetzt als Abgang erfasst, der
  abgehobene Betrag selbst bleibt im Bestand.

### Geändert

- `.gitignore` erfasst lokale Arbeitsverzeichnisse jetzt unabhängig von der
  Gross-/Kleinschreibung und ignoriert CSV-Dateien pauschal, damit Broker-Exporte
  aus Fehlermeldungen nicht versehentlich im öffentlichen Repository landen.

## [0.60.3] — 2026-07-30

### Behoben

- **Sporadisch rote Tests durch nachlaufende Hintergrund-Aufgaben.** Betrifft
  ausschliesslich die Test-Suite, nicht die laufende Anwendung. Mehrere Stellen
  im Code starten Hintergrund-Arbeit, die sich eine eigene Datenbank-Sitzung
  holt — etwa die Snapshot-Regeneration nach einem Recalculate. In den Tests
  lief eine solche Aufgabe in den nächsten Test hinein und arbeitete dort auf
  fremdem Datenbank-Zustand, weil sich die Suite eine einzige Datenbank im
  Arbeitsspeicher teilt. Das Ergebnis war ein gelegentlich roter Test ohne
  erkennbaren Bezug zur Ursache. Die Testumgebung wartet solche Aufgaben jetzt
  ab, bevor sie die Tabellen abräumt — und deckt damit auch künftige
  Hintergrund-Pfade automatisch mit ab. Gemessen: genau ein solcher Pfad über
  die volle Suite, nach der Änderung keiner mehr.

## [0.60.2] — 2026-07-30

### Behoben

- **Das Setup-Skript sperrte sich beim zweiten Lauf aus der eigenen Datenbank
  aus.** Das Datenbank-Volume überlebt jedes `docker compose down` und trägt
  weiterhin das Passwort, mit dem es angelegt wurde — `init.sh` würfelte aber bei
  jedem Durchlauf ein neues `POSTGRES_PASSWORD`. Das Backend kam damit nie wieder
  an seine Daten und startete endlos neu, sichtbar nur als
  `container ... is unhealthy`. Existiert ein Volume und ist die alte `.env`
  lesbar, werden `POSTGRES_PASSWORD` und `ENCRYPTION_KEY` jetzt übernommen. Der
  `ENCRYPTION_KEY` war dabei der gefährlichere Fall: mit einem neuen Schlüssel
  wären alle verschlüsselten Werte (API-Keys, Notizen) still unlesbar geworden,
  ohne dass irgendetwas abstürzt. Ist das Volume vorhanden, die `.env` aber weg,
  benennt das Skript die Lage und bietet das Löschen an — hinter einer
  ausdrücklichen Bestätigung, weil dabei alle Daten verloren gehen.
- **Die abgefragten Ports wurden nicht geprüft.** Kontrolliert wurden nur die
  Vorgabewerte, und das noch vor der Eingabe. Jetzt sind nur Zahlen von 1 bis
  65535 zulässig, Oberflächen- und API-Port müssen verschieden sein (zwei
  Container können sich einen Host-Port nicht teilen), und ein bereits belegter
  Port erfordert eine Bestätigung statt stillschweigend zu scheitern.

## [0.60.1] — 2026-07-30

### Behoben

- **Die Installation unter Windows schlug fehl — mit einer Fehlermeldung, die
  nicht auf die Ursache zeigte.** Dem Repo fehlte eine `.gitattributes`, also
  checkte Git for Windows (dort ist `core.autocrlf=true` Default)
  `backend/entrypoint.sh` mit CRLF-Zeilenenden aus. bash im Linux-Container kann
  die Datei damit nicht einmal mehr parsen (Syntaxfehler bei `do\r` in Zeile 8,
  Exit 2, bevor eine einzige Zeile läuft). Der Backend-Container starb sofort,
  `restart: unless-stopped` startete ihn endlos neu, und Compose meldete nach
  aussen nur `dependency failed to start: container openfolio-backend-1 is
  unhealthy`. Das Repo erzwingt jetzt projektweit LF; zusätzlich entfernt das
  Backend-Image beim Bauen etwaige CR-Zeichen aus `entrypoint.sh`, damit auch
  **bereits geklonte Arbeitskopien wieder bauen** — ohne Re-Clone.
  **Für betroffene Windows-Nutzer:** `git config core.autocrlf false`, dann
  `git rm --cached -r . && git reset --hard`, dann
  `docker compose build --no-cache backend && docker compose up -d`.
  Die `.env` ist nicht versioniert und bleibt dabei unangetastet.
- **Das README verwies nach der Installation auf den falschen Port.** Dort stand
  `http://localhost`, die Oberfläche läuft aber auf Port 5173 (bzw. dem beim
  Setup gewählten `FRONTEND_PORT`).

## [0.60.0] — 2026-07-27

### Geändert

- **Abhängigkeiten durchgängig aktualisiert**, inklusive der Laufzeit-Basis:
  **Python 3.12 → 3.14**, **React 18 → 19**, **Node 20 → 24 (LTS)** im
  Build-Container, Vite 6 → 8, React Router 6 → 8, yfinance 0.2.51 → 1.5.2,
  redis-py 5 → 8, WeasyPrint 62 → 69, dazu rund 30 kleinere Sprünge.
  **Für Self-Hoster:** `docker compose up -d --build` genügt, es sind keine
  manuellen Schritte nötig — die Basis-Images ziehen automatisch nach.
- **`pandas` und `numpy` sind jetzt explizit gepinnt.** Sie kamen bisher nur
  transitiv herein, jeder Rebuild konnte also eine andere Major-Version ziehen —
  unter genau den Berechnungen, auf denen die Korrektheits-Invarianten stehen
  (XIRR, Modified Dietz, cost_basis). Anheben künftig nur mit grünem
  Golden-Master-Test.
- **`cachetools` entfernt** — kein Modul importierte es, kein Paket verlangte es.

### Behoben

- **Inline-Code in Reports wurde als Block gerendert.** Das `inline`-Prop von
  react-markdown gibt es seit v9 nicht mehr; es war seither immer `undefined`,
  wodurch jeder Inline-Code den Block-Zweig nahm. Die Unterscheidung läuft jetzt
  über die CSS-Klasse.
- **Ticker in der Kommandopalette und im Earnings-Banner** wurden unescaped in
  die Ziel-URL konkateniert.
- **`/api/health` bei ausgefallener Datenbank**: der Endpoint meldet jetzt
  `degraded`, statt weiterhin `ok` zu behaupten (bereits in 0.59.0 angelegt).

### Sicherheit

- Alle offenen Dependabot-Alerts geschlossen; `npm audit` meldet 0 Befunde.
  Zwei Abweichungen von den vorgeschlagenen Versionen, jeweils bewusst:
  **aiosmtplib 5.1.2 statt 5.1.1** (5.1.1 ist selbst von CVE-2026-55558
  betroffen, genau im Standardpfad Port 587 + STARTTLS) und **React Router 8.3.0
  statt 7.18.1** (7.18.x trägt GHSA-qwww-vcr4-c8h2; 8.3.0 ist die einzige
  Version ohne offene Advisories).
- **PDF-Export holt keine externen Ressourcen mehr.** Report-Inhalte kommen per
  Schreib-Token über die externe API und durchlaufen einen Markdown-Renderer,
  der rohes HTML durchreicht — ein `<img src="file:///…">` im Text wurde beim
  Export tatsächlich geladen. Der Renderer erlaubt jetzt nur noch `data:`-URIs.

## [0.59.0] — 2026-07-27

### Sicherheit

Härtung nach einem externen Security-Report vom 27.07.2026 (Gesamturteil: solide,
keine kritischen Befunde — die Punkte hier sind Härtung, keine geschlossenen Lücken).

- **`/api/health` nennt Version und Stack nur noch authentifiziert.** Öffentlich
  kommt ausschliesslich `{"status": "ok"}` zurück; Version, DB- und Redis-Status
  gibt es nur mit gültigem Access-Token. Die exakte Version ohne Auth zu nennen
  ist Fingerprinting-Material — sie sagt einem Angreifer, nach welchen bekannten
  Lücken er suchen muss. **Gleichzeitig wird `status` erstmals aussagekräftig:**
  fällt DB oder Redis aus, steht dort `degraded` statt wie bisher immer `ok` —
  Uptime-Monitore mit Keyword-Prüfung auf `ok` schlagen jetzt an. Ein nicht
  konfiguriertes Redis bleibt `ok` (gültige Betriebsart, kein Ausfall).
  Docker-Healthchecks (prüfen nur den HTTP-Status) sind unverändert.
- **CSP ohne `unsafe-inline` und `unsafe-eval` für Scripts.** Beide standen
  bisher wegen einer unbelegten Annahme über die TradingView-Widgets in der
  Policy. Verifiziert: der Vite-Build erzeugt keinen Inline-Script-Block und kein
  Asset nutzt `eval()`/`new Function()`, die TradingView-Loader ebenfalls nicht.
  Browser-Test unter der neuen Policy: Charts rendern, null CSP-Verstösse.
  Zusätzlich neu: `object-src 'none'`, `base-uri 'self'`, `form-action 'self'`,
  `frame-ancestors 'none'` (letzteres schlägt ein widersprüchliches
  X-Frame-Options einer vorgelagerten Proxy-Schicht).
- **`SECURITY.md`** ergänzt: privater Meldeweg, Scope, Reaktionsziele,
  Härtungs-Hinweise für Self-Hoster.
- **Dependabot** aktiviert (`.github/dependabot.yml`): wöchentliche Updates für
  Backend, Frontend und die beiden Docker-Base-Images, minor/patch gruppiert.

## [0.58.2] — 2026-07-15

### Behoben

- **PE-Widget-Summe zählte Fremdwährungs-Beteiligungen 1:1 als CHF.** Die
  Gesamtsumme im Private-Equity-Widget wird als CHF formatiert, war aber
  eine reine Addition der Nativwerte — eine Beteiligung in USD zählte mit
  ihrem USD-Betrag als wäre er CHF. Die Summe wird jetzt korrekt in CHF
  umgerechnet; fehlende Wechselkurse werden geloggt statt still mit 1.0
  verrechnet. **Für Konten mit ausschliesslich CHF-Beteiligungen ändert
  sich keine einzige Zahl.**

### Geändert

- **Performance-Seite lädt das Netto-Vermögen nur noch einmal.** Der
  Endpoint `/analysis/net-worth` wurde bisher doppelt aufgerufen — einmal
  von der Seite selbst, einmal erneut von der Gesamtvermögen-Kachel intern.
  Er läuft über den teuersten Aufruf der Portfolio-Übersicht, der doppelte
  Request entfällt jetzt.
- **Hero-Kachel „Netto-Vermögen" nennt Private Equity im Untertitel**, wenn
  eine PE-Beteiligung mit Netto-Wert enthalten ist — analog zu Immobilien.

### Doku

- **`docs/EXTERNAL_API.md` deckt jetzt alle externen Routen ab.** 11 bisher
  undokumentierte Endpunkte sind nachgezogen (u. a. Dividenden-Prognose,
  Rebalancing, Trade-Journal, FIRE-Projektion, Signal-Backtest-Historie
  sowie die Korrelationsmatrix der Buckets und der administrative
  Worker-Health-Endpunkt). Die veraltete Zeile zu `GET
  /positions/without-type` ist entfernt — die Route existiert seit v0.40
  nicht mehr.

### Hinweise zum Deploy

- **Keine Migration.**

## [0.58.1] — 2026-07-15

### Behoben

- **Private-Equity-Beteiligungen fehlten komplett im Netto-Vermögen.** Der
  dafür vorgesehene Code-Zweig war unerreichbar, weil PE-Positionen von der
  Portfolio-Übersicht hart ausgeschlossen sind — für Immobilien gibt es dafür
  einen eigenen Aufruf, für Private Equity fehlte das Pendant. Die Hilfe
  versprach „Sie erscheinen aber im Gesamtvermögen", was schlicht falsch war.
  PE-Beteiligungen zählen jetzt mit ihrem **Netto-Wert** (Steuerwert nach
  Illiquiditäts-Discount) als eigene Komponente „Private Equity (Netto)" in
  der Vermögensbilanz — bewusst netto und nicht brutto, weil der
  Bewertungsabschlag keinen Gegenposten hat (anders als bei Immobilien, wo die
  Hypothek als expliziter Gegenposten ausgewiesen wird). Die
  Dashboard-Kachel „Gesamtvermögen" zieht dieselbe Zahl und erscheint jetzt
  auch bei Private Equity ohne Immobilien. **Für Konten ohne
  Private-Equity-Beteiligungen ändert sich keine einzige Zahl**; das
  FIRE-Startkapital bleibt bewusst weiterhin ohne Private Equity.

### Geändert

- **Klarstellung Konzentrations-Kennzahl (HHI):** Private Equity und
  Immobilien waren nie Teil der Konzentrations-Berechnung (HHI) — der Code
  ist jetzt an dieses seit je dokumentierte Verhalten angeglichen, eine
  numerische Änderung ergibt sich daraus nicht.
- **Sektor-Nenner-Entscheid dokumentiert:** Der Nenner der Sektor-Aggregation
  bleibt liquides Vermögen ohne Anleihen (Entscheid vom 14.07.2026, siehe
  v0.58.0); an den ausgewiesenen Zahlen ändert sich nichts.

### Doku

- **`GET /analysis/net-worth` ist erstmals in `docs/EXTERNAL_API.md`
  dokumentiert** — inkl. aller Komponenten, JSON-Beispiel und dem
  Netto-Prinzip bei Private Equity.

### Hinweise zum Deploy

- **Keine Migration.**

## [0.58.0] — 2026-07-14

### Hinzugefügt

- **Anleihen sind neu eine eigene Assetklasse.** Börsengehandelte Anleihen-ETFs
  lagen bisher als „ETF" im Bestand — sie sind aber weder Aktien noch Cash. Neu
  gibt es dafür die Klasse **Anleihen**: ein eigener Block in der
  Portfolio-Tabelle direkt unter „Aktien & ETFs", eine eigene Kategorie
  „Anleihen" im Netto-Vermögen (statt unter „Wertschriften") und ein eigener
  Topf in der Allokation. Anlegen und Umstellen über den Neu- und den
  Bearbeiten-Dialog einer Position, über die Auto-Anlage beim Erfassen einer
  Transaktion sowie über die externe API.
- **Ausschliesslich börsengehandelte Anleihen-ETFs/-Fonds.** Direktanleihen —
  Nominal statt Stückzahl, Notierung in Prozent vom Nominal, Stückzinsen,
  Kupon-Ledger, Verfall/Rendite auf Verfall — sind bewusst **nicht** abgedeckt;
  dafür wäre ein eigenes Datenmodell nötig. Broker-Importe von Direktanleihen
  bleiben übersprungen, weisen die betroffenen Zeilen jetzt aber ausdrücklich
  als „Direktanleihe (Notierung in % vom Nominal) — noch nicht unterstützt" aus
  statt sie kommentarlos wegzulassen. Anleihen-ETFs sind davon nicht betroffen
  und werden regulär importiert; der Import erkennt sie am Fondsnamen („Bond",
  „Gilt", „T-Bill", „Anleihe", „Obligation" — mehrdeutige Marker wie „Treasury"
  nur im Fonds-Kontext, damit „Treasury Wine Estates" eine Aktie bleibt).

### Geändert

- **Anleihen zählen als liquide Anlage.** Sie fliessen in Snapshots, History,
  XIRR und Modified Dietz, Tagesveränderung, Allokation, Core-Satellite,
  Rebalancing, HHI-Konzentration sowie Einkommens- und Dividenden-Prognose ein.
  Ausgenommen sind sie von allem, was Aktien-Logik ist: Setup-Score, Mansfield
  RS und Breakout, Earnings, Stop-Loss-Pflicht, Sektor-Aggregation und
  Sektor-Limits, Positions-Limit- und Durchschnitts-Alerts (150/50-Tage-Linie)
  sowie Top-Konzentration. Ein Anleihen-ETF unter seiner 150-Tage-Linie heisst
  „Zinsen sind gestiegen", nicht „These gebrochen".
- **Der Sektor-Nenner schliesst neu den Anleihen-Anteil aus.** Anleihen sind
  strukturell sektorlos: sie können den Zähler eines Sektors nie erhöhen, würden
  den Nenner aber vergrössern — jede Aufstockung des Anleihen-Anteils hätte sonst
  still jeden Sektor-Anteil gesenkt, obwohl der Aktien-Klumpen unverändert bleibt.
  Cash, Krypto und Rohstoffe bleiben bewusst im Nenner; sie dort ebenfalls zu
  entfernen wäre die sachlich sauberere Definition, aber eine stille
  Bedeutungsänderung an einer Risiko-Kennzahl und damit eine eigene Entscheidung
  mit eigenem Backtest. **Für Depots ohne Anleihen-Positionen ändert sich damit
  keine einzige Sektor-Zahl.**
- **„Als Cash zählen" ist neu ETF-exklusiv.** Bei jedem anderen Typ — auch bei
  Anleihen und bei einem Typwechsel weg von ETF — wird das Flag ohne Fehler auf
  „aus" gezwungen; der Vorgang wird protokolliert, damit er nicht stumm verpufft.

### Behoben

- **Der Ausschluss von Anleihen aus dem Aktien-Scoring war nicht erreichbar.**
  Die Weiche im Scoring existierte, aber kein Aufrufer übergab die Assetklasse —
  der Setup-Score hätte eine Anleihe weiterhin gegen die Aktien-Checkliste
  gemessen und ein bedeutungsloses Ergebnis geliefert. Die Score-Abfrage (intern
  und über die externe API) schlägt die Assetklasse jetzt in Position bzw.
  Watchlist nach und übergibt sie. Die Detailseite zeigt für Anleihen statt
  Score, Mansfield RS und Breakout eine kurze Einordnung, warum diese Kennzahlen
  hier nicht berechnet werden; Kurs, Kursverlauf und Kennzahlen bleiben
  unverändert verfügbar.

### Tests

- **Neue Soll-Matrix `test_asset_type_matrix.py`: künftige Assetklassen müssen
  sich erklären.** Die Typ-Zugehörigkeit steckt im Backend in rund einem Dutzend
  Allow-/Deny-Listen; ein neuer Enum-Wert rutschte bisher still in jede Deny-Liste
  hinein bzw. aus jeder Allow-Liste heraus, ohne einen einzigen roten Test — und
  fiel erst auf, wenn eine Position in einer Auswertung fehlte. Der Test ist über
  `list(AssetType)` parametrisiert und zwingt jeden künftigen Wert, sich zu jeder
  zentralen Liste zu verhalten: Weglassen macht ihn rot.

### Hinweise zum Deploy

- **Migration 097** — reines DDL (`ALTER TYPE assettype ADD VALUE 'bond'`), keine
  Datenmigration. Der Rückbau ist ein No-op: PostgreSQL kann einen Enum-Wert nicht
  entfernen. Vor einem Code-Rollback auf eine Version ohne die Klasse müssen
  verbliebene Zeilen mit `type='bond'` manuell auf `etf` zurückgesetzt werden.
- **Bestehende Anleihen-/T-Bill-ETFs werden NICHT automatisch umgestellt.**
  Positionen, die bisher als ETF mit „Als Cash zählen" geführt wurden (z. B.
  IB01), bleiben unverändert. Es gibt kein sicheres automatisches
  Auswahlkriterium — „Als Cash zählen" tragen im Mehrbenutzer-Betrieb auch echte
  Geldmarktfonds, die ETF bleiben sollen. Die Umstellung erfolgt deshalb bewusst
  manuell über „Als Anleihe führen" im Bearbeiten-Dialog bzw. über die API.
  **Folge der Umstellung:** Die Position zählt danach nicht mehr zur Cash-Quote —
  die `cash_chf`-Zeitreihe knickt an diesem Tag einmalig um den Betrag der
  Position. Bereits gespeicherte historische Snapshots bleiben unverändert.
- **Externe API:** `bond` ist in den Literals von `ExternalPositionCreate` und
  `ExternalPositionUpdate` zulässig; `docs/EXTERNAL_API.md` beschreibt die Klasse
  inkl. Scope-Grenze. Ein unbekannter `asset_type` bei der Auto-Anlage per
  Transaktion führt weiterhin zu keinem Fehler, sondern still zu `stock` (z. B.
  `"bonds"` statt `"bond"`) — ebenfalls dokumentiert.

## [0.57.4] — 2026-07-08

### Behoben

- **Die interne Prüfung, ob genügend Positionen eines ETFs einer Branche
  zugeordnet werden können, konnte durch ein ungültiges Fondsgewicht still
  unterdrückt werden.** Fast-Follow zu v0.57.3: Der letzte noch ungehärtete
  Lesepfad auf gespeicherte Fondsgewichte (im Hintergrund-Job nach jedem
  ETF-Holdings-Refresh) filtert jetzt ebenfalls ungültige Werte heraus, bevor
  die Prüfung rechnet. Betraf nur eine interne Diagnose-Meldung im
  Server-Log, keine angezeigten Zahlen oder Auswertungen.

### Hinweise zum Deploy

- **Keine Migration.**

## [0.57.3] — 2026-07-08

### Behoben

- **iShares-ETF-Durchsicht (SWDA, EIMI, CHSPI, …) konnte ein ungültiges Fondsgewicht
  aus dem Feed übernehmen und dadurch die Länder-/Sektor-Durchsicht sowie die
  Überschneidungs-Analyse verfälschen.** Der Schutz gegen ungültige Gewichte
  („NaN"/„Infinity", siehe v0.57.1/v0.57.2) griff bisher nur für die sechs neuen
  Anbieter und für US-ETFs über FMP — nicht aber für iShares, den mit Abstand am
  häufigsten genutzten Anbieter. Ungültige oder negative Gewichte aus einem
  iShares-Feed werden jetzt zuverlässig verworfen statt gespeichert.
- **Bereits gespeicherte ungültige Fondsgewichte konnten drei weitere Auswertungen
  verfälschen:** die Konzentrations-Anzeige pro Ticker, die Branchen-Aggregation
  und die Überschneidungs-Analyse zwischen mehreren ETFs. Grund: Die Datenbank
  ordnet einen ungültigen Wert („NaN") wie den grössten normalen Wert ein, sodass
  er den Zahlen-Filter unbemerkt passiert. Diese drei Auswertungen filtern
  ungültige Werte jetzt zusätzlich beim Einlesen heraus.

### Hinweise zum Deploy

- **Keine Migration.**

## [0.57.2] — 2026-07-08

### Behoben

- **ETF-Länder-/Sektor-Durchsicht für US-ETFs konnte bei einem kaputten FMP-Feed
  mit einem Serverfehler abbrechen.** Der in v0.57.1 gehärtete Schutz gegen
  ungültige Fondsgewichte („NaN"/„Infinity") griff bisher nur für die sechs
  neuen Anbieter (Xtrackers, SPDR, Amundi, HSBC, JPMorgan, Fidelity), nicht aber
  für US-ETFs über FMP. Ein ungültiges Gewicht in einem FMP-Feed hätte die
  Länder-/Sektor-Durchsicht (`/analysis/country-lookthrough`) weiterhin mit
  HTTP 500 abbrechen lassen. Beide Pfade sind jetzt symmetrisch gehärtet, und
  der Endpoint filtert beim Einlesen zusätzlich defensiv gegen ungültige Werte
  in bereits gespeicherten Daten.

### Hinweise zum Deploy

- **Keine Migration.**

## [0.57.1] — 2026-07-08

### Behoben

- **ETF-Länder-/Sektor-Durchsicht konnte bei kaputten Anbieter-Feeds mit einem
  Serverfehler abbrechen.** Lieferte ein Holdings-Feed (Xtrackers, SPDR, Amundi,
  HSBC, JPMorgan oder Fidelity) ein Fondsgewicht als „NaN" oder „Infinity" statt
  einer Zahl, wurde dieser Wert bisher übernommen und liess die Länder-/Sektor-
  Durchsicht (`/analysis/country-lookthrough`) mit HTTP 500 fehlschlagen. Solche
  Werte werden jetzt zuverlässig verworfen statt gespeichert — die Durchsicht
  bleibt stabil, betroffene Positionen fallen sauber auf „keine Daten" statt die
  ganze Abfrage zu blockieren.
- **HSBC-ETF-Durchsicht zählte Index-Futures gelegentlich als Aktienposition.**
  Derivate im Cash-Sleeve wurden von der Länder-Zuordnung nicht immer als Derivat
  erkannt und dadurch fälschlich als Aktie eingerechnet. Die Erkennung wurde um
  weitere gängige Marker (Stoxx, Nikkei, Kospi, Topix, …) ergänzt.

### Geändert

- **Anfragen an die ETF-Holdings-Anbieter mit einer ungültigen ISIN werden jetzt
  gar nicht mehr abgeschickt** statt unnötig ins Leere zu laufen.
- Antworten der ETF-Holdings-Feeds sind jetzt serverseitig grössenbegrenzt
  (max. 64 MiB), damit ein kaputter oder überdimensionierter Feed nicht den
  Arbeitsspeicher des Backends belastet.
- `docs/EXTERNAL_API.md`: Dokumentation für `GET /analysis/country-lookthrough`
  nachgezogen (war seit v0.57.0 unvollständig).

### Hinweise zum Deploy

- **Keine Migration.**

## [0.57.0] — 2026-07-08

### Hinzugefügt

- **ETF-Look-Through deckt jetzt sechs weitere Anbieter ab.** Die Länder- und
  Sektor-Durchsicht durch deine ETF-Positionen (Konzentrations-Banner,
  Core-Overlap) las Fondsbestände bisher nur für US-ETFs (via FMP) und
  iShares-Produkte aus — andere ausländische ETFs wurden übersprungen. Neu
  liest OpenFolio die öffentlich zugänglichen Holdings-Feeds von Xtrackers,
  SPDR, Amundi (inkl. Lyxor), HSBC, JPMorgan und Fidelity direkt aus. Die
  Werte fliessen automatisch in dieselbe Länder-/Sektor-Berechnung wie
  bisher — keine Bedienung nötig. UBS, L&G und WisdomTree bieten weiterhin
  keinen ohne Login abrufbaren Kanal und werden bewusst ausgelassen statt
  mit einer ungenauen Schätzung angenähert (ehrlicher Coverage-Hinweis statt
  falscher Zahl).

### Hinweise zum Deploy

- **Keine Migration.** Die genutzten Datenbankspalten existieren bereits
  (Migration 087/088).
- Das Backend-Image bringt neu `openpyxl` und `xlrd` mit (Lesen von
  Excel-Holdings-Feeds einzelner Anbieter) — ein normaler
  `docker compose build` zieht sie automatisch mit.

## [0.56.2] — 2026-07-07

### Behoben

- **FX-Spalte zeigte überall „–".** Die Felder `local_return_pct`/`fx_return_pct`/
  `fx_cross_pct` fehlten im `response_model` von `/portfolio/summary` und wurden
  dadurch von Pydantic aus der Antwort gestrippt — die neue FX-Spalte im UI blieb
  leer, obwohl die Werte serverseitig korrekt berechnet wurden. Felder im Schema
  ergänzt (Regressionstest gegen das Strippen). Keine Migration.

## [0.56.1] — 2026-07-07

### Geändert

- **Währungsanteil jetzt als eigene Spalte „FX %".** Der FX-Anteil der CHF-Rendite
  steht neu als eigene, immer sichtbare Spalte direkt rechts neben „Perf %"
  (statt als dezente Subzeile unter der Performance) — eindeutig auf jedem Gerät.
  Fremdwährungs-Titel zeigen den Wechselkurs-Anteil, CHF-Titel „–". Der Tooltip
  („Kursanteil … · Währungsanteil …") bleibt erhalten.

## [0.56.0] — 2026-07-07

### Geändert

- **Report-PDF-Export jetzt serverseitig und gebrandet.** Der „PDF"-Knopf im
  Report-Vault rendert den Brief neu serverseitig (WeasyPrint) zu einem
  gebrandeten PDF — mit OpenFolio-Logo-Kopf, Kategorie-Badge, laufender
  Kopfzeile und seiten-nummerierter Fusszeile — statt über den Druckdialog des
  Browsers (v0.55.0). Damit entfällt der Browser-„Chrome" (Datum/URL/Seitenzahl
  des Browsers), und das Layout ist deterministisch und markenkonform. Eine
  führende, den Titel wiederholende Überschrift wird automatisch entfernt.
- **Währungsanteil in der Portfolio-Tabelle deutlicher.** Die „FX"-Subzeile
  unter der Performance ist neu etwas grösser und je nach Vorzeichen grün/rot
  eingefärbt (statt dezentem Grau) — der Effekt ist so leichter zu erkennen.

### Hinweise zum Deploy

- Keine Migration. Das Backend-Image bringt neu native Bibliotheken
  (pango/cairo) für das PDF-Rendering mit; ein normaler
  `./scripts/prod_deploy.sh` baut sie automatisch.

## [0.55.0] — 2026-07-07

### Hinzugefügt

- **FX-vs-Lokal-Renditezerlegung pro Position.** Die CHF-Rendite jeder
  Fremdwährungsposition wird neu additiv in einen Kurs- (lokal) und einen
  Währungsanteil (FX) aufgeteilt, berechnet auf der Ex-Gebühren-Kostenbasis.
  In der Portfolio-Tabelle erscheint bei nennenswertem Währungseffekt eine
  dezente „FX"-Subzeile unter der Gesamt-Performance samt Tooltip
  („Kursanteil … · Währungsanteil …"). Die Zerlegung ist rein additiv: die
  ausgewiesene Gesamt-Performance (`pnl_pct`/`cost_basis_chf`) bleibt
  Byte-genau unverändert (Korrektheits-Invariante #1, per Golden-Master
  gepinnt). Die neuen Felder `local_return_pct`, `fx_return_pct` und
  `fx_cross_pct` sind auch über die External API verfügbar (siehe
  `docs/EXTERNAL_API.md`).
- **PDF-Export des Report-Vaults.** Der Report-Viewer hat neu einen
  „PDF"-Knopf, der den Report über den nativen Druckdialog des Browsers als
  PDF speichert (druckoptimierter Hell-auf-Dunkel-Umbruch, korrekte
  Umlaute/CHF/Fonts) — ohne Server-PDF-Bibliothek und ohne neue Abhängigkeit.
- **MSCI World (URTH) als wählbarer Portfolio-Benchmark.** Die Equity-Kurve
  auf der Performance-Seite lässt sich neu direkt gegen den MSCI World
  vergleichen (zusätzlich zu S&P 500, SMI und dem Bucket-eigenen Benchmark).
- **Installierbare Web-App (PWA).** OpenFolio bringt neu ein Web-App-Manifest
  und einen schlanken Service-Worker mit und lässt sich damit auf Desktop und
  Mobilgerät installieren bzw. zum Homescreen hinzufügen. Finanzdaten unter
  `/api` werden bewusst **nie** gecacht (keine stalen Zahlen); der
  Service-Worker ist nur im Produktions-Build aktiv. Dazu ein echtes
  OpenFolio-Logo (favicon.svg + reale App-Icons in 192/512/maskable/apple-touch)
  statt der bisherigen Platzhalter.

### Behoben

- **Bucket-Drift- und Drawdown-Alerts senden jetzt ntfy-Push.** Beide
  Bucket-Alarme (Gesamt-Drift, Drawdown-Bremse) waren bislang E-Mail-only,
  obwohl die Benachrichtigungs-Einstellungen dafür einen Push-Schalter zeigten
  — der Schalter war ein stiller No-Op. Neu wird nach dem E-Mail-Pfad ein
  ntfy-Push ausgelöst (opt-in über den bestehenden Push-Schalter,
  Multi-User-isoliert, mit unveränderter Tages-Idempotenz).

### Deploy-Hinweis

- **Nach dem Deploy einmalig `recalculate_all` ausführen.** Migration 095 legt
  die neuen Positions-Spalten (`cost_basis_native`, `cost_basis_chf_at_fx`) an,
  lässt sie aber bewusst zunächst `NULL`. Erst ein Neuberechnungs-Lauf füllt sie
  — bis dahin bleibt die neue FX-Subzeile für bestehende Positionen leer (die
  Gesamt-Performance ist davon nicht betroffen).

## [0.54.0] — 2026-07-07

### Hinzugefügt

- **Admin-steuerbare Zwei-Faktor-Pflicht (MFA).** Unter
  Admin → „Wartung & Sicherheit" lässt sich neu eine globale MFA-Policy
  setzen: `off` (MFA optional), `admins_only` (nur Admins),
  `selected` (nur pro Nutzer markierte Konten) oder `all` (alle Konten).
  Ergänzend gibt es im User-Menü ein per-User-Flag „MFA-Pflicht".
  Betroffene Nutzer ohne aktives MFA werden beim nächsten Login auf eine
  dedizierte Einrichtungs-Seite geführt (QR-Code + Backup-Codes) und können
  die App erst nach der Aktivierung wieder nutzen.

### Geändert

- **WICHTIG — Betriebs-/Breaking-Change: MFA ist ab diesem Release
  standardmässig für ALLE Konten verpflichtend.** Migration 094 setzt die
  globale Policy per Default auf `all`. Nach dem Deploy müssen deshalb alle
  bestehenden Nutzer — inklusive der Admins — beim nächsten Login eine
  Authenticator-App einrichten, bevor sie OpenFolio weiter verwenden können.
  Wer das nicht möchte, muss die Policy unmittelbar nach dem Deploy im
  Admin-Panel auf `off`, `admins_only` oder `selected` umstellen. Admins
  sollten vor dem Deploy eine Authenticator-App bereithalten, um sich nicht
  selbst auszusperren.
- **Deploy/Config: `FRONTEND_URL` und `CORS_ORIGINS` gehören jetzt ausschliesslich
  in die `.env`.** `docker-compose.yml` reicht sie durch; ein literaler Wert in einer
  `docker-compose.override.yml` überschreibt die `.env` still (Compose-Merge) und
  macht `.env`-Änderungen wirkungslos — Templates und README entsprechend angepasst.

### Behoben

- **Analyse-Pfade fragen Metall-Pseudo-Ticker nicht mehr bei Yahoo an.**
  XAUCHF=X & Co. existieren dort bewusst nicht (Bewertung läuft über
  Gold.org/Futures) — der Close-Series-Pfad (MRS/MAs/Levels) erzeugte pro
  Aufruf einen toten Download samt Log-Fehler. Zusätzlich werden komplette
  Download-Fehlschläge (Yahoo UND DB leer, z.B. delistete Symbole) jetzt
  15 min negativ gecacht statt bei jedem Aufruf erneut versucht.

- **Korrelations-Matrix: degenerierte Resultate werden nicht mehr 24 h
  gecacht.** Ein transientes Yahoo-Rate-Limit (Vorfall 01.07.: 7 von 14
  Tickern ohne Antwort) pinnte die halbe Matrix einen Tag lang — UI und
  externe API teilen den Cache-Key. Resultate mit `no_price_data`-Warnings
  werden jetzt nur 60 s gecacht und heilen sich beim nächsten Abruf selbst
  (gleiches Muster wie der Broken-Score-Guard aus dem Review-Sweep).

### Sicherheit

- **Dependency-Patch-Runde** (Audit-Follow-up v0.53.0): fastapi 0.121.3→0.139.0,
  starlette 0.50.0→1.3.1 (6 Advisories, u.a. PYSEC-2026-248/249),
  python-multipart 0.0.27→0.0.32 (3 CVEs im Upload-Pfad), cryptography→48.0.1,
  requests→2.33.0, pytest→9.0.3/pytest-asyncio→1.4.0/pytest-cov→7.1.0;
  Frontend `npm audit fix` (vite 6.4.3). pip-audit und npm audit: 0 bekannte
  Schwachstellen. Zusätzlich `get_ticker_info_cached` von api/ nach services/
  verschoben (Audit-Nit #6).


## [0.53.0] — 2026-07-02

### Behoben

- **Code-Review-Sweep 2026-07-02: ~70 Bugs und Performance-Probleme über die
  ganze Codebasis behoben** (vollständige Liste inkl. Datei/Zeile:
  `docs/audits/2026-07-02_code_review_bugs_performance.md`). Die wichtigsten
  Korrekturen an den Zahlen:
  - **Dividenden-Cache war cross-user kontaminiert** (kritisch): Der Redis-Key
    enthielt die Stückzahl des ERSTEN Aufrufers — bei gleichem Ticker konnten
    Forecast/`by_month`/Dividenden-Historie eines anderen Nutzers (oder eine
    veraltete eigene Stückzahl) bis 1 h angezeigt werden. Der Cache ist jetzt
    strikt per-share.
  - **Fremdwährungs-Cash/Vorsorge in `/performance/history`**: Salden wurden
    1:1 als CHF gezählt statt `saldo × FX` (wie Live- und Snapshot-Pfad) —
    betraf die Gesamtvermögens-Sicht und den Bucket-Drawdown.
  - **FX für exotische Währungen**: `get_fx_rate` fiel für alles ausserhalb
    USD/EUR/CAD/GBP/JPY still auf 1.0 zurück (SEK-Dividenden ~11× zu hoch);
    neu wird `{CCY}CHF=X` über DB/yfinance aufgelöst und geloggt.
  - **Pending-Dividends bei Pence-Titeln (.L)**: fehlende GBp→GBP-Normalisierung
    machte erwartete Beträge ~100× zu hoch; die Quote-Währung kommt jetzt aus
    yfinance statt aus `pos.currency`.
  - **Manuell bepreiste Fremdwährungs-Positionen** wurden im Live-Summary ohne
    FX gerechnet (Live ≠ Snapshot); jetzt `shares × price × fx`.
  - **Wochenend-Cashflows** (z.B. Krypto-Kauf am Samstag) gingen bei der
    Snapshot-Regeneration verloren und wurden als Marktgewinn gelesen; sie
    rollen jetzt auf den nächsten Handelstag auf.
  - **Preis-Alert-Emails** wurden beim 15-Min-Throttle endgültig verworfen;
    unversandte Alerts werden jetzt per `notification_sent`-Tracking im
    nächsten Worker-Lauf nachgeliefert. (Einmal-Effekt beim ersten Deploy:
    bereits gemailte Alerts der letzten 24 h können ein zweites Mal gemailt
    werden, da das Flag historisch nie gepflegt wurde.)
  - **Setup-Score war nicht deterministisch**: je nach antwortendem Prozess
    fehlten 5 Kriterien (Redis-Cache ohne Preis-Serien) — derselbe Titel kam
    mal als 16/18, mal als 13/15 zurück. Serien liegen jetzt mit im Cache.
  - **Import**: IBKR — zweite Dividende am selben Tag (z.B. "Payment in Lieu")
    überschrieb die erste, Reversals wurden zu positiven Dividenden geflippt
    (jetzt: alle Zahlungen erhalten, Stornos übersprungen mit Warnung).
    Swissquote — "Zinsen auf Belastungen" (Soll-Zins) zählte als Ertrag, neu
    als Gebühr. FX-Transaktionen und Datei-interne Duplikate sind beim
    Re-Import jetzt idempotent.
  - **Doppel-Fill-Race**: zwei gleichzeitige Fills derselben Pending-Order
    konnten die Transaktion doppelt buchen (jetzt Row-Lock + Unique-Index;
    Prod-Deploy: vor Migration 093 auf Alt-Duplikate prüfen, SQL im
    Migrations-Docstring).
  - **Cache-Schicht**: Invalidation wirkte nicht über uvicorn-Worker hinweg
    (bis 60 s alte Zahlen nach Schreibaktionen; jetzt Redis-first-Reads) und
    ein Redis-Fehlstart klemmte den Prozess dauerhaft auf den lokalen
    In-Memory-Fallback (jetzt Reconnect mit 30 s-Backoff).
  - **UI**: „Import-Regeln"-Liste war durch Route-Shadowing tot;
    „Score neu laden" in der Watchlist bewirkte nichts (stale Closure);
    Datumsanzeigen zeigten westlich von UTC den Vortag; Datums-Filter zeigten
    nach Reset das alte Datum; Panels auf der Aktien-Seite zeigten beim
    Ticker-Wechsel kurz Daten des vorherigen Titels; Watchlist-Notizen kamen
    nach PATCH als Ciphertext zurück; `seed.py` war seit Migration 064 kaputt.
  - **Dividenden-Ertrag**: Zeilen ohne erfasstes Brutto fielen aus der
    Brutto-Summe (Brutto < Netto möglich); sie zählen jetzt mit ihrem Netto.

### Geändert

- **Review-Sweep, bewusste Verhaltensänderungen:**
  - **Macro-Gate**: fehlende Daten zählen bei allen Checks einheitlich als
    „nicht verfügbar" (aus dem Nenner) statt teils als Fail (S&P/VIX/Climate)
    bzw. Pass (Sektor-Momentum). Ohne Sektor-Kontext ist `max_score` jetzt 8
    statt 9; die dynamische Schwelle passt sich an.
  - **Wyckoff-Volumen-Slope** (Heartbeat): Skalierungsfehler behoben — die
    %/Tag-Werte sind jetzt niveau-unabhängig und cross-ticker vergleichbar
    (vorher hingen sie vom absoluten Volumen ab; Werte erscheinen ~9-16×
    grösser, Schwellen unverändert).
  - **Backtest-Harness** importiert die Signal-Gewichte direkt aus dem
    Live-Scoring (vorher fehlten u.a. `six_insider`, `form4_cluster`,
    `activist` — Bucket-Statistiken wurden systematisch zu tief einsortiert).
  - **PII raus aus Redis**: Der Summary-Cache enthält keine entschlüsselten
    `bank_name`/`notes` mehr; die Anreicherung läuft pro Request nach dem
    Cache-Read.
  - **Screening-Universum** enthält nur noch aktive Positionen mit
    `shares > 0` (vorher liefen ~geschlossene Positionen in jedem
    SEC-/Finnhub-Refresh mit).
  - **Prometheus**: das `endpoint`-Label nutzt jetzt die Routen-Templates
    (`path_format`) — Ticker-/ID-Pfade kollabieren, Kardinalität sinkt.
    Grafana-Queries mit endpoint-Regex ggf. anpassen.
  - **Externe API**: `GET /api/v1/external/screening/latest` unterstützt
    optionale `limit`/`offset`-Parameter (Default-Verhalten unverändert).

- **Monatsrenditen-Heatmap: aktuelles Jahr zuoberst + Scope-Beschriftung.** Die
  Jahres-Zeilen der Heatmap (Rendite-Tab und Bucket-Ansicht) waren aufsteigend
  sortiert — das älteste Jahr stand mit seiner grossen Total-Zelle ganz oben und
  wurde leicht als „dieses Jahr" fehlgelesen (gemeldeter Fall: portfolio-weites
  2024er-Total +33.6 % als vermeintliche Core-Bucket-YTD interpretiert). Neu steht
  das aktuelle Jahr in der obersten Zeile, und der Titel nennt den Geltungsbereich
  („Monatsrenditen — Gesamtportfolio" bzw. Bucket-Name). Keine Zahl ändert sich —
  reine Darstellung.

### Performance

- **Review-Sweep**: `/macro-indicators` blockierte den Event-Loop mit einem
  synchronen yfinance-Download; `/dividends/pending` lud pro Zeile einen
  FX-Kurs ungecacht von yfinance (jetzt 7-Tage-Cache + Memo);
  Konzentrations-Requests luden die Portfolio-Summary 5×; Realized-Gains
  scannte Transaktionen ALLER User; die Snapshot-Regeneration rechnete
  O(Serie) pro Preis-Lookup (jetzt bisect) und lud die komplette
  Bucket-Historie pro Tag; History-Charts luden immer die volle Preishistorie
  seit Inception (jetzt nur Anzeigefenster + Warm-up); Report-Listen luden
  alle Markdown-Bodies (jetzt Spalten-Select + SQL-Pagination); der
  Kurs-Refresh feuerte 1 UPDATE pro Ticker (jetzt gebatcht); Import-Duplikat-
  Checks liefen pro Zeile (jetzt 2 Batch-Queries + Index, Migration 093).
  Frontend: Desktop- und Mobile-Baum waren gleichzeitig gemountet (2×
  TradingView-iframes, doppelte Fetches — jetzt bedingtes Rendern via
  `useIsMobile`); identische API-Calls beim Seiten-Mount dedupliziert
  (Props/DataContext); Score-Abfragen auf max. 3 parallel gedrosselt;
  Glossar (72 kB) aus dem Initial-Bundle in einen Lazy-Chunk verschoben.

### Hinzugefügt

- **Externe API: `bucket_id` auf `/performance/monthly-returns`.** Der Parameter
  wurde bisher still ignoriert (FastAPI verwirft undeklarierte Query-Parameter) und
  lieferte unbemerkt das Gesamtportfolio. Neu routet `?bucket_id=` auf die
  bucket-skopierten Monatsrenditen (identisch zu `/buckets/{id}/monthly-returns`);
  ungültige Werte geben 422 statt stillem Fallback.

## [0.52.0] — 2026-07-01

### Hinzugefügt

- **Support-/Widerstands-Marken zeigen jetzt echte Swing-Struktur.** Das „Marken"-
  Panel im Aktien-Detail (und der zugrundeliegende Endpoint `/analysis/levels`) führte
  als Kern-Werte bisher nur die 52-Wochen-Extreme — bei einem Titel nahe seinem Hoch war
  die ausgewiesene „Unterstützung" das Mehrjahres-Tief (oft −50 % und mehr unter dem
  Kurs) und damit als Orientierung wertlos. Neu wird eine **geordnete Leiter der
  nächstgelegenen bestätigten Swing-Tiefs unter dem Kurs** (und Swing-Hochs darüber)
  berechnet — je mit Datum, Abstand in Prozent und in ATR sowie Touch-Anzahl. Dazu
  ATR(22), das Höchsthoch der letzten 22 Tage (Chandelier-Bezug) und eine Parabel-
  Erkennung für senkrechte Aufwärtsläufe. Nachgelagerte Werkzeuge (z. B. Trailing-Stop-
  Berechnung über die externe API) haben damit den nächsten strukturellen Halt nativ,
  ohne Fremd-Charting. Die 52-Wochen-Werte bleiben unverändert als „52W-Hoch/Tief"
  erhalten (keine geänderte Bedeutung).

### Behoben

- **Charts im Handy-Querformat unlesbar.** Beim Drehen ins Querformat klappte links
  die Desktop-Seitenleiste auf (sie erschien bisher ab ~768 px Breite — und ein Handy
  ist im Querformat breiter als das) und nahm rund 240 px der Chart-Breite weg. Der
  Umschaltpunkt zwischen Mobil- und Desktop-Ansicht berücksichtigt jetzt zusätzlich die
  Bildschirmhöhe: Ein Handy im Querformat (breit, aber niedrig) bleibt in der Mobil-
  Ansicht mit der Tab-Leiste unten, der Chart nutzt die volle Breite. Tablets und
  Desktop (genügend Höhe) zeigen die Seitenleiste unverändert.

- **Edelmetall-Risiko-Kennzahlen waren degeneriert.** Physische Edelmetalle
  (Gold/Silber/Platin/Palladium) werden aus `precious_metal_items` gesynct und haben
  keine Transaktionen. In der rekonstruierten Tagesreihe (`history_service`) landeten
  sie dadurch im `static_positions`-Pfad und wurden mit konstantem `cost_basis_chf`
  emittiert — eine **flache Reihe** (Volatilität 0, Sharpe/Sortino/Information-Ratio
  und Faktor-Kennzahlen undefiniert), obwohl der Live-/Summary-Pfad das Metall täglich
  markierte. Sie werden jetzt als markt-bepreiste Holdings geführt und über die bereits
  vorhandene Futures-Mapping (XAUCHF=X → GC=F × USDCHF usw.) **täglich markiert** —
  dieselbe dynamische Methodik wie transaktions-basierte Positionen. Die gehaltene Menge
  wird dabei aus den `precious_metal_items` an deren **tatsächlichem Kaufdatum** verankert
  (pro Stück ein synthetischer Bestandszuwachs): vor dem ersten Kauf 0 (keine Phantom-
  Rendite im Vorlauf), danach exakt die real akkumulierte Menge.
  - **Hinweis zur historischen Vergleichbarkeit:** Für Portfolios mit Edelmetallen
    ändern sich dadurch rückwirkend die rekonstruierte Equity-Kurve, der Drawdown und
    die Faktor-/Risiko-Kennzahlen (vorher fälschlich flach, jetzt korrekt
    markt-bewegt). Korrektheits-Invariante #2 bleibt unberührt (PE/Immobilien weiter
    ausgeschlossen); abgesichert durch neuen Golden-/Charakterisierungs-Test.

### Geändert

- **Markt-Klima: Bewertung kippt das Risk-On/Off nicht mehr.** Die Headline „Risk Off /
  Marktumfeld: Kritisch" wurde bisher von den Makro-Indikatoren als Ganzes bestimmt
  („macro dominates"), inklusive der **Bewertungs-Indikatoren** Shiller PE (CAPE) und
  Buffett Indicator. Da diese strukturell-langsam sind und über Jahre erhöht bleiben,
  stand die Ampel praktisch dauerhaft auf „Risk Off" — unabhängig vom Trend. Neu:
  - Das **Risk-Klima** (Headline) folgt nur noch **taktischen Risk-Treibern** —
    Trend (S&P-500-DMA-Struktur), VIX, Credit Spread, Zinsstruktur, Arbeitslosen-Trend.
    Grün heißt jetzt „Risk On" (statt „Bullish").
  - **CAPE & Buffett** werden als **separates Bewertungs-Badge** geführt
    („Stark überbewertet / Überbewertet / Erhöht / Fair bewertet", Warn-Ton, kein
    Risk-Rot) und **flippen die Headline nicht mehr**.
  - `macro.overall_status` (und der „Marktumfeld: Risk Off"-Alert) zählen nur noch die
    Risk-Treiber; neue Felder `risk_status`/`valuation_status`, jeder Indikator trägt
    eine `group` („risk"/„valuation"). Die Makro-Indikatoren-Liste ist in „Risk-Treiber"
    und „Bewertung (Kontext)" gruppiert.
  - **Verhaltensänderung** (Definition eines verfolgten Signals): bei dir z. B. künftig
    „Risk On" + Badge „Stark überbewertet" statt „Risk Off". Abgesichert durch
    Unit-/API-Tests (`test_macro_indicators_summary`, `test_market_api`).

- **Risiko-Kennzahlen pro Bucket nutzen jetzt den Bucket-Benchmark.** `GET
  /portfolio/risk-metrics?bucket_id=…` (und der externe Spiegel) verglichen bisher
  **immer** gegen ^GSPC — auch ein Momentum-Satellite oder ein Core-Sleeve. Ohne
  explizit gesetztes `benchmark` wird jetzt der pro Bucket konfigurierte
  `bucket.benchmark` aufgelöst (z. B. Core→URTH, Satellite→MTUM; dieselbe Quelle wie
  `/buckets/{id}/benchmark-comparison`), Fallback ^GSPC. Information-Ratio und
  Tracking-Error messen damit den **stil-korrekten** Massstab. Die Antwort enthält neu
  `benchmark_name` (Anzeigename), die UI zeigt ihn statt des rohen Tickers.

- **Degenerierte Risiko-Reihen werden signalisiert statt stiller Nullen.** Ist die
  Wert-Reihe konstant (Volatilität 0, aber genug Beobachtungen), liefert
  `/portfolio/risk-metrics` neu `degenerate: true` (HTTP 200, kein 422 — die Reihe ist
  nicht „zu kurz"). Die Risiko-Karten zeigen dann einen Warnhinweis, dass die
  Kennzahlen nicht aussagekräftig sind.

## [0.51.0] — 2026-06-28

### Hinzugefügt

- **Mobile-Ansicht (Responsive).** OpenFolio ist nicht mehr nur für den Desktop. Auf
  kleinen Bildschirmen erscheint eine native **Bottom-Tab-Navigation** (Markt · Portfolio ·
  Rendite · Watchlist · Mehr) statt der Sidebar, und eine **„Mehr"-Seite** bündelt die
  übrigen Bereiche. Fünf Kern-Screens haben eigene, fingerfreundliche Mobile-Layouts:
  - **Marktklima** — Klima-Gauge, Kennzahlen-Kacheln, Kriterien, Earnings-Scroller, Dividenden.
  - **Portfolio** — Netto-Vermögen-Hero, Allokations-Balken, Positionen als antippbare Karten.
  - **Performance** — Rendite-Hero mit Kurve + Perioden-Umschalter, Kennzahlen-Raster, Buckets.
  - **Watchlist** — kompakte Karten mit voller 18-Punkte-Checkliste.
  - **StockDetail** — Kurs/Chart, Position, Kompakt-Score, Fundamentaldaten, Order-CTA.

### Sonstiges

- Bewusst nur die Übersichts-/Entscheidungs-Screens sind als volle Mobile-Ansicht ausgebaut;
  dichte Bereiche (Branchen, EPS-/Smart-Money-Filter, Transaktions-Ledger, Einstellungen) sind
  mobil über „Mehr" erreichbar, aber weiterhin für den Desktop optimiert. Light-Mode bleibt geparkt.
- Rein additiv: die Desktop-Ansicht und alle Daten/Berechnungen bleiben unverändert.

## [0.50.0] — 2026-06-28

### Geändert

- **Komplettes UI-Redesign.** Das gesamte Frontend wurde auf eine neue, ruhigere
  Designsprache umgestellt: dunkles Cockpit-Theme mit abgestimmten Farb-Tokens,
  IBM Plex Sans/Mono (tabellarische Ziffern), einheitliche Karten, sticky
  Seiten-Header und ein wiederverwendbares Komponenten-System (PageHeader, Card,
  StatTile, Filter-Chips, Badges, Ticker-Chips, Buttons, Logo). Alle Seiten, Modals
  und Zustände (Laden/Leer/Fehler) wurden überführt — Datenanbindung und
  Berechnungen blieben dabei unverändert.
- **Neues Logo** — geometrische Wortmarke mit offenem Ring (Blau→Teal).
- **Performance verdichtet** — die Auswertungen sind nun in fünf Sub-Tabs gegliedert
  (Übersicht, Rendite, Risiko, Allokation, Cashflow).

### Hinzugefügt

- **Worker-Liveness pro Job** — Heartbeat je Hintergrund-Job plus stündlicher
  Silent-Stale-Detektor, einsehbar im Admin-Bereich.
- **Per-Signal-Backtest als Worker-Job** — monatlicher Lauf akkumuliert die
  Forward-Return-Historie je Signal über mehrere Marktphasen.
- **FIRE-Annahmen serverseitig** — werden pro Konto gespeichert und gelten
  geräteübergreifend statt nur lokal.
- **Dividenden-Vorausschau auf Abruf** — manueller, gedrosselter Neuberechnungs-Button
  in der Card (intern + externe API).

### Behoben

- **Changelog-Seite war auf Production leer** — die `CHANGELOG.md` lag ausserhalb des
  Frontend-Docker-Build-Kontexts und die generierte Kopie war ignoriert; die
  versionierte `public/changelog.md` wird nun mit ausgeliefert.
- **Production-Deploy-Skript** — Abbruch durch SIGPIPE im Git-Schritt (`git log | head`
  unter `pipefail`) behoben.
- Letzte hartkodierte Farben durch Design-Tokens ersetzt.

### Sonstiges

- Verbindliches **Design-System** dokumentiert (`frontend/DESIGN_SYSTEM.md` + CLAUDE.md);
  der Pre-Release-Audit prüft neue/geänderte UI auf Design-Konformität.

## [0.49.0] — 2026-06-28

### Hinzugefügt

- **Netto-Vermögen / Vermögensbilanz.** Eine neue Card unter den Kennzahl-Kacheln
  stellt Aktiven und Passiven gegenüber — inklusive einer expliziten Hypothek-Zeile —
  und weist daraus das Netto-Vermögen aus. Damit ergänzt das Gesamtbild den bisher
  rein liquiden Blick um die illiquiden Positionen und Verbindlichkeiten.
- **Trade-Journal: vom Plan zur Ausführung.** Aus einem Report im Vault geplante
  Käufe und Verkäufe werden jetzt automatisch mit der tatsächlich gebuchten
  Transaktion verknüpft — bei manueller Buchung wie beim Import. Eine neue Read-Ansicht
  und Card stellt Plan und Ist nebeneinander, damit die eigene Adhärenz sichtbar wird.
- **Dividenden-Vorausschau.** Eine neue Card zeigt das projizierte Dividenden-Einkommen
  der nächsten zwölf Monate, hochgerechnet als Run-Rate aus den aktuell gehaltenen
  Positionen. Die Berechnung läuft im Hintergrund-Worker und wird zwischengespeichert.
- **Rebalancing je Position.** Ergänzend zum Bucket-Rebalancing weist eine neue Card
  pro Position konkrete Trim-Kandidaten bei Bucket-Überhang aus und markiert
  Klumpenrisiken einzelner Titel.
- **FIRE-/Kapital-Projektion.** Eine reale (inflationsbereinigte) Projektion mit
  FIRE-Zahl, Jahren bis zur finanziellen Unabhängigkeit und Deckungsgrad. Das
  FIRE-Kapital umfasst liquides Vermögen plus Vorsorge; bewusst illiquide Positionen
  (Immobilien, Private Equity) bleiben ausgeschlossen. Die Card hat Live-Regler zum
  Durchspielen von Szenarien.
- **Externe API: acht neue Analyse-Sichten.** Alle neuen Auswertungen sind nun auch
  über die externe API (`/api/v1/external/analysis/*`, mit X-API-Key) lesbar — mit
  denselben Werten wie in der Oberfläche.

### Geändert

- **Härtung des CSV-Imports.** Der Import prüft jetzt serverseitig die Eigentümerschaft
  der Ziel-Daten (Mehrbenutzer-sicher), erkennt und überspringt Duplikate idempotent
  und leitet den Gesamtbetrag pro Zeile serverseitig ab. Das verhindert versehentliche
  Doppel-Importe und schützt vor fremdem Datenzugriff.

## [0.48.1] — 2026-06-26

### Geändert

- **„Neu berechnen" jetzt auch auf der Performance-Seite.** Die Aktion
  (Cost-Basis- und Snapshot-Neuberechnung aus dem Transaktions-Ledger) ist nun
  auf der Portfolio- UND der Performance-Seite verfügbar — beide zeigen Daten,
  die sie auffrischt. Logik in eine gemeinsame Komponente extrahiert.
- **Equity-Curve pro Bucket nutzt den Bucket-Benchmark.** Im „Performance-Verlauf"
  eines Buckets ist jetzt der konfigurierte Benchmark des Buckets (z. B. MTUM bei
  Satellite) der Standard und im Benchmark-Dropdown wählbar — statt fix S&P 500.

### Behoben

- Fehlende Benchmark-Kurve in der Bucket-Equity-Curve, wenn der Bucket-Benchmark
  nicht S&P 500 oder SMI war: der eigene Benchmark des Buckets liess sich nicht
  auswählen und wurde nicht gezeichnet.


## [0.48.0] — 2026-06-26

### Hinzugefügt

- **Neue Seite „Performance".** Eine eigene Lasche in der Seitenleiste bündelt
  jetzt alle Renditen- und Analyse-Auswertungen an einem Ort: Monatsrenditen,
  Top-Gewinner/Top-Verlierer, realisierte Gewinne, Gebühren und Steuern, Asset-
  und Sektor-Allokation sowie die Diversifikations-Kennzahl (HHI). Diese Widgets
  lagen bisher auf der Portfolio-Seite.
- **Neue Risiko-Kennzahlen.** Sharpe-, Sortino- und Calmar-Ratio, Volatilität
  (annualisiert), Information-Ratio und Rolling-Returns (1M/3M/6M/1J) — berechnet
  auf dem liquiden Rendite-Risikobuch. Die annualisierte Rendite ist zeitgewichtet
  (TWR) ausgewiesen und bewusst von der geldgewichteten XIRR-Gesamtrendite getrennt.
- **Faktor-Exposure (Alpha/Beta).** Zeigt die faktor-bereinigte Überrendite (Alpha)
  und die Betas gegenüber Markt, Momentum, Value, Quality, Small-Cap, Gold, Krypto
  und CHF-Wechselkurs inklusive t-Werten und Bestimmtheitsmass (R²).
- **Equity-Curve und Underwater-Drawdown.** Wertverlauf des Portfolios im Vergleich
  zum Benchmark sowie ein Drawdown-Chart, der zeigt, wie weit das Portfolio unter
  seinem letzten Höchststand liegt, plus rollierende 12-Monats-Rendite.
- **Auswertung je Bucket.** Eine Vergleichsleiste stellt Total und jeden eigenen
  Bucket nebeneinander (Wert, YTD, Differenz zum Benchmark, Abstand zum Höchststand).
  Pro Bucket lässt sich ein Akkordeon mit dem vollständigen Widget-Satz aufklappen
  (wird erst beim Öffnen geladen).
- **Konfigurierbarer risikofreier Zinssatz** (`RISK_FREE_RATE_PCT`, Standard 0)
  für die Sharpe-/Sortino-/Calmar-/Information-Ratio. Optional auf den SARON-/
  CHF-Geldmarktsatz setzbar.
- **Externe API:** neue Endpoints `/performance/risk-metrics`,
  `/performance/fee-summary` (war dokumentiert, aber noch nicht ausgeliefert),
  `/buckets/{id}/total-return` und `/buckets/{id}/fee-summary`; der Parameter
  `bucket_id` skopiert zusätzlich `/performance/history` und
  `/analysis/factor-decomposition` auf einen einzelnen Bucket.

### Geändert

- **Portfolio-Seite ist jetzt reine Positionsverwaltung.** Der Umschalter zwischen
  Aggregiert- und Pro-Bucket-Ansicht entfällt; die Bucket-Zugehörigkeit jeder
  Position erscheint stattdessen als farbiges Kürzel direkt in der Tabelle
  „Aktien & ETFs". Der Allokations-Alert verlinkt neu auf die Performance-Seite.

> Die Performance- und Renditeberechnung selbst ist unverändert. Die neuen
> Kennzahlen lesen die bestehende, cashflow-bereinigte Wertreihe nur aus —
> Immobilien, Vorsorge und Direktbeteiligungen bleiben wie bisher von der
> liquiden Performance ausgeschlossen.

## [0.47.6] — 2026-06-26

### Geändert

- Internes Cleanup: toter `count_as_cash`-Cash-Badge aus der Aktien-Tabelle
  entfernt (seit v0.47.5 laufen Geldmarkt-/T-Bill-ETFs im Liquiditäts-Widget,
  der Branch war unerreichbar). Kein funktionaler Effekt.

## [0.47.5] — 2026-06-26

### Behoben

- **`count_as_cash`-ETFs erscheinen jetzt im Liquiditäts-Widget.** Geldmarkt-/
  T-Bill-ETFs mit der Option „Als Cash zählen" wurden bisher in der Tabelle
  „Aktien & ETFs" geführt (mit Cash-Badge) statt im Liquiditäts-Widget —
  inkonsistent zur Cash-Quote, die sie bereits als Cash zählt. Sie werden nun
  in der Liquiditäts-Liste angezeigt (Badge „ETF · live", Ticker, Bestand
  `Anteile × Kurs`) und aus der Aktien-Tabelle entfernt; im Top-Mover-Widget
  zählen sie nicht mehr als Mover. Reine Anzeige-Konsistenz — Bewertung,
  Performance und Cash-Quote-Zahl unverändert.

## [0.47.4] — 2026-06-26

### Behoben

- **Geldmarkt-/T-Bill-ETF als `cash` angelegt → Phantom-Fehlbewertung.** Eine
  Position mit handelbarem Ticker (z.B. `IB01.L`), die als Typ `cash` geführt
  wurde, fiel durch die Live-Bepreisung (Cash steht in `_NON_YAHOO_TYPES`) und
  wurde im `cash`-Bewertungszweig als Fremdwährungs-Saldo `cost_basis_chf × FX`
  gerechnet. Bei echtem CHF-Einstand ergab das einen Phantom-Verlust in Höhe des
  FX-Abschlags (z.B. −19 % bei USD/CHF ≈ 0.81). Korrekt ist Typ `ETF` mit der
  Option „Als Cash zählen".

### Hinzugefügt

- **Guard gegen handelbaren Ticker auf `cash`/`pension`.** `POST`/`PUT` einer
  Position (UI und externe API) wird mit HTTP 422 abgewiesen, wenn ein
  Cash-/Vorsorge-Typ ein Handels-Signal trägt (yFinance-Ticker, CoinGecko-ID,
  Gold.org oder ein Börsen-Symbol als Ticker) — mit Hinweis auf das korrekte
  Modell `ETF` + „Als Cash zählen". Greift auch bei der Transaktions-Auto-Anlage;
  der Import hängt Cash-/Vorsorge-Positionen keinen yFinance-Ticker mehr an.
- **In-Place-Migration im Bearbeiten-Dialog.** Trägt ein Cash-Konto einen
  handelbaren Ticker, bietet der Dialog einen Direkt-Button „Zu ETF migrieren
  (live bepreisen)" — kein Löschen und Neuanlegen nötig.

### Geändert

- Echte `cash`/`pension`-Positionen werden beim Anlegen auf `pricing_mode=manual`
  gesetzt — schliesst nebenbei eine latente Recalc-Nullsetzung txn-loser
  Cash-Konten.

## [0.47.3] — 2026-06-26

### Geändert

- **Core/Satellite-Template: Satellite-Benchmark-Default jetzt MTUM** statt
  `^GSPC`. Ein Satellite-Bucket ist per Definition ein Momentum-/Breakout-Korb
  — der stil-korrekte Massstab ist MTUM (MSCI USA Momentum), nicht der
  niedrig-Beta-S&P-500. Betrifft nur **neu** aus dem Template erstellte Buckets;
  bestehende Buckets behalten ihren gesetzten Benchmark (kein rückwirkender
  Change). Der Core-Default bleibt URTH; die übrigen Template-Buckets
  (Spielgeld/Balanced/Kurz → `^GSPC`, Aggressiv → `^IXIC`) unverändert.

## [0.47.2] — 2026-06-26

### Hinzugefügt

- **MTUM als wählbarer Bucket-Benchmark.** `MTUM` (iShares MSCI USA Momentum
  Factor ETF) ist neu in der Benchmark-Allowlist (`constants/benchmarks.py`),
  hat einen Anzeigenamen („MSCI USA Momentum") und erscheint im Benchmark-
  Dropdown der Bucket-Einstellungen. Damit lässt sich ein Momentum-/Breakout-
  Bucket (Satellite) gegen einen stil-korrekten Massstab vergleichen statt
  gegen den niedrig-Beta-S&P-500: Über 2026-05-16…06-25 lag der Satellite-Sleeve
  +9,6 % gegen ^GSPC −0,7 % (scheinbar +10 pp Alpha), aber gegen MTUM +13,9 %
  (in Wahrheit ein Rückstand). Der Benchmark pro Bucket bleibt das bestehende
  Override-Feld `bucket.benchmark` (PATCH `/buckets/{id}`) — keine
  Kompositions-Heuristik, jeder Bucket ist gezielt setzbar.

## [0.47.1] — 2026-06-25

### Behoben

- **Allokations-Balkendiagramme: `count_as_cash`-ETFs jetzt konsistent als Cash.**
  Die „Anlageklasse"-Balken kamen bereits korrekt vom Backend (`by_type` → cash),
  aber der Hover-Tooltip und das client-seitig gerechnete Sektor-Chart
  gruppierten weiter nach `position.type` — ein cash-markierter ETF erschien im
  Tooltip unter „ETFs" und tauchte im Sektor-Chart unter seinem Aktien-Sektor auf.
  Jetzt werden cash-klassifizierte ETFs im Typ-Tooltip unter „Cash" geführt und
  aus dem Sektor-Chart ausgeschlossen (wie Cash/Pension). Die Währungsallokation
  zählt sie weiterhin (echte FX-Exposure).

## [0.47.0] — 2026-06-25

### Hinzugefügt

- **T-Bill-/Geldmarkt-ETFs als Cash führen** — neues Flag `count_as_cash` pro
  Position. Eine so markierte ETF-Position bleibt eine regulär bepreiste
  Wertschrift (Marktwert = `Anteile × Kurs × FX`, Performance und PnL
  unverändert), wird aber als Cash klassifiziert: sie zählt in der
  Anlageklassen-Allokation (`by_type` → `cash`), in der Cash-Quote sowie in den
  Portfolio- und Bucket-Snapshots (`cash_chf`) und ist aus der Core/Satellite-
  Aufteilung ausgenommen. Im Add-/Edit-Dialog erscheint bei Typ ETF eine
  Checkbox „Als Cash zählen (Geldmarkt-/T-Bill-ETF)"; in der Portfolio-Tabelle
  kennzeichnet ein „Cash"-Badge solche Positionen.
- **External API in Parität**: `count_as_cash` ist über `POST /positions` und
  `PUT /positions/by-id/{id}` (Scope `write`) setzbar und wird in jeder Position
  des `/positions`- und `/portfolio/summary`-Response zurückgegeben. Doku:
  `docs/EXTERNAL_API.md`.

### Migration

- `alembic upgrade head` ausführen (Migration 086 fügt die Spalte
  `positions.count_as_cash` hinzu — additiv, `NOT NULL DEFAULT false`, kein
  Backfill, kein Lock-Risiko, Downgrade vorhanden). Läuft beim Container-Start
  automatisch via Entrypoint.

## [0.46.0] — 2026-06-24

### Hinzugefügt

- **Volle UI-Schreib-Paritaet der External API** — jede Funktion, die im UI
  möglich ist, ist jetzt auch über `/api/v1/external/*` (Header `X-API-Key`,
  Scope `write`) steuerbar. Neu schreibbar: Positionen (CRUD + Recalculate),
  Immobilien (Objekte/Hypotheken/Ausgaben/Einnahmen), Private Equity (Holdings/
  Bewertungen/Dividenden), Edelmetalle (Items/Ausgaben), Pending-Dividenden
  (confirm/dismiss), Buckets (CRUD, Templates, Split/Move, Import-Rules,
  Backfill, Migration-Rollback), Performance-Aktionen (Recalculate,
  Fix-Total-CHF, Snapshot-Regen, Earnings-Refresh), Screening-Scan,
  ETF-Sektorgewichte, EPS-Schwellen, Resistance, Watchlist-Tags, Settings +
  Onboarding sowie der komplette Import-Flow (parse/analyze/mapping/confirm/
  profiles). Geteilte Kernlogik mit dem internen UI über `_core`-Funktionen;
  jeder Schreibvorgang hinterlässt einen atomaren `ApiWriteLog`. Doku:
  `docs/EXTERNAL_API.md`.

### Sicherheit

- **Bewusst NICHT über die External API exponiert**: Secret-Writes (SMTP/ntfy/
  FRED/FMP/Finnhub-API-Keys, API-Token-Erstellung), Auth/Identität
  (Login/MFA/Passwort/Sessions/Account-Delete) und Admin-Funktionen
  (User-Management, Invite-Codes) — bleiben JWT/UI- bzw. admin-only.

### Migration

- `alembic upgrade head` ausführen (Migration 085 erweitert die
  `api_write_log.action`-Whitelist um alle neuen Schreib-Aktionen). Läuft beim
  Container-Start automatisch via Entrypoint. **Ohne diese Migration schlägt der
  erste externe Schreibzugriff mit HTTP 500 fehl** (atomarer Audit-Log-Insert
  gegen den CHECK-Constraint rollt die Mutation zurück).

## [0.45.0] — 2026-06-23

### Hinzugefügt

- **Index-Filter im EPS-Scanner** — neuer Filter `sp500` / `sp400` / `sp600`
  (UI-Sidebar, interne API und External API). Jede Ergebniszeile trägt nun ein
  `index`-Feld; in der Tabelle zeigt ein Mid- bzw. Small-Cap-Badge die
  Index-Zugehörigkeit, in der Detail-Ansicht steht der Index in der Kopfzeile.

### Geändert

- **EPS-Scanner-Universe von S&P 500 auf S&P Composite 1500 erweitert**
  (S&P 500 + 400 MidCap + 600 SmallCap, 1503 Titel). Damit deckt der Scanner das
  Mid- und Small-Cap-Growth-Segment ab, in dem Record-, Turnaround- und
  Super-Quartal-Signale erfahrungsgemäss am stärksten greifen.
- **Reproduzierbarer Universe-Generator** — neues Skript
  `scripts/gen_us_universe.py` erzeugt die Konstituentenliste aus den
  Wikipedia-Indexseiten. Das Modul `sp500_universe.py` wurde zu
  `us_equity_universe.py` umbenannt.

### Dokumentation

- **External-API-Doku** (`docs/EXTERNAL_API.md`) um den `index`-Parameter und
  das neue `index`-Feld pro Ergebniszeile ergänzt.

### Deploy-Voraussetzungen

- Nach dem Deploy den EPS-Refresh-Worker-Job manuell anstossen oder auf den
  nächsten Cron-Lauf um 04:00 CET warten, damit das erweiterte Universe
  (1503 Titel) vollständig befüllt wird.

## [0.44.0] — 2026-06-23

### Hinzugefügt

- **EPS-Scanner** — neues Analyse-Werkzeug unter `/eps-scanner` (Route, Sidebar-Eintrag).
  Scannt das S&P 500 sowie deine eigenen Portfolio-Positionen und Watchlist-Einträge
  auf Quartals-Gewinn-Momentum (Reported EPS, Quelle: Finnhub mit yfinance-Fallback).
  Drei komplementäre Setups:
  - **Super-Quartal** — YoY-Wachstum ≥ Schwelle (Default 25 %), gleichzeitig
    beschleunigt gegenüber den Vorquartalen, positive Vorjahresbasis, kein
    Einmaleffekt. *Hinweis: Die Schwellenwerte sind Arbeits-Defaults und noch nicht
    durch einen Forward-Return-Backtest validiert — das Setup zeigt Momentum,
    keine Kauf-Empfehlung.*
  - **Record-Quartal** — jüngstes Quartal entspricht dem absoluten EPS-Hoch im
    laufenden 8-Quartals-Fenster (Niveau-Signal, unabhängig vom Super-Quartal).
  - **Turnaround** — Verlust-zu-Gewinn-Übergang: im 8-Q-Fenster war mindestens
    ein Quartal verlustig, das jüngste Quartal ist wieder profitabel.
  Filter sind kombinierbar (UND-Verknüpfung). Jeder Filter hat einen erklärenden
  Tooltip.
- **EPS-Detail-Modal** — Klick auf einen Ticker öffnet ein Modal mit
  Recharts-Balkendiagramm der letzten 8 Quartale (YoY-Wachstum, EPS absolut),
  Quartals-Tabelle und grossem TradingView-Chart.
- **EPS-Kontext-Widget auf der Aktiendetailseite** — zeigt, ob ein Ticker im
  EPS-Scanner vertreten ist (Record-, Super- oder Turnaround-Quartal), mit
  Direktlink zum Scanner (Deep-Link via `?search=TICKER`).
- **Hover-Chart (MiniChartTooltip)** — Mouse-over auf einen Ticker im EPS-Scanner
  zeigt einen Mini-Kursverlauf, Firmennamen und GICS-Sektor (S&P-500-Metadaten
  aus Wikipedia).
- **Suchfunktion im EPS-Scanner** — server-seitige Freitext-Suche nach Ticker
  oder Firmenname; verlinkbar per `?search=` URL-Parameter.
- **EPS-Scanner in der External API** — drei neue Read-Only-Endpoints
  (Scope `read`):
  - `GET /api/v1/external/eps-scanner/results` — paginierte Ergebnistabelle mit
    allen Filtern.
  - `GET /api/v1/external/eps-scanner/thresholds` — aktive Filter-Schwellen des
    Token-Eigentümers.
  - `GET /api/v1/external/eps-scanner/status` — Daten-Freshness und Worker-Status.
- **Worker-Job EPS-Refresh** — täglicher Cron um 04:00 CET befüllt `eps_quarterly`
  (Migration 084). Erfordert `FINNHUB_SYSTEM_API_KEY` in der Umgebung; ohne Key
  wird auf yfinance-Fallback zurückgefallen (Abdeckung geringer).
- **ZigZag-Indikator** — auf der Aktiendetailseite kann der eingebaute
  TradingView-ZigZag-Indikator per Toggle ein- und ausgeblendet werden.
  Standardmässig aktiv.

### Deploy-Voraussetzungen

- `alembic upgrade head` ausführen (Migration 084 legt `eps_quarterly`-Tabelle an).
- Neue Env-Variable `FINNHUB_SYSTEM_API_KEY` setzen (System-Key für universe-weite
  EPS-Abfragen). Ohne Key läuft der Scanner mit yfinance-Fallback, Abdeckung und
  Datenqualität sind dabei eingeschränkt.
- Nach dem ersten Deploy den Worker-Job manuell anstossen oder auf den nächsten
  Cron-Lauf um 04:00 CET warten, damit die Tabelle befüllt wird.

## [0.43.1] — 2026-06-19

### Behoben

- **Inception-Teiljahr in den Monatsrenditen ausgeblendet** — das Jahres-Total
  des ersten (Teil-)Jahres wies einen Phantom-Gewinn aus (XIRR ab Startwert 0,
  inklusive der statischen Cash-/Vorsorge-Baseline, die als Rendite gewertet
  wurde). Das Inception-Teiljahr wird in der Monats-Heatmap nun ausgeblendet,
  sofern weitere Jahre vorhanden sind; brandneue Konten sehen ihr erstes Teiljahr
  weiterhin. Die Dietz-/XIRR-Berechnung selbst bleibt unverändert, Folgejahre
  bleiben korrekt.

## [0.43.0] — 2026-06-19

### Behoben

- **Drawdown-Bremse rechnet jetzt cash-flow-bereinigt** — die Bremse las bisher
  rohe Snapshot-Marktwerte; Ein-/Auszahlungen und gestaffelte Käufe (DCA) liessen
  den Wert steigen oder fallen und täuschten so einen Drawdown vor, der gar keiner
  war. Portfolio- und Bucket-Drawdown laufen jetzt über dieselbe indexierte
  TWR-Serie (zeitgewichtete Rendite) — nur echte Kursbewegungen zählen, nicht
  deine Geldflüsse. (16d4b6b, 3b6b4bd)
- **London-ETFs in Pence wurden ~100× zu hoch bewertet** — `.L`-Titel, die in
  Pence (GBX) statt Pfund notieren (z.B. SWDA.L), wurden in der Wert-Rekonstruktion
  nicht umgerechnet. Das verfälschte den Verlauf unter «Performance», die
  Faktor-Analyse und den Bucket-Drawdown. Korrekt umgerechnet; USD-notierte
  LSE-Titel (z.B. EIMI.L) bleiben unangetastet. (6c461b2)
- **CHF-Werte des Drawdowns stimmen jetzt mit den Prozenten überein** — Höchst-,
  Tiefst- und laufender Höchststand (in CHF) werden aus derselben indexierten
  Serie abgeleitet wie die Prozentwerte. Der Tiefststand liegt damit nie mehr über
  dem Höchststand. (c26d2fe)
- **Bucket-Drawdown ist für kleine Bucket-Bestände robust** — abgesicherte
  TWR-Quelle mit Schutz gegen Umbenennungen, gegen Werte vor dem ersten Trade und
  gegen Null-Kollaps. (3b6b4bd, 39e4624)
- **Nachgetragene und rückdatierte Trades verfälschen die Rendite nicht mehr** —
  «Snapshots neu erstellen» baut jetzt auch die Bucket-Snapshots aus dem
  Transaktions-Verlauf neu auf (vorher blieb der erfasste Netto-Geldfluss veraltet).
  Gold- und Krypto-Bestände werden dabei korrekt bewertet (aktueller Wert als
  Rückfall, Krypto in USD mit Wechselkurs). (cf86e44, 883591d, 7d133cf)
- **Verwaiste Preis-Alarme lösen nicht mehr aus** — Alarme zu nicht mehr
  beobachteten Titeln werden deaktiviert statt ausgelöst. (f861f77)
- **Stop-Loss-Banner aktualisiert sich sofort** — nach dem Setzen oder Entfernen
  eines Stop-Loss (auch für alle Positionen auf einmal) verschwindet bzw.
  erscheint der Hinweis ohne Neuladen der Seite. (7ff4e70)
- **Transaktions-Gesamtbetrag wird serverseitig berechnet** — der CHF-Gesamtwert
  einer Transaktion wird zuverlässig auf dem Server abgeleitet; realisierte
  Gewinne werden nach jeder Änderung neu berechnet. (2475539)

### Hinzugefügt

- **Zeitraum «6 Monate» im Performance-Verlauf** der externen API
  (`/performance/history`). (3c9c0c5)

### Geändert

- **«Neu berechnen» stösst jetzt eine Snapshot-Neuerstellung im Hintergrund an** —
  nach dem Neuberechnen sind die Verlaufsdaten ohne weiteres Zutun konsistent.
  (996f96d)

## [0.42.0] — 2026-06-10

### Sicherheit

- **Cross-User-Schreibzugriff über Import-Confirm geschlossen** — client-geliefertes
  `position_id` wird jetzt gegen die eigenen Positionen validiert (fremde/unbekannte
  IDs werden übersprungen); zusätzlich filtern alle Recalculate-Queries Transaktionen
  nach dem Positions-Eigentümer (Defense in Depth). (Review 2026-06-10, C1)
- **Rate-Limiting hinter dem Proxy repariert** — alle Clients teilten sich die
  nginx-Container-IP als Limit-Key; ein einzelner Client konnte Login/Passwort-Reset
  für alle User aussperren. nginx überschreibt `X-Forwarded-For` jetzt (statt
  anzuhängen, Spoofing-Schutz; hinter Cloudflare via `CF-Connecting-IP`-Map), uvicorn
  vertraut dem Header, der Limiter keyt auf die echte Client-IP. (H6)
- **Assessment-Cache leakte per-User-Resistance** — `manual_resistance` ist jetzt
  Teil des Cache-Keys; vorher sah User B bis 15 Min das mit User As manuellem
  Widerstand berechnete Signal. (H7)
- E-Mail-HTML in Preis-Alerts escapet User-Strings (`html.escape`); `/change-email`
  validiert das E-Mail-Format; Import-Upload-Rohdateien (PII) werden stündlich vom
  Worker aufgeräumt statt nur beim nächsten Upload.
- **Dependency-Patches** (Audit-Auflage): pyjwt 2.13.0, cryptography 46.0.7,
  python-multipart 0.0.27; `npm audit fix` (react-router Open-Redirect, postcss)
  → 0 bekannte Vulnerabilities im Frontend. Offen für 0.42.1: starlette-Advisory
  PYSEC-2026-161 (Fix erst in starlette 1.x, braucht FastAPI-Bump — separat testen).

### Behoben (Review 2026-06-10 — 6-Agent-Sweep, alle Findings)

- **Breakout-Alerts feuerten seit v0.21.4 nie** — der Service importierte eine
  nicht-existente Funktion (`download_and_analyze` statt `_download_and_analyze`);
  der ImportError wurde pro User als Warning verschluckt. Fix inkl. `to_thread`
  für den blockierenden Download und Regressionstest, der ALLE Imports des Moduls
  auflöst. (H1)
- **GBX-Pence im Live-Bewertungspfad** — Pence-quotierte `.L`-Ticker (z.B. SWDA.L)
  wurden 100× zu hoch bewertet; die Korrektur existierte nur im Snapshot-Regen-Pfad.
  Neu: zentrale Quote-Währungs-Erkennung (`yf_quote_currency`, 7d-Cache) beim
  Schreiben in den Preis-Cache und beim Historie-Backfill — erkennt auch
  USD-quotierte LSE-Titel (EIMI.L) korrekt. Gleicher Fix im Dividenden-Pfad
  (GBp → GBP, /100, vorher stiller fx=1.0-Fallback). (H2, H3)
- **PE-Tabellen fehlten in Base.metadata** — `alembic autogenerate` hätte
  DROP TABLE generiert, Fresh-Installs via seed hatten keine PE-Tabellen. (H4)
- **Advisory-Lock im Worker leakte über Pool-Connections** — Lock und Unlock
  liefen auf verschiedenen Connections; ein hängendes Lock liess Kurs-Refreshes
  bis zu 1h still skippen. Lock läuft jetzt auf einer dedizierten, für die
  Job-Dauer gehaltenen Connection; Skips werden geloggt. (H5)
- **Snapshot-Regeneration ohne Cash** — regenerierte Snapshots führten Cash/
  Vorsorge-Salden nicht (`cash_chf=0`), zählten Deposits aber als Cashflow →
  fälschlich negative Renditen in Einzahlungsmonaten und ein Wertsprung an der
  Regen→Daily-Grenze. Salden werden jetzt mitgeführt (heutiger Saldo back-solved,
  deposit/withdrawal mutieren ihn). (H8)
- **XIRR zeigte neuen Usern −99 %** — degenerierte Cashflows (alle am selben Tag)
  liefen in der Bisection gegen −0.99; jetzt `None`. (M1)
- **Dividenden-Brutto/Quellensteuer in Originalwährung als CHF ausgewiesen** —
  Aggregation multipliziert jetzt mit `fx_rate_to_chf`. (M2)
- **Oversell machte die Cost-Basis negativ** — `sell_ratio` wird auf 1.0 geklemmt
  (Recalculate, Debug und Snapshot-Regen) mit Warn-Log. (M3)
- **JPY fehlte im Worker-FX-Set** — `JPYCHF=X` wird jetzt refresht; der
  Snapshot-Pfad fällt bei fehlender FX-Rate nicht mehr still auf 1.0 zurück,
  sondern auf Stale-Rate (30d) bzw. Cost-Basis. (M4)
- **Earnings-Quality-Cap griff nach den Earnings** — vergangene Termine werden
  beim Fetch verworfen und der Scorer prüft `0 <= days < 7`; vorher blockierte
  "Earnings in −2 Tagen" genau das Post-Earnings-Breakout-Fenster. (M9)
- **Junge Listings wurden im Score doppelt bestraft** — `no_data` beim
  2-Tages-Breakout-Confirm und NaN-Vergleiche bei MA200-rising zählen jetzt als
  `None` (fallen aus dem Nenner) statt als Fail. (M10)
- **Worker/Async-Härtung** — `rollback()` im Screening-Scan-Fehlerpfad (Scan hing
  sonst ewig auf "running"), `classify_tickers_bulk` via `to_thread`,
  yfinance-Semaphoren auf ≤ 3 (`.calendar`-Bursts = IP-Ban-Risiko), ungedrosselte
  Screening-SMA-Einzeldownloads gedrosselt, Snapshot-Regen-Task nach Import mit
  Strong-Reference (GC konnte ihn vor Abschluss einsammeln).
- **Alert-Dedup erst nach Zustellung** — Breakout- und ETF-200DMA-Alerts setzten
  den 24h-Dedup-Key beim Erkennen; ein SMTP-Ausfall unterdrückte den Alert ohne
  Zustellung. Jetzt wie im Rule-Alert-Service: Dedup nur nach erfolgreichem Kanal. (M16)
- **Import-Confirm idempotent** — serverseitige Duplikat-Re-Prüfung statt Vertrauen
  ins Client-Flag (Doppelklick/Retry buchte die Datei doppelt); Wizard-`date_format`
  wird jetzt tatsächlich angewendet (US-CSVs wurden still als DD/MM geparst);
  `parse_num` strippt typografische Apostrophe, behandelt "1,234.56" korrekt und
  meldet Parse-Fehler als Zeilen-Warnung statt still 0. (M13–M15)
- **Frontend** — Endlos-Fetch-Loop in der Watchlist-Tabelle (Tags wurden im
  Latenz-Takt gepollt); Multi-Tab-Refresh-Race führte zu globalem Force-Logout
  (Cross-Tab-Lock via Web Locks API); API-Fehler wurden in Transaktionen/Orders
  als leere Liste maskiert; StockDetail-Panels verschwanden bei HTTP-Fehlern still;
  hängende Request-Queue bei fehlgeschlagenem Token-Refresh; A11y (FocusTrap/ESC
  auf 3 Modals); MFA-Klartext-Passwort wird bei Abbruch gelöscht.
- **MRS-History**: auch Early-Return-Leerresultate werden 5 min negativ-gecached
  (yf-Hammering); `cache.clear()` leert jetzt auch den In-Memory-Layer;
  Bucket-Backfill verkettet die Wealth-Index-Chain korrekt um existierende
  Snapshots herum; toter `fx_source`-Branch im Swissquote-Parser vereinheitlicht.

### Geändert

- **Schema-Hygiene**: `seed.py` baut Fresh-DBs via `alembic upgrade head` statt
  `create_all` + Stamp (Migration-only-DDL fehlte sonst dauerhaft); Models und
  Migrations-Stand sind abgeglichen — `alembic check` ist grün und taugt als
  CI-Gate. Migration 082 verbreitert Fernet-Felder auf `Text`, Migration 083
  erzwingt NOT NULL auf 8 gedrifteten Spalten (mit Backfill). `ntfy_config`
  nutzt timezone-aware Datetimes passend zu den TIMESTAMPTZ-Spalten.
- **Signal-Sprache im Glossar** neutralisiert ("bei Breakout handeln" /
  "Wenn nein → verkaufen" → neutrale Kriterien-Formulierungen, Regel 10).
- **UI-Konsistenz**: hartcodierte `de-CH`-Locales (29 Stellen) auf die zentralen
  format.js-Formatter umgestellt (respektiert die User-Zahlenformat-Einstellung);
  Umlaut-Schäden (ae/oe/ue) in Backend-Fehlermeldungen und Frontend-Texten korrigiert.

### Hinzugefügt

- **Preis-Historie-Backfill** — neue Positionen bekommen beim Anlegen automatisch
  2 Jahre Tages-Schlusskurse in `price_cache` (`backfill_price_history` in
  `cache_service`, Hook in `_seed_safe`). Vorher akkumulierte der DB-Fallback
  von `_get_close_series` erst ab Anlage-Datum — zu wenig für MRS (≥14 Wochen)
  und die 200-DMA, wenn yfinance im Web-Prozess klemmt (Befund TSM 2026-06-10:
  External-MRS reproduzierbar leer). One-off-Script für Bestandspositionen:
  `python -m scripts.backfill_price_history` (idempotent, on_conflict_do_nothing).
- **External MRS: `warnings`-Feld** — `GET /v1/external/analysis/mrs/{ticker}`
  liefert bei leerem `data` ein `warnings`-Array statt eines stillen `[]`
  (für API-Konsumenten nicht von fehlender Coverage unterscheidbar). Dazu
  präzise WARNING-Logs in `get_mrs_history` (welches Bein fehlte: Stock/Bench-
  Serie oder Wochen-Overlap < 14).
- **`/portfolio/positions-without-stoploss`: `market_value_chf` + `type`** —
  der External-Endpoint lieferte nur Stückzahl/Preis; Konsumenten (Stop-Lücken-
  Reports) brauchen den CHF-Marktwert direkt, ohne Join gegen `/portfolio/summary`.

- **Faktor-Decomposition serverseitig** — `GET /api/analysis/factor-decomposition`
  rechnet die OLS-Regression der liquiden Portfolio-Tagesrenditen (raw=true,
  liquid=true) gegen ein fixes Faktor-Menu (SPY/MTUM/VLUE/QUAL/IWM/GLD/BTC-USD/
  USDCHF=X) serverseitig und liefert Betas, Standardfehler, t-Statistiken, R²,
  adj. R² und n_obs. Ersetzt den clientseitigen TradingView-OLS-Tanz (8 Serien à
  ~165k Zeichen + hart verdrahtete Exchange-Quirks). Alle 8 Ticker werden in
  **einem** gebündelten yfinance-Download geholt (kein Burst-429). Alle Serien
  werden auf den NYSE-Handelskalender alignt, wobei Wochenend-Bewegungen per
  Level-Forward-Fill in die nächste Session **kompoundiert** werden — damit
  behalten Portfolio- und BTC/FX-Returns das Wochenende (BTC-Beta nicht mehr
  unterschätzt, Stichprobe nicht halbiert). USDCHF läuft als eigener Faktor
  (CHF-Sicht-FX-Exposure). Reine Lese-Operation, berührt keine
  Performance-Berechnung. `services/factor_decomposition_service.py`.
  Auch über die External-API gespiegelt:
  `GET /api/v1/external/analysis/factor-decomposition?period=1y|2y|3y|5y|all`
  (X-API-Key, `read`-Scope) — damit headless-Clients den Endpoint nutzen können.
- **Fill-Reconciliation für Pending-Orders** — eine offene Order wird automatisch
  als `filled` markiert und mit der Transaktion verlinkt, sobald eine passende
  buy/sell-Transaktion auftaucht (manuelle Buchung, externes `POST /transactions`
  oder CSV-Import) — ohne manuelles `/fill`. Match bewusst streng: gleicher Ticker
  + Seite + **exakt** gleiche Stückzahl, Order `open` & innerhalb ±35d der Anlage,
  FIFO bei Mehrfachtreffern. Verhindert, dass importierte/extern gebuchte
  Ausführungen Orders offen lassen und ein späteres `/fill` eine Duplikat-
  Transaktion erzeugt. Spiegelt den bestehenden Dividenden-Auto-Match.
  Auto-Cancel ist **nicht** enthalten (kein Signal in Transaktionen ableitbar).
  `services/pending_order_service.py` (`try_auto_fill_order`).
- **Price-Staleness-Guard** — täglicher Worker-Job (07:40 CET) flaggt **gehaltene**
  Positionen (`shares > 0`) **und aktive Watchlist-Items**, deren letzter Kurs
  gegenüber dem frischesten Ticker > 5 Tage zurückliegt (oder gar keine
  `price_cache`-Zeile haben), und mailt den Operator. Fängt stille
  yfinance-Feed-Tode (umbenanntes/delisted Symbol), bevor ein eingefrorener Preis
  Performance/MRS/Score bzw. einen Screening-Kurs verfälscht. Geschlossene
  Positionen (`shares = 0`, oft `is_active=true`) und Crypto-Watchlist-Items
  (CoinGecko-bepreist) werden übersprungen, um Fehlalarme zu vermeiden. Misst gegen
  den frischesten Peer statt gegen "heute" → absorbiert Wochenenden/Feiertage.
  `services/price_staleness_service.py`, Job `price_staleness_check`.
- **External-API: `/performance/history?raw=true`** — Daily-Bypass. Liefert die
  ungedownsamplete tägliche `portfolio_indexed`-Kurve (statt 5-Tage-Ausdünnung
  bei Ranges > 1 Jahr) für empirische Auswertungen wie Faktor-Regression und
  Event-Study, die jede echte Tagesbeobachtung brauchen. Die Serie wird dabei an
  der **echten Inception** (erste Transaktion) verankert statt am angefragten
  Start — `period=all&raw=true` beginnt also bei `min(transaction_dates)`, nicht
  beim 2000-Default; das vermeidet ein synthetisches Pre-Inception-Plateau, das
  statische Cash/Vorsorge-Positionen sonst (Index auf 100 festgenagelt) erzeugen.
  Es wird **keine** synthetische Pre-Inception-Historie erzeugt. Default
  (`raw=false`) inkl. UI-Verhalten unverändert. Doku: `docs/EXTERNAL_API.md`.
- **External-API: `/performance/history?liquid=true`** — liefert nur das
  Rendite-Risikobuch (stock/etf/crypto/commodity inkl. Gold+BTC); Cash **und**
  Vorsorge werden ausgeschlossen. Default zählt Vorsorge als Cash mit (Konvention
  wie `PortfolioSnapshot`) — der konstante Null-Rendite-Ballast dämpft sonst
  Faktor-Betas/Vol für Risk-Faktor-/Event-Study-Analysen. PE + Immobilien sind
  ohnehin immer ausgeschlossen. Kombinierbar mit `raw=true`.
- **External-API: volles CRUD auf `/api/v1/external/transactions`** — Buchen
  (`POST`), Ändern (`PUT`), Löschen (`DELETE`) über ein `write`-Token, volle
  Paritaet zum UI (Position-Auto-Anlage, Positions-Reversal beim Delete,
  Snapshot-Regen, Dividend-Match). Whitelist-Schemas mit `extra="forbid"`;
  Duplikat-Prüfung bleibt caller-seitig. Migrationen 080/081 erweitern die
  `api_write_log.action`-Whitelist. Doku: `docs/EXTERNAL_API.md`.

### Geändert

- **MRS-Cache: leere Resultate nur noch 5 min cachen** — `get_mrs_history`
  cachte auch erfolgreich berechnete *leere* Resultate 1h. Nach einem
  Preis-Historie-Backfill verzögerte das die Heilung des Endpoints um bis
  zu 1h. Leere Resultate bekommen jetzt TTL 300s (verhindert weiterhin
  yf-Hammering pro Request), nicht-leere unverändert 1h.
- **Doku: Score-Semantik in `EXTERNAL_API.md`** — neuer Abschnitt zu
  `GET /analysis/score/{ticker}` erklärt `score`/`max_score`/`pct`/`rating`:
  variabler `max_score` (nicht bewertbare Kriterien fallen aus dem Nenner),
  `pct` als modifier-bewusster Anzeige-Score (≠ score/max_score) und das
  Risk-First-`rating` über die Quality-Variante (nur negative Modifier).
  Konsumenten-Feedback aus dem Finance-Workspace (Handover 2026-06-10).
- **Stop-Loss-Methode defaultet auf `manual`** — `update_stop_loss` und
  `batch_update_stop_loss` schreiben bei fehlender Methoden-Angabe nicht mehr
  `null` (External-Konsumenten lesen das Feld im Status-Report; Alt-Einträge
  CAT/EQIX zeigten `method: null` trotz gesetztem Stop).

### Behoben

- **`/api/health` meldete veraltete Version 0.40.0** — `backend/version.py`
  (`APP_VERSION`) wurde beim v0.41.0-Release nicht mitgezogen; package.json
  und Health-Endpoint widersprachen sich. Auf 0.41.0 nachgezogen, der
  Release-Agent prüft die Stelle jetzt explizit mit.
- **Dataroma-Grand-Portfolio erzeugte Klassen-Ticker mit Punkt statt Bindestrich**
  — `fetch_grand_portfolio` scrapte `BRK.B`/`BF.B` direkt, während `sec_13f_service`
  + `capitoltrades_scraper` die System-Konvention `BRK-B` liefern. Im
  Smart-Money-Consensus (`screening_service`, nach Ticker-String gekeyt) splittete
  derselbe Titel dadurch in zwei Einträge und der aggregierte Score zerfiel. Jetzt
  auf `-` normalisiert — gleicher Fix wie zuvor bei CapitolTrades.
- **Backfill-Script: geschlossene 0-Share-Positionen deaktivieren** —
  `scripts/deactivate_zero_share_positions.py` (Dry-Run by default, `--apply` zum
  Schreiben) wendet `transaction_service._sync_active_state` auf Legacy-Positionen
  an, die `shares <= 0` aber noch `is_active=true` sind (entstanden vor dem
  Auto-Deactivate oder über einen Nicht-Transaktions-Pfad). Cash/Vorsorge/
  Immobilien/PE bleiben unberührt (`shares != 0`). Idempotent. Räumt die auf Prod
  beobachtete Daten-Hygiene-Altlast (~18 Positionen) auf.
- **CapitolTrades-Scraper erzeugte Klassen-Ticker mit Punkt statt Bindestrich**
  — `_clean_ticker` konvertierte `BRK/B` → `BRK.B`, was den yfinance-Kurs-Fetch
  bricht (Yahoo nutzt `BRK-B`). Jetzt auf die System-Konvention `-` normalisiert
  (gleich wie `sec_13f_service`). Verhindert, dass Screening-Hits stille
  „delisted"-Fehler im 60-s-Refresh erzeugen.
- **Roche totes yfinance-Symbol korrigiert (`ROG.SW` → `ROP.SW`)** — Roches
  Genussschein wurde an der GV vom 2026-03-10 in einen Partizipationsschein
  umgewandelt; Yahoo liess `ROG.SW` ~2026-05-19 fallen, was alle 60 s
  yfinance-Delisted-Fehler erzeugte. `yfinance_ticker` auf den korrekten Nachfolger
  `ROP.SW` gestellt (NICHT `RO.SW` — Inhaberaktie mit ~2–5 % Aufschlag, anderes
  Wertpapier). Hinweis: die Position ist geschlossen (`shares = 0`), daher kein
  Wert-/Performance-Effekt — der Fix stoppt nur das Error-Rauschen und liefert den
  korrekten Kurs bei einem allfälligen Re-Buy. Auf Prod separat nachziehen.
  Diagnose: `SPIKE_SIX_COVERAGE.md`.
- **External-API `POST /transactions` schrieb den Audit-Log in einem zweiten
  Commit** — bei fehlendem CHECK-Whitelist-Wert führte das zu einem 500 *nach*
  bereits committeter Buchung; Caller-Retry erzeugte Duplikate. Audit-Log wird
  jetzt atomar mit der Mutation committet.

## [0.41.0] — 2026-05-25

### Hinzugefügt

- **Branchen-Drill-down** (`/branchen`, MarketIndustries): Jede Branchenzeile lässt sich per Chevron aufklappen und zeigt die Einzelaktien dieser Branche — sortiert nach Marktkapitalisierung (max. 50). Sub-Tabelle: Ticker (TradingView-Symbol-Link), Unternehmensname, Intraday-Performance, gewählte Periode, MCap. Nur eine Branche gleichzeitig geöffnet (Single-Expand), Lazy-Load beim ersten Öffnen. A11y: `aria-expanded` + `aria-controls` auf dem Chevron-Button.
  - Neuer Service `services/tradingview_industries_service.py`: `fetch_industry_members(industry_name, *, limit)` filtert die TradingView-Scanner-API nach `industry == <Name>`, sortiert nach MCap desc, Limit 1–200; `get_industry_name_for_slug(db, slug)` löst slug→Anzeigename gegen den letzten MarketIndustry-Snapshot auf — dient zugleich als Whitelist gegen Scanner-Filter-Injection.
  - Interner Endpoint `GET /api/market/industries/{slug}/members?limit=50` (JWT-Auth, 1h-Cache, 404 bei unbekanntem Slug, 502 bei Scanner-Fehler, 30/min).
  - Externer Endpoint `GET /api/v1/external/market/industries/{slug}/members` (API-Key-Auth, 24h-Cache) — dokumentiert in `docs/EXTERNAL_API.md`.
  - 17 neue Tests über drei Dateien (`test_market_api.py`, `test_external_v1_industries.py`, `test_tradingview_industries_service.py`).
- **Smart-Money-Dashboard** (`/smart-money`): Neues Analyse-Dashboard mit Composite-Score 0–100 aus Insider-Käufen, Superinvestor-Positionen, Aktienrückkäufen, Congressional-Trading, Short-Trend und weiteren Quellen. Grid mit Pagination + serverseitigem Filter, Detail-Modal (breiter, TradingView-Link), MiniChart-Tooltip. Cron-Job für täglichen Composite-Scan. Sidebar-Link.
  - `score_display`-Feld in Screening-Endpoints der externen API ergänzt.
- **Screening: Multi-Value-Filter + `all_sectors`** in `/results`: Mehrere Sektoren gleichzeitig filterbar; neues `all_sectors`-Feld liefert die vollständige Sektor-Liste für Autocomplete.
- **Screening: Quant-Probe** — Form-4-Insider-Cluster + Estimate-Revisions als neue Scan-Dimensionen.
- **Realisierte Gewinne: Bucket-Filter** — Tabelle der realisierten Gewinne lässt sich nach Bucket filtern.
- **External-API: `bucket_id_target` + Currency-Override** für Pending-Orders-Endpoints.
- **Orders: Fill-Modal** am TransactionCreate-Layout angeglichen.
- **Equity-only-Universum-Filter** (Quant/Screening) via shared Helper — schliesst Krypto, Edelmetalle und illiquide Positionen aus dem Scan-Universum aus.

### Geändert

- **Seite "Markt & Sektoren" in "Marktklima" umbenannt** — Heatmap und Sektor-Rotation wurden entfernt; der verbleibende Makro-Inhalt passt besser unter "Marktklima".
- Veraltetes Screening-Cockpit entfernt (abgelöst durch Smart-Money-Dashboard).
- `services/settings_service.ALERT_CATEGORIES` ergänzt um `drawdown_brake_bucket` (war bisher in UI gelistet, aber Backend-Validierung lehnte Save ab — Bugfix) und `bucket_total_drift`.

### Hinzugefügt (Bucket-Analyse + Cross-Bucket-Constraints)

- **Bucket-Korrelations-Matrix** (Settings → Buckets, sichtbar ab 2 User-Buckets): paarweise Korrelationen zwischen Buckets über `bucket_snapshots`-TWR-Returns, cashflow-bereinigt. Period-Filter (30d / 90d / 180d / 1y / Gesamt), Heatmap-Darstellung, Auflistung auffälliger Paare ab |r| ≥ 0.7. PE, Immobilien und Vorsorge ausgeschlossen (HEILIGE Regeln 4/5/6).
  - Neuer Service `services/bucket_correlation_service.py`, Endpoint `GET /api/portfolio/buckets/correlation-matrix?period={30d|90d|180d|1y|all}` (60/min, 1h Cache).
  - Frontend-Komponente `BucketCorrelationCard.jsx`.
- **Cross-Bucket-Constraint: `max_total_pct`** als neue Risk-Rule pro Bucket — Max-Anteil am liquiden Gesamtportfolio.
  - Neuer Service `services/bucket_drift_service.py`. Cron-Job `bucket_total_drift` täglich 07:35 CET (nach Drawdown-Bremse 07:30, gleicher Datenstand).
  - Idempotenz analog zur Drawdown-Bremse via `bucket_alert_log` (max 1 Alert pro Bucket+Tag).
  - Email-Hookup mit neutraler Sprache: "Bucket X übersteigt Soll-Anteil" — keine Handlungsaufforderung (HEILIGE Regel 10).
  - Neue AlertPreference-Kategorie `bucket_total_drift` (Default off). Sichtbar in Settings → Alerts.
  - BucketEditModal um Feld "Max % am Gesamtportfolio" erweitert.

### Behoben

- **Bucket-Picker beim Auto-Create einer Position via Transaktion/Order**: Wenn eine neue Position durch Erfassen einer Transaktion oder das Füllen einer Order automatisch angelegt wurde, fehlte die `bucket_id`-Zuweisung. Position landete im System-Bucket statt im gewünschten Ziel-Bucket.
- **Bucket-Metriken einheitlich aus inception-geklemmtem TWR**: TWR-Berechnung für YTD-Performance und Peak-Drawdown verwendete nicht konsistent den Inception-Start des Buckets.
- **Bucket-Benchmark-Vergleich auf Bucket-Inception klemmen**: Benchmark-Returns wurden vor dem Inception-Datum des Buckets mitgerechnet, was den Vergleich verzerrte.
- **FMP analyst-estimates auf `/stable/`-Endpoint umgestellt**: FMP deprecated den alten Endpoint ohne explizite Meldung — Estimate-Revisions lieferten keine Daten mehr.
- **AsyncSession-Races in Snapshot + Earnings isoliert**: Weitere SQLAlchemy-AsyncSession-Instanzen über `asyncio.gather()`-Branches geteilt (Race-Condition). Jeder Gather-Branch erhält jetzt eine eigene Session.
- **Concurrency-Race in `run_scan`** (Screening): DB-Sources wurden parallel über dieselbe Session abgefragt.
- **Bucket-YTD-Performance bei mid-period Cashflows**: `bucket_performance_service.compare_to_benchmark` rechnete bisher mit der simplifizierten Single-Period-Formel `(V_end - cf_sum) / V_start - 1`. Bei Buckets mit kleinem `V_start` (z.B. nur Cash) und grossem mid-period Inflow durch Re-Labeling oder neuer Position bläst diese Formel den Quotienten auf — z.B. Bucket mit 100 CHF Cash + 10'000 CHF Inflow → 11'100 CHF Endwert ergab fälschlich 1000% YTD statt der korrekten ~10% Asset-Performance. Neue Implementierung chained tageweise Sub-Returns analog `drawdown_service._build_wealth_index` und neutralisiert Inflows damit korrekt. Regressions-Test `test_compare_to_benchmark_handles_mid_period_inflow` deckt den Fall ab.
- **Bucket-Drawdown vs Peak wird durch Sells/Outflows aufgebläht**: `running_peak_chf` wurde bisher als `max(prev_peak, total_value)` mit nominalen Werten gerechnet. Nach einem Sell zeigte die Bucket-Performance-Karte fälschlich einen massiven Drawdown an, obwohl nur Kapital entnommen wurde (kein Wertverlust). Schema-Migration 071 fügt `bucket_snapshots.wealth_index` und `running_peak_wealth_index` hinzu und backfillt alle bestehenden Snapshots chronologisch via TWR-Chain. `running_peak_chf` ist neu der Marktwert am Tag des Wealth-Index-Peaks (nicht der nominale Höchststand). Neuer Response-Field `drawdown_vs_peak_pct` aus `get_bucket_summary` wird im Frontend direkt verwendet, statt im Card aus rohen Werten gerechnet. Regressions-Test `test_summary_drawdown_unaffected_by_sell_outflow` deckt den Fall ab.

## [0.40.0] — 2026-05-17

> **Phase 3 des Bucket-Features: `position_type` final entfernt.** DB-Migration 069 droppt die veraltete Spalte aus `positions` und `user_settings`. API-Konsumenten lesen ab jetzt `bucket_id` statt `position_type`. Service-Layer und Frontend sind vollständig auf Bucket-basierte Logik umgestellt.

### Breaking Changes

- **DB-Migration 069**: `positions.position_type` (String) und `user_settings.alert_position_type_missing` (Boolean) werden beim Start automatisch gedroppt. Eine Downgrade-Migration ist vorhanden (`downgrade()`), setzt die Spalten aber ohne Daten wieder ein.
- **API-Felder entfernt**: `PositionResponse`, `PortfolioPositionResponse` und `ExternalPositionResponse` enthalten kein `position_type`-Feld mehr.
- **API-Feld entfernt**: `AllocationsResponse` enthält kein `by_core_satellite`-Feld mehr (wurde durch Bucket-basiertes Mapping ersetzt).
- **Endpunkte entfernt**:
  - `GET /api/portfolio/positions-without-type`
  - `POST /api/portfolio/position-type/batch`
  - `GET /api/v1/external/positions/without-type`
- **Alert-Kategorie entfernt**: `position_type_missing` existiert nicht mehr in `AlertPreference`-Kategorien. Bestehende User-Settings-Toggles für diese Kategorie werden beim Entfernen der Spalte hinfällig.

### Hinweise zur Migration

- Migration 069 läuft beim Containerstart automatisch (`alembic upgrade head`). Kein manueller Eingriff nötig.
- API-Konsumenten (externe Skripte, Claude Finance, eigene Clients), die bisher `position_type` gelesen haben, müssen auf `bucket_id` umstellen. Die Bucket-Zuordnung ist seit v0.39.2 in allen Position-Responses als `bucket_id` und `risk_rules` enthalten.
- Alerts, die auf `position_type_missing` gefiltert haben, sind hinfällig. Bucket-Drift-Alerts (`allocation_bucket_drift`) übernehmen diese Funktion.

### Intern

- **Service-Layer-Refactor**: `alert_service._is_active_risk()` und `_get_position_limit()` arbeiten ausschliesslich über `bucket.risk_rules`. Bucket-`target_pct`-Drift ersetzt `allocation_core`/`allocation_satellite`.
- `stoploss_service`: Bucket-basierte Active-Risk-Erkennung.
- `allocation_service.get_allocation()`: Bucket-basiertes Mapping nach Core/Satellite/Unassigned (API-Label `by_core_satellite` bleibt als semantisches Label erhalten, wird aber aus Buckets befüllt).
- `portfolio_service`: `position_type` aus Output-Dict entfernt, `allocations_cs` entfällt.
- `rule_alert_service`: `position_type_missing` aus `CATEGORY_TO_PREF` entfernt, `allocation_bucket_drift` ergänzt.
- **Frontend-Cleanup**: 9 Komponenten von `position_type` bereinigt (`PortfolioTable`, `EditPositionModal`, `StopLossModal`, `StopLossWizard`, `TransactionModal`, `TransactionCreateModal`, `ContextMenu`, `AlertsBanner`, `AllocationCharts`). `PositionTypeWizard.jsx` gelöscht. Import-Wizard ohne Position-Type-Schritt. `AllocationCharts` zeigt ausschliesslich Bucket-Chart. `AlertsTab` ohne `position_type_missing`-Toggle.
- **Tests**: 974 passed, 0 failed. `test_alert_service_buckets.py`, `test_rule_alert_service.py`, `test_external_api.py` an Phase 3 angepasst.

## [0.39.2] — 2026-05-17

> **External-API um Bucket-Feature erweitert + Pre-Release-Audit eingearbeitet.** Drittparteien (Claude Finance, eigene Skripte) können jetzt mit X-API-Key `read`-Scope die komplette Bucket-Struktur lesen. Schreiben bleibt JWT-only.

### Hinzugefügt

- **External-API Bucket-Endpoints (Read-Only)** unter `/api/v1/external/buckets/*`:
  - `GET /buckets` (Liste mit risk_rules/benchmark/target), `GET /buckets/allocations` (Live-Verteilung), `GET /buckets/{id}/summary`, `GET /buckets/{id}/history`, `GET /buckets/{id}/drawdown`, `GET /buckets/{id}/benchmark-comparison`, `GET /buckets/{id}/monthly-returns`.
  - `GET /analysis/correlation-matrix` akzeptiert jetzt optional `bucket_id` für Konzentrations-Analyse pro Bucket.
  - `EXTERNAL_POSITION_FIELDS` um `bucket_id` und `risk_rules` erweitert — jede Position liefert ab v0.39.2 die Bucket-Zuordnung.
  - Whitelist-Filter `filter_bucket()` im Stil von `filter_position()`.
  - Keine Write-Endpoints (Move/Split/CRUD bleiben JWT-only).
- **`docs/EXTERNAL_API.md` aktualisiert** mit neuer Endpoints-Tabelle, v0.39-Versionsabschnitt und Beispiel-Responses für alle Bucket-Endpoints.

### Geändert / Audit-Findings (AUDIT-v0.39.1-2026-05-17.md)

- `constants/benchmarks.py`: zentrale `ALLOWED_BENCHMARKS`-Whitelist; Bucket-API lehnt Free-Text-Ticker ab.
- `api/buckets.py`: typisiertes `RiskRulesSchema` mit Pydantic-Range-Checks pro Feld, Hex-Color-Pattern, `max_length` für Notes/Strings.
- `BucketsTab.jsx` + `BucketTemplateModal.jsx` + `BucketTabBar.jsx`: native `window.confirm()` durch eigene Confirm-Modals mit FocusTrap ersetzt; localStorage-State revalidiert geloeschte bucket_ids.
- `snapshot_service.py`: Bucket-Imports robuster.
- Neue Tests `test_bucket_performance_service.py`, `test_external_buckets.py` (15 Cases).

### Tests

- 975 passed (+11 seit v0.39.1), 2 skipped.

## [0.39.1] — 2026-05-17

> **Phase-2-UI-Polish** für das Bucket-Feature. Drei Frontend-Lücken aus v0.39.0 geschlossen — Backend war jeweils schon vorhanden, aber ohne UI-Trigger nur via API nutzbar. Keine Schema-Änderungen.

### Hinzugefügt (Phase-2-UI-Polish)

- **F-18 Import-Rules UI**: Neue Sektion "Import-Mapping-Regeln" in Settings → Buckets. Liste mit Priority/Source/Ticker-Pattern → Bucket, Hinzufügen-Form mit Source-Presets-Datalist, Löschen pro Regel. Komponente `frontend/src/components/ImportRulesSection.jsx`.
- **F-19 Backfill-Trigger UI**: Action-Button "Bucket-Snapshots rückwirkend befüllen" in Settings → Buckets ("Erweiterte Aktionen"-Sektion). Mit Confirm-Dialog der die Approximations-Annahme erklärt und Toast mit `days_filled`/`buckets_touched`/`skipped_existing`.
- **F-20 Teil-Wechsel UI im BucketChangeConfirmModal**: Toggle "Ganz / Teilweise", Slider 1-99% bei Teilweise. Button-Label dynamisch ("50% verschieben"). Bei Teil-Wechsel: ruft `POST /split-to-bucket`, ohne Risk-Rules-Override-Checkbox (gilt nur bei Full-Move).

## [0.39.0] — 2026-05-17

> **Bucket-Feature**: 11 Commits, 6 Schema-Migrationen (063→068), 31 neue Tests. Phase 1 MVP + Phase 2 (Templates, Risk-Rules, Benchmark-Vergleich, Backfill, Teil-Wechsel) komplett. Lasttest bestätigt Snapshot-Job bei 1000 User × 10 Buckets in 17.4s (Margin ~109× zum 60min-Target). Phase 2 Item F-12 (Cash-pro-Bucket) wurde vom PO gestrichen.

### Hinzugefügt (Phase 2 — komplett)

- **F-13 Pro-Bucket HhiCard**: `compute_correlation_matrix` und der `/api/portfolio/correlation-matrix`-Endpoint akzeptieren optional `bucket_id`. Im Pro-Bucket-Modus zeigt die Diversifikations-Karte die Konzentration innerhalb des Buckets.
- **F-14 Position-Risk-Override**: Migration 066 fügt `positions.risk_rules` (JSONB) ein. Resolution-Reihenfolge im `alert_service`: Position-Override > Bucket-Override > Default. Bucket-Wechsel-Modal mit Checkbox "Aktuelle Risk-Rules beibehalten" — beim Wechsel werden die effektiven Bucket-Rules in `positions.risk_rules` eingefroren.
- **F-15 Import-Bucket-Mapping-Regeln**: Neue Tabelle `import_bucket_rules` (Migration 067) mit `source`-Substring und `ticker_pattern` (Glob). `import_service.confirm_import` wendet Regeln in Prioritäts-Reihenfolge an, bevor auf `liquid_default` zurückgefallen wird. API-Endpoints `GET/POST/DELETE /api/portfolio/buckets/import-rules`.
- **F-16 Rückwirkender bucket_snapshots-Backfill**: `services/bucket_snapshot_backfill_service.py` projiziert `portfolio_snapshots` proportional zur aktuellen Bucket-Allokation in `bucket_snapshots`. Non-destructive (bestehende Snapshots bleiben). API `POST /api/portfolio/buckets/backfill-snapshots`. Aktuelle-Allokation-Approximation, sinnvoll für User ohne Bucket-Wechsel-Historie.
- **F-17 Teil-Wechsel von Positionen**: Migration 068 lockert die UNIQUE-Constraint von `(user_id, ticker)` auf partial `(user_id, ticker, bucket_id) WHERE is_active`. Neuer Service `split_position_to_bucket(split_pct)` splittet Shares + Cost-Basis proportional in eine neue Position-Row im Ziel-Bucket. Voraussetzung: Ziel-Bucket hat noch keine aktive Position des Tickers. API `POST /api/portfolio/positions/{id}/split-to-bucket`.
- **F-11 Restliche Risk-Rules pro Bucket aktiv**: `max_position_pct`, `alert_loss_pct` und `max_sector_pct` werden in `alert_service.generate_alerts` als per-Bucket-Override angewendet, mit Fallback auf die globalen Konstanten/UserSettings. Sector-Limit kann zusätzlich pro Bucket auf die Sektor-Aggregation **innerhalb** des Buckets greifen. `bucket_service.load_buckets_map(db, user_id)` liefert das User-spezifische Mapping; verwendet von `main.py` (live-Alerts) und `rule_alert_service` (Daily-Digest). BucketEditModal um drei numerische Felder erweitert (leer = globaler Default).
- **F-8 Weitere Bucket-Templates**: `time_horizon` (Kurz/Mittel/Lang mit Drawdown-Bremsen 3/8/15%) und `risk_tiers` (Konservativ/Balanced/Aggressiv mit Drawdown-Bremsen 5/12/20%). Beide via Template-Modal in Settings → Buckets verfügbar.
- **F-9 Per-Bucket Benchmark-Vergleich** im Settings/BucketsTab: jeder User-Bucket mit konfiguriertem Benchmark zeigt YTD-Performance vs Benchmark inkl. Delta. Neuer Endpoint `/api/portfolio/buckets/{id}/benchmark-comparison?period=ytd|1m|3m|6m|1y|all`.
- **F-10 Pro-Bucket Monatsheatmap**: im Portfolio-Pro-Bucket-Modus wird die MonthlyHeatmap auf bucket-spezifische Returns umgeschaltet. Neuer Endpoint `/api/portfolio/buckets/{id}/monthly-returns` (vereinfachtes Wealth-Index-Verfahren auf `bucket_snapshots`).

### Verifiziert

- **Lasttest auf Stage (F-6)** mit 1000 User × 10 Buckets × 50 Positions × 90 Tagen Historie (900k bucket_snapshots): `record_daily_snapshot` läuft in **17.4s** (Rate 57/s), `bucket_consistency_check` in **1.1s**, `bucket_drawdown_brake_check` in **13.8s**. Summe ~33s pro Tag. Plan-Target war <60min — **Margin ~109×**. Worker-Architektur ist nicht ansatzweise ein Bottleneck. `backend/scripts/seed_loadtest.py` reproduzierbar.

### Hinzugefügt

- **Email-Hookup für Drawdown-Bremsen-Alerts (F-5)**: Wenn ein Bucket seine konfigurierte Drawdown-Schwelle erreicht, sendet der Worker (Cron 07:30 CET) eine HTML-Mail an den User. Voraussetzung: AlertPreference `category=drawdown_brake_bucket` mit `is_enabled=true` und `notify_email=true`, SmtpConfig pro User vorhanden. Idempotenz via `bucket_alert_log` bleibt — maximal eine Mail pro Bucket und Tag. Neutrale Sprache, keine Handlungsaufforderung. Neue AlertPreference-Kategorie sichtbar in Settings → Alerts.
- **Bucket-Feature (Phase 1 MVP)**: Liquides Portfolio kann in bis zu 15 frei definierbare Buckets segmentiert werden — z.B. Core/Satellite, FIRE/Spielgeld, Time-Horizon. Pro Bucket:
  - Eigener Name, Farbe (12er Material-Design-Palette), Benchmark, Ziel-Allokation (% oder CHF).
  - **Drawdown-Bremse pro Bucket** (Phase-1-MVP der Risk-Rules): Schwellwert konfigurierbar, max. 1 Alert/Tag (Idempotenz via `bucket_alert_log`), Mindestalter 7 Tage als Anti-Whipsaw-Gate.
  - Pro-Bucket Performance-Snapshots (`bucket_snapshots`) mit `running_peak_chf` für TWR-Wealth-Index-Drawdown.
  - Audit-Trail für Bucket-Wechsel (`position_bucket_history`) — Re-Labeling statt Verkauf+Kauf, Cost-Basis wandert mit.
- **Templates "Core/Satellite" und "FIRE/Spielgeld"**: One-Click-Erstellung zweier User-Buckets mit passenden Drawdown-Defaults (Core 6%, Satellite 15%, FIRE 6%, Spielgeld 25%).
- **Bestandsuser-Onboarding-Modal**: Nach Migration erscheint bei Usern mit `position_type=core|satellite` ein einmaliges Modal mit drei Optionen: Buckets behalten + ansehen, behalten + später, oder aufheben (Rollback).
- **Bucket-Wechsel-Confirmation-Modal mit Risk-Rules-Diff**: Vor jedem Position-Wechsel zeigt eine Diff-Tabelle Änderungen an Drawdown-Bremse, Stop-Loss-Vorschlag und Benchmark.
- **System-Buckets** (`Alle Positionen`, `Immobilien`, `Private Equity`, `Vorsorge`) werden bei User-Registrierung automatisch erstellt; sie sind readonly im Namen, Benchmark/Farbe editierbar.
- Daily Worker-Jobs: `bucket_consistency_check` (03:30 CET, sum(bucket_snapshots) ≈ portfolio_snapshots, Toleranz max(±1 CHF, ±0.05%)) und `bucket_drawdown_brake_check` (07:30 CET, nach Snapshot-Refresh).
- Stage-Environment-Setup (`docker-compose.stage.yml`, `scripts/anonymize_dump.sql`, `scripts/stage_restore.sh`, `scripts/stage_smoke.sh`) für Migration-Tests gegen anonymisierten Prod-Dump.
- Lasttest-Generator `backend/scripts/seed_loadtest.py` (1000 User × 10 Buckets × 365 Tage) für Snapshot-Job-Performance-Verifikation, Target <60min.

### Geändert

- **Konditionale Migration**: Bestandsuser ohne `position_type`-Nutzung bekommen KEINE leeren Core/Satellite-Buckets — UI bleibt unverändert für sie. Nur User mit aktivem `position_type` sehen das Onboarding-Modal.
- `Position.position_type` ist deprecated zu Gunsten von `Position.bucket_id` (FK auf `buckets.id`); wird in Phase 3 entfernt.
- `drawdown_service.get_max_drawdown` akzeptiert optionalen `bucket_id`-Parameter ohne Bruch des Default-Verhaltens (globale Drawdown-Bremse bleibt parallel aktiv).
- Settings-Page: neuer Tab "Buckets" zwischen Portfolio und Alerts.

### Datenbankschema (Migrations 063, 064)

- Neue Tabellen: `buckets`, `position_bucket_history`, `bucket_snapshots`, `bucket_alert_log`.
- Neue Spalten: `positions.bucket_id` (FK, NOT NULL nach Backfill), `user_settings.noticed_buckets_migration` (Onboarding-Flag).
- 2-Step-Migration: 063 idempotent (Schema + System-Buckets), 064 per-User-Backfill (transaktional, Fehler eines Users bricht restliche nicht).

### Tests

- 30 neue Tests (`test_bucket_service.py`, `test_bucket_consistency_service.py`, `test_buckets_api.py`).
- Suite jetzt **919 passed, 2 skipped** (vorher 889).
- Konsistenz-Toleranz `max(±1 CHF, ±0.05%)` ersetzt frühere `±0.01 CHF` Idee — strenger würde False-Positives durch FX-Rundungsdifferenzen produzieren.

## [0.38.1] — 2026-05-09

### Behoben

- **External API: `GET /positions/without-type` war unerreichbar** (Audit Finding #1): Die Route wurde nach `GET /positions/{ticker}` registriert, weshalb Starlette jeden Aufruf als `ticker="without-type"` interpretierte und mit 404 antwortete. Route ist jetzt vor der parametrisierten registriert; ein Regression-Test verhindert die Wiederkehr (`backend/api/external_v1.py`, `backend/tests/test_external_api.py::TestExternalNewEndpointsSmoke::test_positions_without_type`).
- **Stop-Loss-Audit-Log war nicht atomar** (Audit Finding #3): Ein Crash zwischen Service-Commit und nachgelagertem `ApiWriteLog`-Commit hätte den Stop persistent gesetzt aber den Audit-Log verloren. `ApiWriteLog`-Eintrag wird jetzt vor dem Service-Aufruf in die Session geflusht und gemeinsam mit dem Stop-Loss-Update committed (`backend/api/external_v1.py`).

### Geändert

- **`GET /screening/results` Pagination-Cap** (Audit Finding #4): `per_page` von `le=2000` auf `le=200` reduziert (konsistent mit `/transactions`). UI nutzt typisch 50.
- **`GET /market/fx/{from_currency}` Eingabevalidierung** (Audit Finding #7): `from_currency` und `to_currency` werden auf 3-5 Buchstaben validiert (ISO-4217-ähnlich). Garbage-Strings liefern jetzt 422 statt stillem `rate=1.0`-Fallback.
- **EXTERNAL_API.md Scopes-Tabelle** (Audit Finding #2): Veraltete v0.37-Aussage "Bei Read-Only-Tokens werden persönliche Notizen aus `/watchlist` ausgeblendet" entfernt — Notes sind ab v0.38 für alle Token-Scopes sichtbar (Provenienz für Sync).

### Tests

- Happy-Path-Coverage für 10 v0.38-Endpoints ohne Tests ergänzt (Audit Finding #5): `/positions/without-type`, `/positions/by-id/{id}/history`, `/positions/by-id/{id}/dividends`, `/dividends/pending`, `/dividends/count`, `/private-equity` (List + Detail-404), `/precious-metals`, `/precious-metals/sold`, `/precious-metals/expenses/summary`.
- Settings-Test (Audit Finding #6): explizite Assertion dass `*_api_key_masked` (interne UI-Maskierung mit Prefix/Suffix-Bruchstücken) NICHT in der externen Settings-Antwort steht.
- 15 zusätzliche Tests gesamt: Suite jetzt **889 passed, 2 skipped** (vorher 874).

## [0.38.0] — 2026-05-09

### Hinzugefügt

- **External API UI-Parität** (`backend/api/external_v1.py`, `backend/api/external_v1_schemas.py`): Die externe REST-API (`/api/v1/external/*`) liefert jetzt alles aus, was im UI sichtbar ist. 41 neue Read-Endpoints in folgenden Bereichen:
  - **Transaktionen & Dividenden**: `GET /transactions`, `GET /dividends/pending`, `GET /dividends/count`
  - **Private Equity**: `GET /private-equity`, `GET /private-equity/{holding_id}`
  - **Positions-Submodi**: `GET /positions/without-type`, `GET /positions/by-id/{id}`, `GET /positions/by-id/{id}/history`, `GET /positions/by-id/{id}/dividends`
  - **Performance-Lücken**: `GET /performance/benchmark-returns`, `GET /performance/fee-summary`, `GET /performance/allocation/core-satellite`
  - **Marktdaten**: `GET /market/climate`, `GET /market/vix`, `GET /market/macro-indicators`, `GET /market/fx/{from_currency}`, `GET /market/precious-metals`, `GET /market/real-estate`, `GET /market/crypto-metrics`, `GET /market/sectors/{etf_ticker}/holdings`, `GET /market/sectors/{etf_ticker}/scores`
  - **Stock-Suche**: `GET /stock/search`, `GET /stock/{ticker}/profile`, `GET /etf-sectors/{ticker}`
  - **Screening**: `GET /screening/results`, `GET /screening/ticker/{ticker}`, `GET /screening/scan/{scan_id}/progress`
  - **Edelmetalle**: `GET /precious-metals`, `GET /precious-metals/sold`, `GET /precious-metals/expenses`, `GET /precious-metals/expenses/summary`
  - **Einstellungen & Taxonomie**: `GET /watchlist/tags`, `GET /settings`, `GET /settings/alert-preferences`, `GET /settings/onboarding/status`, `GET /taxonomy/sectors`
  - **Alerts**: `GET /alerts/triggered`
- **Stop-Loss vollständig schreibbar via API**: `PATCH /positions/by-id/{id}/stop-loss` setzt oder löscht den Stop-Loss einer einzelnen Position. `POST /portfolio/stop-loss/batch` aktualisiert bis zu 100 Positionen in einem Aufruf (Hard-Cap). Beide Endpoints erfordern Scope `write`. `confirmed_at_broker` hat den Default `false`.
- **Externe API — Stop-Loss-Statusübersicht**: `GET /portfolio/positions-without-stoploss` listet Positionen ohne Stop-Loss. `GET /portfolio/stop-loss-status` gibt eine aggregierte Übersicht aller Stop-Loss-Einstellungen zurück (lese-only, Scope `read`).

### Geändert

- **PII-Verhalten der externen API** (`backend/api/external_v1.py`): Der Token-Eigentümer darf eigene Daten lesen. `bank_name`, `address`, `notes`, `mortgage.bank` und `tenant` werden ab sofort als Klartext ausgeliefert. **IBAN bleibt immer maskiert** (letzte 4 Stellen, Pattern `••••...1234`) über `decrypt_and_mask_iban` — identisch zum internen UI.
- **Marker-Konsistenz bei Watchlist und Pending Orders**: `notes_last_api_write_at` und `notes_last_api_token_name` werden bei `GET /watchlist` und `GET /pending-orders` auch für read-only Tokens ausgeliefert. Externe Sync-Clients (z.B. Claude-Integration via finance-Skill) benötigen diese Provenienz-Felder.
- **`docs/EXTERNAL_API.md`**: Vollständige Dokumentation mit v0.38-Changelog-Abschnitt, Endpoint-Tabellen, Request-/Response-Beispielen und PII-Hinweisen für alle neuen Endpoints.

### Tests

- **874 passed, 2 skipped, 0 failed** — vollständige pytest-Suite grün. Erweiterte Tests in `test_external_api.py` (369 neue Zeilen) und angepasster Marker-Test in `test_external_pending_orders.py`.

## [0.37.0] — 2026-05-08

### Hinzugefügt

- **Pending Limit-Orders** (`/orders`, `backend/api/orders.py`, `backend/services/pending_order_service.py`): Manuell gepflegte Liste der beim Broker platzierten Limit-Orders. Nutzerinnen und Nutzer können offene Orders mit Ticker, Side (Kauf/Verkauf), Anzahl Anteile, Limit-Preis, optionalem Stop-Preis, Währung, Gültigkeit (GTC/Day/GTD) und Broker erfassen. Die Tabelle zeigt den aktuellen Kurs und den prozentualen Abstand zum Limit-Preis. Filter-Tabs: Offen / Erledigt / Alle.
- **Atomarer /fill-Endpoint** (`POST /api/v1/orders/pending/{id}/fill`): Markiert eine Order als gefüllt und legt gleichzeitig eine Transaktion im Portfolio an. Die Transaktion wird über `linked_transaction_id` mit der Order verknüpft. Eingaben: Fill-Preis, Fill-Datum, Gebühren (CHF), Steuern (CHF), FX-Rate, Notiz.
- **Externe API für Pending-Orders** (`GET /api/v1/external/pending-orders`): Externe Clients (z.B. Claude-Integration) können die offenen Orders per API abrufen. Erfordert Token-Scope `read`. Dokumentiert in `docs/EXTERNAL_API.md`.
- **Daily-Digest-Erweiterung für Orders** (`backend/services/rule_alert_service.py`): Der bestehende Regel-Alert-Digest enthält neu zwei zusätzliche Sektionen: «Trigger durchbrochen» (Orders bei denen der aktuelle Kurs den Limit-Preis überschritten hat) und «Offene Limit-Orders nahe am Trigger» (Orders innerhalb von 2% des Limits).
- **DB-Migration 061** (`backend/alembic/versions/061_add_pending_orders.py`): Neue Tabelle `pending_orders` mit Fremdschlüssel auf `transactions`.

### Tests

- **860 passed, 2 skipped, 0 failed** — vollständige pytest-Suite grün. 52 neue Tests in `test_pending_orders.py`.

## [0.36.0] — 2026-05-08

### Hinzugefügt

- **Push-Benachrichtigungen für ETF-200-Tage-Linie-Alerts** (`backend/services/etf_200dma_alert_service.py`): Push wird parallel zum bestehenden E-Mail-Pfad gesendet. Severity `medium`, Pref-Kategorie `etf_200dma_buy`. Alerts werden per `user_id` gebucketed und über `send_push_aggregated` zugestellt (Aggregation ab 3 Alerts).
- **Push-Benachrichtigungen für Regel-Alerts als Tages-Digest** (`backend/services/rule_alert_service.py`): Einmal täglich wird ein aggregierter Push-Digest gesendet, konsistent mit dem bestehenden E-Mail-Digest. Severity `medium`, Pref-Kategorie gemäss `CATEGORY_TO_PREF`-Mapping pro Alert. Dedup über eigenen Per-Alert-Schlüssel `rule_alert_push:{user}:{pref_cat}:{ticker}` (24 h) und Per-Tag-Aggregat-Dedup via ntfy_service.
- **Push-Benachrichtigungen für ausstehende Dividenden als Wochen-Digest** (`backend/services/pending_dividend_service.py`): Wöchentlicher Digest-Push analog zum E-Mail-Digest (Sonntag 09:00). Severity `info`, Pref-Kategorie `pending_dividend`. Stats-Dict um `pushed`-Counter ergänzt.
- **`force_aggregate`-Parameter auf `send_push_aggregated`** (`backend/services/ntfy_service.py`): Neuer optionaler Kwarg `force_aggregate: bool = False`. Bei `True` wird unabhängig vom `AGGREGATION_THRESHOLD` (3) immer ein aggregierter Push gesendet. Wird von `pending_dividend_service` genutzt, damit der wöchentliche Digest auch bei weniger als 3 Einträgen als Sammel-Push erscheint — konsistent mit dem UX-Pattern für Digest-Benachrichtigungen.

### Tests

- **808 passed, 2 skipped, 0 failed** — vollständige pytest-Suite grün. 19 neue Tests: 8 in `test_etf_200dma_alert_service.py` (neu), 6 in `TestPushPath` (`test_rule_alert_service.py`), 4 in `TestWeeklyDigestPush` (`test_pending_dividend_service.py`), 1 in `test_ntfy_service.py` (`test_send_push_aggregated_force_aggregate_with_single_alert`).

## [0.35.0] — 2026-05-08

### Hinzugefügt

- **Push-Benachrichtigungen via ntfy (MVP)** (`backend/services/ntfy_service.py`, `backend/api/settings.py`): Nutzerinnen und Nutzer können Push-Benachrichtigungen auf Android oder iOS über [ntfy.sh](https://ntfy.sh) oder einen self-hosted ntfy-Server empfangen. Die Konfiguration ist user-scoped; der Access-Token wird verschlüsselt gespeichert. Fire-and-forget-Architektur mit Strong-Reference verhindert verlorene Aufgaben. Nachrichten werden severity-basiert getaggt (Tags: z.B. `warning`, `rotating_light`). Ab 3 gleichartigen Alerts pro Kategorie wird automatisch aggregiert statt Einzel-Pushes zu senden. Dedup via Redis verhindert doppelte Zustellungen.
- **ntfy-Integration in Einstellungen** (`frontend/src/pages/settings/IntegrationsTab.jsx`): Neuer Block «Push-Benachrichtigungen (ntfy)» mit Server-URL, Topic, optionalem Access-Token, Test-Push-Button sowie Pausieren/Aktivieren-Toggle. Status-Banner zeigt aktiv (grün) oder pausiert (gelb).
- **Push-Spalte in Alert-Präferenzen** (`frontend/src/pages/settings/AlertsTab.jsx`): Neue «Push»-Spalte in der Benachrichtigungstabelle — bedingt sichtbar, nur wenn ntfy konfiguriert ist. Bei Pausiert-Status bleibt die Spalte eingeblendet, damit die Präferenzen erhalten bleiben.
- **Tab-Change-Callback in Einstellungen** (`frontend/src/pages/Settings.jsx`): `AlertsTab` erhält einen `onTabChange`-Callback; der «Jetzt einrichten»-Link im Push-Hinweisbanner wechselt direkt zum Integrationen-Tab.
- **5 neue API-Endpoints** (`GET/PUT/DELETE/PATCH /api/settings/ntfy`, `POST /api/settings/ntfy/test`): Abrufen, Speichern, Löschen und Umschalten der ntfy-Konfiguration sowie Senden eines Test-Pushs.
- **ntfy-Integration in Preis-Alarme und Breakout-Alerts** (`backend/services/price_alert_service.py`, `backend/services/breakout_alert_service.py`): Wenn Push aktiviert und ntfy konfiguriert ist, wird pro Alert ein Push gesendet (subject + message im JSON-Publish-Mode).
- **Optionaler ntfy-Container in `docker-compose.yml`**: Auskommentierter Service-Block als Empfehlung für self-hosted ntfy.
- **Neue DB-Tabelle `ntfy_config`** (`backend/alembic/versions/060_add_ntfy_config_and_push_pref.py`): User-scoped, enthält Server-URL, Topic und verschlüsselten Token sowie `is_enabled`-Flag.
- **Neue DB-Spalte `alert_preferences.notify_push`**: Boolean, Default `false` (Opt-in).
- **12 neue Tests** (`backend/tests/test_ntfy_service.py`): Decken Konfigurationsrunden, Dedup-Logik, Aggregation, Pausiert-Status und Test-Push ab. Alle grün.

### Behoben

- **Breakout-Alerts haben in Produktion nie gefeuert** (`backend/services/breakout_alert_service.py`): Der Service abfragte die Alert-Präferenz unter dem Kategorieschlüssel `watchlist_breakout`, während `settings_service.ALERT_CATEGORIES` und das Frontend den Schlüssel `breakout` verwenden. Da kein passender Eintrag gefunden wurde, wurde der Alert-Check immer frühzeitig abgebrochen. Fix: `ALERT_CATEGORY` auf `"breakout"` vereinheitlicht. Keine DB-Migration nötig (0 Zeilen unter beiden Namen in Produktion). Das Feature wird durch diesen Fix erstmals aktiv; Default `is_enabled=false` und Push-Opt-in verhindern eine Benachrichtigungs-Flut.

### Tests

- **789 passed, 2 skipped, 0 failed** — vollständige pytest-Suite grün. 12 neue Tests in `test_ntfy_service.py`.

## [0.34.0] — 2026-05-08

### Hinzugefügt

- **Externe Schreib-API: Watchlist-Ticker hinzufügen** (`POST /api/v1/external/watchlist`): Externe Clients können einen Ticker zur Watchlist hinzufügen. Max. 200 Watchlist-Einträge pro User; Duplikate werden mit `409 Conflict` abgelehnt. Ticker-Symbol wird automatisch in Grossbuchstaben normalisiert. Erfordert Token-Scope `write`.
- **Externe Schreib-API: Watchlist-Ticker entfernen** (`DELETE /api/v1/external/watchlist/{ticker}`): Externe Clients können einen Ticker aus der Watchlist entfernen. Cascade-Verhalten identisch zum UI: Preis-Alarme auf Tickern, die gleichzeitig als aktive Portfolio-Position vorhanden sind, werden nicht gelöscht. Erfordert Token-Scope `write`.

### Geändert

- **`api_write_log.action` CHECK-Whitelist** (`backend/alembic/versions/059_api_write_log_watchlist_actions.py`): Die erlaubten Actions im Audit-Log wurden um `watchlist_add` und `watchlist_remove` erweitert (neu 8 Actions insgesamt). Die Migration verwendet `batch_alter_table` für SQLite-Kompatibilität in der Test-Umgebung.
- **`docs/EXTERNAL_API.md`**: Endpoint-Tabelle um `POST /watchlist` und `DELETE /watchlist/{ticker}` erweitert; neue Dokumentations-Sektionen mit Body-Feldern, Response-Beispielen und Status-Code-Tabellen für beide Endpoints sowie Cascade-Hinweis.

### Tests

- **777 passed, 2 skipped, 0 failed** — vollständige pytest-Suite grün. 7 neue Tests in `TestExternalWatchlistAddRemove` (`tests/test_external_api.py`): Scope-403 für Add/Delete, Ticker-Uppercase-Normalisierung, Duplikat-409, Delete-404, Cascade-keeps-on-position.

## [0.33.0] — 2026-05-08

### Hinzugefügt

- **Externe Schreib-API: Watchlist-Notizen** (`PATCH /api/v1/external/watchlist/{ticker}/notes`): Externe Clients (z.B. Claude Code via `X-API-Key`) können Watchlist-Notizen setzen, überschreiben oder anhängen. Max. 10 000 Zeichen pro Notiz; beim Anhängen wird `\n\n---\n` als Trenner eingefügt. Erfordert Token-Scope `write`.
- **Externe Schreib-API: Preis-Alarme** (`GET/POST/PATCH/DELETE /api/v1/external/alerts`): Externe Clients können Preis-Alarme auf Watchlist- und Portfolio-Tickers erstellen, aktualisieren und löschen. Max. 100 aktive Alarme pro User. Erfordert Token-Scope `write`.
- **Token-Scope `write`** (`backend/models/api_token.py`, `backend/services/api_token_service.py`): Neuer optionaler Scope für externe API-Tokens. Bestehende Tokens bleiben `read`-only — keine Breaking Change für bestehende Konsumenten.
- **Audit-Log `api_write_log`** (`backend/models/api_write_log.py`, `backend/alembic/versions/058_external_api_write_scope.py`): Jede Schreiboperation via externer API wird geloggt (Token-ID, User, Ticker, Action, Zeichenanzahl). Der Inhalt von Notizen wird bewusst nicht geloggt.
- **Token-Erstellungs-Modal: Schreib-Zugriff-Checkbox** (`frontend/src/pages/settings/ApiTokensTab.jsx`): Beim Erstellen eines neuen Tokens kann optional der Scope `write` aktiviert werden. Der Standardwert ist deaktiviert.
- **Token-Liste: Scope-Badges** (`frontend/src/pages/settings/ApiTokensTab.jsx`): Jeder Token zeigt jetzt ein Badge «Lesen» (immer) und bei aktiviertem Scope zusätzlich «Schreiben».
- **Notizen: «Zuletzt via API»-Hinweis** (`frontend/src/components/WatchlistTable.jsx`): Wenn eine Notiz zuletzt durch die externe API geschrieben wurde, erscheint unter dem Notiztext ein Bot-Icon mit Datum und Token-Name. Der Hinweis verschwindet, sobald die Notiz manuell gespeichert wird.

### Geändert

- **`docs/EXTERNAL_API.md`**: Scopes-Sektion ergänzt, alle 5 neuen Endpoints dokumentiert (`PATCH /watchlist/{ticker}/notes`, `GET/POST/PATCH/DELETE /alerts`), Beispiel-Responses und Sicherheitshinweise erweitert (708 → 919 Zeilen).
- **`backend/api/settings.py`**: Token-Erstellungs-Endpoint nimmt neu `write_access: bool` entgegen und trägt den Scope in die DB ein.
- **`backend/api/external_v1.py`**: Schreib-Endpoints ergänzt, Scope-Prüfung (`require_write_scope`) für alle mutierende Operationen.

### Behoben

- **Cascade-Delete schont Stop-Loss-Alarme auf aktiven Positionen** (`backend/api/analysis.py`, `remove_from_watchlist`): Beim Löschen eines Watchlist-Eintrags wurden bisher alle zugehörigen Preis-Alarme auf dem Ticker entfernt — auch wenn derselbe Ticker noch als aktive Position im Portfolio vorhanden war. Fix: Alarme werden nur noch gelöscht, wenn der Ticker nicht gleichzeitig eine aktive Portfolio-Position ist. Stop-Loss-Alarme auf Portfolio-Tickers überleben das Entfernen aus der Watchlist.

### Tests

- **770 passed, 2 skipped, 0 failed** — vollständige pytest-Suite grün (lokal verifiziert).

## [0.32.0] — 2026-05-08

### Hinzugefügt

- **Dividenden-Tracker** (`backend/api/dividends.py`, `backend/services/pending_dividend_service.py`): OpenFolio erkennt automatisch ausstehende Dividendenzahlungen, indem yfinance-Ex-Dates täglich gegen erfasste Positionen geprüft werden. Erkannte, noch nicht verbuchte Dividenden werden als «Offene Dividenden» gespeichert und im Dashboard angezeigt.
- **Dashboard-Widget «Offene Dividenden»** (`frontend/src/components/PendingDividendsWidget.jsx`): Zeigt bis zu 5 ausstehende Dividenden mit Ticker, Ex-Date und erwarteter Bruttozahlung in CHF. Jede Position kann direkt als Transaktion erfasst oder ausgeblendet werden.
- **Sidebar-Counter-Badge** (`frontend/src/components/DividendBadge.jsx`): Am «Transaktionen»-Eintrag in der Sidebar erscheint ein gelbes Badge mit der Anzahl offener Dividenden, analog zu den bestehenden Alert-Badges.
- **Erfassen-Modal mit vorausgefüllten Werten** (`frontend/src/components/ConfirmDividendModal.jsx`): Beim Erfassen einer Dividende schlägt OpenFolio Datum (Ex-Date + 14 Tage), Bruttobetrag (aus yfinance) und Quellensteuer automatisch vor. Das Zahlungsdatum ist für die Schweizer Steuererklärung relevant und muss gegen die Broker-Abrechnung geprüft werden.
- **Automatische Quellensteuer-Berechnung**: Die Quellensteuer wird anhand einer ISIN-Country-Map vorausgefüllt (CH 35%, US 15%, DE/AT 15% DBA, GB/IE/LU 0%). Ein positionsspezifischer Wert überschreibt den Länder-Default; dieser wird nach der ersten manuellen Anpassung pro Position gespeichert und beim nächsten Mal wieder vorgeschlagen.
- **Wöchentlicher Dividenden-Digest per E-Mail** (`backend/templates/email/pending_dividends_digest.html`): Optional (opt-in) erhalten Nutzerinnen und Nutzer jeden Sonntag um 09:00 CET eine Zusammenfassung nicht erfasster Dividenden. Der Digest wird unter Einstellungen → Benachrichtigungen → «Offene Dividenden» aktiviert.
- **Standard-Quellensteuer in den Einstellungen** (`frontend/src/pages/settings/PortfolioTab.jsx`): Unter Einstellungen → Portfolio kann ein persönlicher Quellensteuer-Default gesetzt werden, der als Fallback gilt, wenn kein Länder- oder Positionswert vorhanden ist.
- **Auto-Match für importierte Dividenden-Transaktionen** (`backend/services/import_service.py`, `backend/api/transactions.py`): Wird eine `dividend`-Transaktion manuell erfasst oder per CSV-Import eingelesen, prüft OpenFolio automatisch, ob eine offene Pending-Dividende im ±35-Tage-Fenster vorliegt, und verknüpft beide Einträge.
- **Neue Worker-Jobs** (`backend/worker.py`): `dividend_detection` läuft täglich um 09:30 CET und erkennt neue offene Dividenden für alle Nutzerinnen und Nutzer. `dividend_weekly_digest` läuft jeden Sonntag um 09:00 CET und versendet den E-Mail-Digest.
- **Neue DB-Tabelle `pending_dividends`** (`backend/alembic/versions/057_add_pending_dividends.py`): Speichert erkannte, noch nicht verbuchte Dividenden mit User-ID, Position-ID, Ex-Date und Status. Ein UNIQUE-Constraint auf `(user_id, position_id, ex_date)` verhindert Duplikate.
- **Neue DB-Spalten**: `user_settings.dividend_withholding_default` (Standard-Quellensteuer pro User, Default 35%) und `positions.dividend_withholding_pct` (positionsspezifischer Quellensteuer-Override).
- **`get_historical_fx_rate()`** (`backend/services/utils.py`): Die Hilfsfunktion für historische FX-Kurse wurde aus `swissquote_parser.py` in `services/utils.py` ausgelagert und ist nun projektübergreifend verwendbar.

### Geändert

- **Einstellungen → Benachrichtigungen** (`frontend/src/pages/settings/AlertsTab.jsx`): Neue Kategorie «Offene Dividenden» im Benachrichtigungsblock — opt-in für den wöchentlichen Digest.
- **`DividendCountContext`** (`frontend/src/contexts/DividendCountContext.jsx`): Neuer React-Context, der den Zähler offener Dividenden zwischen Sidebar-Badge, Dashboard-Widget und Erfassen-Modal synchronisiert und nach jeder Aktion aktualisiert.

## [0.31.1] — 2026-05-08

### Behoben

- **Kurs-Refresh blockiert APScheduler** (`backend/services/cache_service.py`): Pseudo-Ticker von Cash-, Private-Equity-, Immobilien- und Vorsorge-Positionen wurden bisher an Yahoo Finance geschickt. Yahoo wartete pro Pseudo-Ticker rund 10 Sekunden, bis er die Position als «nicht kotiert» zurückgab. Auf Prod dauerte der Minuten-Refresh dadurch über 60 Sekunden — APScheduler hat wegen `max_instances=1` jeden zweiten Lauf übersprungen, sodass Kurse nur noch alle rund 2 Minuten aktualisierten. Fix: `_NON_YAHOO_TYPES`-Filter in `collect_all_tickers()` schliesst Cash, Private Equity, Immobilien und Vorsorge vom Yahoo-Batch aus. Crypto-Positionen ohne `coingecko_id` werden jetzt geloggt und übersprungen statt an Yahoo geschickt. Refresh-Zeit auf Prod: von 66 s auf 15 s, fehlgeschlagene Downloads von 19 auf 0.
- **Manueller Refresh-Endpoint lief in 504-Timeout** (`backend/main.py`): Nach dem Kurs-Refresh rief `POST /api/cache/refresh` `record_snapshot()` ohne Timeout auf. Wenn der Snapshot länger als 60 s dauerte, schloss nginx nach 120 s mit Gateway Timeout. Fix: `record_snapshot()` wird jetzt in `asyncio.wait_for(timeout=30)` eingewickelt.
- **TradingView-Iframes durch CSP blockiert** (`frontend/nginx.conf`): Die Stock-Heatmap und der Advanced Chart laden ihre Iframes von `*.tradingview-widget.com` — einer separaten Domain, nicht einer Subdomain von `tradingview.com`. Die bisherige `frame-src`-Direktive deckte nur `*.tradingview.com` ab. Fix: `*.tradingview-widget.com` zur `frame-src`-Direktive hinzugefügt.

### Geändert

- **`.gitignore`**: `.envrc` (lokale direnv-Konfiguration) wird nicht mehr ins Repository eingecheckt.

## [0.31.0] — 2026-05-03

### Hinzugefügt

- **Portfolio-HHI und effective_n im Concentration-Block** (`/api/analysis/score/{ticker}`, `/api/v1/external/analysis/score/{ticker}`): Der `concentration.portfolio`-Block enthält neu `hhi` (Herfindahl-Hirschman-Index auf Basis investiertem Kapital), `effective_n` (1/HHI — effektive Anzahl gleichgewichtiger Positionen) und `classification` (`low` / `moderate` / `high`, nach CFA-Konvention). Stichtag: Invested-Capital-Subset inkl. PE/RE, exkl. Korrelationsmatrix.
- **Externe REST-API — Lücken-Schliessung seit v0.27**: Vier bisher fehlende Endpunkte/Parameter wurden in `/api/v1/external/` nachgezogen:
  - `GET /api/v1/external/analysis/score/{ticker}` liefert neu den vollständigen `concentration`-Block inkl. `liquid_portfolio_chf` (identisch zum internen Endpoint, mit defensivem Fallback).
  - `GET /api/v1/external/analysis/heartbeat/{ticker}` (neu): Heartbeat-Pattern inkl. `wyckoff`-Sub-Block.
  - `GET /api/v1/external/analysis/breakouts/{ticker}` (neu): Donchian-20d Breakout/Breakdown-Events.
  - `GET /api/v1/external/market/industries`: Neuer Query-Parameter `min_mcap` (MCap-Schwelle in USD). Cache-Key auf v3 gebumpt.
  - 9 neue Integration-Tests in `test_external_v1_analysis_gaps.py`.

### Geändert

- **`concentration.single_name.hypothetical_position_pct`** (neues Feld im API-Response): Der hypothetische Direktkauf-Anteil (bisher als Magic Number `5.0` im Frontend hardkodiert) kommt jetzt aus `analysis_config.CORE_OVERLAP_HYPOTHETICAL_POSITION_PCT`. `ConcentrationBanner.jsx` liest den Wert aus der API-Antwort (Fallback auf 5.0 für ältere Clients). Damit ist der Konfigurationswert eine einzige Quelle der Wahrheit.
- **`benchmark`-Query-Parameter** auf `GET /api/performance/history` und `GET /api/v1/external/performance/history` validiert jetzt Eingaben per Regex (`^[\^A-Z0-9.\-=]{1,20}$`). Ungültige Ticker werden mit HTTP 422 abgewiesen, bevor sie den yfinance-Thread-Pool erreichen.
- **`period`-Query-Parameter** auf `GET /api/analysis/breakouts/{ticker}`, `GET /api/analysis/mrs-history/{ticker}`, `GET /api/v1/external/analysis/breakouts/{ticker}` und `GET /api/v1/external/analysis/mrs/{ticker}` akzeptiert nur noch `3m|6m|1y|2y`. HTTP 422 bei ungültigem Wert.
- **Rate-Limit auf `GET /api/analysis/watchlist` und `GET /api/analysis/tags`** auf 30/Minute gesetzt, analog zu allen anderen Analysis-Endpoints.
- **Timezone-Berechnung in `external_v1.py`** (Screening-Alter) verwendet jetzt `dateutils.utcnow()` statt dem fragilen `datetime.now(timezone.utc).replace(tzinfo=None)`-Muster.
- **`pytestmark = pytest.mark.asyncio`** aus `test_tradingview_industries_service.py` entfernt. Der globale Marker hatte bei 8 synchronen Testfunktionen `PytestWarnings` ausgelöst (`asyncio_mode = auto` in `pytest.ini` macht den Marker für async-Tests ohnehin überflüssig).

### Tests

- **733/733 grün** — keine Regression nach den Audit-Fixes.

### Hinweis

Alle Änderungen in diesem Release sind rückwärtskompatibel. Keine Breaking-Changes für bestehende API-Konsumenten. Felder werden hinzugefügt, nicht entfernt.

## [0.30.0] — 2026-05-02

### Entfernt (Backward-Compat-Cleanup aus v0.29.0)

Die in v0.29.0 angekündigte 1-Release-Übergangsfrist ist abgelaufen. Folgende Aliase wurden vollständig entfernt:

- **`core_overlap`-Top-Level-Field aus dem Score-API-Response** (`/api/analysis/score/{ticker}`): Der Key ist ab sofort nicht mehr vorhanden. Gültig ist ausschliesslich `concentration` (eingeführt in v0.29.0). Externe Konsumenten, die noch gegen `core_overlap` lesen, müssen auf `concentration.single_name.overlaps` migrieren.
- **`backend/services/core_overlap_service.py`**: Das Alias-Modul wurde gelöscht. Imports müssen auf `services.concentration_service` umgestellt werden.
- **`frontend/src/components/CoreOverlapBanner.jsx`**: Der Re-Export-Alias wurde gelöscht. Die Komponente heisst ab sofort ausschliesslich `ConcentrationBanner`.
- **Deprecated Wrapper-Funktion `get_overlap_for_ticker`** aus `concentration_service.py`: Ersetzt durch `get_concentration_for_ticker`. Bewusst beibehalten wurde `get_overlap_max_weight_for_tickers` — diese Funktion war in v0.29.0 keine deprecated-Funktion, sondern eine bewusste Achsen-Trennung (Watchlist-Spalte zeigt ETF-Overlap-Max-Gewicht, kein N+1-Problem).
- **Interner Import-Pfad in `watchlist_service.py`** umgestellt von `services.core_overlap_service` auf `services.concentration_service`.

### Dokumentiert (Forschungs-Output Long-Accumulation-Detector)

Der Long-Accumulation-Detector war als Feature für v0.30.0 geplant. Die Held-Out-Validation hat den im Plan vorgesehenen Bail-out-Mechanismus aktiviert: **Recall 0/3, Precision 1/9**. Der Feature-Versuch wird transparent dokumentiert — Plan-Disziplin wurde gewahrt (kein Tuning gegen das Held-Out-Set).

Der Forschungs-Code bleibt als Baseline für v0.31.x bestehen:

- **`detect_long_accumulation_pattern()`** Pure-Function in `chart_service.py` (mit Forschungs-Header und Bail-out-Befund im Docstring)
- **`LONG_ACCUMULATION_*`-Konstantenblock** in `analysis_config.py` (als Forschungs-Code markiert, nicht produktiv)
- **`TestLongAccumulationPattern`** (7 Tests) prüfen weiterhin die Geometrie-Korrektheit der Pure-Function
- **`backend/scripts/long_accumulation_held_out_check.py`** (neu): Reproduzierbarer Held-Out-Check (Positiv-Set + Negativ-Set)
- **`LONG_ACCUMULATION_HELD_OUT_RESULTS.md`** (neu): Falsifikations-Dokument mit vollständigem Befund — Pflichtlektüre vor jedem v0.31.x-Forschungs-Release
- **`WYCKOFF_TEXTBOOK_RESULTS.md`** um Step-1b-Sektion erweitert: Pin-Sweep vs. Window-End-Sweep als Diagnose-Achse dokumentiert

Drei methodische Erkenntnisse als Pflichtlektüre für den nächsten Forschungs-Release:

1. **Pin-Methodik vs. Window-End** ist die richtige Sweep-Diagnose-Achse (nicht Threshold-Tuning).
2. **ATR-Compression allein ist auf Textbook-Akkumulationen nicht trennscharf**: Verteilungs-Overlap 42–67 % zwischen Akkumulation und anderen Phasen.
3. **Smooth-Topping ist eine eigene Pattern-Klasse** mit niedrigem ATR (AAPL 2015) — geometrisch fast nicht von Akkumulation unterscheidbar. Heartbeat-Geometrie (Touch-Cluster + ATR-Compression) ist das falsche Pattern-Modell für Long-Accumulations.

Konsequenz: v0.31.x braucht einen anderen Methoden-Approach. Die Pure-Function und die Validierungs-Skripte bleiben als Baseline.

Entfernt wurde ausschliesslich der produktive Pfad (API-Endpoint `/long-accumulation/{ticker}` und Service-Wrapper `get_long_accumulation_pattern()`). Die Konstante `LONG_ACCUMULATION_DETECTOR_VERSION` wurde ebenfalls entfernt — sie wurde nur für den nicht gebauten Logging-Pfad gebraucht.

### Tests

- **722/722 grün** — keine Verluste durch den Cleanup. Die 7 `TestLongAccumulationPattern`-Tests bleiben plan-konform bestehen.

## [0.29.1] — 2026-05-01

### Hinzugefügt

- **Wyckoff-Volumen-Profil als Qualitäts-Sub-Signal des Heartbeat-Patterns** (Phase 2): Das Heartbeat-Panel zeigt jetzt einen dreistufigen Volumen-Score — bestätigt (schrumpfendes Volumen über die Range, Akkumulationsindiz), neutral (Buffer-Zone) und atypisch (steigendes Volumen, Distributions-Verdacht). Der Score wird rein als Anzeige geführt und fliesst nicht in den Setup-Score ein (Score-Modifier-Integration ist explizit Out-of-Scope und erfordert Backtest-Pflicht).
- **Spring-Bonus-Marker**: Kurze Penetration unter Support (max. 2% darunter) am Tag mit dem höchsten Volumen der Range wird als Spring-Sub-Tag mit Datum und Volumen-Ratio angezeigt — Wyckoff-treues Signal für das Aussetzen schwacher Hände vor dem Markup.
- **Panel-Degradierung bei Distributions-Verdacht**: Bei `wyckoff.score = -1` (atypisch) erhält das gesamte Heartbeat-Panel einen roten Border und einen farbigen Header-Hinweis, damit die Warnung im Listing nicht übersehen wird.
- **4 neue Konstanten in `analysis_config.py`**: `HEARTBEAT_WYCKOFF_VOLUME_SLOPE_SHRINKING_PCT` (-0.5%/Tag), `HEARTBEAT_WYCKOFF_VOLUME_SLOPE_RISING_PCT` (+0.5%/Tag), `HEARTBEAT_WYCKOFF_SPRING_PENETRATION_FLOOR_PCT` (2%), `HEARTBEAT_WYCKOFF_MIN_RANGE_VOLUME_DAYS` (30). Alle Schwellen zentral konfigurierbar.
- **Glossar-Eintrag "Wyckoff-Volumen-Profil"** und erweiterter Hilfetext im Heartbeat-Block von `helpContent.js`.
- **`backend/scripts/wyckoff_textbook_check.py`** (neu): Standalone-Skript für historische Textbook-Cases via `yf_download`. Dient als manuelles Verifikations-Tool ausserhalb des regulären Test-Laufs.
- **`WYCKOFF_TEXTBOOK_RESULTS.md`** als Falsifikations-Dokument committet (analog zum Coverage-Sweep aus v0.29.0): Dokumentiert zwei Sweep-Pässe über 5 historische Textbook-Cases (AMD 2015, NVDA 2020, NFLX 2018, SPY 2007, AAPL 2015). Alle 5 Cases werden vom Heartbeat-Detector geometrisch verworfen (primär `no_compression`, bei AAPL `no_alternation`) — erwartbar, da der Detector auf Live-Stocks mit kurzer Konsolidierung kalibriert ist, nicht auf langwierige historische Akkumulationen. Das Wyckoff-Sub-Layer feuert korrekt, sobald die Geometrie eine Range erkennt (Unit-Tests belegen das). Eine "Long-Accumulation"-Variante mit angepassten Schwellen für historische Cases ist Kandidat für v0.30+.
- **8 neue Unit-Tests** (`TestHeartbeatWyckoffVolume` in `test_chart_pattern_detectors.py`): 715/715 Tests grün (707 + 8 Wyckoff-Cases), keine Regression.

### Geändert

- **Heartbeat-Cache-Key auf `v2` gebumpt** (`heartbeat:v2:{ticker}` statt `heartbeat:{ticker}`): Erzwingt Re-Compute beim ersten Read nach dem Deploy. Verhindert Inkonsistenz im Watchlist-Vergleich, da alte v1-Einträge das neue `wyckoff`-Sub-Dict nicht enthalten und nicht mehr gelesen werden.
- **`HeartbeatPanel` in `StockDetail.jsx`**: Wyckoff-Badge (grün/grau/rot) ergänzt, Spring-Sub-Tag bei `spring_detected=True` hinzugefügt, Panel-Degradierung bei `wyckoff.score = -1` implementiert. Phase-1-Hinweis "ohne Volume-Confirm" entfernt.

### Nicht in diesem Release (Out-of-Scope, kommen separat)

- **Score-Modifier-Integration**: Der Wyckoff-Score beeinflusst den Setup-Score noch nicht. Eine Gewichtungsänderung erfordert Forward-Return-Validation (Backtest-Pflicht).
- **Touch-Asymmetry-Analyse** und **Watchlist-Wyckoff-Spalte**: Folgen in eigenen Releases.

## [0.29.0] — 2026-04-30

### Hinzugefügt

- **Konzentrations-Banner mit Single-Name + Sektor-Achse** (Phase 1.1 — Schwur Nr. 3 vollständig operativ): Das bisherige Core-Overlap-Banner zeigt jetzt zwei Informationsebenen. Erste Zeile: Direkt-Position + Indirekt-via-ETF = Gesamt-Exposure mit CHF-Zahlen (Beispiel: JNJ Direkt 9'520 CHF + 320 CHF via OEF = 9'840 CHF, 3.29% des Liquid-Portfolios). Zweite Zeile: Sektor-Gesamt-Exposure — Σ aller Direkt-Aktien in einem Sektor + ETF-anteilig (Beispiel: Healthcare-Total 14.2%). Soft-Warn ab 25% (gelb), Hard-Warn ab 35% (rot).
- **Sektor-Aggregation mit konfigurierbaren Schwellen**: Zwei absolute Schwellen `SECTOR_CONCENTRATION_SOFT_WARN_PCT` (25%) und `SECTOR_CONCENTRATION_HARD_WARN_PCT` (35%) in `analysis_config.py`. Keine Benchmark-Tilt-Logik (Phase 1.2, geplant separat). Sektor-Zeile erscheint nur bei Schwellenüberschreitung — kein Banner-Rauschen unterhalb 25%.
- **TradingView-Industry → GICS-Sektor-Mapping** (kritischer Fix): Die bisherige `INDUSTRY_TO_SECTOR`-Map (Finviz-Style) deckte nur ca. 20 von 130 TradingView-Industries ab, was zu einer ETF-Coverage von nur 31% führte. Neues `TRADINGVIEW_INDUSTRY_TO_SECTOR`-Dict in `sector_mapping.py` mit allen 130 TradingView-Industries. OEF-Coverage steigt damit auf 97% out-of-the-box.
- **`sector_classification_service.py`** (neu): Sektor-Klassifikation mit 3-stufiger Cascade — (1) `SECTOR_OVERRIDES` (manuell, versioniert, initial mit BRK-A/BRK-B), (2) `ticker_industries.industry_name` → `TRADINGVIEW_INDUSTRY_TO_SECTOR` (mit Finviz-Fallback), (3) "Unclassified". `classify_tickers_bulk` macht einen SQL-Roundtrip für N Ticker statt N einzelne Roundtrips (kein N+1-Problem).
- **`concentration_service.py`** (neu, erweitert): Zusammenführung von Phase-B-Single-Name-Logik und neuer Sektor-Aggregation. Strukturierter API-Response mit Top-Level-Key `concentration` und Sub-Struktur `single_name` / `sector`. Der bisherige Key `core_overlap` bleibt bis v0.30.x als Alias auf `concentration.single_name.overlaps`.
- **Vier-Status-Diskriminator** für den Sektor-Block: `below_threshold` / `ok` / `low_coverage` / `no_sector`. Das Frontend kann differenzieren, ob der Sektor-Block gerendert werden soll und mit welchem Hinweis (Coverage-Warning vs. keine Daten vs. kein Trigger).
- **Coverage-Suppression-Logik**: ETF mit ≥10% Portfolio-Gewicht und <95% Sektor-Coverage → die gesamte Sektor-Aggregation wird auf `low_coverage` gesetzt. Verzerrte Zahlen werden unterdrückt, statt falsche Sicherheit zu vermitteln.
- **Post-Refresh-Coverage-Check im `etf_holdings_refresh_job`** (worker.py): Nach dem wöchentlichen FMP-Holdings-Pull wird die Sektor-Coverage neu berechnet. Bei Drop unter 95% erscheint ein Log-Warning. Schützt gegen stillen Decay, wenn FMP einen neu aufgenommenen Ticker rotiert, der noch nicht klassifiziert ist.
- **`scripts/sector_coverage_check.py`** (neu, manuelles Pre-Deployment-Tool): Gibt pro ETF die Coverage-Quote aus, listet unklassifizierte Ticker und generiert `SECTOR_OVERRIDES`-Vorschläge. Nicht Teil des regulären Cron-Laufs — reines Diagnose-Tool.
- **3 neue Glossar-Einträge**: "Konzentration (Gesamt)", "Sektor-Aggregation" und Erweiterung des bestehenden "Core-Overlap"-Eintrags um Phase-1.1-Scope.
- **8 neue Unit-Tests** (`test_sector_classification.py`): 3-Stufen-Cascade, SECTOR_OVERRIDES-Priorität, Finviz-Fallback, bulk-SQL-Logik, Coverage-Berechnung, Suppression-Schwelle. 707/707 Tests grün (699 + 8 neu), keine Regression.

### Geändert

- **`ConcentrationBanner.jsx`** (ehemals `CoreOverlapBanner.jsx`): Zwei Sub-Zeilen statt einer. Single-Name-Zeile zeigt Direkt + Indirekt = Total. Sektor-Zeile zeigt Sektor-Gesamt mit Soft/Hard-Warn-Farbe. Der bisherige `CoreOverlapBanner.jsx` bleibt 1 Release als Re-Export-Alias bestehen und wird in v0.30.x entfernt.
- **`StockDetail.jsx`**: Import-Pfad auf `ConcentrationBanner` aktualisiert, Props auf die neue `concentration`-Struktur des API-Response angepasst.
- **`analysis_config.py`**: 5 neue Phase-1.1-Konstanten ergänzt — `SECTOR_CONCENTRATION_SOFT_WARN_PCT`, `SECTOR_CONCENTRATION_HARD_WARN_PCT`, `SECTOR_AGGREGATION_SUPPRESS_ETF_WEIGHT_PCT`, `SECTOR_COVERAGE_MIN_PCT`, `SECTOR_OVERRIDES`.
- **`helpContent.js`**: Konzentrations-Sektion um Sektor-Aggregation, Suppression-Logik und Phase-1.2-Ausblick erweitert.

### Abwärtskompatibilität (Deprecation-Pfad v0.30.x)

Vier parallele Aliase sind bis v0.30.x aktiv und werden dort entfernt:

1. **Service-Modul**: `backend/services/core_overlap_service.py` ist Re-Export-Alias auf `concentration_service`.
2. **Frontend-Komponente**: `CoreOverlapBanner.jsx` ist Re-Export-Alias auf `ConcentrationBanner.jsx`.
3. **API-Field**: JSON-Key `core_overlap` ist Alias auf `concentration.single_name.overlaps`.
4. **Function-Name**: Public API von `core_overlap_service` bleibt unverändert via Re-Export.

### Deploy-Hinweis

- **Migration-Order**: Backend muss den neuen `concentration`-Key im `/score`-Response liefern, bevor das Frontend den neuen Banner rendert. `docker compose up --build -d` ist unbedenklich, weil der Backend-Container schneller als der Frontend-Container startet. Zusätzlich deckt der Backward-Compat-Alias Race-Conditions ab.
- **ETF-Holdings**: Kein manueller Pull nötig — Holdings sind seit Phase-B-Release (v0.28.0) in der DB persistiert.
- **Sektor-Coverage-Check**: Läuft automatisch nach dem nächsten Mo-04:30-CET-ETF-Holdings-Refresh.

### Nicht in diesem Release (Out-of-Scope)

- **Phase 1.2 — Benchmark-Tilt-Logik**: Sektor-Gewichtung relativ zum S&P-500-Sektor-Benchmark (Übergewichtung vs. Index). Ist separates Feature und erfordert Backtest-Validierung.
- **v0.29.1 — Wyckoff-Volume im Heartbeat**: Geplant als separates Patch-Release.

## [0.28.0] — 2026-04-30

### Hinzugefügt

- **Core-Overlap-Banner auf der Aktiendetailseite** (Schwur Nr. 3 — Klumpenrisiko operativ): Wenn ein Direkt-Ticker mit ≥2% in einem Portfolio-ETF enthalten ist, erscheint ein Banner mit konkreten CHF-Zahlen. Beispiel: NVDA 11.39% von OEF → 1'546 CHF indirekte Exposure bei einer OEF-Position von 13'576 CHF. Der Banner prüft gegen den Single-Name-Cap (~6–8%) und weist auf mögliche Klumpenbildung hin. Hard-Information statt Bauchgefühl.
- **Overlap-Spalte in der Watchlist**: Zeigt pro Watchlist-Eintrag das maximale ETF-Gewicht über alle Portfolio-ETFs des Benutzers. Ermöglicht schnelle Triage beim Watchlist-Scan ohne jeden Titel einzeln aufrufen zu müssen. Sortierbar.
- **ETF-Holdings-Service mit FMP-Stable-API-Integration**: Neuer Service `etf_holdings_service.py` zieht Holdings über den Endpoint `/stable/etf/holdings?symbol={ticker}` (der ursprünglich geplante Endpoint `/api/v3/etf-holder/{ticker}` gibt HTTP 403 bei Standard-Tiers zurück — Korrektur direkt beim ersten Live-Test). Self-Reference-Filter gegen FMP-Response-Quirks (OEF liefert drei Cash-Rows mit `asset=="OEF"` zurück, die einen Composite-PK-Konflikt ausgelöst hätten). UPSERT mit Dedup-Map für idempotente Verarbeitung.
- **Wöchentlicher Cron `etf_holdings_refresh_job`** (Mo 04:30 CET, `0 4 * * 1`): Zieht Holdings aller ETF-Positionen im User-Portfolio nach. 30-Tage-TTL-Check macht den Job robust gegen einzelne API-Failures — ETFs mit frischen Daten werden übersprungen.
- **Neue DB-Tabelle `etf_holdings`** (Alembic 056): Composite-PK `(etf_ticker, holding_ticker)`, Index auf `holding_ticker` für Sub-50ms-Reverse-Lookup bei 100+ Watchlist-Items.
- **Async-Aggregation ohne N+1**: Bulk-IN-Query für die Watchlist-Overlap-Spalte; `score_stock` bleibt user-agnostisch (Architektur-Disziplin aus Phase A). User-Scope verbleibt ausschliesslich im API-Wrapper-Layer.
- **5 neue Konstanten in `analysis_config.py`**: `CORE_OVERLAP_MIN_WEIGHT_PCT`, `CORE_OVERLAP_SINGLE_NAME_CAP_LOW`, `CORE_OVERLAP_SINGLE_NAME_CAP_HIGH`, `CORE_OVERLAP_HYPOTHETICAL_BUY_PCT`, `CORE_OVERLAP_THRESHOLD_PCT`. Alle Schwellen zentral anpassbar ohne Code-Suche.
- **11 neue Unit-Tests** (`test_etf_holdings_service.py`): Pure-Function-Tests für Self-Reference-Filter, TTL-Check, Dedup-Logik und Threshold-Berechnung. 699/699 Tests grün (688 vorher + 11 neu), keine Regression.
- **Tooltip-Datums-Logik** im Overlap-Banner: Drei Branches — FMP liefert `as_of` → "Holdings-Stand laut FMP: YYYY-MM-DD"; FMP liefert kein `as_of` (Stable-Endpoint-Normal) → "Stichtag unbekannt, typisch 30–60 Tage Lag"; `updated_at` (Pull-Zeitpunkt) wird nie als Holdings-Stand kommuniziert.
- **Glossar-Eintrag "Core-Overlap"** und neue Sektion in `helpContent.js` inkl. explizitem Phase-1-Scope-Hinweis.

### Einschränkungen Phase 1 (bekannt, dokumentiert)

- **Nur US-ETFs** (FMP-Coverage): Non-US-ETFs (CHSPI.SW, SWDA.L, EIMI.L u.a.) werden beim Holdings-Pull geskipped. Für den aktuellen User-Scope irrelevant, da OEF der einzige ETF mit relevanter Mag7-Klumpenexposure ist.
- **Direkt-Position-Baseline**: Die eigene Direkt-Position in der Einzelaktie fliesst noch nicht in den Gesamt-Klumpencheck ein (Phase 1.1, geplant ~2 Wochen).
- **Sektor-Aggregation** (z.B. Gesamt-Tech-Exposure über alle ETFs) ist Phase 1.1 — der Banner weist explizit darauf hin, um Falsch-Sicherheit zu verhindern.

### Deploy-Hinweis

Nach dem ersten Deploy von v0.28.0 auf einem frischen System müssen die ETF-Holdings einmalig befüllt werden, da der Cron-Job erst am nächsten Montag 04:30 CET läuft. Prüfung: `SELECT COUNT(*) FROM etf_holdings` — sollte nach dem Pull ≥100 sein (OEF allein: 101 Holdings). Wenn der Wert 0 ist, manuellen Trigger über das Django-Management-Interface oder direkt via `docker compose exec backend python -c "..."` ausführen (Beispiel in den Deployment-Notes im Repository-Wiki).

## [0.27.0] — 2026-04-30

### Hinzugefügt

- **Setup-Score Phase A — 2-Tages-Bestätigung für Donchian-Breakouts** (Kriterium id=8): Ein Breakout gilt erst am Folgetag als bestätigt. Vier Zustände: `confirmed` / `awaiting_day2` / `fakeout` / `no_breakout`. Email-Alerts bleiben Tag-1-Frühwarnung. Das Breakouts-Widget in der Aktiendetailseite zeigt "am Folgetag bestätigt" mit Pending-Hourglass und Tooltip.
- **Earnings-Proximity-Veto** (Kriterium id=19, Gruppe Risiken): Wenn der nächste Quartalsbericht weniger als 7 Tage entfernt ist, wird `setup_quality` auf BEOBACHTEN gecapt — unabhängig vom Score. Bei Score ≥ 15 + MRS > 1.0 + Branchen-Rückenwind und ohne aktive Risk-Modifier erscheint ein Split-Entry-Banner (halbe Position vor Earnings möglich). Datenquelle: bestehender `earnings_service` mit 24h-Cache.
- **Distance-from-MA50** (Kriterium id=20, Modifier): Dreiwertige Anpassung basierend auf dem Abstand zur 50-Tage-Linie. Bis 15% über MA50: +1 (gesund), 15–25%: neutral (0), über 25%: -1 (überstreckt, Mean-Reversion-Risiko).
- **Volume-Confirmation** (Kriterium id=21, Modifier): Misst die Divergenz zwischen Preis-Trend (Linear-Regression der letzten 20 Closes) und Volumen-Ratio (winsorized 20d/60d, Top-3 Ausreisser entfernt gegen Earnings-Volumen-Spikes). Vier-Quadranten-Logik: steigender Kurs auf fallendem Volumen = Distribution (-1), steigender Kurs auf steigendem Volumen = gesunde Bestätigung (+1). Mega-Caps über 500 Mrd. MCap (90-Tage-geglättet) verwenden engere Schwellen (0.75/1.25 statt 0.85/1.15).
- **Industry-MRS** (Kriterium id=22, neue Gruppe "Industry-Stärke"): Vergleicht die 3-Monats-Performance der TradingView-Industry des Tickers mit der S&P-500-Performance. Puffer von ±2 Prozentpunkten gegen Endpunkt-Sensitivität. Phase-2-Stub (rolling Mansfield-Style EMA-13) vorbereitet für spätere Aktivierung.
- **Asymmetrische Score-Aggregation (Risk-First)**: `display_pct = base_pct + modifier_sum × 3` (kosmetisch, beide Vorzeichen wirken). `quality_pct = base_pct + negative_modifier_sum × 8` (nur negative Modifier degradieren die Quality-Einstufung). Die Setup-Quality-Bestimmung läuft über `quality_pct`, nicht `display_pct` — verhindert dass positive Modifier ein schwaches oder Late-Stage-Setup künstlich auf STARK heben. Beispiel: 89%-Setup mit zwei negativen Modifiern → quality_pct 73% (BEOBACHTEN), display_pct 83%.
- **Migration-Logging `pct_legacy`**: Der bisherige Score-Wert wird vier Wochen parallel im Response geloggt (Feld `pct_legacy`) für Drift-Validierung. Kein Breaking Change an der API.
- **25 neue Unit-Tests**: 14 Tests in `test_chart_pattern_detectors.py` (5 für 2-Tages-Confirm, 9 für Volume-Confirmation) und 11 Tests in `test_stock_scorer_phase_a.py` (Aggregationslogik, Asymmetrie, Earnings-Cap). Alle 688 Tests grün, keine Regression.
- **6 neue Glossar-Einträge**: Modifier, Distance from MA50, Volume-Confirmation, Industry-MRS, Earnings-Proximity, Trendbestätigung — mit ausführlicher Erklärung der asymmetrischen Logik.
- **Tunables zentral in `analysis_config.py`**: 14 neue Konstanten für alle Phase-A-Schwellen (`DONCHIAN_CONFIRM_DAYS`, `EARNINGS_PROXIMITY_DAYS`, `MA50_DISTANCE_*`, `VOLUME_CONFIRM_*` inkl. Winsorization und Mega-Cap-Schwelle, `INDUSTRY_OVERRIDES`, `INDUSTRY_MRS_BUFFER_PCT`, `MODIFIER_WEIGHT_PCT_DISPLAY/QUALITY`). Schwellen können ohne Code-Hunt angepasst werden.

### Geändert

- **`StockScoreCard.jsx`**: GROUP_ORDER auf 9 Gruppen erweitert (Modifier und Industry-Stärke als neue Gruppen, Risiken vorgezogen). Modifier-Kriterien werden mit PlusCircle/MinusCircle/CircleCheck gerendert. Pending-Breakout zeigt Hourglass-Icon. Earnings-Banner erscheint über den Alerts. Color-Coding läuft über `setup_quality`, nicht über `pct` — verhindert grüne Darstellung bei BEOBACHTEN-Quality.
- **`StockDetail.jsx` Breakouts-Widget**: Header zeigt "(am Folgetag bestätigt)", Pending-Tag und Tooltip mit Day-2-Bestätigung sichtbar.
- **`helpContent.js`**: Neue Sektionen "Modifier (2 Kriterien, asymmetrisch)" und "Industry-Stärke", erweiterte Sektion "Risiken (3 Kriterien)" mit Earnings-Proximity-Erklärung.
- **`chart_service.py`**: `get_breakout_events` auf 4-State umgebaut, 4 neue Hilfsfunktionen für Confirm-Logik, Volume-Slope und Quadranten-Klassifikation.
- **`stock_scorer.py`**: Kriterium id=8 auf 4-State-Confirm umgebaut, Kriterien id=19–22 hinzugefügt, asymmetrische Aggregation und Earnings-Cap implementiert, `pct_legacy`-Parallel-Logging aktiv.

## [0.26.0] — 2026-04-30

### Hinzugefügt

- **Branchen-Rotation als Layer im Smart Money Screener**: TradingView-Industries (129 US-Branchen) fliessen als zusätzliches Signal in den Smart-Money-Score ein. Jede Aktie erhält eine Branchen-Klassifikation (Tailwind / Headwind / Neutral / Konzentriert / Unbekannt) basierend auf 1M- und 3M-Performance sowie relativem Volumen (RVOL). Tailwind-Branchen erhalten einen konservativen Bonus von +1 Punkt (validierungspflichtig vor Erhöhung).
- **Konzentrations-Block**: Branchen mit Top-1-MCap-Anteil > 50% oder effektiver Mitgliederzahl < 5 werden als "Konzentriert" markiert und erhalten keinen Bonus, da die Performance einzelner Mega-Caps das Branchensignal verzerren würde. NVDA, TSLA, AMZN und XOM werden korrekt klassifiziert.
- **Stock→Industry-Mapping persistiert**: 11'895 Ticker werden aus dem bestehenden TradingView-Scanner-Lauf in der neuen Tabelle `ticker_industries` gespeichert. Kein separater API-Call nötig; Race-Schutz durch atomare Transaktion (MarketIndustry-Snapshot + Ticker-UPSERT gemeinsam).
- **Wöchentlicher Stale-Detection-Cron** (`sector_rotation_stale_check`, Mo 06:30 CET): Prüft, ob Ticker-Industry-Mappings veraltet sind (> 10 Tage kein Update). Bei Orphans wird eine Mail-Eskalation ausgelöst.
- **Frontend — Branchen-Badge in der Signale-Spalte**: Neue farbige Badges (T / H / K) in der Signale-Spalte des Smart-Money-Screeners zeigen die Branchen-Klassifikation auf einen Blick. Tooltip enthält Branchen-Namen und Klassifikationsgrund.
- **Frontend — Branchen-Filter-Dropdown**: Neuer Filter "Nur Tailwind-Branchen" / "Nur Headwind-Branchen" im Screener, unabhängig von den bestehenden Signal-Filtern bedienbar.
- **Frontend — Score-Breakdown im ExpandedRow**: Branchen-Rotation erscheint als eigene Zeile im detaillierten Score-Breakdown ("Schritt 11 — Branchen-Rotation (TradingView)").
- **Score-Telemetrie**: Nach jedem Scan wird eine Verteilungs-Log-Zeile geschrieben (Median-Score, Tailwind-Anteil, Headwind-Anteil, Konzentrations-Anteil).
- **14 neue Unit-Tests** für `classify_ticker` (`test_sector_rotation_service.py`), alle grün.
- **Alembic-Migration 055**: Neue Tabelle `ticker_industries` (Ticker→Industry-Mapping mit Timestamp), dazu `sector_rotation` und `industry_name` als neue Felder auf `ScreeningResult`.

### Geändert

- **Branchen-Rotation**: Branchen-Namen in der Tabelle sind jetzt klickbare Links auf die jeweilige TradingView-Detailseite. Öffnet in neuem Tab (`rel="noopener noreferrer"`). Dezentes External-Link-Icon fadet beim Row-Hover ein.
- **TradingView-Scan-Pagination deterministisch**: Der Scanner-Aufruf nutzt jetzt `sortBy: market_cap_basic, sortOrder: desc`, damit grosse Positionen (NVDA, TSLA, AMZN, XOM) nicht durch instabile Seiten-Splits aus dem Ergebnis fallen.

### Behoben

- **Mega-Caps fehlten im TradingView-Industry-Scan**: Ohne expliziten Sort lieferte die TradingView-Scanner-API eine nicht deterministische Reihenfolge, was bei Pagination dazu führte, dass Ticker mit sehr hoher Market Cap gelegentlich übersprungen wurden. Fix: stabiler `market_cap_basic desc`-Sort.

## [0.25.0] — 2026-04-23

### Hinzugefügt

- **Branchen-Rotation (129 US-Industries)**: Neue Seite `/branchen` mit sortierbarer Tabelle auf Branchen-Ebene parallel zur bestehenden Sektor-Rotation (11 SPDR-ETFs). Datenquelle: TradingView Scanner API (`scanner.tradingview.com/america/scan`, `symbols.query.types=["industry"]`), taeglicher DB-Snapshot um 01:30 CET via neuem Worker-Job `industries_refresh`. Englische Branchen-Namen ("Semiconductors", "Integrated Oil"), Perf-Spalten 1W/1M/3M/6M/YTD/1Y, Quick-Filter (Alle / Top 15 / Bottom 15), Zeitraum-Switcher mit Auto-Sort. Neue Tabelle `market_industries` (Alembic 052), neue Endpoints `GET /api/market/industries` (intern, 1h-Cache) + `GET /api/v1/external/market/industries` (extern, 24h-Cache, X-API-Key). Initial-Populate via `python -m populate_industries`.
- **HHI-Card auf investiertem Kapital**: Herfindahl-Index wurde vorher auf das handelbare Matrix-Subset renormalisiert, wodurch die Groesste-Position-Anzeige inkonsistent mit dem Rest der UI war (z.B. Gold 39 % statt echter 18,5 %). PE und Real Estate fielen komplett raus. Neue Logik `_compute_portfolio_concentration` rechnet auf stock/etf/crypto/commodity/private_equity/real_estate (Cash/Pension raus), liefert zusaetzlich `max_weight_name` (lesbare Firmennamen statt `PE_4E1D1AB1`). HEILIGE Regeln 4/6 unveraendert (betreffen Performance, nicht Risikometriken).
- **Edelmetall-Ausgaben**: Neue Sektion im Edelmetalle-Widget zum Erfassen von Lagergebühren, Versicherung und sonstigen Kosten. Wiederkehrende Ausgaben (monatlich / quartalsweise / jährlich) werden annualisiert und in drei Summary-Karten (Lager, Versicherung, Gesamt pro Jahr) angezeigt. Optional pro Metallart zuordenbar. Neue Tabelle `precious_metal_expenses` (Alembic 051), neue Endpoints unter `/api/precious-metals/expenses`
- **Preisalarme und Notizen direkt in der Portfolio-Tabelle**: Zwei neue Spalten in der Positions-Tabelle — Bell-Icon öffnet den bereits aus der Watchlist bekannten AlertPopover (Kurs über/unter, Tagesveränderung %), MessageSquare-Icon erlaubt Inline-Editieren der Positions-Notiz ohne Umweg über den Bearbeiten-Dialog. Aktive Alarme werden mit Zähler-Badge angezeigt. Portfolio-Summary liefert `notes` (entschlüsselt) und `active_alerts` pro Ticker
- **Smart Money Screener V2 — 5 neue Signal-Quellen** (Scope-Dokumente V2→V4 mit vollständiger Architektur-Dokumentation)
- **Block 0a — Screening-History-Retention**: ScreeningScan/ScreeningResult werden jetzt 365 Tage akkumuliert statt aggressiv überschrieben. Neuer APScheduler-Job `cleanup_old_screening_scans` (04:00 CET, löscht Scans > 365 Tage via CASCADE). Neues CLI-Tool `backtest_harness.py` für zukünftige Signal-Gewichts-Validierung (Skelett, Forward-Return-Berechnung als Stub bis +90 Tage History akkumuliert)
- **Block 1 — CFTC COT Macro-Tab**: Neues isoliertes Macro/Positioning-Panel mit 5 Futures-Instrumenten (Gold, Silber, Crude Oil ICE Brent-WTI, USD Index, 10Y Treasury). Eigene Tabelle `macro_cot_snapshots`, eigener Endpoint `GET /api/screening/macro/cot`, APScheduler-Job `cot_weekly_refresh` (Sa 09:00 CET). Perzentil-Bars über 52-Wochen-Range, Extremzonen-Markierung (≤10, ≥90). CL nutzt ICE Brent-WTI statt NYMEX WTI Financial (dünnerer Kontrakt mit leerer MM-Position)
- **Block 3 — 13F Q/Q-Diffs mit Konsens-Architektur**: Quartalsweise Holdings-Diffs über 9 verifizierte Value-Fonds (Berkshire, Scion, Pershing Square, Appaloosa, Pabrai, Third Point, Oaktree, Baupost, Greenlight). Konsens-Signal: ≥3 Fonds gleiche Action → `superinvestor_13f_consensus` (+3). Single-Fund → `superinvestor_13f_single` (+1 informativ). Tag-75-Regel für deterministische Quartalsstichtag-Aggregation. Neue Tabelle `fund_holdings_snapshot` (Alembic 050). CIK-Verifikations-Skript gegen SEC EDGAR
- **Block 4 — 13D Brief-Volltext Anreicherung**: Bestehendes `activist`-Signal erweitert um `letter_excerpt` (Item 4 Purpose-of-Transaction, max 500 Zeichen) und `purpose_tags` (11 Regex-basierte Kategorien: board_representation, strategic_review, spinoff, merger, governance, capital_return, management_change, going_private, operational, valuation, passive_investment). Kein Score-Impact (enrichment_only)
- **Block 5 — SIX Insider Management-Transaktionen (CH)**: Erster Non-US-Block. 75 Schweizer Emittenten gemappt (SMI-30 vollständig + SMIM). Neues Signal `six_insider` (+3 provisional). Quelle: SIX SER API (`ser-ag.com/sheldon/management_transactions/v1/`). `MIN_ABSOLUTE_VOLUME_CH = 5'000` für `.SW`-Ticker. Universe-Hint-Tooltip auf CH-Tickern ("weniger Signalquellen verfügbar als bei US-Titeln")
- **Alembic-Migrationen 048–050**: 048 dokumentiert Retention-Entscheidung (No-Op), 049 `macro_cot_snapshots`, 050 `fund_holdings_snapshot`

### Geändert

- **Screening-Retention**: `.offset(1)`-Löschlogik in `start_scan` und Pre-Insert-Delete in `run_scan` entfernt — Scans werden jetzt akkumuliert. Fixt als Nebeneffekt einen schlafenden Bug (doppelter `run_scan` mit identischer `scan_id` hätte Results verloren)
- **Screening-UI**: Neuer Tab "Macro / Positionierung" neben "Smart Money Screener". Header-Subtitle aktualisiert auf "US- und CH-Aktien"

### Behoben

- **Edelmetall-Kurse — „Veraltete Kursdaten"-Alert bei warmem Worker**: `_compute_market_value` in `portfolio_service.py` fiel bei leerem `gold_chf`-Redis-Cache (z.B. direkt nach Backend-Restart oder längerer Gold.org-Aussetzer) fälschlich auf den yfinance-Spot-Ticker `XAUCHF=X` zurück, den yfinance nicht kennt → cost_basis-Fallback mit `is_stale=True`, obwohl der Worker `positions.current_price` alle 60 s aktualisiert hält. Neuer Fallback-Pfad: Redis-Cache → `pos.current_price` (DB, vom Worker gepflegt) → cost_basis. Als Nebeneffekt: Silber/Platin/Palladium (`XAGCHF=X/XPTCHF=X/XPDCHF=X`) bekommen erstmals einen echten Live-Preis via yfinance-Futures `SI=F/PL=F/PA=F` × `USDCHF=X`. Bisher hatte `gold_org=True` nur Gold, alle anderen physischen Metalle waren dauerhaft stale. Neues Helper-Modul `METAL_FUTURES`/`get_metal_futures` in `precious_metals_service.py`, neue Funktion `get_metal_price_chf` in `price_service.py`. `gold_org`-Flag ist jetzt der Edelmetall-Marker (historischer Name bleibt). 7 neue Unit-Tests (`test_precious_metals_pricing.py`), 3 neue Cases in `test_portfolio_service.py::TestComputeMarketValue`
- **Screening — Unusual-Volume lieferte nie Ergebnisse**: `period="25d"` ist kein gültiger yfinance-Wert (akzeptiert: `1d/5d/1mo/3mo/...`) und führte zu einem leeren DataFrame. Über 30 Tage hinweg war der Flag in 0 von 3028 Results gesetzt, obwohl der Step als "done" abgeschlossen hat. Fix: `period="1mo"` (~22 Handelstage). `MAX_TICKERS` zusätzlich von 150 auf 500 angehoben.
- **Screening — Unusual-Volume lieferte identische Werte über mehrere Ticker**: yfinance ist nicht thread-safe — concurrent `asyncio.to_thread`-Calls teilten internen State (`yfdata.YfData._instances`), dadurch bekamen z.B. SNAP/RDDT/PRIM alle den Volumen-Wert des zuletzt geladenen Tickers. Ersetzt durch Batch-Aufruf `yf.download(list, group_by="ticker")` — ein HTTP-Request, MultiIndex-DataFrame mit je einer Spaltengruppe pro Ticker, seriell in Batches von 50.
- **Screening — Insider-Personennamen im `sector`-Feld**: OpenInsider Cluster-Buys und Large-Buys haben unterschiedliche Spalten-Layouts, beide gingen aber durch denselben `_parse_table`. Bei Large-Buys ist `row[5]` der Insider-Name (nicht Industry) und `row[6]` der Title (nicht Ins-Count). Getrennter Parser `_parse_large_buy_rows` mit `industry=""`, `insider_count=1`, plus Filter auf `"P - Purchase"` (der Screener lieferte auch Sales zurück).
- **Screening — `price_usd` immer null**: Column seit Migration 041 vorhanden, wurde aber nie beschrieben (0 von 3028 Results befüllt). Der neue Batch-Download aus dem UV-Fix liefert den Close-Preis ohnehin mit — jetzt wird er in `ScreeningResult.price_usd` geschrieben.
- **Cache — `last_refresh` bei Timeout/Error auf null**: Fehler im Kurs-Refresh setzten `last_refresh` fälschlich auf null statt den vorherigen Wert beizubehalten.

### Nicht umgesetzt

- **Block 2 — TRACE Credit-Stress**: Discovery-Spike negativ. FINRA TRACE API erfordert OAuth 2.0 Authentifizierung, kein freier Zugang zu Issuer-Level Bond Spreads. Fallback: FRED IG/HY-Sektor-Spreads im Macro-Tab als optionaler Follow-up

## [0.24.0] — 2026-04-09

### Hinzugefuegt

- **Externe REST-API (`/api/v1/external/*`)**: Vollstaendige read-only API mit X-API-Key Auth — unabhaengig von der JWT-Frontend-Session. Alle Endpoints erfordern einen persoenlichen API-Token aus den User-Settings.
- **API-Token-Verwaltung in Settings → Integrationen**: Tokens generieren, kopieren und widerrufen; kopierbare Base-URL und Link zur Entwickler-Dokumentation direkt im UI.
- **Externe API — Portfolio-Endpoints**: `/portfolio/summary`, `/portfolio/positions`, `/portfolio/performance`, `/portfolio/daily-change`, `/portfolio/realized-gains` (inkl. `transaction_id` und `order_id`), `/portfolio/total-return`, `/portfolio/upcoming-earnings`
- **Externe API — Analyse-Endpoints**: `/analysis/score`, `/analysis/mrs`, `/analysis/levels`, `/analysis/reversal`, `/analysis/correlation-matrix` (inkl. HHI-Konzentrations-Klassifikation)
- **Externe API — Screening-Endpoint**: `/screening` mit aktuellem Smart-Money-Score
- **Externe API — Immobilien und Vorsorge**: `/real-estate` inkl. Hypotheken, `/pension`
- **Externe API — CH-Makro-Snapshot (`/macro/ch`)**: SNB Leitzins, SARON, CHF/EUR + CHF/USD, Schweizer CPI (HICP), CH-10Y-Rendite, SMI vs. S&P 500 — Quellen: SNB Data Portal (Cube `snbgwdzid`), Eurostat HICP, FRED, yfinance
- **Datenbank-Migration 045**: Neue Tabelle `api_tokens` fuer tokenbasierte Authentifizierung
- **HHI-Konzentrations-Card auf Portfolio-Seite**: Herfindahl-Hirschman-Index des Portfolios mit Klassifikations-Badge (niedrig / moderat / hoch)
- **CH-Makro-Card auf dem Dashboard**: Analoges Layout zur US-MarketClimate-Card mit den wichtigsten Schweizer Indikatoren
- **Upcoming-Earnings-Banner auf dem Dashboard**: Zeigt anstehende Quartalszahlen aus dem Portfolio mit Angabe ob vor (bmo) oder nach Boersenhandel (amc) — klickbar auf das Stock-Detail
- **Import-Sektion in Settings → Daten**: Import-Bereich war bisher ausgeblendet, zeigt jetzt den bestehenden ImportWizard direkt in den Einstellungen
- **IBKR-Parser erkennt Dividenden aus Cash Transactions Flex Query**: Interactive-Brokers-Exporte mit Dividenden-Eintraegen im Cash-Transactions-Abschnitt werden korrekt importiert
- **Integrations-Einstellungen fuer FRED, FMP, Finnhub**: Je ein separater Block in Settings → Integrationen mit Save-, Test- und Delete-Aktion sowie Signup-Links zu den jeweiligen Anbietern

### Geaendert

- **BREAKING — News, KI-Zusammenfassung und Newsletter vollstaendig entfernt** (Migration 046): Die Tabelle `news_articles` sowie 6 Spalten in `user_settings` (Newsletter-Frequenz, -Scope, KI-Anbieter, -Modell, -API-Key, Ollama-URL) werden gedroppt. Bestehende Installationen muessen `alembic upgrade head` ausfuehren. Die Worker-Jobs fuer News-Abruf (06:30/18:00) und Newsletter (07:30) entfallen. Der Sidebar-Eintrag `/news` und der zugehoerige Settings-Tab sind entfernt.
- **BREAKING — Per-User API-Keys fuer FRED, FMP und Finnhub; Env-Fallback entfernt** (Migration 047): Die globalen Umgebungsvariablen `FRED_API_KEY`, `FMP_API_KEY` und `FINNHUB_API_KEY` werden nicht mehr ausgewertet. Jeder Nutzer traegt seine eigenen Keys in Settings → Integrationen ein (verschluesselt in `user_settings`). FRED nutzt ein "first user with key"-Sharing-Pattern fuer globale Marktdaten; FMP und Finnhub sind strikt per-user. Die drei Env-Eintraege koennen aus `docker-compose.yml` und `.env` entfernt werden.
- **CH-Makro: CPI-Quelle auf Eurostat HICP umgestellt**: Die bisherigen FRED/OECD-Serien fuer den Schweizer CPI waren seit April 2025 nicht mehr aktualisiert worden — die Quelle wechselt auf die monatlich publizierten Eurostat-HICP-Daten.
- **CH-Makro: SNB-Datenpunkt korrigiert** (Cube `snbgwdzid`): Der zuvor angenommene Cube-Name war falsch und lieferte keine Daten.
- **realized-gains liefert `transaction_id` und `order_id` mit**: Ermoeglicht die eindeutige Zuordnung bei echten Teilausfuehrungen (mehrere Transaktionen zum selben Kauf).
- **Finnhub-FINNHUB_API_KEY aus docker-compose.yml und config.py bereinigt**: Env-Mapping und Config-Feld entfernt, da Keys jetzt per-user verwaltet werden.

### Entfernt

- **News-Feature komplett**: `news_service.py`, `newsletter_service.py`, `ai_summary_service.py`, `models/news_article.py`, `api/news.py`, `pages/News.jsx`, `components/StockNews.jsx`
- **Globale Env-API-Keys**: `FRED_API_KEY`, `FMP_API_KEY`, `FINNHUB_API_KEY` als Env-Vars haben keine Wirkung mehr
- **Verwaiste Markdown-Reports aus dem Repo-Root**: `ARCHITEKTUR.md`, `AUDIT_2026-04-02.md`, `SCREENING_API_SPIKE.md`, `SCREENING_SCOPE.md`

### Behoben

- **Scorer-Cache bei Downloader-Fehler**: Defekte Setups wurden bis zu 15 Minuten lang gecached — die TTL bei Fehlern liegt jetzt bei 60 Sekunden, was den "stuck on 2/18"-Bug behebt
- **`score_stock` crasht nicht mehr bei Tickern ohne MA150**: Ein Cache-Roundtrip korrumpierte die `close_series`-Variable bei kurzlaufenden Titeln
- **ScreeningScan/ScreeningResult JSONB-Spalten SQLite-kompatibel**: Die Test-Suite schlug fehl, weil `JSONB` nicht auf SQLite verfuegbar ist — ersetzt durch `JSON` mit SQLite-Fallback
- **Korrelations-Matrix: HHI auf gefiltertes Matrix-Universum**: HHI wurde vorher ueber alle Positionen berechnet, auch solche die nicht in der Matrix enthalten waren — jetzt konsistent mit dem `tickers[]`-Filter; ausserdem Umlaute in den Klassifikations-Strings korrigiert
- **Eurostat HICP / SNB-Endpunkte korrigiert**: Zwei Datenpunkte im CH-Makro-Snapshot lieferten keine Werte, weil Serien-IDs und Cube-Names veraltet waren
- **Finnhub 403 (keine Coverage) landet in `warnings` statt `no_earnings_in_window`**: Titel ohne Finnhub-Coverage wurden bisher als "keine Earnings" interpretiert — jetzt korrekt als Warnung signalisiert
- **FMP API-Key-Test nutzt `/stable/quote`**: Der bisherige Legacy-v3-Endpoint wurde im August 2025 deprecated und lieferte 404
- **HHI-Card / CH-Makro-Card / Upcoming-Earnings-Banner**: Visuelles Styling an bestehendes KPI-Card-Pattern angeglichen

## [0.23.0] — 2026-04-04

### Hinzugefuegt
- **News-Feed (/news)**: Neue Seite mit aktuellen Finanznachrichten aus Yahoo Finance RSS — filterbar nach Portfolio, Watchlist oder allen Titeln
- **StockNews auf StockDetail**: Aktuelle Nachrichten direkt auf der Aktien-Detailseite, ersetzt die nicht mehr funktionsfaehige FMP-Integration
- **News-Newsletter**: Taeglich oder woechentlich per E-Mail — mit KI-generierter Zusammenfassung der relevanten Nachrichten fuer die eigenen Positionen
- **KI-Zusammenfassung**: Unterstuetzt Anthropic Claude, OpenAI GPT und Ollama (lokal) als LLM-Anbieter — ohne KI-Konfiguration ist der Newsletter deaktiviert
- **LLM-Einstellungen in Settings → Integrationen**: Anbieter, Modell und API-Key konfigurierbar pro Benutzer
- **Worker-Jobs**: News-Abruf taeglich um 06:30 und 18:00 Uhr CET, Newsletter-Versand um 07:30 Uhr CET

## [0.22.0] — 2026-04-03

### Hinzugefuegt
- **Smart Money Tracker (Screening)**: Neuer Bereich in der Sidebar zur systematischen Analyse institutioneller Aktivitaet rund um einzelne Aktien
- **Smart Money Score (0–10)**: Aggregierter Score aus 9 unabhaengigen Datenquellen — Insider-Cluster (+3), Superinvestor (+2), Aktivist 13D/13G (+2), Aktienrueckkauf (+2), Grosser Insider-Kauf (+1), Kongresskauf (+1), Unusual Volume (+1) sowie Warn-Signale Short-Trend (−1) und Fails-to-Deliver (−1)
- **Datenquellen**: FINRA Short Volume, OpenInsider (SEC Form 4), SEC EDGAR Submissions, Capitol Trades, Dataroma (13F Superinvestoren), yfinance Volumendaten — alle live aggregiert bei jedem Scan
- **Scan-Fortschritt**: Live-Anzeige per Quelle mit Timer und regulatorischem Warnhinweis (Daten nicht als Anlageberatung zu verstehen)
- **SmartMoneyPanel**: Neue Detailansicht auf der StockDetail-Seite zeigt alle aktiven Smart Money Signale fuer die angezeigte Aktie
- **Company Logos (TickerLogo)**: Firmenlogos ueber Clearbit/Logo.dev API werden jetzt in Screening-Tabelle, Watchlist, Portfolio und StockDetail-Header angezeigt
- **Sortierung und Filterung im Screening**: Score-Filter (Standard >= 3), Sortierung nach Score, Ticker, Name; Spalten-Sortierung per Klick
- **Glossar-Eintraege**: 9 neue Eintraege fuer alle Smart Money Indikatoren mit ausfuehrlichen Erklaerungen und Quellen-Angaben

### Geaendert
- Score-Berechnung verfeinert: Short-Trend und FTD reduzieren den Score (neg. Punkte), Unusual Volume ist Flag-only ohne Score-Einfluss

## [0.21.24] — 2026-04-02

### Geaendert
- Architektur: stoploss_service.py erstellt — Business-Logik aus api/stoploss.py extrahiert (ARCH-H1)
- Architektur: allocation_service.py erstellt — Core/Satellite-Allocation aus api/performance.py extrahiert (ARCH-H2)
- Architektur: admin_service.py erstellt — Token/PW/Session-Logik aus api/admin.py extrahiert (ARCH-H3)
- Architektur: analyze_csv_structure() in import_service.py extrahiert — 250 LOC aus api/imports.py (ARCH-H4)
- Architektur: precious_metals_service.py erstellt — _sync_position aus api/precious_metals.py extrahiert (ARCH-H5)
- Architektur: Write-Operationen in property_service.py extrahiert (12 CRUD-Funktionen) (ARCH-M4)
- Architektur: watchlist_service.py erstellt — get_watchlist aus api/analysis.py extrahiert (ARCH-M5)
- Architektur: fix_total_chf in transaction_service.py, refresh_earnings in earnings_service.py extrahiert (ARCH-M1, M2)

## [0.21.23] — 2026-04-02

### Behoben
- Security: httpx.get() → httpx.Client() Context-Manager in price_service.py (SEC-M1)
- Security: target_value Constraint gt=0 auf AlertCreate/AlertUpdate (SEC-L1)
- Security: requests-Import in yf_patch.py dokumentiert (SEC-L2)
- Performance: N+1 Query in admin invite-codes, recalculate, batch_position_type behoben (ARCH-H6, PERF-M1, ARCH-M3)
- Performance: Frontend-Poll auf 65s erhoeht (> 60s Backend-Cache-TTL) (PERF-M2)
- Performance: Composite-Index (user_id, is_active) auf positions (PERF-L1)
- DevOps: HEALTHCHECK in Backend- und Frontend-Dockerfiles (DEVOPS-H1)
- DevOps: .env.example vervollstaendigt (SMTP, FRED, Grafana, Uptime-Kuma) (DEVOPS-H3)
- DevOps: Uptime-Kuma Image auf 1.23.16 gepinnt (DEVOPS-H4)
- DevOps: Health Checks + Grafana anon-auth deaktiviert im Monitoring-Stack (DEVOPS-MON1, MON3)
- DevOps: Loki auth-Entscheidung dokumentiert (DEVOPS-K2)
- DevOps: Worker-Heartbeat beim Start initialisiert (DEVOPS-L1)
- DevOps: Sicherheitshinweis fuer ADMIN_PASSWORD nach Setup (DEVOPS-L2)
- DevOps: .dockerignore fuer backend/ und frontend/ erstellt (DEVOPS-MON5)
- DevOps: nginx server_tokens off, Proxy-Timeouts, Rate-Limiting (DEVOPS-M1, M2, M3)
- UX: PreciousMetals-Modals mit role="dialog", Focus-Trap, Escape, ScrollLock (UX-C1)
- UX: AlertPopover mit role="dialog", aria-modal, Focus-Trap (UX-H1)
- UX: HoldingCtxMenu mit Keyboard-Navigation (Pfeiltasten, Enter, Escape) (UX-H2)
- UX: Register Terms-Checkbox mit explizitem id/htmlFor, Fehler mit role="alert" (UX-M1)
- UX: IndustryDropdown mit aria-expanded, aria-haspopup, role="listbox/option" (UX-M2)
- UX: SignalDot mit role="img" und aria-label statt nur Farbe (UX-M3)
- UX: AccountTab — catch {} durch Error-Toasts ersetzt (UX-M4)
- UX: Core/Satellite-Buttons mit aria-pressed (UX-L1)
- UX: HoldingRow confirmDelete mit useEscClose (UX-L2)
- QA: exc_info=True in imports.py, recalculate_service, snapshot_service, settings_service (QA-M1, M3, M4, ARCH-L3)
- QA: trigger_snapshot_regen in Transaction/Position-Tests gemockt (QA-M2)
- Code: Dead Import yfinance in stock.py entfernt (ARCH-L1)
- Code: Redundanter asyncio-Import in benchmark_returns entfernt (ARCH-L2)

## [0.21.22] — 2026-04-02

### Behoben
- Critical: MA/MRS-Berechnung war im falschen Code-Branch — Portfolio-Summary zeigte nie 150-DMA-Warnungen oder Mansfield-RS (PERF-C1)
- Security: Starlette>=0.49.1 explizit gepinnt gegen CVE-2025-62727 DoS (SEC-H1)
- Bug: Transaktionstyp-Aenderung (buy→sell) konnte Positionsdaten korrumpieren — type-Feld aus TransactionUpdate entfernt (QA-H1)
- DevOps: init.sh Passwort-Minimum von 8 auf 12 Zeichen erhoeht + Komplexitaetspruefung (DEVOPS-K1)
- Performance: Blocking yfinance-Call in etf_200dma_alert_service in asyncio.to_thread gewrapped (PERF-H1)
- Security: Benchmark-Returns-Endpoint akzeptiert nur noch erlaubte Ticker (SEC-M2)
- DevOps: security_opt no-new-privileges + cap_drop ALL auf backend, worker, frontend (DEVOPS-H5)
- DevOps: Frontend + Uptime-Kuma Ports auf 127.0.0.1 gebunden (DEVOPS-H2)

## [0.21.21] — 2026-04-02

### Hinzugefuegt
- Frontend Test-Framework: Vitest + jsdom eingerichtet mit `npm run test` Script (QA-L1)
- 42 Unit-Tests fuer `format.js` (formatCHF, formatPct, formatNumber, formatDate, pnlColor, climateColor, configureFormats) und `tradingview.js` (alle 11 Exchange-Mappings + Edge Cases)

## [0.21.20] — 2026-04-02

### Behoben
- Architektur: Alembic Migration mit Hash-Prefix (`68c381537c96_`) auf numerisches Schema (`038_`) umbenannt (ARCH-M1)
- UX: Glossar-Link in Sidebar hinzugefuegt — Glossar ist jetzt direkt erreichbar statt nur ueber Hilfe-Seite (UX-L1)
- Docs: README.md Drift korrigiert — Rate-Limiting-Zaehler aktualisiert (120 Decorators/18 Router), veralteten Mobile-UX Beitragspunkt entfernt (DOCS-L1)

## [0.21.19] — 2026-04-02

### Behoben
- UX: format.js respektiert jetzt User-Settings fuer number_format (CH/DE/EN) und date_format (DD.MM.YYYY/YYYY-MM-DD) — bisher hardcodiert auf de-CH (UX-M2)
- Security: generate_alerts() Signatur auf mehrzeilig refactored fuer bessere Lesbarkeit (SEC-L1)
- Docs: Redis ohne Persistence als bewusste Designentscheidung dokumentiert (DEVOPS-L1)
- Docs: Monitoring Stack als optional und nicht CI-integriert dokumentiert (DEVOPS-L2)

## [0.21.18] — 2026-04-02

### Behoben
- Performance: 3 sequentielle FMP-API-Calls in get_fundamentals() parallelisiert via asyncio.gather (PERF-M1)
- DevOps: Non-root User (appuser) im Frontend Dockerfile — nginx laeuft nicht mehr als root (DEVOPS-M1)
- Architektur: Unbenutzten ttl-Parameter aus _get_cached() in stock_service.py entfernt (ARCH-L1)
- Architektur: 3 stille except-pass Bloecke in Alembic Migration 023 durch logger.warning() ersetzt (ARCH-L2)

## [0.21.17] — 2026-04-02

### Behoben
- Security: 10 synchrone httpx.get() Aufrufe auf async httpx.AsyncClient umgestellt — stock_service (FMP API), macro_indicators_service (FRED API, Shiller PE Scrape), cache_service (CoinGecko Batch) (SEC-H1)
- Architektur: ~100 Zeilen Business-Logik aus performance.py Router in performance_service.calculate_daily_change() extrahiert (ARCH-M2)
- UX: Unbenutzte EmptyState.jsx Komponente entfernt (Dead Code) (UX-M1)
- Docs: CLAUDE.md Rate-Limit-Zaehler aktualisiert — 109 Decorators/15 Router auf 120 Decorators/18 Router (DOCS-M1)

## [0.21.16] — 2026-04-02

### Behoben
- UX: CommandPalette mit vollstaendigem A11y-Pattern — role="dialog", aria-modal, Focus Trap (useFocusTrap), Scroll Lock (useScrollLock) (UX-H1)
- Security: Watchlist-Limit 200 aus hardcodiertem Wert in zentrale Konstante MAX_WATCHLIST_PER_USER in limits.py verschoben (SEC-M2)
- Security: Private-Equity-Limits (MAX_HOLDINGS=20, MAX_VALUATIONS=50, MAX_DIVIDENDS=50) aus Router in zentrale Konstanten in limits.py verschoben (SEC-M3)

## [0.21.15] — 2026-04-02

### Behoben
- Security: Rate Limits auf 8 Performance-Endpoints hinzugefuegt — history, monthly-returns, total-return, realized-gains, daily-change (5/min), benchmark-returns, fee-summary, core-satellite (60/min) (SEC-H2)
- Security: Rate Limits auf GET /price-alerts, GET /price-alerts/triggered, GET /sectors/taxonomy (60/min) (PERF-M3)
- Dependencies: pytest-cov zu requirements.txt hinzugefuegt — war fuer dokumentierten Coverage-Befehl noetig (PERF-M2)

## [0.21.14] — 2026-04-02

### Behoben
- Worker: Yahoo-Batch-Timeout von 30s auf 120s erhöht — bei vielen Tickern (>100) lief der Download auf langsameren VMs in ein Timeout, wodurch keine Kurse aktualisiert wurden
- Worker: Fetch-Fehler (Yahoo/Crypto/Gold) werden jetzt explizit geloggt statt nur im State gespeichert

## [0.21.13] — 2026-04-01

### Behoben
- Performance: FX-Rates und Close-Series-Prefetch in portfolio_service.py parallelisiert via asyncio.gather (H-1)

## [0.21.12] — 2026-04-01

### Behoben
- Docs: Datenschutzseite um 3 neue PII-Felder ergänzt — Hypothekenbank, Mietername, PE-Firmendaten (DRIFT-4)
- Docs: helpContent.js — D/E Ratio nicht mehr als Setup-Score-Kriterium bezeichnet (DRIFT-1)
- Docs: helpContent.js — Makro-Gate als informativer Indikator statt Kaufblocker beschrieben (DRIFT-2)
- Docs: helpContent.js — MRS-Kriterien von "zwei" auf "drei" korrigiert (MRS > 0, > 0.5, > 1.0) (DRIFT-3)
- Docs: helpContent.js — Kauf-Checkliste Fundamentals-Verweis aktualisiert (DRIFT-5)
- Docs: CLAUDE.md — Rate-Limit-Zähler von 77 auf 109 Decorators aktualisiert, PII-Liste ergänzt (DRIFT-6)

## [0.21.11] — 2026-04-01

### Behoben
- Security: Mortgage.bank und PropertyIncome.tenant werden jetzt mit Fernet verschluesselt (PII), Alembic-Migration String->Text (MED-1)
- Security: fred_api_key in UserSettings von String(500) auf Text geaendert — Alembic-Migration (MED-2)
- Security: FRED API-Key wird jetzt 5 Min gecacht statt bei jedem Call aus DB geladen (M-2)
- Architecture: Rate Limit (60/min) auf /api/portfolio/summary (M10)
- Architecture: Export-Logik aus settings.py Router in settings_service.py verschoben (M9)
- Performance: Grafana alerts.yml — email Contact-Point entfernt, verhindert Restart-Loop ohne SMTP (H-3)
- Performance: close:{ticker} Cache-TTL fuer 1y/2y/5y Perioden von 900s auf 86400s erhoeht (L-2)
- Performance: crypto_metrics cache.set mit explizitem TTL 900s (L-1)
- UX: WatchlistTable Notizen-Textarea mit aria-label (F-A11)
- UX: teal-Farbe als "etf" Design-Token in tailwind.config.js registriert (F-A12)
- UX: StockDetail — 3 Panels mit catch { /* ignore */ } zeigen jetzt Fallback-Meldung bei Fehler (K4)
- Docs: CLAUDE.md + README.md — Hilfe-Artikel (31->37), Finanzbegriffe (107->~120) aktualisiert (D-COUNT)

## [0.21.10] — 2026-04-01

### Behoben
- Performance: N+1 MA-Berechnungen in /api/alerts behoben — Broad-ETF-Tickers werden jetzt vorgefiltert, prefetched und in einem Thread berechnet (C-1)
- Performance: N+1 DB-Queries in batch_stop_loss behoben — alle Positionen werden jetzt in einer Query mit IN() geladen (C-2)
- Performance: Portfolio-Summary Cache-TTL von 30s auf 60s erhoeht, passend zum Frontend-Polling-Intervall (M-1)
- Security: Rate Limiter auf 12 fehlenden Auth-Endpoints (logout, MFA, change-password, delete-account, sessions, force-change-password) (AUTH-RL)
- Security: ConfirmRequest in imports.py verwendet jetzt typisierte Pydantic Models statt list[dict] (HIGH-2)
- Security: Worker-Heartbeat von /tmp nach /app/data/ verschoben (MED-4)
- Architecture: _decrypt_field Duplikation in property_service.py entfernt — verwendet jetzt encryption_helpers.decrypt_field (H3)
- UX: Settings-Tabs mit ARIA tablist/tab/aria-selected Pattern (F-A09)
- UX: AlertPopover mit useEscClose und Toast-Fehlermeldungen statt stiller console.error (F-A10)
- Docs: helpContent.js auf 18-Punkte-Scoring aktualisiert (war 21 Punkte) — 6 Stellen korrigiert (D-CRIT)
- Docs: glossary.js — ROE-Duplikat entfernt, Modified Dietz hinzugefuegt, 3 veraltete Eintraege korrigiert (D-GLOSS)

## [0.21.9] — 2026-04-01

### Hinzugefügt
- Tests: test_recalculate_service.py — 19 Tests für gewichteten Durchschnittspreis, realisierte P&L, Teilverkäufe, Fractional Shares, Edge Cases (H5)
- Tests: test_price_service.py — 20 Tests für 4-Layer-Preisauflösung (Cache → DB → Live → Fallback), VIX-Grenzwerte, Crypto/Gold-Preise (H5)
- Tests: test_portfolio_service.py — 31 Tests für MA-Status-Badges, MRS, Market-Value-Berechnung aller Asset-Typen, Allocation-Bucketing (H5)

## [0.21.8] — 2026-04-01

### Behoben
- Security: CSP in nginx verschärft — /api/ und /assets/ Locations haben jetzt restriktive CSPs ohne unsafe-eval/unsafe-inline; root CSP dokumentiert warum TradingView-Widgets unsafe-eval/unsafe-inline erfordern (MED-2)
- Architecture: Settings.jsx von 1231 auf 51 Zeilen aufgeteilt — 6 Tab-Komponenten in eigene Dateien unter pages/settings/ extrahiert (M1)
- Architecture: Verbleibende grosse Dateien (ImportWizard 1190, Transactions 925, ImmobilienWidget 855) als kohäsive Einheiten dokumentiert — kein künstliches Splitting (M1)
- Architecture: Backend-Services über 500 Zeilen geprüft — swissquote_parser, alert_service, macro_indicators_service, cache_service, settings_service sind kohäsive Module ohne sinnvolle Splitpunkte; heilige Dateien nicht betroffen (M2)

## [0.21.7] — 2026-04-01

### Behoben
- Markt & Sektoren: HTTP 500 behoben — fehlender AsyncSession-Import in macro_indicators_service.py

### Hinzugefügt
- Tests: test_sector_mapping.py — 18 Tests für ETF-Whitelist, is_broad_etf(), FINVIZ-Taxonomie-Integrität (H5)
- Tests: test_encryption_helpers.py — 12 Tests für encrypt/decrypt Roundtrip, Legacy-Fallback, IBAN-Maskierung (H5)
- Tests: test_swissquote_parser.py — 30 Tests für CSV-Erkennung, Typ-Mapping, Datum-Parsing, Ticker-Mapping, Teilausführungs-Aggregation (H5)
- Tests: test_stock_scorer.py — 16 Tests für Signal-Bestimmung, Breakout-Trigger, Formatierungs-Helfer (H5)
- Tests: test_scoring_service.py — 5 Tests für assess_ticker Signal-Logik, ETF 200-DMA Override, Cache (H5)

## [0.21.6] — 2026-04-01

### Behoben
- Architecture: settings.py Router von 733 auf 267 Zeilen refactored — Business-Logik und DB-Queries in neuen settings_service.py extrahiert (H4, M4)
- Accessibility: aria-label auf 17 Inputs ohne programmatische Labels in 8 Komponenten (ImportWizard, WatchlistTable, StopLossWizard, EtfSectorPanel, EditPositionModal, Hilfe, Glossar, Transactions) (F-A04)
- Accessibility: text-muted Farbe von #64748b auf #7a8ba3 aufgehellt — Kontrastratio auf bg-card von 3.84:1 auf 5.27:1 verbessert, besteht jetzt WCAG AA fuer kleine Schriftgroessen (F-A07)

## [0.21.5] — 2026-04-01

### Behoben
- Security: forgot-password Rate Limiter von In-Memory TTLCache auf Redis-backed slowapi umgestellt — kein split-brain mehr bei 2 Uvicorn Workers (HIGH-2)
- Security: X-Frame-Options von SAMEORIGIN auf DENY geaendert in allen nginx Location-Blocks (MED-1)
- Security: totp_secret Spaltentyp von String(255) auf Text geaendert — verschluesselte Felder muessen Text sein (MED-3, Alembic Migration 035)
- Architecture: INFLOW_TYPES/OUTFLOW_TYPES nach constants/cashflow.py extrahiert — Code-Duplikation in 3 Services beseitigt (H2)
- Architecture: Worker-Container Health Check hinzugefuegt — Docker erkennt jetzt haengende Worker (MED-6)
- Architecture: PostgreSQL Memory-Limit von 16GB auf 4GB reduziert — passend zu shared_buffers 1GB (M7)
- Quality: request_id in allen HTTPException-Responses — neuer Exception-Handler in main.py (QA-15, M5)
- Accessibility: aria-expanded auf allen Dropdown-Triggern (MoreVertical-Buttons, Filter-Toggle, Kalender) in 9 Dateien (F-A05)
- Accessibility: aria-live Regionen auf LoadingSpinner, CacheStatus, Skeleton, AlertsBanner — Screen-Reader erfahren von Statusaenderungen (F-A03)

## [0.21.4] — 2026-04-01

### Behoben
- Architecture: breakout_alert_service.py erstellt — Worker-Job fuer Watchlist Breakout-Alerts (Donchian 20d + Volumenbestaetigung) funktioniert jetzt korrekt (C1)
- Accessibility: useFocusTrap in alle 15 Modals mit role="dialog" eingebaut — Tab-Fokus bleibt jetzt im Dialog (F-A01, WCAG 2.4.3)
- Accessibility: useScrollLock in alle Modals eingebaut — Hintergrund scrollt nicht mehr bei offenem Dialog (F-A02)
- Accessibility: text-slate-400 durch text-text-secondary ersetzt in 13 Stellen — konsistentes Theming, besserer Kontrast bei kleinen Schriftgroessen (F-A06)
- Security: Unbenutzte ANTHROPIC_API_KEY aus docker-compose.yml entfernt (LOW-1)
- Quality: Silent Exception in stock.py _yf_search() behoben — Logging hinzugefuegt (QA-18)

## [0.21.3] — 2026-04-01

### Behoben
- Security: Per-User-Limits auf allen erstellbaren Entitäten — Edelmetalle (200), Immobilien (20), Hypotheken (10/Immobilie), Ausgaben/Einnahmen (500/Immobilie), Watchlist-Tags (50), Import-Profile (20)
- Quality: 27 ungenutzte Imports entfernt in 17 Dateien (api/ und services/) — kein Dead Code mehr
- Quality: Alle Limits zentralisiert in constants/limits.py

## [0.21.2] — 2026-04-01

### Behoben
- Security: Rate Limiter auf allen POST/PUT/PATCH/DELETE Endpoints (positions, imports, analysis, stock, market) — CRIT-2, CRIT-3
- Security: Rate Limiter auf rechenintensive GET Endpoints (market climate, sectors, scores, stock search/profile/news, analysis MRS/breakouts/levels/reversal/score) — 5-30/min je nach Aufwand
- Security: Pydantic Constraints (ge, gt, le, min_length, max_length) auf allen numerischen und String-Feldern in 10 Routern (positions, transactions, alerts, precious_metals, real_estate, analysis, settings, imports) — CRIT-5
- Quality: Silent Exception Handler behoben — Logging hinzugefügt in encryption_helpers, property_service, price_service (crypto, VIX) — CRIT-6

## [0.21.1] — 2026-04-01

### Behoben
- Security: 11 Backend-CVEs behoben — cryptography 44.0.0 -> 46.0.6, pyjwt 2.9.0 -> 2.12.1, python-multipart 0.0.20 -> 0.0.22, requests 2.32.3 -> 2.32.5, FastAPI 0.115.6 -> 0.121.3 (inkl. starlette 0.50.0)
- Security: 1 Frontend-CVE behoben — picomatch (ReDoS + Method Injection) via npm audit fix

## [0.21.0] — 2026-03-30

### Geändert
- Performance: Market Climate API — 3 sequenzielle API-Calls parallelisiert mit `asyncio.gather()` (K-1)
- Performance: Macro-Gate — Climate-Daten werden einmal geladen und durchgereicht statt 3× redundant (K-2)
- Performance: Precious-Metals-Endpoint — 3 sequenzielle Calls parallelisiert (H-9)
- Performance: Crypto-Metrics-Endpoint — 4 API-Calls (CoinGecko, Fear&Greed, DXY, BTC ATH) parallelisiert (M-10)
- Performance: Price-Service — Event-Loop-Schutz verhindert blockierende yfinance/httpx-Calls im API-Request (K-4, H-5)
- Performance: In-Memory Cache von 1'000 auf 2'500 Einträge erhöht (M-1)
- Performance: nginx gzip-Kompression für SVG und Webfonts aktiviert (N-2)
- Performance: `fetch_all_indicators()` — 7 FRED/VIX-Calls parallel mit ThreadPoolExecutor, API-Key einmal geladen (H-2, M-4)
- Performance: `fetch_extra_indicators()` — 5 Calls (WTI, Brent, Fed Rate, USD/CHF) parallelisiert (H-3)
- Performance: `score_stock()` — `yf.Ticker().info` wird mit 24h TTL gecacht statt bei jedem Call neu geladen (K-3)
- Performance: `get_total_return()` akzeptiert vorgeladene Summary, vermeidet redundante Neuberechnung (H-4)
- Performance: Daily-Change — FX-Rates in einem Batch-Query geladen statt N+1 (M-8)
- Performance: StockDetail — Portfolio-Summary aus DataContext statt 2× separater API-Call, Score-Daten einmal geladen und geteilt (H-6)
- Performance: Portfolio-Seite — Waterfall-Loading: abhängige Endpoints erst nach Summary laden (H-7)
- Performance: DataContext STALE_MS von 60s auf 55s reduziert, verhindert Timing-Drift (N-1)
- Performance: `prefetch_close_series()` — nur noch 2y-Download, 1y wird aus letzten 252 Tagen abgeleitet (M-2)
- Performance: `calculate_xirr_for_period()` akzeptiert vorgeladene Snapshots/Transaktionen (M-3)
- Performance: Neuer `get_cached_prices_batch_sync()` — eine DB-Session für mehrere Ticker statt N einzelne (M-5)
- Performance: Watchlist PriceCache-Query auf letzte 7 Tage beschränkt statt alle historischen Daten (M-7)

## [0.20.1] — 2026-03-28

### Hinzugefügt
- MIT LICENSE-Datei im Repository-Root
- Datenschutzerklärung: TradingView, Gold.org, multpl.com als externe Dienste ergänzt
- Datenschutzerklärung: Differenzierte Rechtsgrundlagen pro Verarbeitungszweck (Art. 6 DSGVO)
- Datenschutzerklärung: Kontaktadresse für Datenschutzanfragen
- TradingView-Hinweis: IP-Übermittlung und DSGVO-Drittlandtransfer dokumentiert
- Yahoo Finance-Hinweis: yfinance-Verfügbarkeit nicht garantiert

### Behoben
- Impressum: Platzhalter durch echte Betreiberdaten ersetzt (Imprint.jsx + Legal.jsx)
- Signal-Sprache: "Verkaufen!" → "Verkaufskriterien erreicht" in alert_service.py
- Signal-Sprache: "kaufe nicht", "Dann kaufe" → neutrale Formulierungen in helpContent.js
- Signal-Sprache: "Kaufsignal"/"Verkaufssignal" → "Kaufkriterien erfüllt"/"Verkaufskriterien erreicht" in glossary.js
- Hilfe-Texte: Makro-Gate korrekt als "informativer Indikator" beschrieben (war fälschlich als "Blocker" dokumentiert)
- AGB: Änderungsklausel differenziert (wesentliche Änderungen → erneute Zustimmung)
- AGB: Hinweis "sollte von Anwalt geprüft werden" entfernt

## [0.20.0] — 2026-03-28

### Hinzugefügt
- Rate Limiting auf allen ~60 schreibenden Endpoints (POST/PUT/PATCH/DELETE) — 30/min für CRUD, 5/min für rechenintensive Operationen
- CoinGecko Rate-Limiter (max 25 Calls/Minute mit Sliding-Window)
- DataContext Error-State: Netzwerkfehler werden geloggt und im Context verfügbar gemacht
- PriceCache Index auf `date`-Spalte für schnellere Queries
- Alembic-Migration 034 für PriceCache-Index
- Zentralisierte Encryption-Helpers (`services/encryption_helpers.py`)
- Shared Pydantic-Schemas (`api/schemas.py`) und Constants (`constants/limits.py`)

### Behoben
- Silent Exception in `price_service.py` — yfinance-Fehler werden jetzt geloggt (debug)
- Silent Exceptions in `utils.py` (FX-Rate, MRS, Close-Series) — alle mit Logging
- Silent Exceptions in `portfolio_service.py` (MA-Status, MRS-Lookup)
- Silent Exception in `stock.py` — yfinance Ticker-Fallback-Lookup
- User-Löschung: Private Equity Holdings und AdminAuditLog werden jetzt korrekt mitgelöscht
- nginx `/assets/` Location: Security Headers (HSTS, CSP, X-Frame-Options etc.) fehlten — nginx vererbt `add_header` nicht bei eigenen Direktiven
- `validate-reset-token` akzeptiert jetzt Pydantic-Model statt unvalidiertem `dict`
- `/api/errors` Body auf 10 KB limitiert
- CORS: `OPTIONS` aus `allow_methods` entfernt (wird automatisch von CORSMiddleware behandelt)

### Geändert
- `_encrypt_field`/`_decrypt_field`/`_decrypt_and_mask_iban` aus 7 Dateien in zentrale `services/encryption_helpers.py` konsolidiert
- `RecalculateRequest` aus `positions.py` und `performance.py` in `api/schemas.py` konsolidiert
- `MAX_POSITIONS_PER_USER`/`MAX_TRANSACTIONS_PER_USER` in `constants/limits.py` zentralisiert
- PriceCache-Query in daily-change Endpoint: nur benötigte Ticker statt alle laden
- Earnings-Refresh: parallel mit Semaphore (max 5 concurrent) statt sequentiell
- Alerts: Moving Averages nur für Broad-Index-ETFs berechnen (nicht alle Watchlist-Items)
- PE Holdings Count: `select(func.count())` statt `len(scalars.all())`

## [0.19.5] — 2026-03-27

### Entfernt
- Fundamentaldaten-Sektion komplett entfernt (Revenue, Margins, D/E, PE, PEG, FCF, Market Cap, ROIC, EPS, EPS Growth) — yfinance-Daten weichen systematisch von StockAnalysis ab und sind für Investitionsentscheidungen unzuverlässig
- 4 Fundamental-Kriterien aus dem Setup-Score entfernt (Umsatz steigend, EPS steigend, ROE > 15%, D/E unter Branche Ø) — Score von 22 auf 18 rein technische Kriterien reduziert
- `fundamental_service.py` gelöscht, API-Endpoints `/stock/{ticker}/key-metrics` und `/stock/{ticker}/fundamentals` entfernt
- Bollinger Bands Toggle "BB(20)" aus der TradingView-Chart Indikator-Leiste entfernt

### Hinzugefügt
- Aktien-Detailseite: Link zu StockAnalysis (US-Aktien) bzw. Yahoo Finance (Nicht-US) für Fundamentaldaten
- ETFs zeigen "ETF Holdings & Zusammensetzung" mit Link zu Yahoo Finance Holdings
- Backend: `quoteType` Feld im Company-Profile-Endpoint für ETF-Erkennung
- TradingView Chart: RSI standardmässig aktiv

### Geändert
- Setup-Score Schwellen bleiben prozentual gleich (≥70% STARK, 45-69% MODERAT, <45% SCHWACH)
- Glossar: Setup-Score Beschreibung aktualisiert (18 Kriterien, rein technisch)
- CLAUDE.md und README.md an neue Architektur angepasst

## [0.17.4] — 2026-03-27

### Hinzugefügt
- PEG Ratio als neue Fundamental-Karte auf der Aktien-Detailseite (PE Ratio / Earnings Growth)
- Farbcodierung: Grün < 1.0 (potenziell unterbewertet), Gelb 1.0–2.0 (fair), Rot > 2.0 (potenziell überbewertet)
- Backend: Primär `pegRatio` aus yfinance, Fallback-Berechnung aus `trailingPE / earningsGrowth`
- Glossar-Eintrag für PEG Ratio mit GlossarTooltip

## [0.17.3] — 2026-03-27

### Behoben
- S&P 500 Kurs im Marktklima-Widget zeigte 119.52 statt ~5'500 — korrupter In-Memory-Cache bereinigt
- `prefetch_close_series`: Single-Ticker mit `group_by="ticker"` schlug fehl wegen MultiIndex-Spaltenstruktur (KeyError auf `data["Close"]`)
- Sanity-Check für S&P 500 Kurs von >100 auf >1'000 angehoben (S&P war seit 2014 nie unter 1'000)

## [0.17.2] — 2026-03-27

### Geändert
- Monatsrenditen-Heatmap: Benchmark-Zeile (S&P 500) in neutralem Grau statt grün/rot — klare visuelle Trennung zwischen Portfolio (farbig) und Benchmark (grau)

## [0.17.1] — 2026-03-26

### Behoben
- Benchmark-Heatmap: yfinance MultiIndex-Columns korrekt geflattened — S&P 500 Zeile wird jetzt angezeigt

## [0.17.0] — 2026-03-26

### Hinzugefügt
- Monatsrenditen-Heatmap: Benchmark-Zeile (S&P 500) unter jeder Jahreszeile — zeigt Index-Monatsrenditen zum Vergleich
- Neuer Endpoint `GET /api/portfolio/benchmark-returns?ticker=^GSPC` mit 24h Redis-Cache
- Neuer Service `benchmark_service.py` berechnet Monatsrenditen aus yfinance-Kursdaten (5 Jahre Historie)

## [0.16.1] — 2026-03-26

### Behoben
- ROIC: Erweiterte Fallback-Kette (returnOnCapital → returnOnInvestedCapital → Financials-Berechnung → ROE als Annäherung)
- ROIC: Label wechselt automatisch zu "ROE" wenn nur Eigenkapitalrendite verfügbar ist
- EPS: Zeigt jetzt Währungssymbol (z.B. "$8.52" statt "8.52")

### Hinzugefügt
- Glossar: Neue Einträge für ROIC, ROE, EPS Growth mit GlossarTooltip auf den Fundamental-Karten

## [0.16.0] — 2026-03-26

### Hinzugefügt
- Aktien-Detailseite: Drei neue Fundamental-Kennzahlen — ROIC (Return on Invested Capital), EPS (TTM), EPS Growth (YoY)
- ROIC: Berechnet aus yfinance returnOnCapital oder operatingIncome / (totalAssets - currentLiabilities)
- Farbcodierung: ROIC grün > 12%, gelb 8–12%, rot < 8%; EPS grün wenn positiv; EPS Growth grün wenn wachsend

## [0.15.6] — 2026-03-26

### Behoben
- Direktbeteiligungen-Widget: Farbige Linie (emerald) an der oberen Kante hinzugefügt — konsistent mit allen anderen Portfolio-Widgets

## [0.15.5] — 2026-03-26

### Hinzugefügt
- Aktien & ETFs: "Dividende erfassen" im Drei-Punkte-Menü (⋮) — öffnet Transaktionsformular mit Typ Dividende vorausgewählt

## [0.15.4] — 2026-03-26

### Behoben
- Private Equity: Unrealisierter Gewinn/Verlust und investiertes Kapital werden jetzt aus der Gesamtrendite-Karte ausgeschlossen (total_return_service.py)
- Private Equity: PE-Positionen fliessen nicht mehr in MWR-Fallback-Berechnung ein
- Private Equity: Komplett aus Snapshot-Berechnungen entfernt (war faelschlicherweise als cost_basis inkludiert, verursachte -89K Phantom-Cashflow in XIRR)
- Private Equity: Aus Portfolio-History-Berechnung entfernt (history_service.py)
- Snapshots regeneriert nach PE-Entfernung (727 Snapshots, sauber)
- XIRR Diagnose-Report erstellt (XIRR_DIAGNOSE.md): 11.36% annualisiert, plausibel, alle 12 PE-Ausschluss-Stellen verifiziert

## [0.15.3] — 2026-03-26

### Behoben
- Private Equity: Wird jetzt korrekt aus allen liquiden Performance-Berechnungen ausgeschlossen (Heute, Gesamtrendite, YTD, Monatsrenditen, XIRR, Snapshots)
- Private Equity: current_price bleibt NULL wenn keine Bewertung hinterlegt ist (kein falscher −90K Verlust mehr)
- Private Equity: In Liquides Vermögen, Daily Change, History und Snapshot-Berechnung gleich behandelt wie Vorsorge/Immobilien

## [0.15.2] — 2026-03-26

### Geändert
- UI Polish: Alle Portfolio-Widgets an das Design des Direktbeteiligungen-Widgets angeglichen — grössere Titel, farbige Icons, ausgefüllte Add-Buttons

## [0.15.1] — 2026-03-26

### Behoben
- Direktbeteiligungen: Drei-Punkte-Menü (⋮) auf jeder Holding-Zeile mit Aktionen "Bewertung hinzufügen", "Dividende hinzufügen", "Bearbeiten", "Löschen"

## [0.15.0] — 2026-03-26

### Hinzugefügt
- Neues Widget: Direktbeteiligungen / Private Equity — nicht-börsenkotierte Unternehmensbeteiligungen mit jährlicher Steuerwert-Bewertung und Dividendenhistorie
- Private Equity: Drei neue Tabellen (Holdings, Valuations, Dividends) mit Fernet-Verschlüsselung für PII
- Private Equity: Vollständige CRUD-API mit 12 Endpoints (Holdings, Bewertungen, Dividenden)
- Private Equity: Position-Sync für Gesamtvermögen-Tracking (analog Edelmetalle)
- Private Equity: Automatische Berechnung von Netto-Steuerwert (Pauschalabzug) und Dividenden-Beträgen (Verrechnungssteuer)
- Private Equity: Detail-Ansicht mit Bewertungshistorie, Dividendenhistorie und Kennzahlen
- Private Equity: Eigene Kategorie "Private Equity" im Sektor-Chart
- Private Equity: Wird NICHT in liquide Performance eingerechnet (wie Vorsorge/Immobilien)

## [0.14.0] — 2026-03-26

### Hinzugefügt
- Neue Alert-Kategorie: "ETF unter 200-DMA (Kaufkriterien)" — benachrichtigt wenn breite Index-ETFs (27-Ticker Whitelist) unter die 200-Tage-Linie fallen
- ETF 200-DMA Alerts prüfen sowohl Portfolio-Positionen als auch Watchlist-Einträge
- E-Mail-Benachrichtigung für ETF 200-DMA Alerts (aktivierbar in Einstellungen, tägliche Deduplizierung)
- Worker-Job für ETF 200-DMA E-Mail-Alerts (täglich 22:35 CET nach US-Marktschluss)
- Positiver Alert-Stil (grün, TrendingUp-Icon) für Kaufkriterien-Alerts

### Geändert
- ETF 200-DMA Whitelist aus `scoring_service.py` in gemeinsame Konstante `sector_mapping.py` extrahiert (DRY)

## [0.13.0] — 2026-03-26

### Hinzugefügt
- Portfolio-Sektorchart: ETF-Sektorgewichtungen werden aufgelöst — OEF, CHSPI, EIMI verteilen ihren Marktwert anteilig auf die hinterlegten Sektoren statt als "Multi-Sector" zu klumpen

### Behoben
- TradingView Mini-Widget (Portfolio-Tabelle, Watchlist): Symbol-Mapping für .SW-Ticker (z.B. CHSPI.SW → SIX:CHSPI) — bisher wurde der rohe yfinance-Ticker übergeben
- TradingView-Widgets: Graceful Fallback bei nicht verfügbaren Symbolen (z.B. EIMI.L) — Mini-Widget zeigt "Chart nicht verfügbar", Hauptchart zeigt Fallback mit Link zu TradingView

### Geändert
- TradingView Symbol-Mapping in gemeinsame Utility-Funktion `toTradingViewSymbol()` extrahiert (DRY)

## [0.12.0] — 2026-03-25

### Hinzugefügt
- Immobilien: SARON-Hypotheken mit Marge — dynamische Zinsberechnung (Marge + SARON-Leitzins, Floor auf Marge)
- Immobilien: Effektiver Zinssatz wird im Hypothek-Formular live berechnet und in der Tabelle angezeigt
- Immobilien: Hypothek-Tabelle zeigt bei SARON Subtext "Marge X.XXX%"

## [0.11.0] — 2026-03-25

### Hinzugefügt
- Transaktionen: Ticker-Autocomplete mit Suche (bestehende Positionen + yfinance) ersetzt Positions-Dropdown
- Transaktionen: Positionen werden automatisch erstellt wenn Ticker neu ist (gleicher Flow wie CSV-Import)
- Transaktionen: Erweiterte Währungsauswahl (JPY, SEK, NOK, DKK, AUD, HKD, SGD)
- API: Neuer Endpoint `GET /api/stock/search?q=...` für Ticker-Suche
- Pocket (pocketbitcoin.com) CSV-Import mit Auto-Detection (nur BTC-Käufe, deposit/withdrawal werden übersprungen)
- Watchlist: Resistance-Level (Breakout) manuell setzen über Crosshair-Button im Actions-Bereich

### Geändert
- Watchlist: "Ticker analysieren" öffnet jetzt die volle Detailseite (Chart, Fundamentals, Score) statt nur den Score inline
- Portfolio: Resistance-Level aus dem Positions-Editor entfernt (jetzt nur noch über Watchlist)

## [0.10.0] — 2026-03-25

### Hinzugefügt
- Portfolio: "Position hinzufügen" Button bei Aktien & ETFs und Crypto mit Weiterleitung zu Transaktionen
- Portfolio: Empty States bei leeren Aktien/ETF- und Crypto-Tabellen mit Buttons "Transaktion erfassen" und "CSV importieren"
- Immobilien: Dreipunkte-Menü (⋮) als Mobile-Alternative zum Rechtsklick-Kontextmenü
- Immobilien: "Immobilie löschen" Option im Kontextmenü
- Changelog-Seite unter /changelog mit Versions-Link im Footer

### Behoben
- Immobilien: Netto-Berechnung rechnete Hypothekarkosten doppelt ein (Ausgaben + Zinsen/Amortisation statt nur Ausgaben)

## [0.9.0] — 2026-03-25

### Hinzugefügt
- IBKR Flex Query CSV-Import (Auto-Erkennung, 22 Börsen-Mappings)
- 3-Punkt-Umkehr-Erkennung im Setup-Score (Kriterium #19)
- Versionsnummer im Footer
- Self-Hosting-Dokumentation (Reverse Proxy, CORS, Override)

### Behoben
- JPY-Dividenden wurden nicht in CHF umgerechnet
- Portfolio-Daten nach Import/Erfassung erst nach Hard Refresh sichtbar
- Fresh Install: Fehlende Tabellen bei erstmaliger DB-Erstellung
- Admin-User Race Condition bei mehreren Uvicorn-Workers
- Immobilien-Akkordeon per Default aufgeklappt

### Geändert
- CORS_ORIGINS aus Environment statt hardcoded
- Backend-Port auf localhost für Reverse Proxy
- Score-System: 18 → 19 Kriterien (alle 4 Strategy-Regeln implementiert)
