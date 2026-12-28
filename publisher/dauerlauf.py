"""Dauerlauf: schaut mehrere Stunden lang alle paar Minuten nach fälligen Einträgen.

GitHub startet den Zeitplan nur unregelmäßig (Lücken von 3,5 bis 8 Stunden). Deshalb bleibt ein
gestarteter Lauf aktiv und ruft selbst in jeder Runde auf:
  1. Stand von GitHub holen (neue oder geänderte Einträge in queue/, aktueller Status)
  2. publish.py run (fällige Einträge veröffentlichen, abgelaufene Angebote aufräumen)
  3. Status committen und hochladen

Schutz vor doppelten Beiträgen: Veröffentlicht wird nur, wenn der Stand vorher erfolgreich
abgeglichen wurde und kein Status mehr auf das Hochladen wartet.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAUFZEIT = int(os.environ.get("LAUFZEIT_SEK", 330 * 60))  # danach beginnt keine neue Runde (GitHub-Grenze: 6 h je Job)
PAUSE = int(os.environ.get("PAUSE_SEK", 5 * 60))
PUSH_VERSUCHE = 5
MELDUNG = "Status: Veröffentlichungen aktualisiert, abgelaufene Angebote aufgeräumt"


def git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        print(f"git {args[0]}: {(r.stderr or r.stdout).strip()[:300]}")
    return r.returncode == 0


def abgleichen():
    """Lokalen Stand auf origin/main bringen; eigene, noch nicht hochgeladene Status-Commits bleiben erhalten."""
    if not git("fetch", "-q", "origin", "main"):
        return False
    if git("rebase", "-q", "origin/main"):
        return True
    git("rebase", "--abort")
    return False


def hochladen():
    """Status committen und hochladen. True, wenn danach nichts mehr aussteht."""
    if not git("add", "-A", "state", "queue"):
        return False
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode:
        if not git("commit", "-q", "-m", MELDUNG):
            return False
    for versuch in range(PUSH_VERSUCHE):
        if abgleichen():
            offen = subprocess.run(["git", "rev-list", "--count", "origin/main..HEAD"], cwd=ROOT,
                                   capture_output=True, text=True).stdout.strip()
            if offen == "0" or git("push", "-q", "origin", "HEAD:main"):
                return True
        if versuch < PUSH_VERSUCHE - 1:
            time.sleep(min(PAUSE, 5 * (versuch + 1)))
    return False


def main():
    from publish import GRUPPE
    if os.environ.get("VERSAND_GRUPPE") != GRUPPE:
        print("Lauf aus einer alten Warteschlange, wird beendet.")
        return 0
    ende = time.monotonic() + LAUFZEIT
    fehler, runde, gesichert = False, 0, True
    while True:
        runde += 1
        print(f"--- Runde {runde}, {time.strftime('%d.%m. %H:%M:%S', time.gmtime())} UTC", flush=True)
        if not gesichert:
            gesichert = hochladen()
        if gesichert and abgleichen():
            rc = subprocess.run([sys.executable, str(ROOT / "publisher" / "publish.py"), "run"], cwd=ROOT).returncode
            fehler = fehler or rc != 0
            gesichert = hochladen()
        else:
            print("Stand nicht abgeglichen, in dieser Runde wird nichts veröffentlicht.")
        sys.stdout.flush()
        if time.monotonic() + PAUSE >= ende:
            break
        time.sleep(PAUSE)
    if not gesichert:
        gesichert = hochladen()
    if not gesichert:
        print("ACHTUNG: Status konnte nicht hochgeladen werden, state/published.json von Hand prüfen.")
    return 1 if fehler or not gesichert else 0


if __name__ == "__main__":
    sys.exit(main())
