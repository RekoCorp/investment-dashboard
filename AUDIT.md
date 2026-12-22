# Audit des données — 16 décembre 2026

Objectif : que chaque donnée nécessaire soit récupérable gratuitement, à jour, et présentée de la même façon pour tous les pays.

## 1. Couverture prévue, pays par pays

Produit par `python -m tdb couverture` (sans réseau) :

| Pays | Bourse | Change | Taux État | Inflation | Avancé | Taux court | Big Mac | Immobilier | Croissance | Chômage | Dette | Solde | Bal. cour. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Japon | 2+S | 2 | 2 | 2 | 2 | 2 ≈ | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| Chine | 1 | 2 | 2 | 2 | 2 | 2 ≈ | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| Inde | 1 | 2 | 3 | 2 | 2 | 2 ≈ | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| Corée du Sud | 1+S | 2 | 2 | 2 | 2 | 2 ≈ | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| Australie | 1 | 2 | 2 | 2 | 2 | 2 ≈ | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| États-Unis | 2+S | 2 | 2 | 2 | 2 | 2 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| Canada | 1 | 2 | 2 | 2 | 2 | 2 ≈ | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| Brésil | 1 | 2 | 2 | 2 | 2 | 1 ≈ | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| Mexique | 1 | 2 | 2 | 3 | 2 | 2 ≈ | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| Allemagne | 1+S ≈ | € | 2 | 3 | 2 | 2 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| France | 1+S | € | 2 | 3 | 2 | 2 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| Italie | 1 | € | 2 | 3 | 2 | 2 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| Royaume-Uni | 1+S | 2 | 2 | 2 | 2 | 2 ≈ | 1 | 1 | 1 | 1 | 1 | 1 | 1 |

Chiffre = nombre de sources (la première, puis les secours) · +S = secours Stooq facultatif · ≈ = approximation signalée · · = aucune source gratuite


## 2. Rythme de mise à jour

| Donnée | Publiée | Retard habituel | Alerte orange après | Retirée après |
|---|---|---|---|---|
| Bourses, changes, or, pétrole, cryptos | chaque jour ouvré | 1 jour | 7 jours | 10 jours |
| Taux d'État, inflation, indicateurs avancés, taux courts | chaque mois | 1 à 3 mois (FMI : parfois 4) | 100 jours | 150 jours |
| Immobilier (BRI) | chaque trimestre | 4 à 6 mois | 300 jours | 330 jours |
| Big Mac | 2 fois par an | — | 240 jours | 270 jours |
| Croissance, chômage, dette, déficit, balance courante (FMI) | avril et octobre | année écoulée | 850 jours | 900 jours |

Le tableau de bord se met à jour **trois fois par jour, juste après les clôtures : 10:35, 17:15 et 22:35 UTC** (cron-job.org, crons GitHub en secours). Chaque fiche pays montre les évolutions sur **1 an, 5 ans et 10 ans**.

## 3. Ce qui a été corrigé lors de cet audit

1. **Une source qui répond mais ne se met plus à jour** n'était jamais remplacée par son secours : la série était simplement retirée. Désormais une source en retard cède la place à la suivante, et la plus récente est gardée.
2. **Les tests sur GitHub** : 15 tests sur 35 n'étaient jamais exécutés (lancement par `python tests/test_tdb.py`, dont la boucle s'arrêtait au milieu du fichier). Ils passent maintenant par pytest : 42 tests, tous exécutés à chaque mise à jour.
3. **Secours ajoutés** : taux à 10 ans OCDE pour le Japon, la Corée, l'Australie, le Canada et le Royaume-Uni ; taux directeurs de la BRI pour tous les taux courts ; un taux court pour le Brésil (Selic, qui manquait : pas de portefeuille permanent brésilien) ; Stooq pour six grandes bourses (facultatif, voir README).
4. **Disposition identique** : chaque fiche pays a les mêmes cases, dans le même ordre (bilan de santé, évolutions, quadrants, bourse, règle croissance, règle inflation, taux, monnaie, Big Mac, portefeuille permanent, immobilier, indicateur avancé). Une case sans donnée reste à sa place et dit pourquoi.
5. **Pays de la zone euro** : la case « monnaie » montre maintenant l'euro face au dollar (elle était absente).

## 4. Supprimé car impossible gratuitement de façon fiable et récente

Règle : une donnée qui n'est pas officielle, pas vérifiable ou pas tenue à jour n'est pas affichée.

**Pages pays supprimées**

| Pays | Pourquoi |
|---|---|
| Thaïlande, Malaisie, Philippines | pas de taux d'État à 10 ans vérifiable : le FMI publie un rendement dont l'échéance dépend du pays ; AsianBondsOnline (BAD) ne propose que des données Bloomberg à télécharger à la main ; les banques centrales n'ont pas d'API ouverte. Sans ce taux : ni règle inflation, ni boussole, ni portefeuille permanent, ni taux réel. Pas d'indicateur avancé de l'OCDE non plus. |
| Vietnam | en plus : pas d'indice boursier officiel gratuit (la bourse de Hô-Chi-Minh-Ville n'a pas d'API ; les outils gratuits passent par des API non officielles de courtiers) |
| Bangladesh | ni bourse, ni taux d'État, ni Big Mac |
| Russie | taux d'État non vérifiable, pas d'indicateur avancé ni de Big Mac, données sous sanctions |

**Secours supprimés** (ils remplaçaient la série par un autre indice, ou étaient arrêtés)

| Secours | Pourquoi |
|---|---|
| Indice de Shanghai pour la Chine, Sensex pour l'Inde, Stoxx 600 pour la zone euro | ce sont d'autres indices que le CSI 300, le Nifty 50 et l'Euro Stoxx 50 : la courbe changerait de nature sans prévenir |
| FMI pour le taux indonésien | échéance non garantie (le taux à 10 ans de l'OCDE est gardé, retiré automatiquement s'il n'est plus à jour) |
| FRED pour le cuivre | FRED a cessé de recopier les prix des matières premières du FMI en juillet 2025 ; la copie DBnomics est figée depuis avril 2024 |

**Ajouté** : l'indice Big Mac pour l'Allemagne, la France et l'Italie. The Economist ne publie qu'une valeur pour la zone euro : c'est la valorisation de l'euro face au dollar (vérifiée en ligne : dernier relevé juillet 2026, +13,8 %). Elle est donc la même pour les trois pays.

**Gardé, faute de mieux et sous contrôle automatique** : l'or (contrat à terme Yahoo ; le prix officiel de Londres est sous licence et FRED l'a retiré en 2022) et les bourses Yahoo (seule source gratuite, comparée à FRED pour le S&P 500 et le Nikkei).

## 5. Risques qui restent (sans solution gratuite)

- **Bourses : Yahoo est la seule source** pour 8 pays sur 14. Si Yahoo bloque les serveurs de GitHub, les dernières données valides sont gardées, puis les séries sont retirées après 10 jours. Le secours Stooq couvre 6 pays si tu crées la clé gratuite.
- **Non testé en conditions réelles depuis cet environnement** : seuls l'indice Big Mac et les registres de paquets ont pu être joints. La première exécution sur GitHub fait le vrai test.

## 6. Vérifier pour de vrai

À chaque mise à jour, GitHub affiche la **matrice d'audit réelle** (pays × indicateur, pastille et date de la dernière donnée, ↺ si un secours a servi) sur la page de l'exécution : onglet *Actions*, puis la dernière exécution, section *Summary*. Elle est aussi enregistrée dans `data/audit.md`. En local : `python -m tdb diagnostic`.

## 7. Premier vrai lancement sur GitHub (16 décembre 2026)

Trois exécutions réelles ont permis de corriger ce que les tests simulés ne pouvaient pas voir. Résultat final : **216 séries fiables, 6 à vérifier, 1 retirée**.

| Constat réel | Correction |
|---|---|
| FRED ne répond pas depuis les serveurs de GitHub (délai dépassé, même à 2 minutes) | OCDE, Eurostat, Trésor américain, BLS, BRI et Yahoo en source principale ; FRED en dernier secours ; disjoncteur par site |
| Le DataMapper du FMI refuse les serveurs (HTTP 403) | même base WEO par l'API SDMX du FMI, qui répond |
| Eurostat : l'ancien jeu d'inflation (prc_hicp_manr) s'arrête en décembre 2025 | nouveau jeu prc_hicp_minr (classification ECOICOP 2) |
| OCDE : inflation du Japon arrêtée en 2021, du Mexique en 2024 ; taux 3 mois du Royaume-Uni et de l'Indonésie arrêtés | sources mortes retirées ; FMI et BRI à la place |
| Masse monétaire M2 : seulement sur FRED | retirée |
| Chômage américain (BLS) : un mois non publié (« - ») faisait échouer la lecture | mois manquant ignoré |
| Alertes « variation inhabituelle » sur de vrais mouvements de marché | seuls les pics isolés, annulés le lendemain, sont signalés |
| Un pays sans historique commun suffisant faisait planter la construction de la page | pas de boussole plutôt qu'un plantage ; l'audit est écrit avant la page |

Corrigés ensuite grâce aux valeurs réelles : WNRG introuvable par son ISIN (code Euronext Amsterdam WNRG.AS, historique coupé avant le lancement de l'ETF en 2016) ; ETC or trouvé sous un code hors bourse à l'historique court (code IGLN.L, Londres, depuis 2011) ; Yahoo ne renvoie plus qu'un seul point pour le CSI 300 (Chine) : remplacé par l'indice composite de Shanghai.

Restent : le taux à 10 ans de l'Indonésie (arrêté par l'OCDE en décembre 2024 : pas de boussole indonésienne) et l'immobilier japonais (dernière donnée 4e trimestre 2025, publiée avec 14 mois de retard).


## 8. Suppressions du 17/12/2026

- **Page Indonésie supprimée** : aucun taux d'État à 10 ans gratuit et à jour (OCDE arrêté en décembre 2024), donc pas de boussole.
- **Immobilier supprimé sur toutes les pages** : la seule source gratuite (BRI) publie chaque trimestre avec environ 5 mois de décalage, et plus d'un an pour le Japon.

## 9. Allègement et secours du 17/12/2026 (soir)

- **Retirés de la vue d'ensemble** : tuiles « Dollar, indice large », « Indice de peur (VIX) », « Écart 10 ans - 2 ans É.-U. » (VIX et écart restent sur la fiche États-Unis) ; barres de performance des actions, des obligations et des classes d'actifs en euros ; taux réels ; Big Mac comparé ; test « La boussole a-t-elle de l'avance ? ».
- **Retirés de la page Monde** : bourse mondiale reconstituée (le calcul reste, il nourrit la règle mondiale des cadrans), pétrole Brent contre WTI, or par once, cuivre ÷ or, dollar face aux grandes devises. Séries WTI et dollar large supprimées.
- **Portefeuille** : ETC or = Xtrackers IE Physical Gold (XGDU, DE000A2T0VU5, Xetra en euros).
- **Boussole** : bord de l'affichage à ±5 écarts habituels au lieu de ±3. Le cadran reste le simple croisement des moyennes 1 an / 7 ans (testé).
- **Secours gratuits ajoutés** : VIX officiel CBOE (principal), Brent officiel EIA, bitcoin et ether Coinbase, or gold-api.com (cours du moment, raccordé à l'historique en mémoire). Une source principale bloquée garde ses dernières données si elles sont plus récentes que le secours.

## 10. Allègement du 18/12/2026

- **Vue d'ensemble** : tuiles ajoutées (taux 10 ans France, inflation France, Chine, Inde).
- **Monde** : le tableau des évolutions ne montre plus que les 4 éléments qui placent le monde dans les cadrans (actions mondiales, pétrole, or, obligations d'État mondiales).
- **Fiches pays** : retirés la bourse en base 100, la monnaie en base 100, le graphique Big Mac, le portefeuille permanent et l'indicateur avancé. La valorisation Big Mac de la monnaie reste dans le bilan de santé, à titre d'information (sans compter dans la note).
- **Crypto** : cours en dollars ; retirés la volatilité sur 3 mois, « bitcoin, or et taux 10 ans » et les corrélations sur 52 semaines ; ajouté bitcoin face à la masse monétaire M2 américaine (source officielle : archive H.6 de la Réserve fédérale).
- **Redondance** : CNBC en secours de Yahoo (bourses, matières premières, secteurs, 4 ETF) ; contrôle quotidien des secours (scripts/secours.py).

## 11. Recentrage long terme du 18/12/2026 (après-midi)

- **Vue d'ensemble** : plus de VIX dans les variations, plus de liste de santé des pays (la boussole suffit), plus d'alerte de dérive du portefeuille ; tuile cuivre déplacée.
- **Monde** : cuivre retiré (il passe dans les secteurs d'hypercroissance).
- **Fiches pays et Monde** : tableau des évolutions sur 1 an, 5 ans et 10 ans seulement (le court terme est du bruit).
- **Crypto** : recul depuis le plus haut retiré.
- **Hypercroissance** : recul depuis le plus haut et courbes sur 3 ans retirés ; cuivre ajouté.
- **Portefeuille** : départ au 1er janvier 2025 ; ne restent que la performance, la part de chaque poche, la dérive, le tableau et les règles.

## 12. Indicateurs structurels du 18/12/2026 (soir)

- **Bilan de santé (comptent dans la note)** :
  - trappe à dette r − g : taux à 10 ans moins croissance nominale du PIB (croissance réelle et inflation du FMI) ;
  - dépendants pour 100 actifs (Banque mondiale, démographie de l'ONU), avec l'évolution sur 10 ans ;
  - autosuffisance énergétique (Energy Institute via Our World in Data, deux adresses).
- **Monde** : actions mondiales en onces d'or, et valeurs d'efficacité ÷ valeurs de rareté (XLK ÷ XLE). Chacune avec ses moyennes sur 1 an et sur 7 ans, le même filtre que la règle des cadrans.
- **États-Unis** : vélocité de la monnaie (PIB nominal ÷ M2), bilan de la Fed, indicateur de Buffett (comptes Z.1 de la Fed).
- **Zone euro (France, Allemagne, Italie)** : M3 sur un an et bilan de l'Eurosystème (BCE).
- **Écartés faute de source gratuite et fiable** :
  - part du chiffre d'affaires réalisée à l'étranger, par pays (seulement dans des rapports payants ou ponctuels) ;
  - écart de taux État / entreprises ;
  - indicateur de Buffett hors États-Unis (la série de la Banque mondiale n'est plus tenue à jour).

## 13. Grille « pays » du 18/12/2026 (nuit)

- **Bilan de santé (comptent dans la note)** :
  - croissance réelle par habitant sur 10 ans (FMI : PIB réel ÷ population ; la population des 15-64 ans de la Banque mondiale s'est révélée trop instable) ;
  - poids de l'État (dépenses publiques, FMI) ;
  - excès de crédit privé (écart à la tendance de la BRI, seuil d'alerte de Bâle III : la trace du cycle de Juglar) ;
  - antifragilité des obligations d'État (corrélation actions/obligations sur 5 ans).
- **Fiches pays** : actions ÷ obligations d'État, avec les moyennes sur 1 an et 7 ans (1 an face à 7 ans).
- **Chine** : dépôts en dollars à Hong Kong et leur part dans les dépôts (HKMA, officiel).
- **Monde** : « suzerain financier », la corrélation des taux à 10 ans de chaque pays avec ceux des États-Unis et ceux de la Chine.
- **Écartés faute de source gratuite et fiable** :
  - rentabilité du capital (ROE ou ROIC) par pays ;
  - part du commerce d'énergie réglée en monnaie locale ;
  - balance commerciale hors pétrole ;
  - part de l'or dans les réserves des BRICS ;
  - réserves de change chinoises (fichiers annuels de la SAFE, à adresse changeante) ;
  - structure de la dette par monnaie ;
  - prix à la production pays par pays (le cadran se calcule déjà sur les prix de marché).

## 14. Solvabilité de l'État et bourse en or (18/12/2026, fin de soirée)

- **Bilan de santé (comptent dans la note)** :
  - dette ÷ recettes publiques (FMI), en années de recettes ;
  - multiplicateur de la dette sur 10 ans : PIB nominal créé ÷ dette publique ajoutée, en monnaie locale (FMI).
- **Fiches pays** : la bourse en onces d'or, en monnaie locale, avec les moyennes sur 1 an et 7 ans.
- **Déjà présents** : r − g, solde primaire, charge d'intérêts, écart avec le Bund, actions mondiales en or, cadrans de marché.
- **Écartés faute de source gratuite, fiable et à jour pour tous les pays** :
  - besoin brut de financement et maturité moyenne de la dette (publications nationales ou rapports annuels, formats variables) ;
  - part de la dette détenue par les non-résidents, et par les banques et assureurs nationaux ;
  - réserves de change asiatiques par emploi ;
  - poids de l'énergie dans le S&P 500.

## 15. Audit des valeurs réelles du 18/12/2026

- **Comparées à des sources indépendantes, conformes** :
  - Nikkei 60 482,35 et KOSPI 5 150 (18/12) ;
  - VIX 20,38 (17/12) ;
  - bitcoin vers 45 000 $, −47 % sur un an ;
  - or vers 3 700 $, environ −15 % sur 2026 ;
  - Brent 89,66 $ (Yahoo et CNBC concordent) ;
  - euro à 1,07 $ ;
  - taux de la Fed au milieu de la fourchette de 4,00 à 4,25 % ;
  - inflation des États-Unis 3,7 %, de la zone euro 3,7 %, de la France 3,1 %, de l'Allemagne 2,7 % et de l'Italie 5,6 %.
- **Corrigé** : les taux à 10 ans de la France, de l'Italie, de la Corée, de l'Inde, de la Chine, du Brésil et du Mexique étaient des moyennes mensuelles (France : 4,81 % en novembre, contre 4,52 % le 18/12). Ils deviennent quotidiens, avec les moyennes mensuelles officielles en historique et en secours. L'Allemagne passe au Bund de référence (Bundesbank en secours). L'écart avec le Bund se calcule sur le dernier jour commun.
- **Brésil, erreur antérieure corrigée** : la série de l'OCDE (environ 9 %) n'est pas le rendement de l'obligation à 10 ans (14 à 15 % sur le marché). Le Brésil passe au cours de marché seul. Son historique s'allonge de mise à jour en mise à jour, sans jamais reprendre l'ancienne série. Ses règles longues (règle d'inflation des cadrans, antifragilité) restent vides tant que l'historique est trop court.
- **Inde** : aucun flux quotidien gratuit trouvé, la moyenne mensuelle officielle est conservée.
- **Garde-fous** :
  - un flux de taux qui renverrait un prix d'obligation au lieu d'un rendement est rejeté ;
  - le vérificateur signale toute rupture de niveau dans une série de taux.

## 16. Investment Dashboard RekoCorp (19/12/2026)

- **Nom** : Investment Dashboard RekoCorp. Toute mention d'auteurs tiers est retirée de la page et de la documentation.
- **Relevés** : cron-job.org à 6 h, 11 h, 16 h et 19 h (heure de Paris, `releves_paris`). GitHub ne fait plus que rattraper un relevé manqué. La date de mise à jour s'affiche en heure de Paris.
- **Retirés** :
  - tableaux d'évolution (pays et Monde) ;
  - graphiques : inflation et taux à 10 ans, écart 10 ans − 2 ans, VIX, taux directeur/inflation anticipée/taux réel, bilans de la Fed et de l'Eurosystème, chômage américain, indicateur de Buffett, « suzerain financier », bitcoin en onces d'or, écart et part de chaque poche ;
  - bloc « Santé des pays : indicateurs qui changent de niveau » ;
  - séries devenues inutiles (moins de sources, moins de pannes possibles).
- **Ajouts** :
  - Espagne, Suisse et Taïwan (Taïwan sans Banque mondiale ni indicateur avancé de l'OCDE) ;
  - variations sur 1 mois ;
  - tuiles rangées par économie (Suisse comprise) ;
  - bitcoin : planchers de long terme (moyenne sur 200 semaines, prix réalisé), MVRV, puissance de calcul.
- **Carte** : la Russie et les Fidji ne tracent plus de trait à travers le monde (contours raccordés au-delà de 180°).
- **Documentation** : README réécrit, avec deux façons d'utiliser le projet (GitHub et cron-job.org, ou serveur systemd et Caddy, dans `deploiement/serveur`).

## 17. Décision, cycles et nettoyage (19/12/2026, après-midi)

- **Vue d'ensemble** :
  - carte « Décision » : les quatre cadrans, ce que chacun favorise historiquement, les pays qui s'y trouvent aujourd'hui, et chaque poche face au cadran de sa zone ;
  - tuile « Euro en roupies ».
- **Carte du monde** : un pays suivi sans cadran (le Brésil) apparaît en gris foncé, avec la raison au survol.
- **Taïwan retiré** : aucune source gratuite et fiable pour son taux à 10 ans, son inflation mensuelle ou son taux court.
- **Crypto** : graphique des cycles de 4 ans.
  - Faits : halvings, sommets et creux détectés dans les cours du bitcoin, de l'ethereum et de solana.
  - Hypothèse (si le cycle se répète) : fenêtres du prochain creux et du prochain sommet, bornées par les durées des cycles complets du bitcoin. Prochain halving estimé à partir de la hauteur de la chaîne.
  - Aucun prix n'est projeté.
- **Hypercroissance** : évolutions sur 1 semaine, 1 mois et 1 an, cuivre compris.
- **Garde-fou** : un test refuse toute fonction ou constante utilisée par la page sans être définie.

## 18. Bilan de santé réduit et redondance (19/12/2026)

- Bilan de santé : seuls les indicateurs choisis sont affichés (`affiches` dans `config/sante.yaml`). Comptent dans la note : croissance réelle par habitant, chômage, inflation, taux réel, r − g, dette ÷ recettes, solde primaire, poids de l'État, balance courante, autosuffisance énergétique, excès de crédit, dépendants, stabilité politique, antifragilité, écart face au Bund (zone euro). Affichés sans compter : dette publique ÷ PIB, cadran du pays.
- Dette publique détenue par l'étranger : essayée (Banque mondiale, base trimestrielle 20, DP.DOD.DECX.CR.GG.Z1). L'API officielle répond HTTP 502, même pays par pays, et la copie DBnomics s'arrête au 1er trimestre 2024 (rien pour la Chine, l'Inde, la France et l'Allemagne). Donnée trop ancienne : retirée. Le code reste prêt (config/sante.yaml, commentaire).
- Redondance ajoutée : BRI crédit (BRI → DBnomics), puissance de calcul du bitcoin (mempool.space → Blockchain.com). `scripts/secours.py` contrôle désormais aussi ces secours (échantillon de 2 pays par groupe de 15).
- FMI : deux adresses officielles (DataMapper puis API SDMX). La copie DBnomics a été testée puis écartée : édition ancienne (Japon : solde public +302 %, population en millions au lieu de personnes). Un secours faux est pire que pas de secours.
- Restent à source unique, faute d'alternative gratuite et fiable : MVRV (BGeometrics), indice Big Mac (The Economist), stabilité politique (Banque mondiale), Hong Kong (HKMA). Si la source tombe, la dernière valeur en mémoire est gardée puis masquée une fois périmée.

## 19. Brésil retiré (19/12/2026)

Le cadran du Brésil ne peut pas être fiable : le vrai taux à 10 ans n'est coté gratuitement que depuis décembre 2025, et la règle d'inflation demande 7 ans d'historique (fiable vers 2032 au plus tôt). L'ETF IRFM11 n'a pas été retenu : non vérifiable depuis cette session, et un indice d'obligations à taux fixe toutes échéances n'est pas le taux à 10 ans. Le Brésil est retiré (zones, séries, poids du monde) ; les poids du monde se répartissent sur les 14 pays restants. Les sections précédentes qui le citent décrivent l'état d'alors.

## 20. Vue d'ensemble refondue (19/12/2026, soir)

- Cadrans : couleurs fixes partout (récession inflationniste rouge, boom inflationniste jaune, boom déflationniste vert, récession déflationniste bleu). Contenu de chaque cadran selon l'investisseur ; l'or passe en boom inflationniste seulement ; CEBL (actions Asie) en boom déflationniste.
- La carte « Décision » et la boussole ne font plus qu'une. Deux lignes y sont calculées à chaque relevé : la monnaie la plus robuste (récession inflationniste) et les États les mieux gérés, avec ceux dont la monnaie est sous-évaluée selon l'indice Big Mac (récession déflationniste).
- Nouveau tableau, entièrement calculé : pays classés par note de santé ; monnaies classées par la moyenne de leurs rangs sur 4 critères (pouvoir d'achat en or sur 10 ans, inflation, taux réel, balance courante). Contrôle indépendant : franc suisse en or sur 10 ans recalculé par le vérificateur.
- Retirés : petites cases de la vue d'ensemble, « Tes poches face au cadran actuel », « Comparer des pays », quadrant de chaque pays. Pages des pays : seulement les 4 graphiques des règles, par paires. Liquidité américaine (M2, vélocité), M3 de la zone euro et Hong Kong passent sur la page Monde.
- Crypto : capitalisation totale des cryptomonnaies (jetons en circulation), CoinGecko puis CoinPaprika en secours. Les API gratuites ne donnent que la valeur du jour : l'historique se construit en mémoire à chaque relevé. Bitcoin orange, ethereum bleu, solana violet.

## 21. Pays et page Monde simplifiés (19/12/2026, nuit)

- Classement des pays : colonne « taux d'État à 10 ans » (dernier cours relevé, source et date au survol), contrôlée par le vérificateur.
- Page Monde : M2 américaine, vélocité, M3 de la zone euro et dépôts de Hong Kong retirés, ainsi que les séries qui ne servaient qu'à eux (PIB nominal américain, M3, HKMA). La M2 reste relevée pour le graphique crypto « Bitcoin face à M2 ».
- Une seule section « Pays » : boutons rangés par continent pour choisir n'importe quel pays ; la France s'ouvre par défaut.

## 22. Audit final (19/12/2026, nuit)

- Bitcoin : capitalisation de tous les bitcoins minés = règle du protocole appliquée à la hauteur de la chaîne × dernier cours. Contrôlée par le vérificateur (calcul indépendant des bitcoins émis, bornes 18 à 21 millions, capitalisation à 0,5 Md$ près). Premier relevé réel : 20 127 603 bitcoins au bloc 980 832.
- Le premier relevé réel a trouvé un écart d'arrondi (0,95 affiché contre 0,946 recalculé, en milliers de milliards) : capitalisations désormais en milliards de dollars, sans décimale.
- Le vérificateur bloque maintenant la publication au moindre écart (code de sortie 1).
- Variations de la vue d'ensemble : ethereum et solana retirés (ils restent dans la section Cryptomonnaies).
- Séries relevées mais plus affichées, retirées pour réduire les points de panne : taux à 3 mois (11 pays), indicateur avancé de l'OCDE (13), solde public du FMI.
- README réécrit pour correspondre exactement au projet.

## 23. Baromètre de l'énergie, fragile et antifragile, compte RekoCorp (20/12/2026)

- Compte GitHub renommé RekoCorp, dépôt investment-dashboard : liens, badge, page et script d'installation à jour dans les trois projets (investment-dashboard, Investment-Simulator, ETF-Base).
- Baromètre de l'énergie sous les cadrans : cours du Brent du jour situé parmi les moyennes mensuelles depuis 1987 en dollars d'aujourd'hui (25e, 75e, 90e centiles), et en or. Nouvelles séries : Brent mensuel (EIA, FMI via DBnomics, FMI via FRED) et indice des prix américain (FRED, BLS). Recalcul indépendant dans le vérificateur.
- Grille des cadrans : colonne de gauche (décroissance) marquée « partie antifragile », colonne de droite (croissance) « partie fragile » ; sur téléphone, la mention suit le nom de chaque cadran.

## 24. Bugs d'affichage de la partie Pays (20/12/2026)

- Lignes du bilan de santé écrasées (14 px de haut, textes superposés) : le baromètre de l'énergie réutilisait le nom de style « jauge », déjà pris par ces lignes. Styles du baromètre renommés (« baro »). Le contrôle dans le navigateur mesure désormais la hauteur des lignes du bilan et des cases des cadrans, et bloque la publication en dessous de 60 px.
- Menu : la section en cours était parfois fausse (« Monde » affiché dans la partie Pays), surtout après un changement de pays. Calcul refait à partir de la position des sections à l'écran.
- Texte de la dette publique : renvoi à une ligne supprimée (« voir la ligne suivante ») corrigé.

## 25. Date du baromètre de l'énergie (22/12/2026)

- Le baromètre affichait « au 01/11/2026 » : le cours était bien celui du dernier jour de cotation, mais sa date était écrasée par celle de la série la plus lente du calcul (indice des prix américain, mensuel). La date affichée est désormais celle du cours du jour ; celle de l'indice des prix est indiquée à part. Test et contrôle du vérificateur ajoutés. Recherche du même défaut dans tout le code : aucun autre cas.

## 26. Audit complet (22/12/2026)

Méthode : relecture du code, examen de chaque série « à vérifier » sur 3 relevés réels, audit visuel de toutes les sections (ordinateur et téléphone), recherche de textes défectueux (undefined, NaN, null…) et de débordements, comparaison de valeurs clés avec des sources indépendantes (Brent, taux américain à 10 ans, bitcoin, prix réalisé du bitcoin : concordants).

Corrigé :
- Pastilles orange pendant des mois : une « variation inhabituelle » restait signalée 400 jours (baisse du bitcoin du 05/02/2026, KOSPI de mars…). Elle n'est plus signalée qu'aussi longtemps qu'elle est récente : 14 jours pour une série quotidienne, 30 hebdomadaire, 75 mensuelle, 200 trimestrielle, 800 annuelle.
- Dates « données au » : elles prenaient la série la plus lente du graphique (les graphiques mensuels de la page Monde affichaient « au 01/12/2026 »). Elles donnent maintenant les données les plus récentes, et la série la plus lente est indiquée à part quand elle a plus d'une semaine de retard.
- Inflation suisse : l'OCDE ne la publie plus dans ce jeu de données (copie arrêtée en 12/2025) ; le FMI, seule source à jour, passe en premier.
- Hypercroissance : bouton « a3 » au lieu de « 3 ans, par an ».
- Bas de carte : la pastille restait seule sur sa ligne quand le texte était long.
- Crypto : titres des cases de capitalisation raccourcis ; libellés du graphique des cycles qui se chevauchaient (« creux ? » en bas, « sommet ? » en haut, « halving estimé »).

Vérifié sans correction nécessaire : pannes passagères de CNBC (Italie) et de Statistique Canada sur un seul relevé, reprises au suivant par les secours et la mémoire ; aucun texte défectueux ni erreur JavaScript ; tableaux larges défilant normalement sur téléphone.
- CNBC : réponses vides ou HTTP 503 passagères (5 secours en échec sur un relevé) : un second essai après 3 secondes.

## 27. Téléphone, variations sur 1 an, suivi du portefeuille (22/12/2026)

- Cadrans : la grille 2 × 2 reste en place sur téléphone (en plus compact), au lieu d'une liste.
- Vue d'ensemble : plus fortes variations sur 1 an, en plus de 7 jours et 1 mois.
- Portefeuille :
  - résumé (date de départ, depuis le 1er janvier, depuis le début, en or) ;
  - tableau année par année : une ligne par année civile, ajoutée seule le 1er janvier, l'année en cours depuis la clôture du 31 décembre, et un total, avec la performance nominale, l'inflation du pays choisi (`inflation_pays`), la performance hors inflation et en or, et les 5 ETF de comparaison (VOO, VTI, QQQ, IWDA, VWCE, dividendes réinvestis, en euros) ;
  - graphique de l'année en cours, à partir de 0 %, face à ces ETF.
- Une seule simulation quotidienne sert désormais au graphique, aux statistiques et au suivi : avant, les statistiques reposaient sur des cours hebdomadaires et donnaient un chiffre un peu différent (+33,0 % contre +32,2 % sur les données de démonstration). Le vérificateur recalcule le portefeuille en quotidien et contrôle l'enchaînement des années, la formule hors inflation et chaque ETF de comparaison.
- Nouvelles séries : indice des prix (niveau) du pays choisi (OCDE, DBnomics, FRED) et ETF de comparaison (Yahoo, CNBC).
- Premier relevé réel bloqué par le vérificateur (comme prévu) : performance 2025 et totale vides (départ le 1er janvier, jour férié : aucune clôture ce jour-là) et indice des prix OCDE de la France arrêté en 12/2025. Corrigé : la première clôture qui suit le départ sert de base ; indice des prix d'Eurostat en premier pour les pays européens (indice direct, sinon variations mensuelles chaînées), OCDE en secours.

## 28. Portefeuille centré sur l'année en cours (22/12/2026)

- Résumé : case « mesuré en or » retirée (la colonne « en or » reste dans le tableau année par année).
- Année par année : l'année la plus récente en haut, puis les plus anciennes, et la ligne « depuis le début » en bas.
- Tableau des statistiques et graphique des poches : année en cours seulement, base 100 à la clôture du 31 décembre, remis à 100 automatiquement chaque 1er janvier. « Jamais rééquilibré cette année » garde les positions réelles du 31 décembre sans les rééquilibrages d'avril et d'octobre : l'écart mesure leur effet. Le vérificateur recalcule les deux versions et chaque poche.
- Graphique face aux ETF : en base 100 lui aussi.
- Double arrondi supprimé (26,747 % s'affichait 26,7 % dans un tableau et 26,8 % dans l'autre).
- Yahoo ne met plus à jour les cotations des ETF européens depuis le 18/12/2026 (portefeuille, IWDA, VWCE arrêtés au 17/12 alors que les indices et les ETF américains sont au 21/12). Nouveau : quand la source principale répond mais a plus d'un jour ouvré de retard, les jours manquants sont repris de CNBC, ramenés au même niveau, seulement si les deux évoluent ensemble sur 20 jours (rapport stable à 0,5 %) ; testé.

## 29. Allègements et WTI (22/12/2026)

- Année par année : colonnes « en or » et ETF de comparaison retirées du tableau (la comparaison reste dans le graphique de l'année).
- Monnaies les plus robustes : colonne « en or, 10 ans » retirée, et retirée du classement pour qu'il reste transparent (3 critères : inflation, taux réel, balance courante ; rang si au moins 2 critères connus). Le calcul en or reste contrôlé par le vérificateur.
- Baromètre de l'énergie : le graphique compare le Brent et le WTI, tous deux en dollars d'aujourd'hui (WTI : Yahoo, CNBC, FRED pour le cours du jour ; EIA et FMI pour les moyennes mensuelles depuis 1987). Les zones du baromètre restent calculées sur le Brent, référence mondiale.

## 30. Pastilles partout, jamais figées (22/12/2026)

- Quatre pastilles étaient écrites en vert dans la page (cadrans, carte du monde, historique des régimes, bourses du monde) : elles restaient vertes même si les données tombaient. Elles reflètent maintenant l'état réel des séries utilisées (le pire des graphiques des règles pour les cadrans).
- Pastilles ajoutées là où il n'y en avait pas : chaque ligne des plus fortes variations (état et date de sa série), cases et tableau crypto, tableau Hypercroissance, résumé et tableau de l'année du portefeuille, classement des pays.
- Un test interdit désormais toute pastille verte écrite en dur.
