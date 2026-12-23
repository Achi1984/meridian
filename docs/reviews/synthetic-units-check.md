# Synthetische Gegenprüfung: Mengen, Einheiten, Rundung

Ausschließlich erfundene Daten, nur Python-Standardbibliothek, kein Netz.
Beträge `u` (Einzelwert) und `b` (Gesamtgrenze) sind Millionstel als ASCII-Ziffernstrings (1–14 Zeichen), `n` eine positive Ganzzahl.
Centgenau heißt: `u` und `b` sind Vielfache von 10 000 Millionsteln.

## Reproduzierbare Fehler der Referenz `check`

| Eingabe | Referenz | Soll | Ursache |
|---|---|---|---|
| `("70000","210000",3)` | `None` | `"0.07"` | Float: `0.07*3 = 0.21000000000000002 > 0.21` |
| `("70000","210000",True)` | `"0.07"` | `None` | `bool` ist Unterklasse von `int` |
| `("5000","10000",1)` | `"0.01"` | `None` | Untercent (0,005) wird gerundet statt abgelehnt |
| `("15000","20000",1)` | `"0.01"` | `None` | Untercent, Float-Rundung zufällig abwärts |
| `("0","10000",1)` | `"0.00"` | `None` | Null ist kein positiver Betrag |
| `("１0000","20000",1)` | `"0.01"` | `None` | `isdigit()` akzeptiert Unicode-Ziffern (nicht ASCII) |
| `("²","20000",1)` | `ValueError` | `None` | `isdigit()` wahr, `int()` scheitert |
| `(70000,210000,1)` | `"0.07"` | `None` | Nicht-Strings werden über `str()` akzeptiert |
| `("1"*15,"1"*15,1)` | angenommen | `None` | Längenlimit 1–14 fehlt |
| `("10000","10000",10**400)` | `OverflowError` | `None` | Float-Überlauf bei sehr großem `n` |

## Robuste ganzzahlige Referenz und Test

Ausführen: Codeblock in ein leeres Verzeichnis als `t.py` speichern, dann `python3 -I t.py`.

```python
import re
import unittest

CENT = 10_000  # Millionstel pro Cent
_RE = re.compile(r"[0-9]{1,14}")


def check(u, b, n):
    """Ganzzahlig, ohne Float. Ergebnis: Dezimalstring mit 2 Nachkommastellen oder None."""
    if type(n) is not int or n <= 0:
        return None
    for x in (u, b):
        if type(x) is not str or not _RE.fullmatch(x):
            return None
    ui, bi = int(u), int(b)
    if ui <= 0 or bi <= 0:
        return None
    if ui % CENT or bi % CENT:  # nicht centgenau
        return None
    if ui * n > bi:
        return None
    cents = ui // CENT
    return f"{cents // 100}.{cents % 100:02d}"


class T(unittest.TestCase):
    def test_basis(self):
        self.assertEqual(check("70000", "210000", 3), "0.07")

    def test_grenze(self):
        self.assertEqual(check("70000", "210000", 3), "0.07")
        self.assertIsNone(check("70000", "210000", 4))
        self.assertEqual(check("10000", "10000", 1), "0.01")
        self.assertIsNone(check("10000", "10000", 2))

    def test_typen(self):
        for bad in (True, False, 1.0, "1", None, 0, -1):
            self.assertIsNone(check("70000", "210000", bad))
        for bad in (70000, 7e4, None, b"70000", ["7"]):
            self.assertIsNone(check(bad, "210000", 1))
            self.assertIsNone(check("70000", bad, 1))

    def test_ziffern(self):
        for bad in ("", " 70000", "70000 ", "+70000", "-70000", "7e4", "7.5",
                    "７" "0000", "²", "70000\n", "1" * 15):
            self.assertIsNone(check(bad, "210000", 1), bad)
            self.assertIsNone(check("70000", bad, 1), bad)

    def test_untercent_null(self):
        for u in ("0", "5000", "15000", "25000", "10001", "9999"):
            self.assertIsNone(check(u, "999990000", 1), u)
        self.assertIsNone(check("10000", "0", 1))
        self.assertIsNone(check("10000", "15000", 1))

    def test_obergrenze(self):
        self.assertEqual(check("99999990000", "99999990000", 1), "99999.99")
        self.assertIsNone(check("10000", "10000", 10**400))
        self.assertEqual(check("1" + "0" * 4, "9" * 10 + "0000", 1), "0.01")

    def test_format(self):
        self.assertEqual(check("1000000", "1000000", 1), "1.00")
        self.assertEqual(check("120000", "120000", 1), "0.12")
        self.assertEqual(check("10000", "100000000", 10), "0.01")


if __name__ == "__main__":
    unittest.main()
```
