# Audit de fiabilité

État au 22 décembre 2026. Ce document décrit le projet **tel qu'il est aujourd'hui** ; l'historique des changements est dans [CHANGELOG.md](CHANGELOG.md).

Objectif : chaque chiffre affiché est gratuit, public, à jour, recalculable, et dit d'où il vient. Ce qui ne peut pas l'être est retiré plutôt qu'affiché.

## 1. Couverture, pays par pays

Nombre de sources prévues pour chaque donnée : la principale, puis les secours, essayés dans l'ordre. Produit par `PYTHONPATH=src python -m tdb couverture`, sans réseau.

| Pays | Bourse | Change | Taux État | Inflation | Big Mac | Croissance | Chômage | Dette | Primaire | Dépenses | Bal. cour. | Énergie | Crédit | Stabilité | Dépendants |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Japon | 3+S | 2 | 3 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Chine | 2 | 2 | 3 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Inde | 2 | 2 | 2 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Corée du Sud | 2+S | 2 | 3 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Australie | 2 | 2 | 3 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| États-Unis | 3+S | 2 | 2 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Canada | 2 | 2 | 3 | 4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Mexique | 2 | 2 | 3 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Allemagne | 2+S ≈ | € | 4 | 4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| France | 2+S | € | 3 | 4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Italie | 2 | € | 3 | 4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Espagne | 2 | € | 3 | 4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Suisse | 2 | 2 | 3 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Royaume-Uni | 2+S | 2 | 3 | 4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |

| Pays | Bourse | Change | Taux État | Inflation | Big Mac | Croissance | Chômage | Dette | Primaire | Dépenses | Bal. cour. | Énergie | Crédit | Stabilité | Dépendants |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Japon | 3+S | 2 | 3 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Chine | 2 | 2 | 3 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Inde | 2 | 2 | 2 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Corée du Sud | 2+S | 2 | 3 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Australie | 2 | 2 | 3 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| États-Unis | 3+S | 2 | 2 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Canada | 2 | 2 | 3 | 4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Mexique | 2 | 2 | 3 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Allemagne | 2+S ≈ | € | 4 | 4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| France | 2+S | € | 3 | 4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Italie | 2 | € | 3 | 4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Espagne | 2 | € | 3 | 4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Pays-Bas | 2 | € | 3 | 4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Suisse | 2 | 2 | 3 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Royaume-Uni | 2+S | 2 | 3 | 4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Norvège | 2 | 2 | 3 | 4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Suède | 2 | 2 | 3 | 4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |
| Finlande | 2 | € | 3 | 4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 1 | 2 |

Chiffre = nombre de sources (la première, puis les secours ; le FMI compte pour 1 mais passe par deux adresses officielles) · +S = secours Stooq facultatif · ≈ = approximation signalée · · = aucune source gratuite

Hors tableau : or, pétrole Brent, cuivre (3 à 4 sources chacun), cryptomonnaies (2 à 3), ETF du portefeuille (Yahoo et CNBC), ETF de comparaison (Yahoo et CNBC), indice des prix du pays du portefeuille (Eurostat en 3 variantes, OCDE, DBnomics, FRED), M2 américaine (Réserve fédérale, FRED).

Les pays nordiques (ajoutés le 23/12/2026) et les Pays-Bas (25/12/2026) ont les mêmes données que les autres pays européens ; le Big Mac de la Finlande et des Pays-Bas est celui de la zone euro. Ils n'entrent pas dans les poids du « Monde », qui restent ceux du MSCI ACWI des pays déjà suivis.

Restent à source unique, faute d'alternative gratuite et fiable : indice Big Mac (The Economist), stabilité politique (Banque mondiale), MVRV du bitcoin (BGeometrics, sert au prix réalisé). Le FMI est un seul fournisseur, mais il est interrogé par deux adresses officielles (DataMapper, puis API SDMX). Sa copie par DBnomics a été écartée : c'est une ancienne édition, et un secours faux est pire que pas de secours.

## 2. Rythme de publication et fraîcheur exigée

Réglé dans `config/reglages.yaml` (`controles`). Au-delà du premier délai, la pastille passe à l'orange ; au-delà du second, la série est retirée des graphiques et des calculs, et listée en bas de la vue d'ensemble.

| Rythme de la série | Exemples | Orange après | Retirée après |
|---|---|---|---|
| Chaque jour ouvré | bourses, changes, taux d'État du jour, or, pétrole, ETF, cryptomonnaies | 7 jours | 10 jours |
| Chaque mois | inflation, indice des prix, moyennes mensuelles des taux et du pétrole, M2 | 85 jours | 150 jours |
| Chaque trimestre | crédit privé (BRI) | 300 jours | 330 jours |
| Deux fois par an | indice Big Mac | 240 jours | 270 jours |
| Chaque année | FMI (croissance, chômage, dette, solde primaire, dépenses, balance courante), Banque mondiale, énergie | 850 jours | 900 jours |

Certaines séries ont leur propre réglage, par exemple le taux à 10 ans australien, publié chaque semaine (orange après 12 jours). Les relevés ont lieu 4 fois par jour, à 6 h, 11 h, 16 h et 19 h (heure de Paris), avec un rattrapage automatique toutes les 30 minutes si un relevé a été manqué.

## 3. Ce qui est contrôlé à chaque relevé

1. **Sources** : chaque source est essayée dans l'ordre. Un disjoncteur par site évite d'attendre un site en panne. Quand la source principale répond mais a plus d'un jour ouvré de retard, les jours manquants sont repris d'une seconde source, ramenés au même niveau, à condition que les deux évoluent ensemble.
2. **Mémoire** : si toutes les sources échouent, la dernière valeur valide est gardée (pastille orange), puis retirée une fois trop ancienne.
3. **Pastilles** : chaque graphique, chaque tableau, chaque case et chaque ligne de variation porte l'état réel des séries qu'il utilise. Aucune pastille n'est écrite en dur, et un test le vérifie. Une « variation inhabituelle » reste signalée tant qu'elle est récente (14 jours pour une série quotidienne, 75 pour une mensuelle), puis devient de l'histoire.
4. **Tests** (`tests/`, 118 tests, à date fixe : mêmes résultats chaque jour ; tout le projet est aussi rejoué à 7 dates critiques du calendrier) : calculs sur des données connues, formats des sources, page.
5. **Vérificateur indépendant** (`scripts/verifier.py`, environ 1 650 résultats) : il recalcule autrement les cadrans, les notes de santé (mêmes indicateurs pour tous les pays, croissance par habitant recalculée autrement), les classements, le baromètre de l'énergie, les bitcoins minés et la capitalisation, ainsi que le graphique bitcoin face à la tech américaine, les tableaux des cryptomonnaies et de l'hypercroissance (année en cours et 1 an), le portefeuille sur 30 jours et sur l'année en cours, la performance et l'apport de chaque poche (recalculés avec les parts détenues chaque jour) (rééquilibré et jamais rééquilibré, chaque poche), l'enchaînement des années, le calcul hors inflation et chaque ETF de comparaison. Il contrôle aussi des bornes de plausibilité, les ruptures de niveau des taux et le recoupement du Brent mensuel avec les cours quotidiens. **Un seul écart bloque la publication.**
6. **Contrôle des secours** (`scripts/secours.py`) : chaque secours est testé à chaque relevé, pour savoir avant la panne s'il fonctionne.
7. **Navigateur réel** (`scripts/controle_page.py`) : la page est ouverte sur ordinateur et sur téléphone. La publication est bloquée en cas d'erreur JavaScript, de case vide, de page sans graphique ou de mise en page écrasée (lignes du bilan de santé et cases des cadrans de moins de 60 pixels).
8. **Relevé complet** : le journal de chaque exécution liste les dernières valeurs (lignes `VAL`, `CADRAN`, `PAYS`, `MONNAIE`, `SUIVI`, `PORTEFEUILLE`…), pour les comparer à des sources indépendantes. La matrice pays × indicateur s'affiche aussi dans le résumé de l'exécution GitHub.

Dernier relevé : 286 séries fiables, 1 à vérifier, 0 retirée · 1 644 contrôles conformes, 0 écart · 132 secours opérationnels sur 134.

Le 22/12/2026, des valeurs clés ont été comparées à des sources indépendantes : Brent, taux américain à 10 ans, bitcoin et prix réalisé du bitcoin. Toutes concordent.

## 4. Limites connues

- **CNBC est instable** (réponses vides, erreurs 503 passagères). Il donne le cours du jour des taux à 10 ans de plusieurs pays européens, de la Corée, de la Chine et du Mexique. Quand il ne répond pas, la dernière valeur est gardée en orange, et les moyennes mensuelles officielles restent en secours.
- **Yahoo et les ETF européens** : leurs cotations se sont figées du 18 au 22/12/2026. Le complément par CNBC prend le relais tant que les deux sources concordent.
- **BRI** : son ancienne API (v1) a répondu « 503 » du 22 au 24/12/2026. L'API v2, que la BRI demande d'utiliser, est maintenant interrogée en premier, la v1 en secours.
- **EIA** (Brent officiel) refuse les serveurs de GitHub (erreur 403). Le Brent garde Yahoo, CNBC et FRED.
- **OCDE** : certains pays sortent de ses jeux de données sans prévenir (Suisse et France arrêtées en 12/2025 pour les prix). Le FMI ou Eurostat passent alors en premier, et le contrôle des secours le révèle.
- **Inde et Norvège** : aucun taux à 10 ans quotidien gratuit. La moyenne mensuelle officielle (OCDE) est utilisée.
- **Capitalisation totale des cryptomonnaies** : les API gratuites ne donnent que la valeur du jour. L'historique se construit en mémoire depuis décembre 2026.
- **Classement des monnaies** : il ne mesure pas la libre circulation des capitaux (le yuan est contrôlé).
- **Inflation officielle** : c'est l'indice des prix à la consommation. Il ne compte ni l'immobilier à l'achat ni les actifs, et il est souvent jugé inférieur à l'inflation vécue.
- **Les sources gratuites peuvent changer** sans prévenir : comptez une ou deux petites réparations par an. Le contrôle des secours et les pastilles orange le signalent à l'avance.

## 5. Retiré, faute de source gratuite fiable et à jour

Taïwan et le Brésil (pas de taux à 10 ans fiable sur 7 ans) ; l'Indonésie ; l'immobilier (BRI, 5 à 14 mois de retard) ; la dette publique détenue par l'étranger (API de la Banque mondiale en erreur, copie arrêtée en 2024) ; la part du chiffre d'affaires réalisée à l'étranger ; la rentabilité du capital par pays ; la maturité de la dette et le besoin de financement ; l'écart de taux entre l'État et les entreprises ; l'indicateur de Buffett hors États-Unis.

## 6. Vérifier soi-même

- **Sur GitHub** : onglet **Actions**, puis le dernier relevé, puis la section *Summary* (matrice de chaque donnée, avec son état et sa date). Le journal de l'étape « Mise à jour » donne le bilan et les lignes `VAL`.
- **En local** : `PYTHONPATH=src python -m tdb diagnostic` teste chaque source une par une ; `python scripts/verifier.py` fait le recalcul indépendant après un relevé.
