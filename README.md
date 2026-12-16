# Tableau de bord économique

Un tableau de bord visuel pour suivre l'économie mondiale sur le long terme, en priorité l'Asie-Pacifique, puis les Amériques et l'Europe, la santé économique de chaque pays et ton portefeuille. Il reprend la grille de lecture de l'Université de l'Épargne (quatre quadrants, règles croissance et inflation, portefeuille permanent). Il est gratuit, mis à jour automatiquement chaque jour, et il vérifie lui-même la fiabilité de chaque donnée.

## Ce qu'il affiche

| Partie | Contenu |
|---|---|
| Vue d'ensemble | **Ce qui a changé cette semaine** (changements de cadran, plus fortes variations sur 7 jours, indicateurs de santé qui changent de niveau, poches hors de ±5 points) · 15 valeurs clés avec leurs variations sur 1 mois et 1 an · le **tableau de santé économique** des 14 pays (note sur 100, chaque indicateur en vert / orange / rouge, clic pour ouvrir le pays) · la **boussole des cadrans** (chaque zone placée selon croissance et inflation, avec son parcours sur 12 mois) · la **carte du monde** colorée par régime · l'**historique des régimes** mois par mois · en barres triées, avec choix 1 an / 5 ans / 10 ans : **actions**, **obligations d'État**, **classes d'actifs** (tout en euros) · **taux réels** · **valorisation des devises** (indice Big Mac) · **comparer des pays** (jusqu'à 5, sur la règle croissance, la règle inflation, la bourse en euros ou les taux) · **la boussole a-t-elle de l'avance ?** (signal croissance américain face aux récessions officielles du NBER) |
| Monde | Boussole mondiale (actions mondiales ÷ pétrole, or ÷ obligations mondiales) · prix mondiaux : pétrole, or, cuivre, cuivre ÷ or, dollar |
| Asie-Pacifique | Japon, Chine, Inde, Corée du Sud, Australie, Indonésie |
| Amériques | États-Unis (avec le cycle américain : écart de taux 10 ans − 2 ans, VIX, Fed, inflation anticipée, taux réel, M2, chômage), Canada, Brésil, Mexique |
| Europe | Allemagne, France, Italie, Royaume-Uni |
| Pour chaque pays | **Bilan de santé économique** (note sur 100 et jauge vert / orange / rouge pour 10 indicateurs) · **Prix de l'immobilier résidentiel** (BRI) · **Quatre quadrants** (sa position et son parcours) · bourse en monnaie locale et en euros · **règle croissance** et **règle inflation** (écart à la moyenne, en aires bleues et rouges) · inflation et taux à 10 ans · change · monnaie selon le **Big Mac** · **portefeuille permanent** en monnaie locale (25 % actions, or, obligations, liquidités) face aux actions seules · indicateur avancé de l'OCDE |
| Cryptomonnaies | Bitcoin, Ethereum et Solana en euros : valeurs du jour, performance sur 1, 3 et 5 ans, perte maximale, recul depuis le plus haut, volatilité sur 3 mois · **prix d'un bitcoin en onces d'or** · **bitcoin, or et taux 10 ans américain** sur un même graphique (taux sur l'axe de droite) · corrélation du bitcoin avec les actions américaines, l'or et le taux 10 ans américain |
| Hypercroissance | Les 8 secteurs de ta liste (IA, robots, métaux, spatial, réseau électrique, nucléaire, quantique, génomique, plus le bitcoin) : performance, recul, volatilité, corrélation avec ton portefeuille |
| Portefeuille | Performance, volatilité et pertes maximales · **effet du yen sur XJSE** (ETF non couvert : actif en yens et yen face à l’euro) · effet du rééquilibrage · **mes règles** vérifiées automatiquement · **ce que chaque poche a rapporté dans chaque régime** · **ton portefeuille sur longue période** et ses plus fortes baisses, avec le temps qu'il a fallu pour revenir · part de chaque poche · écart à l'objectif · recul depuis le plus haut · corrélations depuis le départ et sur les 26 dernières semaines |

**La règle de sécurité** : une série qui ne répond pas, ou qui n'a plus été mise à jour depuis bien plus longtemps que son rythme normal (10 jours pour une série quotidienne, 5 mois pour une mensuelle…), est **retirée des graphiques et des calculs**. Elle est listée au bas de la vue d'ensemble avec la raison, et dans la matrice d'audit (voir `AUDIT.md`). Tu ne vois donc jamais une donnée morte présentée comme actuelle.

**Les pastilles** : verte = fiable · orange = à vérifier (source de secours utilisée, donnée ancienne, variation inhabituelle, désaccord entre deux sources) · rouge = indisponible. La mention « ≈ approximation » signale une donnée qui remplace une mesure officielle absente.

## Les sources (toutes gratuites)

| Donnée | Source principale | Secours |
|---|---|---|
| Change | BCE (taux de référence) | FRED, recalculé via le dollar ; BRI |
| Pétrole | FRED (EIA) | Yahoo |
| Or, cuivre | Yahoo (contrats à terme) | FRED (cuivre mensuel) |
| Taux d'État à 10 ans | FRED (OCDE), Eurostat ; OCDE pour la Chine, le Brésil, l'Inde, l'Indonésie | OCDE, Eurostat |
| Inflation | OCDE, Eurostat, FMI (mensuelle) | FMI (annuelle) |
| Indicateurs avancés | OCDE | DBnomics |
| Bourses | Yahoo (indices) | FRED (Nikkei, S&P 500), Stooq (facultatif) |
| ETF du portefeuille | Yahoo, recherché par ISIN | dernière donnée valide |
| Taux courts | FRED (OCDE, Trésor américain), Eurostat ; taux directeurs de la BRI | — |
| Croissance, chômage, dette, solde public, balance courante | FMI, Perspectives de l'économie mondiale (API DataMapper) : années passées seulement, jamais de prévision | — |
| Cryptomonnaies | FRED (Coinbase) pour le bitcoin et l'ethereum, Coinbase pour Solana | Yahoo |
| Valorisation des devises | The Economist, indice Big Mac (GitHub), deux relevés par an ; pour l'Allemagne, la France et l'Italie : l'euro face au dollar | — |
| Immobilier résidentiel | BRI, via FRED | — |

Yahoo n'est pas une source officielle : elle sert pour les bourses et les ETF, qu'aucune source officielle ne publie gratuitement. Quand Yahoo et une source officielle donnent la même donnée, elles sont comparées.

## Sources vérifiées

Vérifiées en ligne le 15 décembre 2026, publiées et à jour :
- **FRED** : taux directeur de la Fed, inflation anticipée et taux réel à 10 ans (quotidiens), masse monétaire M2 (mensuelle), prix de l'immobilier (BRI, trimestriels) ; taux à 10 ans de la France, du Japon, de la Corée, de l'Australie, de l'Inde, de l'Allemagne, du Royaume-Uni, de la Suisse et du Canada (octobre 2026) ; Brent et dollar large (quotidiens) ; écart 10 ans - 2 ans et VIX (quotidiens) ; taux à 3 mois américain (novembre 2026) et japonais (septembre 2026) ; cuivre (octobre 2026).
- **Eurostat** : dette publique trimestrielle, solde public annuel, inflation harmonisée, taux à 10 ans et à 3 mois de la zone euro.
- **The Economist** : indice Big Mac, testé sur les vraies données.
- **OCDE** : le format des requêtes est conforme à la documentation officielle. La réponse de l'API, elle, sera vérifiée à la première mise à jour.

Écartée, car limitée à 3 ans d'historique et à rediffusion restreinte : l'écart de crédit des entreprises américaines (ICE BofA).

Écartées, car arrêtées : les séries FRED de la zone euro à 19 pays (taux à 10 ans et à 3 mois, figées en janvier 2026), et les copies FRED de l'inflation et des indicateurs avancés de l'OCDE (figées entre 2021 et 2025).

À confirmer à la première mise à jour, et retirées automatiquement si elles ne répondent pas : les bourses et les ETF (Yahoo), les taux de change (BCE), l'inflation hors Europe et les indicateurs avancés (OCDE, puis DBnomics en secours), le taux de dépôt de la BCE, le taux à 3 mois indien.

## Limites connues

- **Pas de temps réel** : une mise à jour par jour. L'inflation et les indicateurs avancés sont mensuels, publiés avec 1 à 2 mois de retard.
- **Bourses hors dividendes** : les indices avec dividendes sont sous licence payante. Le portefeuille, lui, utilise les vrais ETF, dividendes compris pour les ETF capitalisants.
- **Boussole** : la Chine, Hong Kong et Taïwan n'ont pas de point, faute de taux à 10 ans gratuit et fiable (Chine, Taïwan) ou parce que la monnaie est arrimée au dollar (Hong Kong). Leurs autres graphiques sont présents.
- **Indice obligataire reconstitué** : l'axe inflation compare l'or à un indice d'obligations à 10 ans recalculé à partir du taux (portage + effet prix, duration de 8). C'est une approximation documentée et testée.
- **Pas de PMI** (payants) : remplacés par les indicateurs avancés de l'OCDE.
- **Pas de « premium action »** (rendement des bénéfices moins taux à 10 ans) : les ratios cours/bénéfices par pays ne sont pas disponibles gratuitement.
- **Bilan de santé** : les données du FMI sont annuelles (mises à jour en avril et en octobre) ; l'année affichée est la dernière année écoulée, parfois encore une estimation du FMI. Les seuils sont des repères usuels (60 % de dette, 3 % de déficit, inflation de 1 à 3 %…), plus souples pour les pays émergents : ils se règlent dans `config/sante.yaml`.
- **Portefeuille permanent par pays** : actions hors dividendes et obligations reconstituées, donc une approximation prudente.
- Les formats des sources changent de temps en temps : compte une ou deux réparations par an (voir plus bas).

---

## Installation (environ une heure, une seule fois)

Tu n'as rien à installer sur ton ordinateur : tout se passe sur le site de GitHub.

### 1. Créer un compte GitHub
Va sur github.com, puis *Sign up*. L'offre gratuite suffit.

### 2. Créer le dépôt
1. En haut à droite : **+** puis **New repository**.
2. Nom : `tableau-de-bord` (ou ce que tu veux).
3. Choisis **Public**. C'est nécessaire pour la page gratuite ; voir plus bas l'option privée.
4. Clique sur **Create repository**.

### 3. Déposer les fichiers
1. Décompresse le fichier `tableau-de-bord.zip` sur ton ordinateur.
2. Dans le dépôt vide, clique sur le lien **uploading an existing file**.
3. Fais glisser **le contenu** du dossier décompressé dans la fenêtre : les dossiers `config`, `src`, `templates`, `tests`, `assets`, `.github` et les fichiers. Avec Chrome ou Edge, le glisser-déposer garde les dossiers.
4. Vérifie que le dossier **`.github`** est bien présent. Il est parfois caché sur Mac (Cmd + Maj + . pour l'afficher) ou sur Windows (Affichage, puis Éléments masqués).
5. Clique sur **Commit changes**.

### 4. Activer la page
1. Dans le dépôt : **Settings**, puis **Pages** (menu de gauche).
2. Dans *Build and deployment*, *Source* : choisis **GitHub Actions**.

### 5. Lancer la première mise à jour
1. Onglet **Actions**. Si GitHub demande d'autoriser les workflows, accepte.
2. Clique sur **Mise à jour du tableau de bord**, puis **Run workflow**, puis **Run workflow**.
3. Attends 3 à 5 minutes que la ligne devienne verte.
4. L'adresse de ta page apparaît dans le résultat (*deploy*), et dans Settings, puis Pages. Elle ressemble à `https://ton-nom.github.io/tableau-de-bord/`. Ajoute-la aux favoris de ton téléphone et de ton ordinateur.

Ensuite, tout est automatique : la page se met à jour chaque matin.

### 6. Lire le premier rapport
Sur la page, section **Fiabilité** : toutes les pastilles rouges ou orange y sont listées avec la raison. Pour le détail technique, ouvre la dernière exécution dans l'onglet **Actions**, puis l'étape *Récupérer, contrôler, construire* : chaque série y a une ligne (`ok` ou `!!`). Si des lignes affichent `!!`, copie ce journal et donne-le à une IA ou à un développeur (voir « Si quelque chose casse »).

---

## Modifier ton portefeuille

Ouvre `config/portefeuille.yaml` sur GitHub, clique sur le crayon ✏️, modifie, puis *Commit changes*. La page se reconstruit seule.

- `isin` : l'identifiant de l'ETF, inscrit sur sa fiche.
- `part` : sa part en %. Le total doit faire 100.
- `ticker` : laisse vide. Remplis-le seulement si la page de fiabilité montre que Yahoo a choisi une mauvaise cotation (par exemple `IGLN.L` ou `PPFB.DE`).
- `debut` : date de départ de la simulation (base 100).

Le fichier ne contient jamais de montants en euros : seulement des pourcentages.

## Tes règles

`config/regles.yaml` contient tes règles d'investissement, écrites à froid. Le tableau de bord vérifie celles qui sont mesurables (dates de rééquilibrage, écart maximal d'une poche, poche maximale) et affiche les autres pour mémoire. Ajoute ou modifie une ligne comme pour les autres fichiers.

## Le bilan de santé de chaque pays

En tête de chaque fiche pays : une **note sur 100** et un état (Solide ≥ 75, Correcte ≥ 55, Fragile ≥ 35, Préoccupante en dessous), puis une jauge par indicateur, avec le niveau (bien / moyen / mauvais), les seuils et pourquoi l'indicateur compte. Bien = 2 points, moyen = 1, mauvais = 0 ; la note est la part des points obtenus sur les indicateurs disponibles (au moins 5).

| Indicateur | Source | Bien (pays avancé) | Bien (pays émergent) |
|---|---|---|---|
| Croissance du PIB | FMI | > 1,5 % | > 4 % |
| Inflation | mensuelle (Eurostat, OCDE, FMI), FMI annuel en secours | 1 à 3 % | 1 à 4 % |
| Chômage | FMI | < 5 % | < 5 % |
| Dette publique | FMI | < 60 % du PIB | < 50 % du PIB |
| Solde public | FMI | > −3 % du PIB | > −3 % du PIB |
| Balance courante | FMI | > −2 % du PIB | > −2 % du PIB |
| Taux réel à long terme | taux d'État − inflation | −1 à 3 points | −1 à 4 points |
| Monnaie sur 1 an | face à l'euro (l'euro face au dollar) | > −5 % | > −5 % |
| Indicateur avancé | OCDE | > 100 et en hausse | > 100 et en hausse |
| Cadran de Charles Gave | boussole | boom déflationniste | boom déflationniste |

Tous les seuils, les noms des états et le nombre minimal d'indicateurs se règlent dans `config/sante.yaml`. Un indicateur sans donnée sûre et à jour n'est pas compté (il est listé sous la fiche).

## Fiches pays : la même disposition partout

Chaque fiche pays a les mêmes cases, dans le même ordre : bilan de santé, **évolutions** (1 semaine, 1 mois, 1 an, 5 ans), quadrants, bourse, règle croissance, règle inflation, inflation et taux, monnaie, Big Mac, portefeuille permanent, immobilier, indicateur avancé. Quand une donnée manque, la case reste à sa place et dit pourquoi (pas de source gratuite, ou source retirée par la règle de sécurité).

## Audit des données

`AUDIT.md` décrit ce qui est couvert pour chaque pays, le rythme de mise à jour et les risques restants. À chaque mise à jour, la **matrice d'audit réelle** (pays × indicateur, avec la date de la dernière donnée) s'affiche sur la page de l'exécution GitHub (onglet *Actions* → dernière exécution → *Summary*).

## Données supprimées faute de source fiable

Voir `AUDIT.md`, section 4 : pages Russie, Thaïlande, Malaisie, Philippines, Vietnam et Bangladesh ; secours qui étaient d'autres indices (Chine, Inde, zone euro) ; secours du cuivre. Un test empêche de les remettre par erreur.

## Clé du FMI (facultative, gratuite)

L'API du FMI sert de secours à l'inflation du Mexique et de l'Indonésie. Si la matrice d'audit montre ces sources en échec avec une erreur d'autorisation (401), crée une clé gratuite sur le portail de l'API du FMI, puis ajoute-la sur GitHub comme secret `IMF_SDMX_KEY` (même chemin que pour Stooq ci-dessous).

## Secours Stooq (facultatif, gratuit)

Si Yahoo ne répond plus, Stooq prend le relais pour six grandes bourses (États-Unis, Allemagne, France, Royaume-Uni, Japon, Corée). Depuis mars 2026, Stooq demande une clé gratuite :
1. ouvre `https://stooq.com/q/d/?s=^spx&get_apikey`, recopie le code affiché (captcha) ;
2. copie la valeur `apikey=…` du lien de téléchargement en bas de page ;
3. sur GitHub : *Settings* → *Secrets and variables* → *Actions* → *New repository secret*, nom `STOOQ_APIKEY`, valeur = la clé.
Sans clé, ce secours est simplement ignoré, sans alerte.

## ETF non couvert contre le change

Dans `config/portefeuille.yaml`, une poche avec `devise_exposition: jpy` et `couverture: non` (c'est le cas de XJSE) ajoute deux graphiques au portefeuille : l'ETF en euros, l'actif seul en yens et le yen face à l'euro (base 100 au départ), puis le yen face à l'euro sur longue période avec ta période de détention.

## Ajouter une zone ou une donnée

- **Une donnée** : ajoute une ligne dans `config/series.yaml`, sur le modèle des autres. Tout est expliqué en tête du fichier.
- **Une zone** (Amérique latine, Afrique…) : ajoute ses séries dans `series.yaml` (bourse, change, taux, inflation), puis un bloc dans `config/zones.yaml`.
- **Les réglages** de la boussole et des contrôles sont dans `config/reglages.yaml`.
- **Boussole mondiale et par pays (règle de Charles Gave)** : 14 pays, tous avec une fiche complète, + un point **Monde**.
  - Pays : Japon, Chine, Inde, Corée du Sud, Australie, Indonésie, États-Unis, Canada, Brésil, Mexique, Allemagne, France,
    Italie, Royaume-Uni (`config/zones.yaml`).
  - Retirés faute de données fiables et récentes gratuites (voir `AUDIT.md`) : Russie, Thaïlande, Malaisie, Philippines, Vietnam, Bangladesh.
  - Monde : bourses suivies pondérées (poids fixes proches du MSCI ACWI) ÷ Brent ; or ÷ obligations d'État reconstituées,
    pondérées par la taille des marchés. Poids renormalisés si un pays manque.
  - Taux d'État à 10 ans : FRED/OCDE et Eurostat pour les pays de l'OCDE ; OCDE pour la Chine, le Brésil, l'Inde et l'Indonésie.
  - Si une source tombe, le point du pays disparaît (règle de sécurité) et il est listé « sans point ».
- **Les idées** : cadrans, ratios, rééquilibrage, jauges. Elles ne dépendent d'aucune mode.
- **L'affichage** : la bibliothèque de graphiques et la carte sont incluses dans le projet. Aucun site extérieur n'est nécessaire pour afficher la page.
- **Les versions** des bibliothèques Python sont figées. Une mise à jour de pandas ou de yfinance ne peut donc pas casser le tableau de bord par surprise.
- **La règle de sécurité** : une source qui disparaît retire seulement ses graphiques, le reste continue de fonctionner.
- **Chaque source est une petite fonction isolée** dans `src/tdb/sources.py`. Une réparation prend quelques minutes, et ce guide explique comment la faire faire par une IA.

Ce que personne ne peut garantir sur 10 ans :
- qu'une source gratuite le restera (Yahoo surtout) ;
- que GitHub gardera son offre gratuite identique.

Compte une ou deux petites réparations par an, et accepte les propositions de mise à jour de Dependabot.

## Options d'hébergement

**A. Dépôt public + GitHub Pages (par défaut)** : le plus simple, gratuit. La page n'est pas référencée par les moteurs de recherche, mais toute personne qui a l'adresse peut la voir. Elle ne contient aucune donnée personnelle, seulement des données de marché et les pourcentages de tes poches.

**B. Dépôt privé + page protégée par un identifiant** : rien n'est visible publiquement. GitHub Pages n'est pas gratuit pour un dépôt privé. On passe alors par Cloudflare Pages, avec Cloudflare Access pour la connexion ; les deux ont une offre gratuite, à vérifier au moment de l'installation. Ça demande environ 30 minutes de plus.

**C. Ton ordinateur toujours allumé** : rien ne sort de chez toi.
```
pip install -r requirements.txt
PYTHONPATH=src python -m tdb mettre-a-jour      # à planifier chaque jour (cron, ou le Planificateur de tâches sous Windows)
python -m http.server 8000 --directory site     # la page est alors sur http://adresse-de-l-ordinateur:8000
```

## Commandes (pour un développeur)

```
PYTHONPATH=src python -m tdb mettre-a-jour   # récupère, contrôle, construit site/index.html
PYTHONPATH=src python -m tdb construire      # reconstruit la page depuis les dernières données
PYTHONPATH=src python -m tdb demo            # page avec données simulées, sans réseau
PYTHONPATH=src python -m tdb diagnostic      # teste chaque source et liste les problèmes
python -m pytest -q tests                    # tests des calculs et des formats de sources
```

La page générée existe aussi en un seul fichier, `site/tableau-de-bord-autonome.html`, à ouvrir sans connexion.

## Structure

```
config/        ce que tu peux modifier : séries, zones, portefeuille, réglages
src/tdb/       sources.py (une fonction par source) · donnees.py (secours, dernière donnée valide)
               controles.py (pastilles) · calculs.py (boussole, ratios, portefeuille) · page.py
templates/     la page (HTML + graphiques ECharts)
assets/        ECharts et la carte du monde, inclus localement : aucune dépendance à un site externe
tests/         tests des calculs et des formats
.github/       la mise à jour automatique quotidienne
```

*Outil personnel et pédagogique. Ce n'est pas un conseil en investissement. Les performances passées ne préjugent pas des performances futures.*
