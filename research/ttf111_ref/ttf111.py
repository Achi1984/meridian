"""TTF111 Wiedereinstieg: Zustandsautomat für eine Woche (#3835).

Nur Referenzlogik, reine stdlib, keine Daten, keine Orders.

Ablauf pro Woche:
  VOLL   (Exposure 1.0)  -- Breiten- UND Derivatewarnung gleichzeitig --> HALB
  HALB   (Exposure 0.5)  -- beide Warnungen aus                      --> ERLEDIGT
  ERLEDIGT (Exposure 1.0) -- keine weiteren Signale bis reset()

Annahmen (Auftrag nennt keine Zahlen): Halbieren = Faktor 0.5, Aufbauen =
zurück auf volle Größe in einem Schritt. Eine einzelne Warnung löst nichts
aus. Im Zustand HALB bleibt die Größe, solange mindestens eine Warnung aktiv ist.
"""

VOLL = "VOLL"
HALB = "HALB"
ERLEDIGT = "ERLEDIGT"

EXPOSURE = {VOLL: 1.0, HALB: 0.5, ERLEDIGT: 1.0}


class Wiedereinstieg:
    def __init__(self):
        self.reset()

    def reset(self):
        """Wochenbeginn: zurück auf voll, Signale wieder erlaubt."""
        self.zustand = VOLL

    @property
    def exposure(self):
        return EXPOSURE[self.zustand]

    def schritt(self, breite, derivate):
        """Verarbeitet einen Zeitschritt, gibt Signal zurück.

        Rückgabe: "HALBIEREN", "AUFBAUEN" oder None.
        """
        breite, derivate = bool(breite), bool(derivate)
        if self.zustand == VOLL and breite and derivate:
            self.zustand = HALB
            return "HALBIEREN"
        if self.zustand == HALB and not breite and not derivate:
            self.zustand = ERLEDIGT
            return "AUFBAUEN"
        return None

    def woche(self, schritte):
        """Spielt eine Folge von (breite, derivate) ab, gibt Signalliste zurück."""
        self.reset()
        return [self.schritt(b, d) for b, d in schritte]
