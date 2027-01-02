"""L'horloge du projet : une seule source pour « aujourd'hui », à l'heure de Paris.

Tous les calculs qui dépendent de la date (année en cours, fraîcheur des données, affichage) la lisent ici. Les tests
la fixent (variable TDB_AUJOURDHUI, voir tests/conftest.py) : ils donnent le même résultat chaque jour et ne peuvent
plus échouer selon la date du relevé. Les dates délicates (1er janvier, première séance, rééquilibrages…) sont testées
exprès, en fixant l'horloge à ces dates.
"""
import os

import pandas as pd


def aujourd_hui() -> pd.Timestamp:
    """La date du jour à Paris, à minuit, sans fuseau."""
    fixe = os.environ.get("TDB_AUJOURDHUI")
    if fixe:
        return pd.Timestamp(fixe).normalize()
    return pd.Timestamp.now(tz="Europe/Paris").tz_localize(None).normalize()
