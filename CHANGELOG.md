# Journal des changements

Du plus récent au plus ancien. L'état actuel du projet est décrit dans le [README](README.md) ; la fiabilité des données, dans [AUDIT.md](AUDIT.md). Les sections anciennes décrivent le projet tel qu'il était à leur date.

## Tests à date fixe : plus d'échec « pour rien » (02/01/2027)

- **Cause de fond des relevés bloqués** (28/12, 02/01…) : les tests utilisaient des données simulées qui s'arrêtaient à la date du jour. Chaque relevé testait une situation différente, et le jour où elle tombait sur un cas particulier, un test échouait et bloquait la publication alors que les vraies données étaient justes.
- **Une seule horloge** (`src/tdb/horloge.py`, heure de Paris) pour tout ce qui dépend de la date : année en cours, fraîcheur des données, affichage, vérificateur. Avant, certains calculs lisaient l'heure de Paris et d'autres celle du serveur (UTC).
- **Les tests tournent à une date fixe** (`tests/conftest.py`, vendredi 18/12/2026) : mêmes résultats chaque jour. Les dates délicates restent testées exprès, en fixant l'horloge à chacune (7 dates du calendrier).
- Preuve : la suite complète rejouée en faisant croire au système qu'on est le 01/01/2027, le 04/01/2027, le 01/04/2027, le 31/12/2027 et le 29/02/2028 : 118 tests réussis à chaque fois.
- Les bibliothèques restaient figées (`requirements.txt`) : aucune mise à jour nocturne ne peut changer le résultat.

## Relevés bloqués le 02/01/2027 : les pièges du calendrier traités à la racine

- **Symptôme** : relevés de 6 h, 8 h et 11 h non publiés (e-mail « Some jobs were not successful ») ; la page est restée sur le relevé précédent, données justes.
- **Cause 1 (bug réel, aurait frappé la page lundi 4 janvier)** : le tableau de l'année en cours n'apparaissait qu'à partir de 3 jours de cours. À la première séance de l'année, il était vide, et le vérificateur aurait bloqué la publication jusqu'à la troisième. Il apparaît maintenant dès la première séance (performance tout de suite, volatilité et perte maximale dès les séances suivantes).
- **Cause 2 (mesure fausse)** : la corrélation des secteurs d'hypercroissance avec le portefeuille était calculée sur les points du graphique de l'année en cours, et non sur 52 semaines comme annoncé. En janvier, presque rien ; et les dates de ces points, ramenées à « aujourd'hui » pour l'affichage, pouvaient se dédoubler et faire planter le calcul. Elle utilise maintenant la valeur quotidienne complète du portefeuille, et le vérificateur la recalcule.
- **Pour que ça n'arrive plus** : un nouveau test rejoue tout le projet à 7 dates critiques (31/12, 1er janvier bourses fermées, premier week-end, première et deuxième séances, jours de rééquilibrage d'avril et d'octobre, dernier jour de l'année) et contrôle à chaque date les règles du vérificateur. Ces bugs apparaissaient seulement le jour J en production ; ils sont maintenant rejoués à chaque relevé.

## Année en cours dans les tableaux crypto et hypercroissance (01/01/2027)

- Nouvelle colonne **« Depuis le 1er janv. »** dans le tableau des cryptomonnaies (en dollars) et dans celui des secteurs d'hypercroissance (en euros, cuivre et bitcoin compris) : dernier cours ÷ dernière clôture de l'année passée. L'année suit le calendrier, comme pour le portefeuille : le 1er janvier, les cryptos (cotées tous les jours) ont déjà bougé, les ETF (bourses fermées) sont à 0 %.
- Le vérificateur recalcule maintenant, depuis les séries brutes, l'année en cours et la performance sur 1 an de chaque ligne des deux tableaux (il ne contrôlait pas ces tableaux jusqu'ici).

## Passage à la nouvelle année (01/01/2027)

- **L'année en cours suit maintenant le calendrier** (heure de Paris), et non plus le dernier cours de bourse. Le 1er janvier, les bourses sont fermées (dernier cours le 30 ou le 31/12) : avant, la page restait sur « 2026 (depuis le 1er janvier) » jusqu'à la première séance. Désormais, dès le 1er janvier, 2026 devient une année close, une ligne « 2027 (depuis le 1er janvier) » s'ajoute à 0 %, les poches repartent de 0, les graphiques de l'année passent à 2027 (base 100 à la dernière clôture de 2026), et la carte l'indique : « aucune séance en 2027 pour l'instant ».
- **Trésor américain** : le fichier des taux de la nouvelle année n'existe qu'après la première séance (404 le 1er janvier). Il n'est plus exigé les 10 premiers jours de janvier ; avant, toute la source tombait et le taux américain passait en orange.
- Le vérificateur suit la même règle du calendrier et sait qu'un tableau de l'année vide est normal tant qu'aucune séance n'a eu lieu (il aurait sinon planté et bloqué la publication).
- Test dédié : 1er janvier avec un dernier cours au 30/12, lignes 2025, 2026 (close), 2027 à 0 %, poches à 0, inflation « aucun mois publié », enchaînement des années exact.

## Relevés bloqués le 28/12/2026 au matin

- Les relevés de 6 h, 9 h et 11 h n'ont pas été publiés : un test a échoué, ce qui bloque la publication (la page est restée sur le relevé de 1 h 53, données justes). Cause : un cas limite d'arrondi. Une valeur de 0,9996 s'affichait « 1,0 » mais était classée dans la bande « 0 à 1 ». Le niveau de chaque indicateur se lit maintenant sur la valeur arrondie telle qu'elle est affichée, dans le calcul comme dans le vérificateur, avec un test dédié.

## Pays-Bas à la place du Danemark (25/12/2026)

- **Danemark retiré** : sa bourse (OMX Copenhague 25) suit surtout une seule entreprise, ce qui brouillait son cadran.
- **Pays-Bas ajoutés** : bourse AEX (Yahoo, CNBC), taux à 10 ans (CNBC chaque jour, Eurostat et FRED en secours), inflation (Eurostat, OCDE, DBnomics, FMI), Big Mac de la zone euro, FMI, Banque mondiale, crédit privé (BRI), énergie. Comme pour les autres pays de l'euro, l'écart de taux face à l'Allemagne est affiché sans compter. Les poids du « Monde » ne changent pas.

## Notes de santé harmonisées, graphique du pétrole retiré (24/12/2026)

- **Mêmes indicateurs pour tous les pays.** L'écart de taux face à l'Allemagne, qui n'existe que pour la France, l'Italie, l'Espagne et la Finlande, est maintenant affiché sans compter : ces pays étaient notés sur un indicateur de plus que les autres. Le taux réel, r − g et l'antifragilité des obligations mesurent déjà le coût et la confiance de la dette, pour tous.
- **Note partielle signalée.** Quand un indicateur manque faute de donnée sûre et à jour (aujourd'hui : le crédit privé des pays nordiques, BRI en panne), la note est calculée sur les autres et marquée d'un astérisque dans le classement, avec le détail au survol et sur la fiche du pays.
- Le vérificateur contrôle que chaque pays est noté sur la liste commune, que les manques sont signalés, et recalcule la croissance réelle par habitant de chaque pays par une autre méthode (indice du PIB sur 10 ans ÷ rapport des populations).
- **Baromètre de l'énergie** : graphique « Pétrole depuis 1987 : Brent et WTI » retiré, avec les séries du WTI devenues inutiles. La jauge, les repères et la mesure en or restent.
- Noms des couronnes norvégienne, suédoise et danoise dans le classement des monnaies.

## Mon portefeuille sur téléphone (24/12/2026)

- Sur téléphone, la carte devient une vraie grille : les noms des poches (avec leur poids) une seule fois à gauche, puis les trois périodes en colonnes, chaque chiffre sur la ligne de sa poche, tout aligné à droite. Titres courts (30 jours, 1er janv., Début) et « brut » au lieu de « avec l'inflation ». L'ordinateur garde sa présentation.
- Le contrôle dans le navigateur mesure l'alignement des poches entre les colonnes, sur ordinateur et sur téléphone, et bloque la publication au-delà de 2 pixels de décalage.

## Poches sous chaque période (24/12/2026)

- Le détail des poches n'est plus un tableau à part : chaque période (30 jours, depuis le 1er janvier, depuis le début) a sa liste juste sous son chiffre, avec la performance et l'apport de chaque poche. Les trois colonnes sont alignées ligne par ligne, sur ordinateur comme sur téléphone.

## Ce que chaque poche a fait (24/12/2026)

- **Vue d'ensemble, Mon portefeuille** : sous les trois périodes (30 jours, depuis le 1er janvier, depuis le début), un tableau donne pour chaque poche sa performance en euros et son apport en points au portefeuille, avec son poids actuel. Les apports sont calculés jour après jour (poids de la veille × variation du jour), rééquilibrages compris : leur somme est exactement la performance brute. Sur téléphone, le tableau se resserre (ticker et poids seulement).
- Le vérificateur recalcule chaque performance et chaque apport par une autre méthode (parts détenues chaque jour × variation de cours) et contrôle que la somme des apports égale la performance.
- **BRI** : l'ancienne API (v1) répond « 503 » depuis le 22/12 ; l'API v2 est maintenant interrogée en premier, la v1 en secours. Les quatre pastilles rouges du crédit privé des pays nordiques viennent de cette panne.

## Correction de l'infobulle de la boussole (23/12/2026)

- Survoler (ou toucher) le point d'un pays dans la boussole des cadrans n'affichait plus sa croissance ni son inflation : le dernier point avait changé de format avec les étiquettes. Corrigé.
- Le contrôle dans le navigateur ouvre maintenant l'infobulle de chaque pays, sur ordinateur et sur téléphone, et bloque la publication si l'une est vide. Essayé sur la version fautive : il l'aurait bloquée.

## Pays nordiques (23/12/2026)

- **Norvège, Suède, Finlande, Danemark** ajoutés en Europe, avec toutes les données des autres pays : bourse (OSEBX, OMX Stockholm 30, OMX Helsinki 25, OMX Copenhague 25), couronnes (BCE), taux à 10 ans, inflation, Big Mac, FMI, Banque mondiale, crédit privé (BRI), énergie. Ils apparaissent dans la boussole, la carte, le bilan de santé, les classements des pays et des monnaies.
- Essai réel avant publication : toutes les sources répondent, sauf le taux norvégien quotidien (CNBC ne le publie pas). La Norvège utilise donc la moyenne mensuelle officielle, comme l'Inde. Inflation norvégienne : Eurostat en premier (plus rapide que l'OCDE).
- Borne du solde primaire élargie à +35 % du PIB : la Norvège a dégagé +23 % en 2022 grâce au pétrole, un chiffre réel.
- Les poids du « Monde » ne changent pas.

## Vue d'ensemble recentrée sur le portefeuille, crypto allégée (23/12/2026)

- **Mon portefeuille, en tête de la vue d'ensemble** : 30 derniers jours, depuis le 1er janvier, depuis le début. Le chiffre principal est la performance hors inflation (indice officiel des prix ; sur 30 jours, variation du dernier mois publié) ; la performance brute est en gris dessous. La carte quitte la section Portefeuille, qui garde le tableau année par année et l'année en cours. Sa pastille suit aussi l'indice des prix.
- **Fortes variations retirées** (blocs 1 mois et 1 an, réglage `suivre_aussi`, contrôle du vérificateur).
- **Boussole des cadrans** : onglet « Tout » par défaut.
- **Cryptomonnaies** : graphiques MVRV, puissance de calcul et cycles de 4 ans retirés, avec leurs séries et réglages devenus inutiles (puissance de calcul, dates des halvings). Le MVRV reste relevé : il donne le prix réalisé du graphique des planchers. Nouveau graphique **bitcoin face à la tech américaine** (Nasdaq 100, ETF QQQ dividendes réinvestis, secours CNBC et FRED), base 100 au premier jour commun, performances sur 1, 5 et 10 ans affichées sous le graphique. Le vérificateur recalcule le dernier point et la performance sur 1 an.
- Le vérificateur recalcule aussi la performance sur 30 jours et son inflation.

## Application Android et fortes variations recentrées (22/12/2026, soir)

- **Application installable** : manifeste, icônes (la boussole des 4 cadrans) et service worker. À la première visite dans Chrome sur Android, un bandeau propose d'ajouter le tableau de bord à l'écran d'accueil ; « Plus tard » le repropose 14 jours après. Raccourcis par appui long : Portefeuille, Vue d'ensemble, Cryptomonnaies. Les liens directs (#portefeuille…) mènent à la bonne section. Hors connexion, la dernière page vue reste lisible ; en ligne, c'est toujours celle du dernier relevé.
- **Fortes variations** : seulement les 4 poches du portefeuille et le bitcoin (`suivre_aussi` dans `config/portefeuille.yaml`), en euros, sur 1 mois et 1 an. Plus de variations sur 7 jours, plus de bourses, d'or, de pétrole ni de cuivre. Une variation de 5 % ou moins n'est pas affichée. Le vérificateur recalcule chaque actif et contrôle aussi qu'aucune variation sous le seuil n'apparaît.
- Pourcentages sur une seule ligne dans ces blocs (ils se coupaient sur ordinateur).

## Pastilles partout, jamais figées (22/12/2026)

- Quatre pastilles étaient écrites en vert dans la page (cadrans, carte du monde, historique des régimes, bourses du monde) : elles restaient vertes même si les données tombaient. Elles reflètent maintenant l'état réel des séries utilisées (le pire des graphiques des règles pour les cadrans).
- Pastilles ajoutées là où il n'y en avait pas : chaque ligne des plus fortes variations (état et date de sa série), cases et tableau crypto, tableau Hypercroissance, résumé et tableau de l'année du portefeuille, classement des pays.
- Un test interdit désormais toute pastille verte écrite en dur.

## Allègements et WTI (22/12/2026)

- Année par année : colonnes « en or » et ETF de comparaison retirées du tableau (la comparaison reste dans le graphique de l'année).
- Monnaies les plus robustes : colonne « en or, 10 ans » retirée, et retirée du classement pour qu'il reste transparent (3 critères : inflation, taux réel, balance courante ; rang si au moins 2 critères connus). Le calcul en or reste contrôlé par le vérificateur.
- Baromètre de l'énergie : le graphique compare le Brent et le WTI, tous deux en dollars d'aujourd'hui (WTI : Yahoo, CNBC, FRED pour le cours du jour ; EIA et FMI pour les moyennes mensuelles depuis 1987). Les zones du baromètre restent calculées sur le Brent, référence mondiale.

## Portefeuille centré sur l'année en cours (22/12/2026)

- Résumé : case « mesuré en or » retirée (la colonne « en or » reste dans le tableau année par année).
- Année par année : l'année la plus récente en haut, puis les plus anciennes, et la ligne « depuis le début » en bas.
- Tableau des statistiques et graphique des poches : année en cours seulement, base 100 à la clôture du 31 décembre, remis à 100 automatiquement chaque 1er janvier. « Jamais rééquilibré cette année » garde les positions réelles du 31 décembre sans les rééquilibrages d'avril et d'octobre : l'écart mesure leur effet. Le vérificateur recalcule les deux versions et chaque poche.
- Graphique face aux ETF : en base 100 lui aussi.
- Double arrondi supprimé (26,747 % s'affichait 26,7 % dans un tableau et 26,8 % dans l'autre).
- Yahoo ne met plus à jour les cotations des ETF européens depuis le 18/12/2026 (portefeuille, IWDA, VWCE arrêtés au 17/12 alors que les indices et les ETF américains sont au 21/12). Nouveau : quand la source principale répond mais a plus d'un jour ouvré de retard, les jours manquants sont repris de CNBC, ramenés au même niveau, seulement si les deux évoluent ensemble sur 20 jours (rapport stable à 0,5 %) ; testé.

## Téléphone, variations sur 1 an, suivi du portefeuille (22/12/2026)

- Cadrans : la grille 2 × 2 reste en place sur téléphone (en plus compact), au lieu d'une liste.
- Vue d'ensemble : plus fortes variations sur 1 an, en plus de 7 jours et 1 mois.
- Portefeuille :
  - résumé (date de départ, depuis le 1er janvier, depuis le début, en or) ;
  - tableau année par année : une ligne par année civile, ajoutée seule le 1er janvier, l'année en cours depuis la clôture du 31 décembre, et un total, avec la performance nominale, l'inflation du pays choisi (`inflation_pays`), la performance hors inflation et en or, et les 5 ETF de comparaison (VOO, VTI, QQQ, IWDA, VWCE, dividendes réinvestis, en euros) ;
  - graphique de l'année en cours, à partir de 0 %, face à ces ETF.
- Une seule simulation quotidienne sert désormais au graphique, aux statistiques et au suivi : avant, les statistiques reposaient sur des cours hebdomadaires et donnaient un chiffre un peu différent (+33,0 % contre +32,2 % sur les données de démonstration). Le vérificateur recalcule le portefeuille en quotidien et contrôle l'enchaînement des années, la formule hors inflation et chaque ETF de comparaison.
- Nouvelles séries : indice des prix (niveau) du pays choisi (OCDE, DBnomics, FRED) et ETF de comparaison (Yahoo, CNBC).
- Premier relevé réel bloqué par le vérificateur (comme prévu) : performance 2025 et totale vides (départ le 1er janvier, jour férié : aucune clôture ce jour-là) et indice des prix OCDE de la France arrêté en 12/2025. Corrigé : la première clôture qui suit le départ sert de base ; indice des prix d'Eurostat en premier pour les pays européens (indice direct, sinon variations mensuelles chaînées), OCDE en secours.

## Audit complet (22/12/2026)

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

## Date du baromètre de l'énergie (22/12/2026)

- Le baromètre affichait « au 01/11/2026 » : le cours était bien celui du dernier jour de cotation, mais sa date était écrasée par celle de la série la plus lente du calcul (indice des prix américain, mensuel). La date affichée est désormais celle du cours du jour ; celle de l'indice des prix est indiquée à part. Test et contrôle du vérificateur ajoutés. Recherche du même défaut dans tout le code : aucun autre cas.

## Bugs d'affichage de la partie Pays (20/12/2026)

- Lignes du bilan de santé écrasées (14 px de haut, textes superposés) : le baromètre de l'énergie réutilisait le nom de style « jauge », déjà pris par ces lignes. Styles du baromètre renommés (« baro »). Le contrôle dans le navigateur mesure désormais la hauteur des lignes du bilan et des cases des cadrans, et bloque la publication en dessous de 60 px.
- Menu : la section en cours était parfois fausse (« Monde » affiché dans la partie Pays), surtout après un changement de pays. Calcul refait à partir de la position des sections à l'écran.
- Texte de la dette publique : renvoi à une ligne supprimée (« voir la ligne suivante ») corrigé.

## Baromètre de l'énergie, fragile et antifragile, compte RekoCorp (20/12/2026)

- Compte GitHub renommé RekoCorp, dépôt investment-dashboard : liens, badge, page et script d'installation à jour dans les trois projets (investment-dashboard, Investment-Simulator, ETF-Base).
- Baromètre de l'énergie sous les cadrans : cours du Brent du jour situé parmi les moyennes mensuelles depuis 1987 en dollars d'aujourd'hui (25e, 75e, 90e centiles), et en or. Nouvelles séries : Brent mensuel (EIA, FMI via DBnomics, FMI via FRED) et indice des prix américain (FRED, BLS). Recalcul indépendant dans le vérificateur.
- Grille des cadrans : colonne de gauche (décroissance) marquée « partie antifragile », colonne de droite (croissance) « partie fragile » ; sur téléphone, la mention suit le nom de chaque cadran.

## Audit final (19/12/2026, nuit)

- Bitcoin : capitalisation de tous les bitcoins minés = règle du protocole appliquée à la hauteur de la chaîne × dernier cours. Contrôlée par le vérificateur (calcul indépendant des bitcoins émis, bornes 18 à 21 millions, capitalisation à 0,5 Md$ près). Premier relevé réel : 20 127 603 bitcoins au bloc 980 832.
- Le premier relevé réel a trouvé un écart d'arrondi (0,95 affiché contre 0,946 recalculé, en milliers de milliards) : capitalisations désormais en milliards de dollars, sans décimale.
- Le vérificateur bloque maintenant la publication au moindre écart (code de sortie 1).
- Variations de la vue d'ensemble : ethereum et solana retirés (ils restent dans la section Cryptomonnaies).
- Séries relevées mais plus affichées, retirées pour réduire les points de panne : taux à 3 mois (11 pays), indicateur avancé de l'OCDE (13), solde public du FMI.
- README réécrit pour correspondre exactement au projet.

## Pays et page Monde simplifiés (19/12/2026, nuit)

- Classement des pays : colonne « taux d'État à 10 ans » (dernier cours relevé, source et date au survol), contrôlée par le vérificateur.
- Page Monde : M2 américaine, vélocité, M3 de la zone euro et dépôts de Hong Kong retirés, ainsi que les séries qui ne servaient qu'à eux (PIB nominal américain, M3, HKMA). La M2 reste relevée pour le graphique crypto « Bitcoin face à M2 ».
- Une seule section « Pays » : boutons rangés par continent pour choisir n'importe quel pays ; la France s'ouvre par défaut.

## Vue d'ensemble refondue (19/12/2026, soir)

- Cadrans : couleurs fixes partout (récession inflationniste rouge, boom inflationniste jaune, boom déflationniste vert, récession déflationniste bleu). Contenu de chaque cadran selon l'investisseur ; l'or passe en boom inflationniste seulement ; CEBL (actions Asie) en boom déflationniste.
- La carte « Décision » et la boussole ne font plus qu'une. Deux lignes y sont calculées à chaque relevé : la monnaie la plus robuste (récession inflationniste) et les États les mieux gérés, avec ceux dont la monnaie est sous-évaluée selon l'indice Big Mac (récession déflationniste).
- Nouveau tableau, entièrement calculé : pays classés par note de santé ; monnaies classées par la moyenne de leurs rangs sur 4 critères (pouvoir d'achat en or sur 10 ans, inflation, taux réel, balance courante). Contrôle indépendant : franc suisse en or sur 10 ans recalculé par le vérificateur.
- Retirés : petites cases de la vue d'ensemble, « Tes poches face au cadran actuel », « Comparer des pays », quadrant de chaque pays. Pages des pays : seulement les 4 graphiques des règles, par paires. Liquidité américaine (M2, vélocité), M3 de la zone euro et Hong Kong passent sur la page Monde.
- Crypto : capitalisation totale des cryptomonnaies (jetons en circulation), CoinGecko puis CoinPaprika en secours. Les API gratuites ne donnent que la valeur du jour : l'historique se construit en mémoire à chaque relevé. Bitcoin orange, ethereum bleu, solana violet.

## Brésil retiré (19/12/2026)

Le cadran du Brésil ne peut pas être fiable : le vrai taux à 10 ans n'est coté gratuitement que depuis décembre 2025, et la règle d'inflation demande 7 ans d'historique (fiable vers 2032 au plus tôt). L'ETF IRFM11 n'a pas été retenu : non vérifiable depuis cette session, et un indice d'obligations à taux fixe toutes échéances n'est pas le taux à 10 ans. Le Brésil est retiré (zones, séries, poids du monde) ; les poids du monde se répartissent sur les 14 pays restants. Les sections précédentes qui le citent décrivent l'état d'alors.

## Bilan de santé réduit et redondance (19/12/2026)

- Bilan de santé : seuls les indicateurs choisis sont affichés (`affiches` dans `config/sante.yaml`). Comptent dans la note : croissance réelle par habitant, chômage, inflation, taux réel, r − g, dette ÷ recettes, solde primaire, poids de l'État, balance courante, autosuffisance énergétique, excès de crédit, dépendants, stabilité politique, antifragilité, écart face au Bund (zone euro). Affichés sans compter : dette publique ÷ PIB, cadran du pays.
- Dette publique détenue par l'étranger : essayée (Banque mondiale, base trimestrielle 20, DP.DOD.DECX.CR.GG.Z1). L'API officielle répond HTTP 502, même pays par pays, et la copie DBnomics s'arrête au 1er trimestre 2024 (rien pour la Chine, l'Inde, la France et l'Allemagne). Donnée trop ancienne : retirée. Le code reste prêt (config/sante.yaml, commentaire).
- Redondance ajoutée : BRI crédit (BRI → DBnomics), puissance de calcul du bitcoin (mempool.space → Blockchain.com). `scripts/secours.py` contrôle désormais aussi ces secours (échantillon de 2 pays par groupe de 15).
- FMI : deux adresses officielles (DataMapper puis API SDMX). La copie DBnomics a été testée puis écartée : édition ancienne (Japon : solde public +302 %, population en millions au lieu de personnes). Un secours faux est pire que pas de secours.
- Restent à source unique, faute d'alternative gratuite et fiable : MVRV (BGeometrics), indice Big Mac (The Economist), stabilité politique (Banque mondiale), Hong Kong (HKMA). Si la source tombe, la dernière valeur en mémoire est gardée puis masquée une fois périmée.

## Décision, cycles et nettoyage (19/12/2026, après-midi)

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

## Investment Dashboard RekoCorp (19/12/2026)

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

## Audit des valeurs réelles du 18/12/2026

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

## Solvabilité de l'État et bourse en or (18/12/2026, fin de soirée)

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

## Grille « pays » du 18/12/2026 (nuit)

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

## Indicateurs structurels du 18/12/2026 (soir)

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

## Recentrage long terme du 18/12/2026 (après-midi)

- **Vue d'ensemble** : plus de VIX dans les variations, plus de liste de santé des pays (la boussole suffit), plus d'alerte de dérive du portefeuille ; tuile cuivre déplacée.
- **Monde** : cuivre retiré (il passe dans les secteurs d'hypercroissance).
- **Fiches pays et Monde** : tableau des évolutions sur 1 an, 5 ans et 10 ans seulement (le court terme est du bruit).
- **Crypto** : recul depuis le plus haut retiré.
- **Hypercroissance** : recul depuis le plus haut et courbes sur 3 ans retirés ; cuivre ajouté.
- **Portefeuille** : départ au 1er janvier 2025 ; ne restent que la performance, la part de chaque poche, la dérive, le tableau et les règles.

## Allègement du 18/12/2026

- **Vue d'ensemble** : tuiles ajoutées (taux 10 ans France, inflation France, Chine, Inde).
- **Monde** : le tableau des évolutions ne montre plus que les 4 éléments qui placent le monde dans les cadrans (actions mondiales, pétrole, or, obligations d'État mondiales).
- **Fiches pays** : retirés la bourse en base 100, la monnaie en base 100, le graphique Big Mac, le portefeuille permanent et l'indicateur avancé. La valorisation Big Mac de la monnaie reste dans le bilan de santé, à titre d'information (sans compter dans la note).
- **Crypto** : cours en dollars ; retirés la volatilité sur 3 mois, « bitcoin, or et taux 10 ans » et les corrélations sur 52 semaines ; ajouté bitcoin face à la masse monétaire M2 américaine (source officielle : archive H.6 de la Réserve fédérale).
- **Redondance** : CNBC en secours de Yahoo (bourses, matières premières, secteurs, 4 ETF) ; contrôle quotidien des secours (scripts/secours.py).

## Allègement et secours du 17/12/2026 (soir)

- **Retirés de la vue d'ensemble** : tuiles « Dollar, indice large », « Indice de peur (VIX) », « Écart 10 ans - 2 ans É.-U. » (VIX et écart restent sur la fiche États-Unis) ; barres de performance des actions, des obligations et des classes d'actifs en euros ; taux réels ; Big Mac comparé ; test « La boussole a-t-elle de l'avance ? ».
- **Retirés de la page Monde** : bourse mondiale reconstituée (le calcul reste, il nourrit la règle mondiale des cadrans), pétrole Brent contre WTI, or par once, cuivre ÷ or, dollar face aux grandes devises. Séries WTI et dollar large supprimées.
- **Portefeuille** : ETC or = Xtrackers IE Physical Gold (XGDU, DE000A2T0VU5, Xetra en euros).
- **Boussole** : bord de l'affichage à ±5 écarts habituels au lieu de ±3. Le cadran reste le simple croisement des moyennes 1 an / 7 ans (testé).
- **Secours gratuits ajoutés** : VIX officiel CBOE (principal), Brent officiel EIA, bitcoin et ether Coinbase, or gold-api.com (cours du moment, raccordé à l'historique en mémoire). Une source principale bloquée garde ses dernières données si elles sont plus récentes que le secours.

## Suppressions du 17/12/2026

- **Page Indonésie supprimée** : aucun taux d'État à 10 ans gratuit et à jour (OCDE arrêté en décembre 2024), donc pas de boussole.
- **Immobilier supprimé sur toutes les pages** : la seule source gratuite (BRI) publie chaque trimestre avec environ 5 mois de décalage, et plus d'un an pour le Japon.

## Premier vrai lancement sur GitHub (16 décembre 2026)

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
