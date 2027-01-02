# Investment Dashboard RekoCorp

[![Relevé automatique](https://github.com/RekoCorp/investment-dashboard/actions/workflows/mise-a-jour.yml/badge.svg)](https://github.com/RekoCorp/investment-dashboard/actions/workflows/mise-a-jour.yml)
[![Page en ligne](https://img.shields.io/badge/page-en%20ligne-2f6fdf)](https://rekocorp.github.io/investment-dashboard/)
![Python 3.13](https://img.shields.io/badge/python-3.13-1e9e4a)
![Sources gratuites](https://img.shields.io/badge/sources-gratuites%20et%20publiques-e8b400)

Un tableau de bord d'investissement de long terme, gratuit, qui se met à jour tout seul. Il lit les marchés et les statistiques officielles 4 fois par jour et n'en garde que les faits utiles sur 10 à 15 ans. Il ne fait **aucune prévision** : il mesure, il compare, il signale.

Trois principes :
- **Des faits, pas des opinions** : des prix de marché et des statistiques publiques. Chaque chiffre affiche sa source, sa date et son rythme de publication.
- **Le long terme, pas le bruit** : les signaux comparent une moyenne sur 1 an à une moyenne sur 7 ans. Une séance agitée ne change rien.
- **Fiable ou absent** : une donnée qui n'est plus à jour est retirée automatiquement, au lieu d'être affichée comme actuelle.

Page publique : https://rekocorp.github.io/investment-dashboard/

**Sur Android** : ouvrez la page dans Chrome. À la première visite, un bandeau propose « Ajouter » : le tableau de bord rejoint l'écran d'accueil et s'ouvre directement, en plein écran, comme une application. Un appui long sur l'icône mène droit au Portefeuille, à la Vue d'ensemble ou aux Cryptomonnaies. « Plus tard » repropose l'installation 14 jours après. Hors connexion, la dernière page vue reste lisible. Sur iPhone : Partager, puis « Sur l'écran d'accueil ».

---

## Ce qu'il affiche

| Partie | Contenu |
|---|---|
| **Vue d'ensemble** | **Mon portefeuille, hors inflation**, tout en haut : sur les 30 derniers jours, depuis le 1er janvier et depuis le début. Le chiffre principal est le gain de pouvoir d'achat ; la performance brute (avec l'inflation) est en gris dessous. Sous chaque période, ses poches : sa performance et son **apport** en points (poids de la veille × variation du jour, jour après jour, rééquilibrages compris) ; les apports s'additionnent exactement à la performance brute. Ce qui a changé : changements de cadran sur le dernier mois. **Les cadrans** : la boussole de tous les pays (onglet « Tout » par défaut), avec à côté ce que chaque cadran favorise, les pays qui y sont et la poche du portefeuille qui y correspond. **Classements** : pays par note de santé, avec leur taux d'État à 10 ans ; monnaies les plus robustes. **Baromètre de l'énergie** : le pétrole est-il cher ? Le cours du Brent du jour situé dans son histoire depuis 1987, en dollars d'aujourd'hui et en or, avec l'historique du Brent et du WTI en graphique. Carte du monde et historique des régimes. |
| **Monde** | Règle croissance et règle inflation mondiales, côte à côte. Actions mondiales en onces d'or et valeurs d'efficacité ÷ valeurs de rareté, côte à côte. |
| **Pays** | Un pays à la fois, au choix parmi 18 (la France par défaut). Asie-Pacifique : Japon, Chine, Inde, Corée du Sud, Australie. Amériques : États-Unis, Canada, Mexique. Europe : Allemagne, France, Italie, Espagne, Suisse, Royaume-Uni, Pays-Bas, Norvège, Suède, Finlande. Pour chacun : bilan de santé, règle croissance, règle inflation, la bourse en onces d'or, actions ÷ obligations d'État. |
| **Cryptomonnaies** | Capitalisation de tous les bitcoins minés · capitalisation totale des cryptomonnaies · bitcoin, ethereum et solana en dollars · deux planchers de long terme (moyenne sur 200 semaines, prix réalisé) · bitcoin face à la M2 américaine · bitcoin face à la tech américaine (Nasdaq 100, base 100, avec les performances sur 1, 5 et 10 ans) |
| **Hypercroissance** | 8 secteurs (IA, robots, métaux, spatial, réseau électrique, nucléaire, quantique, génomique) et le cuivre : 1 semaine, 1 mois, 1 an, 3 ans |
| **Portefeuille** | Tableau **année par année**, la plus récente en haut, avec « depuis le début » en dernière ligne (une ligne s'ajoute seule chaque 1er janvier, même bourses fermées : la nouvelle année part de 0 % à la dernière clôture) : performance, inflation du pays choisi, performance hors inflation · **année en cours**, base 100 au 31 décembre et remise à 100 chaque 1er janvier : rééquilibré, jamais rééquilibré, chaque poche, volatilité et pertes maximales · graphique de l'année face aux 5 ETF les plus détenus au monde · vérification automatique des règles d'investissement |

Couleurs des cadrans, partout dans la page : **récession inflationniste en rouge**, **boom inflationniste en jaune**, **boom déflationniste en vert**, **récession déflationniste en bleu**.

### La méthode des cadrans

Deux ratios de prix de marché placent chaque économie dans l'un des quatre cadrans :
- **Croissance** : actions ÷ énergie (pétrole Brent). Si les actions battent l'énergie, l'économie transforme efficacement la ressource en valeur.
- **Inflation** : or ÷ obligations d'État (coupons réinvestis). Si l'or bat les obligations, la monnaie se déprécie.

Pour chaque ratio, la moyenne sur 1 an est comparée à la moyenne sur 7 ans. Le cadran change seulement quand ces deux moyennes se croisent : c'est le filtre anti-bruit.

Dans la grille des cadrans, la colonne de gauche (décroissance : les récessions) est la **partie antifragile**, celle des placements qui tiennent quand l'économie se contracte. La colonne de droite (croissance : les booms) est la **partie fragile**, celle des placements qui ont besoin de la croissance.

| Cadran | Ce qu'il favorise (`config/reglages.yaml`) | Calculé à chaque relevé |
|---|---|---|
| Récession inflationniste | Énergie ; liquidités dans la monnaie la plus forte | La monnaie la plus robuste du moment |
| Boom inflationniste | Réserve de valeur : l'or, ou le bitcoin s'il résiste à l'informatique quantique | — |
| Récession déflationniste | Obligations d'un État sérieux ; mieux encore si sa monnaie est sous-évaluée | Les 3 pays les mieux notés ; parmi les 5 premiers, ceux dont la monnaie est sous-évaluée selon l'indice Big Mac |
| Boom déflationniste | Valeurs de croissance : actions, ETF actions | — |

### Le baromètre de l'énergie

L'économie, c'est de l'énergie transformée, et cette énergie reste d'abord le pétrole. Le baromètre compare le cours du Brent du jour à toutes les moyennes mensuelles depuis 1987, exprimées en dollars d'aujourd'hui grâce à l'indice des prix américain. Sous le 25e centile de cette histoire, le pétrole est bon marché ; jusqu'au 75e, il est dans la normale ; jusqu'au 90e, il est cher ; au-delà, très cher. Une seconde mesure, indépendante de l'inflation, dit combien de barils achète une once d'or. Sources : EIA et FMI (prix mensuels), BLS et Réserve fédérale (indice des prix), cours du jour du Brent.

### Le bilan de santé de chaque pays

Chaque indicateur compté vaut 2 points s'il est « bien », 1 s'il est « moyen » et 0 s'il est « mauvais ». La note sur 100 est la part des points obtenus sur les indicateurs disponibles. Les seuils diffèrent pour les pays avancés et les pays émergents ; ils se règlent dans `config/sante.yaml` (liste `affiches`).

| | Indicateurs |
|---|---|
| **Comptés dans la note** | croissance réelle par habitant sur 10 ans · chômage · inflation · taux réel à 10 ans · trappe à dette r − g · dette ÷ recettes de l'État · solde primaire · poids de l'État · balance courante · autosuffisance énergétique · excès de crédit privé (BRI) · dépendants pour 100 actifs · stabilité politique · antifragilité des obligations d'État |
| **Affichés sans compter** | dette publique ÷ PIB · cadran du pays · écart de taux face à l'Allemagne (zone euro seulement) |

Tous les pays sont notés sur **les mêmes indicateurs**. Un indicateur qui n'existe que pour certains pays (l'écart de taux face à l'Allemagne) est affiché sans compter. Si une donnée manque, faute de source sûre et à jour, la note est calculée sur les autres indicateurs et signalée « partielle » (astérisque dans le classement, détail au survol et sur la fiche du pays).

### Les monnaies les plus robustes

Le classement est calculé à chaque relevé, sans aucune saisie à la main. Chaque monnaie est classée sur 3 critères : l'inflation, le taux réel (taux à 10 ans moins inflation) et la balance courante en % du PIB. Son rang final est la moyenne de ces rangs. L'indice Big Mac est affiché pour information et ne compte pas. Pour l'euro, chaque critère est la moyenne des pays de la zone euro suivis. Chaque chiffre a sa pastille de fiabilité ; au survol, on voit sa période, son rythme de publication et sa source.

Limite : le classement ne mesure pas la libre circulation des capitaux. Une monnaie dont le change est contrôlé, comme le yuan, peut donc être bien classée.

### Les chiffres du bitcoin

- **Bitcoins minés** : la règle du protocole est appliquée à la hauteur actuelle de la chaîne (50 BTC par bloc au départ, divisés par deux tous les 210 000 blocs). La hauteur est lue chez Blockchain.com, puis chez mempool.space en secours.
- **Capitalisation du bitcoin** : bitcoins minés × dernier cours.
- **Capitalisation totale des cryptomonnaies** : jetons en circulation seulement, sans ceux qui restent à émettre (CoinGecko, puis CoinPaprika en secours), affichée à la valeur du jour.

---

## Les sources (toutes gratuites)

| Donnée | Source principale | Secours |
|---|---|---|
| Change | BCE (cours de référence) | FRED, BRI |
| Taux d'État à 10 ans | Trésor américain, ministère des Finances du Japon, Banques d'Angleterre, du Canada et d'Australie, Eurostat, OCDE, CNBC (cours du jour) | FRED, OCDE, Eurostat, Bundesbank, DBnomics |
| Inflation | Instituts nationaux (BLS, ONS, ABS, Statistique Canada, e-Stat), Eurostat, OCDE | FMI, DBnomics, OCDE, FRED |
| Bourses, ETF, or, pétrole Brent, cuivre | Yahoo | CNBC, Stooq, FRED, Gold API, EIA |
| Données budgétaires, chômage, croissance | FMI : années passées seulement, jamais de prévision | deuxième adresse du FMI (API SDMX) |
| Indice des prix du pays du portefeuille (niveau) | Eurostat (indice harmonisé, base 2025, puis 2015) | Eurostat (variations mensuelles chaînées), BLS pour les États-Unis, OCDE, DBnomics, FRED |
| ETF de comparaison (VOO, VTI, QQQ, IWDA, VWCE) | Yahoo, dividendes réinvestis | CNBC (les 5) |
| Démographie, stabilité politique | Banque mondiale | DBnomics (démographie) |
| Crédit privé | BRI (API v2, puis v1) | DBnomics |
| Énergie | Energy Institute, via Our World in Data | deuxième adresse de la même publication |
| Indice Big Mac | The Economist (données publiées sur GitHub) | — |
| Masse monétaire M2 américaine | Réserve fédérale (H.6) | FRED |
| Pétrole Brent, moyennes mensuelles depuis 1987 | EIA (via FRED) | FMI (via DBnomics et FRED) |
| Indice des prix américain (niveau) | BLS (via FRED) | BLS (API officielle) |
| Crypto : cours | Yahoo, Coinbase | Coinbase, Yahoo, FRED |
| Crypto : chaîne du bitcoin | BGeometrics (MVRV, pour le prix réalisé), Blockchain.com (hauteur) | mempool.space (hauteur) |
| Tech américaine (Nasdaq 100), face au bitcoin | Yahoo (ETF QQQ, dividendes réinvestis) | CNBC, FRED (indice) |
| Crypto : capitalisation totale | CoinGecko | CoinPaprika |

Quand une source tombe, la suivante prend le relais. Quand elle répond mais a plus d'un jour ouvré de retard (Yahoo fige parfois les ETF européens), les jours manquants sont repris d'une seconde source et ramenés au même niveau, à condition que les deux sources évoluent ensemble à 0,5 % près sur les 20 derniers jours. Si toutes échouent, la dernière valeur valide est gardée, avec une pastille orange, jusqu'à ce qu'elle devienne trop ancienne : elle est alors retirée.

---

## Fiabilité : ce qui est contrôlé à chaque relevé

1. **Règle de sécurité** : chaque rythme de publication a une fraîcheur exigée (`config/reglages.yaml`, `controles`). Au-delà, la pastille passe à l'orange. Plus tard encore, la série est retirée des graphiques et des calculs, et listée en bas de la vue d'ensemble avec la raison.
2. **Pastilles** : verte = fiable · orange = à vérifier (secours utilisé, variation inhabituelle, désaccord entre deux sources) · rouge = retirée. Chaque graphique, tableau, case et ligne de variation porte l'état réel des séries qu'il utilise ; aucune pastille n'est écrite en dur (un test le vérifie). Une variation inhabituelle reste signalée tant qu'elle est récente (14 jours pour une série quotidienne, 75 pour une mensuelle), puis devient de l'histoire.
3. **Tests automatiques** (`tests/`, 118 tests, à date fixe : mêmes résultats chaque jour ; tout le projet est aussi rejoué à 7 dates critiques du calendrier) : calculs, formats des sources, page. Si un test échoue, rien n'est publié.
4. **Vérificateur indépendant** (`scripts/verifier.py`) : environ 1 650 résultats sont recalculés par une autre méthode. Cela couvre les cadrans, les notes de santé, r − g, les écarts de taux, les classements, les bitcoins minés et la capitalisation, le baromètre de l'énergie (rang, cours, date, Brent mensuel recoupé avec les cours quotidiens), le graphique bitcoin face à la tech américaine (base 100, dernier point, performance sur 1 an) et le portefeuille : année en cours rééquilibrée et jamais rééquilibrée, chaque poche, 30 derniers jours, performance et apport de chaque poche sur les trois périodes, enchaînement des années, calcul hors inflation, chaque ETF de comparaison. Le vérificateur contrôle aussi des bornes de plausibilité et repère les ruptures de niveau. **Un seul écart bloque la publication** : la page précédente reste en ligne, et le journal dit quel chiffre pose problème.
5. **Contrôle des secours** (`scripts/secours.py`) : chaque source de secours est testée à chaque relevé, pour savoir avant la panne si elle fonctionne.
6. **Contrôle dans un vrai navigateur** (`scripts/controle_page.py`) : la page est ouverte sur ordinateur et sur téléphone. Rien n'est publié en cas d'erreur JavaScript, de case vide, de page sans graphique ou de mise en page écrasée.
7. **Relevé complet** : le journal de chaque exécution liste les dernières valeurs (lignes `VAL`, `CADRAN`, `PAYS`, `MONNAIE`, `PORTEFEUILLE`, `SUIVI`…), pour les comparer à des sources indépendantes.

---

## Mise en route

### Option A : GitHub + cron-job.org (gratuit, sans serveur, recommandé)

GitHub fait tourner le relevé et publie la page. cron-job.org lance le relevé aux heures choisies, car les tâches planifiées de GitHub sont souvent en retard ou sautées.

1. **Copier le dépôt** : ouvrez ce dépôt sur GitHub et cliquez sur **Fork**. La copie doit être publique pour que GitHub Pages soit gratuit. La page ne contient que des données de marché et les pourcentages des poches, jamais de montants.
2. **Activer les Actions** : onglet **Actions** de votre copie, puis « I understand my workflows, go ahead and enable them ».
3. **Activer la page** : **Settings → Pages → Build and deployment → Source : GitHub Actions**.
4. **Ajouter la clé FRED (recommandée, gratuite)** :
   - créez-la sur https://fred.stlouisfed.org/docs/api/api_key.html ;
   - puis **Settings → Secrets and variables → Actions → New repository secret**, nom `FRED_API_KEY`.

   FRED sert de secours à une quarantaine de séries. Sans clé, ses fichiers publics répondent mal depuis GitHub, et ces secours ne servent à rien.
5. **Premier relevé** : **Actions → Investment Dashboard RekoCorp → Run workflow**, branche `main`. Comptez 15 à 25 minutes. La page est ensuite publiée sur `https://<votre-compte>.github.io/<nom-du-dépôt>/`.
6. **Créer un jeton GitHub limité** : **Settings (du compte) → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**.
   - Repository access : *Only select repositories*, votre copie seulement.
   - Permissions : *Actions : Read and write*, rien d'autre.
   - Expiration : à votre choix. Avec une date, il faudra le renouveler avant, sinon les relevés s'arrêtent.
   - Ce jeton ne doit aller que dans l'en-tête de cron-job.org, nulle part ailleurs.
7. **Programmer les relevés sur cron-job.org** (compte gratuit) → **Create cronjob** :
   - URL : `https://api.github.com/repos/<votre-compte>/<nom-du-dépôt>/actions/workflows/mise-a-jour.yml/dispatches`
   - Exécution : chaque jour à **6 h, 11 h, 16 h et 19 h**, fuseau **Europe/Paris**.
   - Onglet **Advanced** :
     - méthode : **POST** ;
     - en-têtes : `Accept: application/vnd.github+json` et `Authorization: Bearer <votre jeton>` ;
     - corps : `{"ref":"main"}`.
   - Cochez « Notify on failure » si vous voulez un e-mail en cas d'échec.
   - Lancez un essai avec **Test run** : une réponse **204 No Content** signifie que c'est réussi.
8. **Si vous changez les heures**, reportez-les dans `config/reglages.yaml` (`releves_paris`). La page les affiche, et le rattrapage s'en sert : toutes les 30 minutes, GitHub vérifie qu'aucun relevé prévu n'a été manqué et le relance si besoin.

Clés facultatives, au même endroit : `STOOQ_APIKEY` (un secours de plus pour quelques bourses), `IMF_SDMX_KEY` (seulement si le FMI se met à exiger une clé).

**Ce qui se passe ensuite, sans rien faire** :
- 4 relevés par jour, avec rattrapage automatique d'un relevé manqué ;
- tests, vérification, contrôle des secours et contrôle de la page à chaque relevé ;
- publication seulement si les tests, le vérificateur et le contrôle de la page sont bons : sinon, la page précédente reste en ligne (le relevé apparaît en rouge dans l'onglet Actions) ;
- 3 tentatives de publication si GitHub Pages a un raté ;
- les dernières données valides sont gardées d'un relevé à l'autre ;
- Dependabot propose chaque mois la mise à jour des actions GitHub. Acceptez ces propositions : GitHub retire régulièrement les anciennes versions.

**Suivre un relevé** : onglet **Actions**, puis le dernier passage. La fin du journal donne le bilan : séries fiables, à vérifier et retirées ; contrôles conformes et écarts ; secours opérationnels.

### Option B : votre propre serveur (indépendant de GitHub)

Il faut un petit serveur Linux : un VPS à quelques euros par mois, un mini-PC ou un Raspberry Pi 4 ou 5. Système : **Debian 12 ou plus récent, ou Ubuntu 24.04 ou plus récent** (Python 3.11 au minimum). Le serveur fait tout seul :
- les relevés à 6 h, 11 h, 16 h et 19 h, heure de Paris (minuterie systemd, qui rattrape un relevé manqué après une coupure) ;
- la publication de la page avec Caddy, qui gère seul le certificat HTTPS si vous avez un nom de domaine.

```bash
# en root, sur le serveur
apt-get install -y git
git clone https://github.com/RekoCorp/investment-dashboard.git /opt/investment-dashboard
bash /opt/investment-dashboard/deploiement/serveur/installer.sh mon-domaine.fr   # ou sans argument : accès par l'adresse IP
```

- Suivre un relevé : `journalctl -u investment-dashboard -n 100`.
- Lancer un relevé à la main : `systemctl start investment-dashboard`.
- Mettre à jour le logiciel : relancez `installer.sh`.
- Clés facultatives : une par ligne dans `/etc/investment-dashboard.env` (ex. `FRED_API_KEY=...`).
- Les dernières données valides sont gardées dans `/opt/investment-dashboard/data`.

Sur un simple ordinateur :
```bash
pip install -r requirements.txt
PYTHONPATH=src python -m tdb mettre-a-jour          # à planifier (cron, Planificateur de tâches)
python -m http.server 8000 --directory site         # page sur http://localhost:8000
```
La page existe aussi en un seul fichier, qu'on peut ouvrir sans connexion : `site/tableau-de-bord-autonome.html`.

---

## Suivre son propre portefeuille

Tout se règle dans `config/portefeuille.yaml`, sans toucher au code :

```yaml
nom: Mon portefeuille
debut: 2025-01-01            # le jour où ce portefeuille a commencé
reequilibrage_mois: [4, 10]  # les mois où l'on revient aux parts d'origine
inflation_pays: fr           # le pays dont l'inflation sert au calcul « hors inflation » (fr, de, us, gb, ch, jp…)
poches:                      # ses ETF : nom, isin, ticker Yahoo, part en % (les parts font 100)
  - {nom: Or physique (XGDU), isin: DE000A2T0VU5, ticker: XGDU.DE, part: 25, zone: monde}
comparaison:                 # les ETF de référence : ticker Yahoo, devise de cotation, symbole CNBC (secours)
  - {nom: "S&P 500 (Vanguard VOO)", ticker: VOO, devise: USD, cnbc: VOO}
```

- **Année par année** : chaque année civile depuis `debut` a sa ligne, et l'année en cours repart de 0 % à la clôture du 31 décembre. Le 1er janvier, une nouvelle ligne s'ajoute toute seule. Les années passées sont recalculées à l'identique à chaque relevé, à partir des cours historiques.
- **Changer de portefeuille** : modifiez les poches et mettez la nouvelle date dans `debut`. Le suivi repart de cette date.
- **Seulement des pourcentages** : aucun montant n'est demandé ni affiché.
- **Les 5 ETF de comparaison** : ce sont les plus détenus au monde, un par grand indice. VOO (S&P 500) est le n° 1 mondial ; les n° 2 et 3, IVV et SPY, suivent le même indice. S'y ajoutent VTI (marché américain entier), QQQ (Nasdaq 100), IWDA (MSCI World, n° 1 en Europe) et VWCE (FTSE All-World). Leurs cours sont corrigés des dividendes et convertis en euros au cours de la BCE.

### « Hors inflation » : quelle inflation ?

- **Hors inflation** : (1 + performance) ÷ (1 + inflation) − 1. L'inflation est celle de l'indice officiel des prix à la consommation du pays choisi (indice harmonisé d'Eurostat pour les pays européens, BLS pour les États-Unis, OCDE sinon), du dernier mois connu avant la période au dernier mois publié.
- **Limite connue de l'indice officiel** : il mesure le prix d'un panier de consommation courante. Il ne compte ni le prix de l'immobilier à l'achat, ni celui des actifs (actions, or), et ses corrections de qualité sont discutées. Beaucoup estiment donc que l'inflation « vécue » est plus forte.


## Personnaliser

| Fichier | À quoi il sert |
|---|---|
| `config/portefeuille.yaml` | Vos ETF (ISIN), leurs parts en %, la date de départ, les mois de rééquilibrage, le pays de l'inflation, les ETF de comparaison, le cadran de chaque poche. Jamais de montants. |
| `config/regles.yaml` | Vos règles d'investissement, écrites à froid. Celles qui sont mesurables sont vérifiées automatiquement. |
| `config/zones.yaml` | Les pays suivis, leur région, les poids du « Monde ». |
| `config/series.yaml` | Chaque donnée et ses sources, de la principale aux secours. |
| `config/sante.yaml` | Les indicateurs du bilan de santé, leurs seuils, ceux qui sont affichés (`affiches`). |
| `config/reglages.yaml` | Les horaires des relevés, les durées des moyennes, ce que favorise chaque cadran, la fraîcheur exigée selon le rythme de publication. |

**Ajouter un pays** : ajoutez ses séries dans `series.yaml` (bourse, change, taux à 10 ans, inflation), puis une ligne dans `zones.yaml`. Les données du FMI, de la Banque mondiale, de la BRI et de l'énergie sont ajoutées automatiquement à partir de son code pays (`iso3`).

Toute modification envoyée sur `main` relance les tests, puis un relevé complet. Si un test échoue, la page en ligne ne change pas.

---

## Commandes

```bash
PYTHONPATH=src python -m tdb mettre-a-jour   # récupère, contrôle et construit site/index.html
PYTHONPATH=src python -m tdb construire      # reconstruit la page depuis les dernières données
PYTHONPATH=src python -m tdb demo            # page avec des données simulées, sans réseau
PYTHONPATH=src python -m tdb diagnostic      # teste chaque source une par une
python scripts/verifier.py                   # recalcul indépendant (après un relevé réel)
python scripts/secours.py                    # teste les sources de secours
python -m pytest -q tests                    # tests
```

## Structure

```
config/        ce qui se règle sans programmer : séries, pays, portefeuille, seuils, horaires, cadrans
src/tdb/       sources.py (une fonction par source) · donnees.py (secours, mémoire) · controles.py (pastilles) · horloge.py (la date du jour, heure de Paris ; fixée pendant les tests)
               calculs.py (cadrans, classements, crypto, portefeuille) · sante.py (bilan des pays) · page.py
templates/     la page (HTML et graphiques ECharts)
assets/        ECharts et la carte du monde, inclus : aucun site extérieur n'est nécessaire pour afficher la page
               appli/ : icônes, manifeste et service worker de l'application installable
scripts/       vérificateur, contrôle des secours, contrôle dans un navigateur, rattrapage des relevés
deploiement/   installation sur un serveur (systemd, Caddy)
tests/         tests des calculs, des formats de sources et de la page
AUDIT.md       fiabilité aujourd'hui : couverture par pays, fraîcheur exigée, contrôles, limites connues
CHANGELOG.md   journal des changements, du plus récent au plus ancien
.derniere-execution   trace mensuelle écrite par le relevé : GitHub suspend les tâches planifiées d'un dépôt inactif 60 jours
```

## Durabilité

Les versions des bibliothèques sont figées (`requirements.txt`) : une mise à jour extérieure ne peut pas casser le tableau de bord par surprise. Chaque source est une petite fonction isolée. Une source qui disparaît ne retire que ses propres chiffres, et ses secours prennent le relais. Personne ne peut garantir qu'une source gratuite le restera : comptez une ou deux petites réparations par an. Le contrôle des secours et les pastilles orange le signalent à l'avance.

---

*Données : FMI, Banque mondiale (CC BY 4.0), BRI, OCDE, Eurostat, BCE, Réserve fédérale, instituts statistiques nationaux, Energy Institute et Our World in Data (CC BY 4.0), The Economist (indice Big Mac), BGeometrics, mempool.space, Blockchain.com, CoinGecko, CoinPaprika, Coinbase, Yahoo et CNBC (cours de marché).*

*Outil personnel. Ce n'est pas un conseil en investissement. Les performances passées ne préjugent pas des performances futures.*
