# Investment Dashboard RekoCorp

Un tableau de bord d'investissement de long terme, gratuit et mis à jour automatiquement. Il lit chaque jour ce que disent les marchés et les statistiques officielles, et n'en garde que les faits qui comptent sur 10 à 15 ans. Il ne fait **aucune prévision** : il mesure, il compare, il signale.

Trois principes :
- **Des faits, pas des opinions** : des prix de marché et des statistiques publiques, avec leur source et leur date sous chaque graphique.
- **Le long terme, pas le bruit** : les signaux comparent une moyenne sur 1 an à une moyenne sur 7 ans. Une séance agitée ne change rien.
- **Fiable ou absent** : une donnée qui n'est plus à jour est retirée automatiquement plutôt qu'affichée comme actuelle.

Page publique du projet : https://reko-co.github.io/tableau-de-bord/

---

## Ce qu'il affiche

| Partie | Contenu |
|---|---|
| **Vue d'ensemble** | Ce qui a changé : changements de cadran sur le dernier mois, plus fortes variations sur 7 jours et sur 1 mois · valeurs clés rangées par économie (taux à 10 ans, monnaie, inflation des États-Unis, de la zone euro, de la Suisse, du Japon, de la Chine et de l'Inde ; or et pétrole) · boussole des cadrans · carte du monde · historique des régimes · comparaison de pays |
| **Monde** | Le cadran mondial (actions mondiales ÷ pétrole, or ÷ obligations d'État mondiales) · actions mondiales en onces d'or · valeurs d'efficacité ÷ valeurs de rareté (technologie ÷ énergie) |
| **14 pays** | Asie-Pacifique : Japon, Chine, Inde, Corée du Sud, Australie · Amériques : États-Unis, Canada, Mexique · Europe : Allemagne, France, Italie, Espagne, Suisse, Royaume-Uni |
| **Chaque pays** | Bilan de santé (note sur 100, plus de 20 indicateurs) · position dans les cadrans et parcours sur 12 mois · règle croissance · règle inflation · la bourse en onces d'or · actions ÷ obligations d'État |
| **En plus** | États-Unis : masse monétaire M2, vélocité de la monnaie · zone euro : M3 · Chine : dépôts en dollars à Hong Kong |
| **Cryptomonnaies** | Bitcoin, Ethereum, Solana en dollars · bitcoin face à ses deux planchers de long terme (moyenne sur 200 semaines, prix réalisé) · MVRV · puissance de calcul du réseau · bitcoin face à la M2 américaine |
| **Hypercroissance** | 8 secteurs (IA, robots, métaux, spatial, réseau électrique, nucléaire, quantique, génomique) et le cuivre |
| **Portefeuille** | Performance depuis le départ, rééquilibré ou non, volatilité, pertes maximales · vérification automatique des règles d'investissement |

### La méthode des cadrans

Deux ratios de prix de marché placent chaque économie dans l'un des quatre cadrans :
- **Axe croissance** : actions ÷ énergie (pétrole Brent). Si les actions battent l'énergie, l'économie transforme efficacement la ressource en valeur.
- **Axe inflation** : or ÷ obligations d'État (coupons réinvestis). Si l'or bat les obligations, la monnaie se déprécie.

Pour chaque ratio, la moyenne sur 1 an est comparée à la moyenne sur 7 ans. Le cadran ne change que si les moyennes se croisent : c'est le filtre anti-bruit. Les quatre cadrans sont : boom déflationniste, boom inflationniste, récession inflationniste et récession déflationniste.

### Le bilan de santé de chaque pays

Note sur 100 : chaque indicateur vaut 2 points s'il est « bien », 1 s'il est « moyen », 0 s'il est « mauvais ». La note est la part des points obtenus sur les indicateurs disponibles. Les seuils se règlent dans `config/sante.yaml`.

| Thème | Indicateurs |
|---|---|
| Activité | croissance du PIB, croissance réelle par habitant sur 10 ans, chômage, indicateur avancé de l'OCDE |
| Prix et taux | inflation, taux réel à long terme, taux court réel |
| Solvabilité de l'État | dette publique, dette ÷ recettes de l'État, solde public, solde primaire, charge d'intérêts, trappe à dette r − g, multiplicateur de la dette sur 10 ans, poids de l'État, écart de taux face à l'Allemagne (zone euro) |
| Équilibres | balance courante, monnaie sur 1 an, excès de crédit privé (BRI, seuil d'alerte de Bâle III) |
| Structure | dépendants pour 100 actifs, autosuffisance énergétique, stabilité politique, antifragilité des obligations d'État |
| Repère (hors note) | valorisation de la monnaie selon l'indice Big Mac |

---

## Les sources (toutes gratuites, sans abonnement)

| Donnée | Source principale | Secours |
|---|---|---|
| Change | BCE (cours de référence) | FRED ; Yahoo pour le dollar de Taïwan |
| Taux d'État à 10 ans | Trésor américain, ministère des Finances du Japon, Banques d'Angleterre, du Canada et d'Australie, CNBC (cours quotidiens) | OCDE, Eurostat, Bundesbank, FRED |
| Inflation | Instituts nationaux (BLS, ONS, ABS, Statistique Canada, e-Stat), Eurostat, OCDE | DBnomics, FMI |
| Bourses, ETF, or, pétrole, cuivre | Yahoo | CNBC |
| Données budgétaires et croissance | FMI (années passées seulement, jamais de prévision) | — |
| Démographie, stabilité politique | Banque mondiale | DBnomics |
| Crédit privé, taux directeurs | BRI | — |
| Énergie | Energy Institute, via Our World in Data | deuxième adresse de la même publication |
| Liquidité | Réserve fédérale (M2), BCE (M3), Autorité monétaire de Hong Kong | — |
| Bitcoin (chaîne) | Coin Metrics, Blockchain.com | — |

Chaque graphique indique sa source, la date de la dernière donnée et son rythme de publication.

---

## Fiabilité : ce qui est contrôlé à chaque relevé

1. **Règle de sécurité** : une série trop ancienne par rapport à son rythme normal est retirée des graphiques et des calculs. Elle est alors listée en bas de la vue d'ensemble, avec la raison.
2. **Pastilles** : verte = fiable · orange = à vérifier (secours utilisé, variation inhabituelle, désaccord entre deux sources) · rouge = retirée.
3. **Vérificateur indépendant** (`scripts/verifier.py`) : il recalcule environ 1 800 résultats par une autre méthode (cadrans, notes de santé, r − g, écarts de taux, portefeuille…). Il contrôle aussi des bornes de plausibilité et repère les ruptures de niveau.
4. **Contrôle des secours** (`scripts/secours.py`) : chaque source de secours est testée, pour savoir avant la panne si elle fonctionne.
5. **Contrôle dans un vrai navigateur** (`scripts/controle_page.py`) : la page est ouverte sur ordinateur et sur téléphone. Le contrôle échoue s'il trouve une erreur JavaScript, une case vide ou une page sans graphique.
6. **Relevé complet** des dernières valeurs dans le journal de chaque exécution, pour les comparer à des sources indépendantes.

---

## Utiliser le projet : deux façons

### Option A : GitHub + cron-job.org (gratuit, sans serveur, recommandé)

GitHub fait tourner le relevé et publie la page. cron-job.org lance le relevé aux heures choisies, car les tâches planifiées de GitHub sont souvent en retard ou sautées.

1. **Copier le dépôt** : connectez-vous à GitHub, ouvrez ce dépôt et cliquez sur **Fork**. Le dépôt doit être public pour que GitHub Pages soit gratuit. La page ne contient que des données de marché et les pourcentages des poches, jamais de montants.
2. **Activer les Actions** : onglet **Actions** de votre copie, puis « I understand my workflows, go ahead and enable them ».
3. **Activer la page** : **Settings → Pages → Build and deployment → Source : GitHub Actions**.
4. **Premier relevé** : **Actions → Investment Dashboard RekoCorp → Run workflow**. Comptez environ 10 minutes. La page est ensuite publiée sur `https://<votre-compte>.github.io/<nom-du-dépôt>/`.
5. **Créer un jeton GitHub limité** : **Settings (du compte) → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**.
   - Repository access : *Only select repositories*, votre copie seulement.
   - Permissions : *Actions : Read and write*, rien d'autre.
   - Expiration : à votre choix. Sans expiration, le jeton ne s'arrête jamais. Avec une date, il faudra le renouveler.
   - Ne collez jamais ce jeton ailleurs que dans l'en-tête de cron-job.org.
6. **Programmer les relevés sur cron-job.org** (compte gratuit) → **Create cronjob** :
   - URL : `https://api.github.com/repos/<votre-compte>/<nom-du-dépôt>/actions/workflows/mise-a-jour.yml/dispatches`
   - Exécution : chaque jour à **6 h, 11 h, 16 h et 19 h**, fuseau **Europe/Paris**.
   - Onglet **Advanced** :
     - méthode : **POST** ;
     - en-têtes : `Accept: application/vnd.github+json` et `Authorization: Bearer <votre jeton>` ;
     - corps : `{"ref":"main"}`.
   - Activez « Notify on failure » si vous voulez un e-mail en cas d'échec.
   - Une réponse **204 No Content** signifie que c'est réussi.
7. **Si vous changez les heures**, reportez-les dans `config/reglages.yaml` (`releves_paris`). La page les affiche, et le rattrapage automatique s'en sert : toutes les 30 minutes, GitHub vérifie qu'aucun relevé prévu n'a été manqué.

Clés facultatives, toutes gratuites, à ajouter dans **Settings → Secrets and variables → Actions** :
- `FRED_API_KEY` (**recommandée**) : l'API officielle de FRED. FRED sert de secours à une trentaine de séries (taux, inflation, changes, crypto) ; sans clé, ses fichiers publics ne répondent souvent pas depuis GitHub, et ces secours sont alors inopérants. Clé gratuite, sans expiration : https://fred.stlouisfed.org/docs/api/api_key.html, puis dépôt GitHub > Settings > Secrets and variables > Actions > New repository secret, nom `FRED_API_KEY` ;
- `STOOQ_APIKEY` : un secours supplémentaire pour quelques bourses ;
- `IMF_SDMX_KEY` : seulement si le FMI se met à exiger une clé.

### Option B : votre propre serveur (indépendant de GitHub)

La solution la plus simple et la plus fiable est un petit serveur Linux : un VPS à quelques euros par mois, un mini-PC ou un Raspberry Pi 4 ou 5. Il faut **Debian 12 ou plus récent, ou Ubuntu 24.04 ou plus récent** (Python 3.11 au minimum). Le serveur fait tout seul :
- les relevés à 6 h, 11 h, 16 h et 19 h, heure de Paris (minuterie systemd, qui rattrape un relevé manqué après une coupure) ;
- la publication de la page avec Caddy, qui gère seul le certificat HTTPS si vous avez un nom de domaine.

```bash
# en root, sur le serveur
apt-get install -y git
git clone https://github.com/reko-co/tableau-de-bord.git /opt/investment-dashboard
bash /opt/investment-dashboard/deploiement/serveur/installer.sh mon-domaine.fr   # ou sans argument : accès par l'adresse IP
```

- Suivre un relevé : `journalctl -u investment-dashboard -n 100`.
- Lancer un relevé à la main : `systemctl start investment-dashboard`.
- Mettre à jour le logiciel : relancez simplement `installer.sh`.
- Clés facultatives : une par ligne dans `/etc/investment-dashboard.env` (ex. `FRED_API_KEY=...`).
- Les dernières données valides sont gardées dans `/opt/investment-dashboard/data`. Si une source tombe, le tableau de bord continue avec elles, sous la règle de sécurité.

Sans serveur, sur un ordinateur allumé :
```bash
pip install -r requirements.txt
PYTHONPATH=src python -m tdb mettre-a-jour          # à planifier (cron, Planificateur de tâches)
python -m http.server 8000 --directory site         # page sur http://localhost:8000
```
La page existe aussi en un seul fichier, à ouvrir sans connexion : `site/tableau-de-bord-autonome.html`.

---

## Personnaliser

| Fichier | À quoi il sert |
|---|---|
| `config/portefeuille.yaml` | Vos ETF (ISIN), leurs parts en %, la date de départ, les mois de rééquilibrage. Jamais de montants. |
| `config/regles.yaml` | Vos règles d'investissement, écrites à froid. Celles qui sont mesurables sont vérifiées automatiquement. |
| `config/zones.yaml` | Les pays suivis et leur région. Les poids du « Monde ». |
| `config/series.yaml` | Chaque donnée et ses sources, de la principale aux secours. |
| `config/sante.yaml` | Les indicateurs du bilan de santé et leurs seuils. |
| `config/reglages.yaml` | Les horaires des relevés, les durées des moyennes, la fraîcheur exigée de chaque rythme de publication. |

**Ajouter un pays** : ajoutez ses séries dans `series.yaml` (bourse, change, taux à 10 ans, inflation), puis une ligne dans `zones.yaml`. Les données du FMI, de la Banque mondiale, de la BRI et de l'énergie sont ajoutées automatiquement à partir de son code pays (`iso3`).

---

## Commandes

```bash
PYTHONPATH=src python -m tdb mettre-a-jour   # récupère, contrôle et construit site/index.html
PYTHONPATH=src python -m tdb construire      # reconstruit la page depuis les dernières données
PYTHONPATH=src python -m tdb demo            # page avec des données simulées, sans réseau
PYTHONPATH=src python -m tdb diagnostic      # teste chaque source
python scripts/verifier.py                   # recalcul indépendant des résultats
python -m pytest -q tests                    # tests
```

## Structure

```
config/        ce qui se règle sans programmer : séries, pays, portefeuille, seuils, horaires
src/tdb/       sources.py (une fonction par source) · donnees.py (secours, mémoire) · controles.py (pastilles)
               calculs.py (cadrans, ratios, portefeuille) · sante.py (bilan des pays) · page.py
templates/     la page (HTML et graphiques ECharts)
assets/        ECharts et la carte du monde, inclus : aucun site extérieur n'est nécessaire pour afficher la page
scripts/       vérificateur, contrôle des secours, contrôle dans un navigateur, rattrapage des relevés
deploiement/   installation sur un serveur (systemd, Caddy)
tests/         tests des calculs, des formats de sources et de la page
AUDIT.md       journal des contrôles et des corrections
```

## Durabilité

Les versions des bibliothèques sont figées (`requirements.txt`) : une mise à jour extérieure ne peut pas casser le tableau de bord par surprise. Chaque source est une petite fonction isolée, et une source qui disparaît ne retire que ses propres graphiques. Personne ne peut garantir qu'une source gratuite le restera. Comptez une ou deux petites réparations par an, et acceptez les mises à jour proposées par Dependabot.

---

*Données : FMI, Banque mondiale (CC BY 4.0), BRI, OCDE, Eurostat, BCE, Réserve fédérale, instituts statistiques nationaux, Energy Institute et Our World in Data (CC BY 4.0), Coin Metrics Community (CC BY-NC 4.0), Blockchain.com, The Economist (indice Big Mac), Yahoo et CNBC (cours de marché).*

*Outil personnel. Ce n'est pas un conseil en investissement. Les performances passées ne préjugent pas des performances futures.*
