# QF180 · Unabhängige Verlustzerlegung

Isolierte Offline-Referenz für #3869 und #3872. Keine Datenabfrage, Orders,
Optimierung oder Änderung an bestehenden Entwürfen. Nur synthetische Beispiele;
ein Vergleich mit dem künftigen gemeinsamen Bericht steht noch aus.

`compare` setzt die erste Warnung, ein striktes, quellengebunden verifiziertes
Paar und dieselbe positive ganze reservierte Kontraktzahl an beiden Enden voraus.
Diese Evidenz wird übergeben, nicht von dieser Rechnung selbst geprüft. Fehlende
oder abgelehnte Paare und unvollständige Größen liefern keine Kennzahlen.
Einstiegs- und Ausstiegsnotional umfassen jeweils die gesamte Position; Gebühren
sind absolute positive Beträge je Seite. Netto ist vor Funding und kein Fill.

Für frühes Netto A und spätes Netto B sind Verlust L(x)=max(0,-x) und Gewinn
G(x)=max(0,x). Vermieden: max(0,L(B)-L(A)); zusätzlich: max(0,L(A)-L(B)).
Verpasst: max(0,G(B)-G(A)); gesichert: max(0,G(A)-G(B)).
A−B entspricht vermieden minus zusätzlich minus verpasst plus gesichert, auch
beim Nullübertritt. Keine Aggregation, Wiederanlage oder Schätzung von Lücken.

Offline aus diesem Verzeichnis: `python3 -B -m unittest -v`.
