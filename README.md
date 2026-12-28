# rewe-richter-social

Automatische Veröffentlichung auf Instagram (@rewerichter) für den REWE Markt Richter.

- `queue/<id>/`: geplante Beiträge (item.json + Bild/Video), werden über GitHub Pages für Instagram bereitgestellt
- `state/published.json`: was wann veröffentlicht wurde
- Am letzten Angebotstag ab 22 Uhr (normal Samstag; kürzere Wochen wie an Heiligabend früher) werden die Angebote (`angebot_bis`) auf Instagram gelöscht; Storys sind dann schon von selbst weg und werden nur vermerkt. Angebots-Storys nach 20 Uhr am Vortag (normal Freitag) werden nicht veröffentlicht. Ihre Dateien werden danach aus `queue/` entfernt. Der Eintrag in `state/published.json` bleibt als Protokoll.
- `publisher/publish.py`: Veröffentlichungs-Skript (Instagram Graph API)
- `.github/workflows/publish.yml`: startet über den Zeitplan oder nach einem Push und bleibt rund 5,5 Stunden aktiv; `publisher/dauerlauf.py` schaut dabei alle 5 Minuten nach fälligen Einträgen. Manuelle Läufe (`run`, `aufraeumen`) warten, bis der Dauerlauf fertig ist; wenn es eilt, den Dauerlauf vorher in Actions abbrechen

Der Zugangsschlüssel liegt ausschließlich als GitHub-Secret `IG_ACCESS_TOKEN` vor.
