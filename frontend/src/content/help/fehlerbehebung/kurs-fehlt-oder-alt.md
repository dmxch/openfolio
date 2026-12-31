---
id: "kurs-fehlt-oder-alt"
title: "Kurs fehlt oder ist alt"
summary: "Warum eine Position keinen oder einen alten Kurs zeigt und wie du Zeitplan, Anzeige und Ticker prüfst."
section: "fehlerbehebung"
order: 10
---

Zeigt eine Position keinen oder einen alten Kurs, liegt es am Abruf-Zeitplan, an einem falschen Ticker oder am Kursdaten-Anbieter. Prüfe die Punkte in dieser Reihenfolge.

## Wann OpenFolio Kurse abruft

Ein Hintergrundprozess holt die Kurse täglich um 07:00 Uhr (Zürcher Zeit). Montag bis Freitag zwischen 08:00 und 23:00 Uhr wiederholt er den Abruf jede Minute. Ausserhalb dieser Zeiten, also abends, nachts und am Wochenende, läuft nur der Abruf um 07:00 Uhr. Dazwischen zeigt OpenFolio den zuletzt gespeicherten Kurs, solange er höchstens 5 Tage alt ist. Für neue Positionen holt OpenFolio sofort einen Kurs, egal ob du sie importierst, von Hand anlegst oder mit einer Transaktion erstellst.

## Vorschlag von OpenFolio übernehmen

Hat eine Position keinen passenden Kurs, steht auf der Seite «Portfolio» der Hinweis «Position ohne passenden Kurs». Er erscheint in zwei Fällen: Für das Symbol gibt es keinen aktuellen Kurs, oder der Kurs ist in einer anderen Währung als die Position. Ob ein neuer Titel einen Kurs hat, prüft OpenFolio nach 30 Minuten, die Währung einmal täglich.

**Schritt 1:** Klicke auf «Vorschläge anzeigen». OpenFolio sucht Handelsplätze mit aktuellem Kurs in der Währung der Position.

**Schritt 2:** Klicke auf den Handelsplatz, an dem du gekauft hast. OpenFolio holt den Kurs und rechnet Depotwert und Verlauf neu.

Findet OpenFolio nichts, klicke auf «Kurs selbst pflegen».

## Woran du einen alten Kurs erkennst

Die Seitenleiste zeigt den Stand der Abrufe. «Kurse aktuell» mit Uhrzeit heisst: letzter Abruf vor weniger als einer Stunde. «Kurse von» mit Uhrzeit heisst: bis zu 12 Stunden alt. Danach steht dort «Kurse veraltet». Bei Problemen steht «Timeout» oder «Fehler» mit der Uhrzeit des letzten Erfolgs.

Hat eine Position keinen Kurs, zeigt die Spalte «Kurs» ein «–». Der Wert erscheint mit einem Warndreieck und entspricht dem Einstandswert. Der Hinweis lautet «Kein aktueller Kurs verfügbar — Einstandswert wird angezeigt».

## Manuell aktualisieren

Ein Klick auf die Anzeige in der Seitenleiste startet einen Abruf. Das dürfen nur Administratoren. Andere Konten sehen «Refresh fehlgeschlagen».

## Ticker prüfen

**Schritt 1:** Öffne in der Portfolio-Tabelle das Menü «Aktionen» der Position und wähle «Bearbeiten».

**Schritt 2:** Öffne den Reiter «Kursdaten». Dort steht der Ticker, mit dem OpenFolio den Kurs beim Kursdaten-Anbieter sucht. Klicke auf «Testen».

**Schritt 3:** Meldet OpenFolio «Kein aktueller Kurs für 'X' gefunden», stimmt der Ticker oder sein Börsensuffix nicht, oder es gibt für diesen Handelsplatz keine aktuellen Kurse. Schweizer Titel enden auf .SW, britische auf .L, kanadische auf .TO. Klassen-Aktien schreibst du mit Bindestrich, zum Beispiel BRK-B.

## Handelsplatz ohne aktuelle Kurse

Die Ticker-Suche zeigt auch Handelsplätze, für die es kaum Kurse gibt, zum Beispiel mit der Endung .XC oder .SG. Wählst du beim Erfassen einer Transaktion ein solches Symbol, warnt dich OpenFolio und schlägt andere Handelsplätze vor. Achte darauf, dass Kurs und Währung zu deinem Kauf passen.

Willst du den Kurs selbst pflegen, stelle «Pricing-Modus» und «Preisquelle» auf «manual» und trage den «Manuellen Kurs» ein. Zu Krypto und Edelmetallen: [Crypto](#crypto) und [Edelmetalle](#edelmetalle).
