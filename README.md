# Müller, Mueller und der Preis eines e

Seit dem 9. Oktober 2025 prüfen Banken vor einer Überweisung, ob Name und IBAN des Empfängers zusammenpassen
([Verification of Payee][datev]). Was passiert, wenn auf dem Konto „Müller“ steht und in der Überweisung „Mueller“?

Folgt eine Bank den Beispielen der [EPC-Empfehlung][epc], erscheint eine Warnung. Dort steht „ö = o = oe“, für ü aber nur „ü = u“.
In einer Simulation mit künstlichen Namen liegt der Anteil der Fehlalarme unter umgeschriebenen Namen
in DE bei 51,6 %, in TR bei 28,1 % und in PL bei 0,1 % (Namenslisten nach Staatsangehörigkeit).

**[Kommt mein Name durch?](https://enerarslan.github.io/vop-namenstest/)** Zwei Schreibweisen im Browser vergleichen.

![Fehlalarme und falsche Annahmen nach Namensliste und Regel](vergleich.png)

- **Wen es trifft.** Fast jeder Fehlalarm und fast jeder Name mit ü fallen zusammen. In der türkischen Liste enthalten 19,5 % aller
  gezogenen Namen ein ü, in der deutschen 7,3 %. Schreibt jemand „u“ statt „ue“, gibt es keine Warnung.
- **Was „ue“ kostet.** Zählt auch „ue“ als ü, entfallen die Warnungen, weil der Test genau diese Umschrift erzeugt.
  Dafür steigt die Zahl falscher Treffer bei ähnlichen Namen in DE von 90 auf 98 je 5.000 Paare, immer durch Bauer/Baur.
- **Warum nicht einfach Tippfehler zulassen?** Ein Match ab 0,95 Jaro-Winkler-Ähnlichkeit senkt die Fehlalarme in DE auf 8,2 %, bestätigt aber
  72,8 % der ähnlichen Paare. Die gezielte Regel ist in diesem Test auf beiden Seiten besser.

## Wie häufig sind solche Namen?

| Liste | Gezogene Namen | Mit Buchstaben außerhalb A–Z/a–z | Mit ü oder Ü |
|:--|--:|--:|--:|
| DE | 35.230 | 14,2 % | 7,3 % |
| TR | 7.247 | 69,0 % | 19,5 % |
| PL | 10.725 | 46,6 % | < 0,1 % |

Vor- und Nachnamen sind unabhängig nach ihrer Häufigkeit in Wikidata gezogen und zu künstlichen Personen kombiniert.
Je Liste gingen 5.000 geänderte Namen in den Umschrifttest ein. Close Match und No Match zählen als Fehlalarm.

## Welche Paare werden verwechselt?

Ein Namensteil bleibt gleich, der andere unterscheidet sich um genau ein Zeichen. Jedes solche Paar der Liste ist gleich wahrscheinlich.
Ein Match gilt als falsche Annahme, auch wenn es sich wie bei Şahin/Sahin um Varianten desselben Namens handeln kann.

| Treffer je 5.000 Paare | Grundbuchstaben (Şahin/Sahin) | Erst mit aa, ae, ee, oe (Jo/Joe) | Erst mit ue (Bauer/Baur) |
|:--|--:|--:|--:|
| DE | 87 | 3 | 8 |
| TR | 176 | 7 | 0 |
| PL | 200 | 39 | 0 |

## Grenzen

- **Grundlage ist EPC288-23 v1.0. Der Text der gemeldeten Version 2.0 lag nicht vor.** Die Empfehlung nennt Beispiele, jede Bank entscheidet selbst.
  Getestet wurden Regeln, keine Banken.
- Wie oft jemand „ue“, „u“ oder „ü“ schreibt, ist unbekannt. Fehlalarme und falsche Annahmen lassen sich deshalb nicht verrechnen.
- Die Listen zeigen bekannte Personen nach Staatsangehörigkeit, weder Herkunft noch Bankkunden.
- Die Basis wurde nach den ersten Ergebnissen korrigiert. Zuerst waren nur die aufgezählten Buchstaben ersetzt worden, der Text verlangt es aber
  für alle Akzente. Die alte Lesart steht als „Nur die Beispiele“ in der Grafik.
- ı → i, ł → l, đ → d, ß → ss und die Schwellen für Close Match sind eigene Annahmen.

## Nachrechnen und ausprobieren

```sh
python -m pip install -r requirements.txt
python report.py
python -m pytest -q
python -m http.server 8000 --bind 127.0.0.1
```

Der letzte Befehl startet die Seite lokal. Sie lädt Pyodide vom CDN und führt dieselbe
[rules.py](rules.py) im Browser aus. Der Versuchsaufbau steht in [study.py](study.py).

## Quellen

Abgerufen am 23. Dezember 2026.

- [EPC288-23 v1.0][epc], Abschnitt II, S. 2–4
- [ICAO Doc 9303, Teil 3](https://www.icao.int/sites/default/files/publications/DocSeries/9303_p3_cons_en.pdf), Abschnitte 3.4 und 6.A, S. 24–26, für die Umschriften
- [Wikidata](https://query.wikidata.org/) (CC0), P27, P734/P735 und P1705, gefiltert mit [prepare.py](prepare.py)
- [DATEV zur Empfängerüberprüfung][datev]

Code unter [MIT-Lizenz](LICENSE). Code und Auswertung sind mit KI-Unterstützung entstanden.

[epc]: https://www.europeanpaymentscouncil.eu/sites/default/files/kb/file/2024-10/EPC288-23%20v1.0%20EPC%20Recommendations%20for%20the%20Matching%20Processes%20under%20the%20VOP%20Scheme%20Rulebook_0.pdf
[datev]: https://www.datev.de/web/de/presse/pressemeldungen/meldungen-2025/empfaengerueberpruefung-bringt-aenderungen-im-zahlungsprozess/
