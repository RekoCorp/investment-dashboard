"""Les tests tournent à une date fixe : ils donnent le même résultat chaque jour.

Avant (jusqu'au 02/01/2027), les données simulées s'arrêtaient à la date du jour : chaque relevé testait une situation
différente, et le jour où elle tombait sur un cas particulier (1er janvier, première séance, arrondi pile sur une limite),
un test échouait et bloquait la publication alors que les vraies données étaient justes. Les dates délicates sont
maintenant testées exprès (test_calendrier_complet_sans_bug), en fixant l'horloge à chacune d'elles.
"""
import os

# un vendredi ordinaire : séance normale, milieu de mois, loin des rééquilibrages et du changement d'année
os.environ["TDB_AUJOURDHUI"] = "2026-12-18"
