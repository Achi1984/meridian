"""Unabhängige Zerlegung der Veränderung durch eine 50-%-Teilglattstellung (Short)."""


def split(size, fee, partial, final, carry_partial, carry_final):
    """Veränderung: 50 % Rückkauf bei `partial`, Rest bei `final`,
    gegenüber vollem Rückkauf bei `final`.

    size: Anfangsnominal (Einstiegspreis = 1), partial/final: Preise relativ
    zum Einstieg, fee: Bruchteil je Seite, carry_*: kumuliertes Funding je
    Anfangsnominal bis zum jeweiligen Zeitpunkt (positiv = Short erhält).
    Funding beim Teilrückkauf läuft noch auf der vollen Menge.
    Rückgabe: (Preisbeitrag, Gebührenersparnis, Fundingbeitrag, Summe).
    """
    half = size / 2
    price = half * (final - partial)
    fee_saving = fee * half * (final - partial)
    funding = half * (carry_partial - carry_final)
    return (price, fee_saving, funding, price + fee_saving + funding)
