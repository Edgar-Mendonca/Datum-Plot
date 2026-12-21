# Guide Datum Plot

## Bienvenue

Datum Plot est un logiciel pour Windows qui analyse des données scientifiques et produit des graphiques prêts à publier. Vous saisissez, collez ou importez vos données dans un tableau, vous choisissez une analyse, et Datum Plot affiche les résultats accompagnés d’une conclusion en langage simple, trace le graphique et met en page la figure pour une revue, un poster ou une diapositive. Tout reste lié : modifiez une valeur du tableau, et chaque résultat et chaque graphique qui l’utilisent se mettent à jour.

Les calculs et les tracés sont réalisés par Python (numpy, SciPy et matplotlib), intégré à l’application. Rien d’autre n’est à installer, et vos données ne quittent jamais votre ordinateur.

Ce guide vous accompagne pas à pas dans Datum Plot, de l’installation jusqu’à la figure exportée. Inutile de le lire d’une traite : chaque chapitre se suffit à lui-même.

Comment lire ce guide :

- L’interface de Datum Plot est en anglais. Les noms en **gras** sont les onglets, boutons et champs tels qu’ils apparaissent dans Datum Plot, suivis de leur sens en français entre parenthèses, par exemple **Test Chooser** (Choix du test). Il suffit de chercher le nom anglais dans le logiciel.
- Une flèche › indique un chemin : **Analyze › Test Chooser** (Analyser › Choix du test) signifie l’onglet **Analyze**, puis le bouton **Test Chooser**.
- Les touches sont notées ainsi : [[Ctrl+S]].
- Les numéros orange sur les images correspondent aux listes numérotées placées en dessous.

> **Astuce.** Presque chaque outil de Datum Plot a un petit **?** à côté de son nom. Cliquez dessus pour ouvrir une courte fiche qui explique à quoi sert l’outil et comment l’utiliser.

## Installer, mettre à jour et démarrer

### Installation

1. Téléchargez `DatumPlot-x.y.z-setup.exe` depuis la page des versions (Releases) : github.com/Edgar-Mendonca/Datum-Plot/releases.
2. Lancez-le. Il s’installe pour votre propre compte Windows : les droits d’administrateur ne sont pas nécessaires.
3. La première fois, Windows peut afficher **Windows protected your PC** (Windows a protégé votre ordinateur), car le programme d’installation n’est pas encore signé. Cliquez sur **More info** (Informations complémentaires), puis sur **Run anyway** (Exécuter quand même).

Le premier démarrage prend un peu plus de temps, le temps que Datum Plot prépare son moteur Python. La barre d’état indique **Ready** (Prêt) une fois le moteur démarré.

### Mises à jour

Datum Plot recherche une nouvelle version à chaque démarrage. Lorsqu’une version est disponible, un bouton **Update x.y.z available** (Mise à jour x.y.z disponible) apparaît dans la barre de titre ; cliquez dessus, ou ouvrez **File › Updates** (Fichier › Mises à jour) et cliquez sur **Update now** (Mettre à jour maintenant). Le téléchargement est vérifié par sa somme de contrôle avant l’installation, puis Datum Plot redémarre tout seul. Vos projets ne sont pas modifiés.

![File › Updates : la version, la recherche de mises à jour et les liens vers GitHub.](img/updates.png)

### La page Home

![La page Home (File › Home).](img/home.png)

1. **New** (Nouveau). Datum Plot s’ouvre sur cette page. **Empty project** (Projet vide) : rien encore. **XY table** (Tableau XY) : un tableau sans graphique, pour saisir et analyser des données seulement. **XY table and graph** (Tableau XY et graphique) : le même avec son graphique. **Column table** (Tableau en colonnes) : des groupes côte à côte, pour les tests t et l’ANOVA. **Grouped table** (Tableau groupé) : lignes × séries avec leurs réplicats côte à côte, pour l’ANOVA à deux facteurs. **Matrix (3D) table** (Matrice 3D) : Z sur une grille X–Y, avec sa surface 3D. **Import data** (Importer des données) : un fichier CSV, TXT ou .xlsx. Un graphique peut être ajouté plus tard avec **Graph › New Graph** (Graphique › Nouveau graphique).
2. **Examples** (Exemples). De petits projets complets, avec des données réalistes, des analyses et des graphiques, chacun avec l’image de son graphique, rangés sous des titres : courbes et régression, comparaison de groupes, survie et fiabilité, tests médicaux, signaux et analyse thermique, cartes et graphiques spéciaux, graphiques 3D. Les boutons au-dessus n’affichent qu’un domaine à la fois : **Core** (le cœur), un module ou **3D**. Ouvrez-en un pour voir à quoi ressemble un projet abouti, puis remplacez les données par les vôtres. Vos projets récents sont listés plus bas. Si le projet ouvert a des modifications non enregistrées, Datum Plot demande d’abord s’il faut les enregistrer (aussi pour **New** et **Open**, nouveau et ouvrir).
3. **La page File** (Fichier). **New** (Nouveau), **Open** (Ouvrir), **Import** (Importer), **Save** (Enregistrer), **Save As** (Enregistrer sous), **Export** (Exporter), **Print** (Imprimer), le **User guide** (ce guide, en anglais, en chinois ou en français) et la **Roadmap** (Feuille de route) ; tout en bas **Options** et **Updates** (Mises à jour). La flèche en haut ramène au projet.

![Les exemples 3D (le bouton 3D).](img/samples.png)

### Modules

Les outils de chaque domaine sont réunis en modules : **Life Sciences / Bio-chem** (sciences de la vie : IC50 / EC50, survie, courbes ROC, Bland-Altman, kappa, aire sous la courbe), **Engineering & Materials** (ingénierie et matériaux : essais de traction, Weibull, Arrhenius, courbes S–N, DSC / TGA, pics, signaux, lissage, ajustement de surfaces) et **Quality** (qualité : cartes de contrôle, plans d’expériences) , **Analytical Chemistry** (chimie analytique : étalonnage, LOD et LOQ, échantillons inconnus) et **Astronomy** (astronomie : courbes de lumière et leurs périodes). Le socle (tableaux, statistiques, comparaison de groupes, régression, graphiques, mises en page, exports et AI Link) est toujours actif.

L’onglet **Modules**, après **Analyze**, présente un groupe par module actif : **Life Sciences** (IC50 / EC50, Survival : survie, Bland-Altman, ROC Curve : courbe ROC, Agreement : concordance, Area : aire), **Engineering & Materials** (Tensile Test : essai de traction, Weibull, Arrhenius, S–N Curves, DSC / TGA, Peaks : pics, Signal, Smooth : lissage, Surface Fit : ajustement de surface) et **Quality** (Control Chart : carte de contrôle, New Design : nouveau plan, Factorial Analysis : analyse factorielle, Process Assessment : évaluation du procédé). **Guided tasks** (tâches guidées) mènent un travail entier des fichiers aux résultats : **Compare Tensile Tests** (comparer des essais de traction, Engineering & Materials) prend un fichier par éprouvette, trouve la déformation et la contrainte (ou la charge et l’allongement, avec la section et la longueur utile) d’après leurs titres et unités, donne à chaque éprouvette son module, sa limite d’élasticité conventionnelle et sa résistance à la traction à partir de ses propres points, regroupe les éprouvettes en lots d’après le nom des fichiers, ajoute pour chaque lot un tableau de courbes avec son essai de traction, compare les lots et indique l’état de chaque éprouvette (utilisée, utilisée avec une remarque, ou ignorée et pourquoi). **Compare Dose–Response** (comparer des courbes dose-réponse, Life Sciences) lit une colonne de dose (avec son unité : nM, µM, M ou ng/mL, µg/mL…) et des colonnes de réponse, regroupe par nom les colonnes de chaque composé (Drug A rep 1, Drug A rep 2), peut normaliser chaque fichier sur ses propres témoins (véhicule ou DMSO = 100 %, blanc ou positif = 0 %, ou dose 0), ramène les doses à une unité, ajuste chaque composé, compare leurs CI50 et met l’axe des doses en échelle logarithmique. **Calibration and Unknowns** (étalonnage et inconnus, Analytical Chemistry) lit une colonne Sample, une colonne Concentration et une ou plusieurs colonnes de réponse : les lignes avec une concentration sont des étalons (une ligne nommée Blank compte pour 0), celles sans concentration des échantillons inconnus ; il ajuste la droite (droite, passant par zéro ou quadratique ; pondérée 1/x ou 1/x² au besoin), donne LOD et LOQ (3,3σ/S et 10σ/S) et lit chaque inconnu sur la droite avec son intervalle à 95 %, signalé sous les limites ou hors des étalons. **Modules › Analytical Chemistry › Calibration** fait de même sur un tableau que vous avez saisi. **Assess a Process** (évaluer un procédé, Quality) demande les limites de spécification (et une cible si vous voulez), puis lit les fichiers dans l’ordre du temps : une colonne de mesures (Value, Measurement, Diameter…) et, s’il y en a une, une colonne Subgroup (ou Batch, Lot) dont les valeurs égales forment les sous-groupes. **Process Assessment** montre la carte de contrôle, Cp et Cpk (σ intra-sous-groupes), Pp et Ppk (écart type global), Cpm, les parties par million hors spécification (observées et attendues), le test de normalité d’Anderson–Darling, un histogramme de capabilité et une droite de Henry, avec la façon dont chaque nombre a été obtenu. **Analyze a Light Curve** (analyser une courbe de lumière, Astronomy) prend un fichier par objet avec une colonne de temps (BJD, HJD, MJD…), une magnitude ou un flux, son erreur et un indicateur de qualité (les lignes dont l’indicateur n’est pas 0 sont écartées et comptées) ; **Light Curve** donne le périodogramme de Lomb-Scargle pondéré, la période avec son erreur type, la demi-amplitude, la probabilité de fausse alarme du pic le plus haut (sous 0,01, la période ne vient probablement pas du bruit) et la courbe repliée sur la période, les magnitudes sur un axe inversé. **Examples ▾** (Exemples) dans un groupe ouvre un projet d’exemple du domaine. L’onglet **Analyze** garde les analyses du socle.

Tous les modules sont actifs. Au premier démarrage, Datum Plot demande une fois **What do you work on?** (dans quel domaine travaillez-vous ?) : décochez un domaine inutile et ses commandes disparaissent de l’onglet **Modules**, d’**Analyze Data**, de la recherche de commandes et des exemples. Modifiez ce choix à tout moment avec le bouton **Modules** (sur l’onglet **Modules** et dans **View**, Affichage) ou dans **File › Options › Modules**. Rien n’est supprimé : un projet qui utilise un module désactivé s’ouvre et se recalcule comme d’habitude.

### Langue

La fenêtre parle anglais, 简体中文, 日本語, français ou español (0.6.0). Choisissez la langue dans **File › Options › Language** (Fichier › Options › Langue) ou dans l’onglet **View** (Affichage, groupe **Language**) ; elle change aussitôt, et vos données, titres et projets restent tels quels. Au premier démarrage, si Windows utilise l’une de ces langues, Datum Plot demande une fois s’il faut l’utiliser. Les menus, boîtes de dialogue, messages, fiches d’aide et résultats sont traduits ; les termes statistiques (valeur P, SD, SEM, CI, R², ANOVA…) restent en anglais, avec leur sens dans une info-bulle, sauf si vous cochez **Terms too** (termes aussi), et le texte que Datum Plot écrit dans les graphiques (titres d’axes, étiquettes) reste en anglais, comme la plupart des articles, sauf si vous cochez **Draw the graphs' own text in this language** (écrire le texte des graphiques dans cette langue). Les textes Méthodes, les classeurs exportés et la console restent en anglais. Les traductions sont faites par machine ; vos corrections sont les bienvenues sur GitHub.

## La fenêtre en un coup d’œil

![La fenêtre de Datum Plot avec un graphique ouvert.](img/window.png)

1. **Onglets.** **File** (Fichier) ouvre la page Fichier. **Data** (Données), **Analyze** (Analyser), **Modules** (Modules), **Graph** (Graphique), **Layout** (Mise en page), **Tools** (Outils), **View** (Affichage) et **Help** (Aide) affichent chacun leur propre ruban.
2. **Ruban.** Les outils de l’onglet actif, rangés en groupes nommés. Quand la fenêtre est étroite (un écran de portable), les groupes se replient depuis la droite en un bouton portant leur nom, par exemple **Style ▾** : cliquez dessus pour ses commandes. Sur un écran peu haut, la page Fichier présente ses commandes en une colonne compacte.
3. **Barre latérale.** Permet de passer de la feuille **Info** (Informations) du projet aux **Data** (Données), **Results** (Résultats), **Graphs** (Graphiques) et **Layouts** (Mises en page).
4. **Navigator** (Navigateur). Tous les tableaux de données, résultats, graphiques et mises en page du projet, avec des miniatures des graphiques. Faites un clic droit sur un élément pour le renommer, le dupliquer ou le supprimer ; **Show Only This Family** (N’afficher que cette famille, sur un tableau, un résultat ou un graphique) montre un seul tableau avec tout ce qui en découle. Renommer un tableau renomme aussi ses graphiques et résultats qui portent son nom.
5. **L’élément ouvert.** Ici un graphique ; ce peut aussi être un tableau de données, une feuille de résultats ou une mise en page.

Le champ **Tell me what you want to do** (Dites-moi ce que vous voulez faire), en haut (ou [[Ctrl+K]]), trouve n’importe quelle commande par son nom : tapez « log axis » (axe logarithmique) ou « t-test » (test t) et appuyez sur [[Enter]].

### Comment un projet est lié

Un projet contient des tableaux de données, des analyses, des graphiques et des mises en page :

- Un **data table** (tableau de données) contient les nombres.
- Une **analysis** (analyse) lit un tableau de données et produit une **results sheet** (feuille de résultats).
- Un **graph** (graphique) trace un tableau de données et peut afficher les courbes et les étoiles de significativité de ses analyses.
- Une **layout** (mise en page) dispose des graphiques et du texte sur une page.

Quand vous modifiez une valeur, chaque résultat et chaque graphique qui en dépendent sont recalculés. Vous n’avez jamais besoin d’« actualiser ».

## Tableaux de données

### Types de tableau

Choisissez le type de tableau qui correspond à votre expérience : **Data › New Table** (Données › Nouveau tableau).

![Data › New Table : choisir un type de tableau.](img/new-table.png)

1. **Familles de tableaux.** Data tables (tableaux de données), et Worksheets and 3D (feuilles de calcul et 3D).
2. **Les types.** Cliquez sur un type pour lire à quoi il sert ; double-cliquez pour le créer.

| Type | Ce qu’il contient | Analyses typiques |
|---|---|---|
| **XY** | des valeurs X (temps, dose, déformation…) et des séries Y avec réplicats | régression, ajustement de courbe |
| **Column** (Colonnes) | chaque colonne est un groupe | tests t, ANOVA, Bland-Altman, ROC |
| **Grouped** (Groupé) | deux facteurs : les lignes et les séries de données | ANOVA à deux facteurs |
| **Contingency** (Contingence) | effectifs des issues par groupe | khi-deux, test exact de Fisher |
| **Survival** (Survie) | une ligne par sujet : le temps, et 1 (événement) ou 0 (censuré) | Kaplan-Meier, test du log-rank |
| **Parts of whole** (Parties d’un tout) | les parts d’un total | fractions, secteurs et anneaux |
| **Many variables** (Variables multiples) | une ligne par échantillon, de nombreuses propriétés | régression multiple, ACP, classification |
| **Nested** (Imbriqué) | des groupes avec sous-groupes (lots, animaux) | test t et ANOVA imbriqués |
| **Worksheet** (Feuille de calcul) | des colonnes libres avec rôles, unités et formules | données brutes d’instrument |
| **Matrix** (Matrice) | des valeurs Z sur une grille X–Y | cartes de contours, surfaces 3D, ajustements de surface |

### Saisir les données

![Un tableau de données (onglet Data).](img/table.png)

1. **Data › Create, Data Sets, Editing, Number** (Données › Créer, Séries, Édition, Nombre). **Create** : **New Table** (Nouveau tableau), **New Graph** (Nouveau graphique), **Import** (Importer), **Several Files** (Plusieurs fichiers), **Digitize Graph** (Numériser un graphique). **Data Sets** : ajouter, supprimer et mettre en forme les séries, **Add 10 Rows** (Ajouter 10 lignes), **Fill Down** (Recopier vers le bas). **Editing** : **Find** (Rechercher), **Sort** (Trier), **Exclude** (Exclure), **Check Data** (Vérifier les données), **Column Formula** (Formule de colonne), **Transform** (Transformer), **Reshape** (Restructurer : empiler une valeur par ligne, désempiler en une série par groupe, scinder par groupe, réduire les lignes, retirer les doublons, combler les trous, statistiques par ligne et par colonne, tableau croisé, joindre un autre tableau par une colonne clé, filtrer les lignes selon des conditions ; chaque fois un nouveau tableau ; son ▾ contient **Matrix Tools** (Outils de matrice : mailler des points X, Y, Z dispersés en matrice, transposer, retourner, pivoter, agrandir, réduire ou recadrer une matrice, ou relever Z le long d’une ligne ; **Change Table Type** (changer le type du tableau : un nouveau tableau d’un autre type avec les mêmes valeurs, par exemple un tableau à colonnes en tableau à plusieurs variables pour un nuage 3D, l’original étant gardé ; 0.6.11 ; il garde les formules de colonnes dont les séries restent des colonnes simples, et les notes du nouveau tableau nomment celles laissées de côté, 0.6.20))). **Number** : plus ou moins de décimales, ou **As typed** (Tel que saisi). Dans une fenêtre étroite, les groupes les moins utilisés se replient d’abord.
2. **En-têtes.** Le titre et les unités de X, et le titre de chaque série de données. Double-cliquez sur un en-tête pour le modifier, ainsi que les réplicats ou le mode de saisie des valeurs. Les titres longs passent à la ligne, sur trois lignes au plus. Faites glisser le bord droit d’un en-tête pour élargir sa colonne ; double-cliquez sur ce bord pour l’ajuster au titre et aux valeurs.
3. **Cellules.** Tapez une valeur et appuyez sur [[Enter]]. Le copier-coller fonctionne avec les tableurs ([[Ctrl+C]], [[Ctrl+V]]) ; [[Ctrl+D]] recopie vers le bas. Les virgules décimales (1,5) sont comprises ; [[Ctrl+T]] colle en transposant (les lignes deviennent des colonnes).

Une série de données peut être saisie sous forme de réplicats (chaque valeur dans sa propre colonne) ou sous forme de **mean, SD and N** (moyenne, écart-type et N) ou de **mean, SEM and N** (moyenne, erreur-type de la moyenne et N) tirés d’un article ou d’un autre logiciel : choisissez-le dans l’en-tête de la série.

Pour exclure une valeur des graphiques et des analyses sans la supprimer, sélectionnez-la et appuyez sur [[Ctrl+E]] (**Data › Exclude**, Exclure). Les valeurs exclues apparaissent en italique bleu, barrées.

### Formules et transformations

- **Data › Column Formula** (Données › Formule de colonne) remplit une colonne à partir des autres, par exemple `(B - A) / A * 100`. La colonne se met à jour quand les données changent. Une série saisie en moyenne, SD (ou SEM) et N accepte trois formules séparées par des virgules, par exemple `sin(X), 0.1, 3` ; une seule formule ne remplit que la moyenne. Les dates aussi : `date(2026, 11, 5)`, `today()`, `year(X)`, `month(X)`, `day(X)`, et `days(B, A)` ou `hours(B, A)` pour le temps entre deux dates.
- **Data › Transform** (Données › Transformer) crée un nouveau tableau de valeurs transformées : logarithmes, 1/X, °C en K, soustraction d’une ligne de base, normalisation.
- **Data › Check Data** (Données › Vérifier les données) recherche les fautes de frappe, les valeurs manquantes et les valeurs qu’un axe logarithmique ne peut pas afficher.

### Importer

**Data › Import** (Données › Importer), ou **File › Import** (Fichier › Importer), lit les fichiers CSV, TXT et TSV, les classeurs .xlsx et les projets .pzfx. Un aperçu montre comment les colonnes seront lues ; choisissez la ligne d’en-tête et les réplicats, puis cliquez sur **Import**. Quand la colonne X contient des dates, **The X column holds dates** (La colonne X contient des dates) est coché pour vous. **Data › Several Files** (Données › Plusieurs fichiers) importe de nombreuses séries de mesures d’un coup : une série de données par fichier dans un seul tableau lorsqu’ils partagent les mêmes valeurs X, sinon un tableau par fichier. Toute importation indique combien de lignes et de colonnes contient le fichier et ce qui a été laissé de côté (un tableau prend au plus 500 colonnes et un million de lignes) ; **Several Files** liste aussi le sort de chaque fichier (autres feuilles d’un classeur laissées de côté, fichiers ignorés). Les plans de microplaques (96 et 384 puits) sont reconnus.

**Les fichiers HDF5 et NetCDF** (.h5, .hdf5, .he5, .nc, .nc4, .cdf) ouvrent la liste de leurs variables numériques, avec la taille et les unités de chacune. Cochez celles à charger et choisissez **X** ; une coordonnée comme le temps est choisie pour vous, ou choisissez **Row number** (numéro de ligne). Chaque variable à 1 dimension devient une série de données, de même que chaque colonne d’une variable à 2 dimensions. Les unités vont dans les titres et sur l’axe, les valeurs de remplissage deviennent des cellules vides, les valeurs compressées sont décompressées et les attributs du fichier sont gardés dans les notes du tableau (0.6.7).

### Les points d’une image de graphique

**Data › Digitize Graph** (Données › Numériser un graphique) lit les points d’un graphique publié à partir de son image (PNG, JPG, GIF, BMP ou WebP) dans un nouveau tableau. Cliquez sur **X mark 1** (repère X 1), puis sur une graduation de l’axe X dont vous connaissez la valeur, et tapez cette valeur ; faites de même pour **X mark 2**, **Y mark 1** et **Y mark 2**, en choisissant des repères éloignés. Cochez **Log** pour un axe à échelle logarithmique. Cliquez ensuite sur **Points** puis sur chaque point de la courbe ; un clic droit enlève le dernier, et **＋ Data set** (série) commence une autre courbe dans sa propre couleur. **Make Table** (Créer le tableau) donne une colonne X et une colonne par série, avec un graphique. Une image numérisée un peu de travers se lit quand même correctement, car chaque clic est mesuré le long de la droite qui passe par les deux repères de son axe.

### Dates et heures

La colonne X d’un tableau XY peut contenir des dates. Cliquez avec le bouton droit sur son en-tête (ou choisissez **Format X Column** (Format de la colonne X) dans le menu contextuel d’une cellule), puis **Dates** ou **Dates and times** (Dates et heures), et leur affichage : `5 Nov 2026`, `05-Nov-26`, `2026-11-05`, `05/11/2026` ou `Nov 2026`.

- Coller des dates dans une colonne X de nombres propose de la traiter comme des dates.
- Tapez ou collez les dates sous la forme `2026-11-05`, `5-Nov-26`, `5 Nov 2026`, `Nov 5, 2026` ou `05/11/2026`, avec une heure si vous voulez (`2026-11-05 14:30`). **File › Options › Dates** (Fichier › Options › Dates) indique si `05/11/2026` commence par le jour ou par le mois.
- Les dates sont gardées comme des nombres, les jours depuis le 1er janvier 1970, si bien que graphiques et ajustements les utilisent directement : le graphique a un axe de dates (**Format Graph › X Axis › Tick labels** (Mettre en forme › Axe X › Étiquettes) : automatique, jour et mois, mois et année, ISO ou numéro de semaine ; **Major ticks every** (Graduations principales tous les) : jour, semaine, 2 semaines, mois, 3 mois ou année), et une droite ajustée donne sa pente **par jour**, l’intersection avec l’axe X sous forme de date et la valeur à la première date.
- **Format Graph › Notes › Line at a date** (Mettre en forme › Notes › Ligne à une date) trace une ligne pointillée sur tout le graphique à la date saisie, avec une étiquette.
- Les classeurs exportés (.xlsx, .ods) contiennent de vraies dates. Les fichiers venant de Datum Plan s’ouvrent avec leurs dates déjà réglées.

## Analyses et résultats

### Choisir une analyse

![L’onglet Analyze.](img/analyze-tab.png)

1. **Analyze… et Test Chooser.** **Analyze…** (Analyser…) liste toutes les analyses ; **Test Chooser** (Choix du test) vous pose trois questions sur vos données et propose le test adapté.

Les autres groupes de l’onglet **Analyze** (Analyser) lancent directement une analyse : **Statistics** (Statistiques), **Compare Groups** (Comparer des groupes), **Regression** (Régression) et **More** (Plus) ; les analyses de chaque domaine sont sur l’onglet **Modules**. Les analyses prévues pour un autre type de tableau sont grisées ; survolez-en une, ou cliquez dessus, pour voir à quel tableau elle est destinée.

![Analyze… : recherche, toutes les analyses, les séries.](img/analyze.png)

1. **Recherche.** Tapez une partie d’un nom ou ce que vous voulez faire (« ANOVA », « IC50 », « peaks ») ; les flèches parcourent la liste.
2. **Analyses.** Celles qui conviennent au tableau ouvert viennent d’abord (**Suggested for this … table**, suggérées pour ce tableau), puis chaque groupe : statistiques, régression et ajustement, matériaux, comparaison de groupes, relations, survie, signaux et spectres.
3. **Analyze which data sets?** (Quelles séries analyser ?) Cochez les séries à inclure (**Select All** tout cocher, **Deselect All** tout décocher).
4. **Ce qu’elle fait.** Une courte explication de l’analyse choisie. **Next…** (Suivant…, ou un double-clic) ouvre ses options avec ces séries.

Les longues fenêtres d’options sont en onglets : l’ANOVA à un et deux facteurs a **Model** (Modèle), **Comparisons** (Comparaisons) et **Graph** (Graphique). Un encadré jaune en bas, **What will be done** (Ce qui sera fait), dit en mots simples ce qui sera calculé et suit chaque changement ; avec des mesures répétées, un petit schéma entoure les valeurs d’un même sujet. **Graph › Residual plots** (Graphiques des résidus) ajoute aux résultats les résidus, leur dispersion et un diagramme QQ normal, et les comparaisons peuvent être corrigées par le **false discovery rate** (taux de fausses découvertes). Les analyses choisies récemment sont listées en premier sous **Recently used** (Utilisées récemment). Dans les résultats, chaque comparaison donne les moyennes prédites des deux côtés, l’erreur-type de la différence, t et les degrés de liberté ; la différence « A vs B » vaut A − B. Dans l’onglet **Graph**, les étoiles peuvent aller jusqu’à \*\*\*\* (P ≤ 0,0001) pour les revues qui le demandent. En ANOVA à un facteur, le **?** à côté de **ANOVA** explique chaque variante (ordinaire, Welch, Brown-Forsythe, Brown-Forsythe avec la correction de Mehrotra, mesures répétées) et quand l’utiliser.

Quand les écarts types des groupes diffèrent, **Comparisons › Correction** propose **Games-Howell**, **Tamhane's T2** et **Dunnett's T3**, qui ne supposent pas des écarts types égaux. Dans l’onglet **Graph**, **Compact letters (a, b, ab)** (lettres compactes) écrit des lettres au-dessus des groupes au lieu des crochets : les groupes qui partagent une lettre ne diffèrent pas, et le plus haut reçoit a. **Format Graph › Table under the graph** (tableau sous le graphique) écrit n, la moyenne, l’écart type, l’erreur type, la médiane ou l’IC à 95 % sous chaque groupe d’un graphique en colonnes. **N-way ANOVA** (ANOVA à N facteurs, tableaux à plusieurs variables) prend autant de facteurs que voulu, chacun une variable dont les valeurs sont les niveaux, avec leurs interactions, les sommes des carrés de type II ou III, η² et ω² partiels et les moyennes des cellules.

![One-way ANOVA › Comparisons : chaque groupe contre un témoin.](img/comparisons.png)

1. **Onglets.** **Model** (le type d’ANOVA, le seuil de signification), **Comparisons**, **Graph** (les crochets et les étoiles).
2. **How many** (Combien). **Every pair** (chaque paire), **Each against a control** (chacun contre un témoin, à choisir) ou **Only the pairs I choose** (seulement les paires choisies) ; l’ANOVA à deux facteurs règle aussi **What to compare** (Que comparer).
3. **Le schéma.** Un cercle par moyenne et un trait par comparaison ; le témoin est plein. En dessous, le nombre de comparaisons.

### La feuille de résultats

![Une feuille de résultats : ajustement d’une courbe logistique.](img/results.png)

1. **Tableaux de résultats.** Les valeurs, avec leurs erreurs-types et leurs intervalles de confiance à 95 %. **Copy** (Copier) copie un tableau pour un tableur ou un document.
2. **La réponse.** Ce que l’analyse a trouvé, en termes simples.
3. **Vérifications.** Si les hypothèses sont respectées (par exemple, si les résidus se dispersent au hasard), avec une coche ou un avertissement.

En dessous se trouvent le texte **Methods** (Méthodes), prêt à coller dans un article (**Copy methods text**, Copier le texte des méthodes), et la légende de la figure. **Change…** (Modifier…) rouvre les options ; **Python code** (Code Python) montre le code Python à l’origine du résultat, pour le reproduire ailleurs. Cochez **Show on graph** (Afficher sur le graphique) pour tracer un ajustement ou les étoiles de significativité sur le graphique. Côté graphique, **Format Graph › Graph › Analyses** (Mettre en forme › Graphique › Analyses) liste les analyses du tableau : cochez celles que ce graphique montre et choisissez à côté de chacune les crochets que ce graphique trace (toutes les paires, les paires significatives ou aucun) et des étoiles ou des valeurs P ; **As the analysis** (comme l’analyse) suit les options de l’analyse. Si vous lancez une analyse que le tableau a déjà, Datum Plot propose d’abord de l’ouvrir (ou de la cocher sur le graphique affiché) ou d’en faire une autre (**Make Another**).

> **Astuce.** Vous ne savez pas ce que signifie une valeur ? Cliquez sur le **?** à côté, ou ouvrez **Help › Glossary** (Aide › Glossaire).

### Ce que Datum Plot sait analyser

- **Statistiques :** statistiques descriptives, tests de normalité, valeurs aberrantes, distributions de fréquences, fractions d’un total, intervalles de confiance bootstrap de la moyenne, de la médiane ou de l’écart-type, **Distribution Fit** (ajustement de lois : normale, log-normale, Weibull, gamma, exponentielle, logistique et Gumbel comparées par l’AIC, avec les tests de Kolmogorov-Smirnov et d’Anderson-Darling et un diagramme Q–Q), et corrélations partielles (Correlation › **Hold constant**, tenir constant).
- **Comparaison de groupes :** tests t (non apparié, de Welch, apparié), tests non paramétriques (P exacts dès que possible, ou approchés, sous **P value** (valeur P)), ANOVA à un et à deux facteurs avec comparaisons multiples, mesures répétées et modèles à effets mixtes, tests t multiples avec taux de fausses découvertes et graphiques en volcan, tests t et ANOVA imbriqués, tailles d’effet, puissance, ANOVA à trois facteurs, ANCOVA (groupes comparés en tenant compte d’une covariable). Les tests t, l’ANOVA à un facteur et la corrélation donnent aussi un **Bayes factor** (facteur de Bayes, BF₁₀) : combien de fois les données sont plus probables avec une différence que sans ; contrairement à une valeur P, il peut aussi montrer des preuves d’absence de différence. En ANOVA à un et deux facteurs, la partie **Comparisons** (Comparaisons) de la fenêtre fixe ce qui est comparé : en ANOVA à deux facteurs **the data sets within each row** (les séries dans chaque ligne), **the rows within each data set** (les lignes dans chaque série), **every cell with every other** (chaque cellule avec toutes les autres) ou les moyennes d’un facteur (effets principaux) ; **How many** (Combien) : chaque paire, chacun contre un témoin, ou seulement les paires choisies. Un petit schéma du tableau trace un trait par comparaison et remplit le témoin ; les crochets des comparaisons sont tracés sur le graphique.
- **Relations :** corrélation, comparaison de méthodes de Bland-Altman (différences, % ou rapports ; les rapports de préférence par les logarithmes), P des corrélations de rangs exact ou approché (**Rank correlations' P**), courbes ROC (l'intervalle de confiance de l'AUC par la méthode de DeLong ou celle de Hanley et McNeil, au choix sous **CI of the AUC** (IC de l'AUC)), tableaux de contingence (khi-deux, Fisher, risque relatif, rapport des cotes), concordance de jugements appariés (kappa de Cohen, tests de McNemar et de Bowker).
- **Régression et ajustement :** régression linéaire, ajustement de courbe à partir d’une bibliothèque d’environ 120 modèles classés en onze catégories (dont matériaux et physique, et biologie) par catégorie (chacun avec son équation et une petite image) ou de votre propre équation (**Save as My Function**, enregistrer dans Mes fonctions, la garde pour tous les projets ; ses valeurs de départ sont trouvées par une recherche à l’échelle des données quand vous les laissez vides, et **Try several starts** (essayer plusieurs départs) fait de même pour tout modèle ; chaque ajustement montre son **Fit status** (état), pourquoi il s’est arrêté et d’où il est parti, de sorte qu’un ajustement dont l’incertitude est inutilisable le dit), **IC50 / EC50** (courbes dose-réponse : chaque IC50 ou EC50 avec son IC à 95 %, la pente de Hill et le pIC50 ; normalisation à 0–100 % ; si les IC50 des composés diffèrent, et de combien), ajustements globaux et comparaison de modèles, bornes des paramètres (**Limits** : au moins, au plus), pondération par 1/Y², 1/Y (comptages) ou 1/SD² (l’écart type à chaque X), erreurs sur X comme sur Y (**Errors in X**, erreurs sur X : régression orthogonale, avec le rapport des deux écarts types), ajustements implicites de cercles, d’ellipses ou de toute équation f(X, Y) = 0 (**Implicit Fit**, ajustement implicite), bandes de confiance et de prédiction, interpolation, aire sous la courbe, lissage, régression multiple, logistique et de Poisson, analyse en composantes principales et classification, **MANOVA** (groupes comparés sur plusieurs variables à la fois), analyse **Discriminant** (discriminante : ce qui sépare les groupes, avec un tableau de classement), **Factor Analysis** (analyse factorielle par maximum de vraisemblance, rotation varimax) et régression pas à pas (**Multiple › Choose predictors**, choisir les prédicteurs, par AIC), toutes vérifiées avec R, ajustements de surface, splines de lissage.
- **Précision de l’ajustement** (Curve Fit) : **Intervals › Profile likelihood** (vraisemblance profilée) donne des intervalles à 95 % asymétriques, plus justes pour les courbes (comme confint de R pour les ajustements non linéaires) ; **Outliers › Find them with a robust fit and leave them out** (valeurs aberrantes) ajuste de façon robuste, repère les points par le taux de fausses découvertes Q (1 % par défaut) et ajuste le reste par les moindres carrés, en listant ce qui a été écarté ; **Hougaard's skewness** (asymétrie de Hougaard) dit à quel point chaque paramètre s’écarte d’un comportement linéaire ; **Compare each parameter between the data sets** donne chaque différence avec son IC à 95 % et P. Quand des valeurs de X se répètent, le **test des répétitions** demande si la courbe est aussi proche des données que les répétitions le sont entre elles. La régression linéaire de deux droites indique **où elles se croisent**, avec l’IC à 95 % de X.
- **Ajustements avancés :** **Regression › Fit and Rank** (ajuster et classer) ajuste tous les modèles de la bibliothèque (ou une catégorie) et les classe par AICc avec les poids d’Akaike, en signalant les modèles qui sont la même courbe écrite autrement ; **Segmented** (régression segmentée) ajuste une ligne brisée à un, deux ou trois points de rupture, tous ajustés, avec la pente de chaque segment et un test de la cassure ; **ODE Fit** ajuste une équation différentielle comme dY/dX = r*Y*(1 - Y/K), résolue numériquement, Y0 ajusté ; **Convolution Fit** ajuste un modèle flouté par la réponse de l’instrument (une gaussienne de largeur ajustée, ou une réponse mesurée dans un autre jeu de données).
- **Simulation et rééchantillonnage :** **Analyze › Simulate** (simuler) crée un tableau à partir d’un modèle avec un bruit aléatoire : une courbe (une équation avec les valeurs de ses paramètres, l’étendue de X, les points, les répétitions, et le bruit en écart type ou en % de Y) ajustée par la même équation, ou des groupes (moyennes, un écart type et n chacun) comparés par un test t ou une ANOVA à un facteur. Une étude de **Monte Carlo** répète l’analyse sur jusqu’à 2000 jeux simulés : pour chaque paramètre la moyenne, l’écart type, le biais et la fréquence à laquelle son IC à 95 % contient la vraie valeur, ou la fréquence de P < 0,05 (la puissance). Une graine redonne les mêmes données. **Curve Fit › Bootstrap** rééchantillonne les résidus pour l’intervalle à 95 % de chaque paramètre, et l’**analyse parallèle** (Horn) de l’ACP garde les composantes dont les valeurs propres dépassent celles de données aléatoires.
- **Séries temporelles :** **Analyze › Time Series** sur un tableau XY dont X contient des temps régulièrement espacés : l’**autocorrélation** (ACF et PACF avec la bande du bruit blanc, et le test de Ljung-Box), un modèle **ARIMA** (l’ordre saisi, avec une partie saisonnière, ou choisi par l’AICc) dont la prévision est tracée sur le graphique avec son intervalle à 95 %, ou une **décomposition saisonnière** en tendance, saison et reste (STL ou moyennes mobiles). Les modèles et les prévisions sont égaux à ceux d’arima et predict de R.
- **Survie :** courbes de Kaplan-Meier, test du log-rank et rapports de risques instantanés (hazard ratios).
- **Signaux et spectres :** détection de pics au-dessus d’une ligne de base (droite, polynôme, **moindres carrés asymétriques**, **boule roulante**, ou courbe **par des points d’ancrage**, trouvés pour vous ; faites glisser un carré sur le graphique pour en déplacer un, clic droit pour en ajouter ou en supprimer ; les données corrigées deviennent un nouveau tableau), ajustement de plusieurs pics à la fois (**Multi-peak Fit**, ajustement multi-pics : formes gaussienne, lorentzienne, de Voigt, pseudo-Voigt, avec traînée, Pearson VII, log-normale et asymétrique, une par pic si vous le souhaitez, une largeur commune, des paramètres fixés ou bornés, la ligne de base ajustée avec les pics ; chaque pic tracé en pointillés avec leur somme, et pour chacun le centre, la hauteur, la largeur à mi-hauteur, l’aire et le % de l’aire), spectres de Fourier et filtres, l’**enveloppe**, la **corrélation** entre jeux de données (ou d’un signal avec lui-même, pour sa période), la **convolution** et la **déconvolution**, la **densité spectrale de puissance**, le **rapport signal sur bruit**, les **temps de montée et de descente** et la **décimation** (tous dans Signal › Operation ; Smooth propose aussi des filtres médian et percentile glissants), et l’évolution des fréquences dans le temps : un **scalogramme en ondelettes** ou un **spectrogramme** (Signals › Operation), une carte de chaleur temps–fréquence, avec la fréquence la plus forte à chaque instant en tableau à tracer.
- **Qualité :** cartes de contrôle (valeurs individuelles, X̄–R, X̄–S, p) avec vérification des règles et Cp/Cpk ; **Analyze › New Design** (Analyser › Nouveau plan) crée un plan factoriel à deux niveaux (complet ou demi-fraction) à remplir, et Factorial Analysis (Analyse factorielle) donne les effets, un diagramme de Pareto et les effets principaux.
- **Matériaux :** essais de traction, résistance de Weibull, énergies d’activation d’Arrhenius, courbes de fatigue S–N (ajustées selon la norme ASTM E739, ou log S selon log N, sous **Fit** (Ajustement)), analyse thermique DSC et ATG.
- **Apprentissage automatique** (le module **Machine Learning**, apprentissage automatique) : **Classification** apprend à quel groupe appartient chaque ligne d’un tableau de plusieurs variables (l’**Answer**, la réponse : les titres de ligne ou une variable de numéros de groupe) d’après les autres variables cochées, par une **machine à vecteurs de support** (noyau RBF ou linéaire), une **forêt aléatoire** ou les **k plus proches voisins** (la machine à vecteurs de support et les k plus proches voisins mettent les prédicteurs à l’échelle). La **Cross-validation** (validation croisée : 5 blocs stratifiés par défaut, ou leave-one-out pour les petits tableaux) donne l’exactitude sur des lignes que le modèle n’a pas vues, l’exactitude équilibrée, le kappa de Cohen et la précision, le rappel et le F1 de chaque groupe, à côté de l’exactitude obtenue en devinant toujours le plus grand groupe ; la **matrice de confusion** (un tableau et une carte de chaleur), l’**importance par permutation** de chaque prédicteur (un diagramme en barres) et, avec deux prédicteurs, les **régions de décision**. Une **Seed** (graine, 1 par défaut) fait que les mêmes données donnent les mêmes nombres.
- **Apprentissage automatique : régression** (module Machine Learning) : **Regression** (régression) prédit un nombre (l’**Answer**, la réponse) à partir des autres colonnes cochées d’un tableau de plusieurs variables, par une **Random forest** (forêt aléatoire) ou un petit **Neural network** (réseau de neurones) ; chaque ligne est prédite par un modèle qui n’a pas appris d’elle (**Cross-validation**, validation croisée : 5 ou 10 blocs, ou leave-one-out), et son R², sa RMSE et sa MAE figurent à côté d’un ajustement par moindres carrés des mêmes prédicteurs, avec **Which predictors matter** (les prédicteurs qui comptent : la baisse du R² quand un prédicteur est mélangé) et **Predicted vs measured** (prédit contre mesuré). **Redundancy Analysis** (analyse de redondance) dit quelle part de plusieurs réponses les variables **Explanatory** (explicatives) cochées expliquent (variance contrainte et non contrainte, R² ajusté, tests par permutation du modèle et de chaque axe, un triplot). **Predict New Rows** (prédire de nouvelles lignes) applique un modèle à un tableau de nouvelles lignes dont les colonnes portent les noms des prédicteurs, en signalant les lignes hors de la plage apprise. La **Seed** (graine) fixe chaque étape aléatoire.

![Une feuille de résultats d’ANOVA à un facteur avec comparaisons multiples.](img/anova-results.png)

## Graphiques

### L’onglet Graph

![L’onglet Graph.](img/graph-tab.png)

1. **Graph** (Graphique). **New Graph** (Nouveau graphique), **Graph Type** (Type de graphique : nuage de points, barres, boîte à moustaches, violon, avant–après, courbes et d’autres) **Format Graph** (Mettre en forme : tous les réglages du graphique) et **Data Table** (Tableau de données, pour revenir aux données).
2. **Axes** (Axes). Axes logarithmiques et **Format Axes** (Mettre en forme les axes).
3. **Style** (Style). Des **Styles** (Styles) prêts à l’emploi pour les revues et les présentations (**Save This Graph's Style** garde le vôtre, apparence des séries comprise, et **File › Options › Style for new graphs** fait partir chaque nouveau graphique d’un style ; **Import .mplstyle File** (Importer un fichier .mplstyle) fait d’un fichier de style un style : couleurs, polices, tailles, traits, graduations et grille, et **Format Graph › Graph › Style file › Remove** (Retirer) l’enlève ; un style ne remplit que ce que vous n’avez pas réglé vous-même, les réglages changés dans Format Graph restant (couleurs, taille des symboles et épaisseur de trait d’une série aussi), sauf si **Format Graph › Graph › Styles › The style wins over my settings** (le style l’emporte sur mes réglages) est coché ; **Forget My Changes** (oublier mes changements) les rend aux styles), **Copy Look** (Copier l’apparence) vers d’autres graphiques, et **Colour Schemes** (Jeux de couleurs, dont certains adaptés aux daltoniens).
4. **Share** (Partager). **Export** (Exporter), **Copy Picture** (Copier l’image, à coller directement dans un document ou des diapositives), **Copy Embedded** (Copier en objet incorporé : un graphique que le document peut rouvrir dans Datum Plot) et **Print** (Imprimer).

Les autres groupes règlent les **Error Bars** (Barres d’erreur : la moyenne avec SD, SEM, IC à 95 % ou étendue, ou la médiane avec l’écart interquartile, l’étendue ou un IC à 95 %), affichent **Each Replicate** (Chaque réplicat), relient les points, et ajoutent un ajustement de courbe, des étoiles de significativité ou des annotations. L’apparence du graphique (texte, notes, **Axis Break**, **Size** (Taille), légende, axes encadrés) se trouve dans l’onglet **Format** voisin ; sur un graphique en colonnes, la légende nomme chaque groupe par sa couleur. Avec un **Axis Break** (Coupure d’axe), **Format Graph › Y Axis** (Mettre en forme › Axe Y) règle aussi la part de l’axe de chaque côté de la coupure et les graduations au-delà. Les graphiques XY d’un tableau à plusieurs variables acceptent aussi les coupures de l’axe X. Sur un axe coupé, **Reverse** (Inverser) retourne tout l’axe : les deux parties échangent leurs places, les valeurs vont donc du plus grand au plus petit de part et d’autre de la coupure ; le titre de l’axe et celui du graphique sont centrés sur l’axe entier, et les marques de coupure ont l’épaisseur des axes.

### Mettre en forme un graphique

Double-cliquez sur n’importe quelle partie d’un graphique (un axe, une série de données, le titre) pour la mettre en forme, ou cliquez avec le bouton droit sur un axe › **Format Axes** (Mettre en forme les axes), ou utilisez **Graph › Format Axes** (Graphique › Mettre en forme les axes). Il n’y a qu’une fenêtre Format Graph : ces commandes l’amènent à la page demandée, et elle agit toujours sur le graphique affiché (ouvrez-en un autre et elle le suit ; ouvrez un tableau ou des résultats et elle se ferme). Les changements s’appliquent aussitôt : [[Enter]] valide la valeur saisie et laisse la fenêtre ouverte. Le nom du graphique est affiché au-dessus ; dans le navigateur, l’aperçu de chaque graphique est sous son nom (clic droit › **Hide Previews** (Masquer les aperçus) pour gagner de la place). Faites glisser le bord droit du navigateur pour l’élargir. Ctrl+clic (ou Maj+clic) sélectionne plusieurs éléments : clic droit pour les supprimer ensemble, les ranger dans un dossier (**Move to Folder › New Folder…** (Ranger dans un dossier › Nouveau dossier)) ou colorer leur nom (**Text Colour**, couleur du texte) ou leur fond (**Fill Colour**, couleur de fond) ; clic droit sur un dossier › **Colour** (Couleur) pour le colorer. Les éléments d’un dossier ouvert sont dans un bloc légèrement ombré, pour voir où il se termine. Faites glisser un élément vers le haut ou le bas (ou clic droit › **Move Up** / **Move Down**, monter / descendre) pour ranger le navigateur dans votre ordre ; déposez-le sur un dossier, ou à côté d’un élément d’un dossier, pour l’y mettre. Clic droit sur un tableau › **Show Only This Family** (Afficher seulement cette famille) pour ne voir que ce tableau avec ses résultats, graphiques et mises en page ; **Show All** (Tout afficher) ramène le reste. Le **＋** à côté de Graphs crée un graphique de n’importe quel tableau ou copie le graphique ouvert avec sa mise en forme ; clic droit sur un tableau › **Duplicate with Graphs and Results** (Dupliquer avec graphiques et résultats) ou **Duplicate Table Only** (Dupliquer le tableau seul) ; clic droit sur une mise en page › **Copy Picture** (Copier l’image) ou **Export** (Exporter). Dans **Format Graph › Data Sets** (Mettre en forme › Séries), **Order** (Ordre) déplace les séries le long d’un graphique en colonnes (le tableau garde son ordre) ; sur un graphique groupé, **Rows** (Lignes) affiche, masque et ordonne les groupes de l’axe X, et **Graph Type** propose aussi des boîtes à moustaches et des violons groupés ; et **Fill** (Remplissage) et **Border** (Bordure) colorent barres, boîtes et violons.

![Format Graph, ancré à côté du graphique.](img/format.png)

1. **Pages.** **Data Sets** (Séries de données : symboles, couleurs, lignes, barres d’erreur, axe Y de droite, qui ne trace que le côté droit du cadre et suit **Frame sides › right**), **X Axis** (Axe X), **Y Axis** (Axe Y), **Graph** (Graphique : taille et polices ; des tailles à part pour le titre, les titres d’axes, les nombres des axes et la légende), **Legend** (légende) et les notes. La page **Legend** (aussi **Format › Legend Options** dans le ruban) affiche ou masque la légende et la place (un coin, à l’extérieur, ou **Custom place**, place libre en % du graphique) ; **Show with one data set** (afficher avec une seule série) donne une légende même pour une seule série ; elle règle un **Title** (titre), les **Columns** (colonnes, 1 à 6) et un **Frame** (cadre : épaisseur et couleur du trait, **Rounded** arrondi, couleur et opacité du fond). Sa liste contient chaque entrée telle que tracée : décochez-en une pour l’enlever, tapez **Its text** (son texte) pour la renommer dans la légende seulement, et utilisez ↑ ↓ pour l’ordre. Ces réglages suivent leur série quand vous la renommez ou la déplacez. **Add Entry…** (ajouter une entrée) construit votre propre entrée, avec un aperçu : une ligne (continue, tirets, pointillés ou tiret-point), un symbole, une ligne avec un symbole, une boîte pleine (avec un motif) ou du texte seul, qui se lit comme un titre en gras depuis le bord gauche de la légende ; ses couleurs, épaisseurs et taille ; **Edit…** (modifier) la change et × la retire. **Add Another Legend** (ajouter une légende) ajoute une deuxième légende (jusqu’à six) avec son titre, sa place, ses colonnes et son cadre ; la colonne **Legend** de la liste dit quelle légende montre chaque entrée. Faites glisser une légende sur le graphique pour la placer : elle prend une **Custom place** (place libre) là où vous la lâchez. Un encart de mise en page peut perdre sa carte blanche (clic droit › **Inset Without Its Card**), pour poser sur une page un graphique qui n’est qu’une légende. À côté du titre, **Use the graph's name** (utiliser le nom du graphique) en fait le titre (c’est le cas des nouveaux graphiques, masqué tant que **Show** n’est pas coché), et **Subtitle** (sous-titre) ajoute une ligne plus petite dessous (graphiques 3D compris) ; les titres et sous-titres longs passent à la ligne selon la largeur de tout le graphique (les deux parties d’un axe coupé), et une équation entre signes $ est mesurée telle qu’elle s’affiche et jamais coupée. Tout texte (titres, sous-titres, titres d’axes, noms des séries, textes et titres de légende, notes, texte d’une mise en page) se met en forme en tapant : `**gras**`, `*italique*`, `^exposant^` (m^2^) et `~indice~` (H~2~O), dans la police du graphique ; une étoile seule, comme dans `2 * 3`, reste une étoile. **X Axis › Label angle** (Axe X › Angle des étiquettes) incline les noms des groupes : automatiquement s’ils se chevauchent, ou toujours à 30°, 45° ou 90°. Sur chaque axe, **Numbers** (Nombres) les écrit en clair, en notation scientifique (1×10⁻³), en pourcentages ou avec séparateur de milliers, et **Reverse** (Inverser) fait aller l’axe du plus grand au plus petit ; **Numbers** propose aussi **Engineering** (ingénieur : 10k, 2.5m) et **Multiples of π** (multiples de π : π/2, π, 3π/2), et **Labels** (étiquettes) divise les étiquettes par π, 1000 ou tout autre nombre (le titre de l’axe l’indique, ×10³ ou / π) et fixe leur nombre de décimales (0.6.10) ; **Graph › Lines and ticks** (Lignes et graduations) règle l’épaisseur des axes ainsi que la longueur et l’épaisseur des graduations, principales et secondaires (vide = automatique ; les axes 3D les suivent aussi), **Graph › Gridlines** (quadrillage) règle l’épaisseur, la couleur et l’opacité du quadrillage, une épaisseur **minor** au-dessus de 0 ajoutant un quadrillage secondaire, **Graph › Frame sides** (côtés du cadre) affiche ou masque la ligne et les graduations de chaque côté et règle leur sens (vers l’intérieur, l’extérieur ou à cheval), et avec **Minor ticks** (graduations secondaires) coché, un axe peut en placer un nombre donné entre deux graduations principales, ou une toutes les tant d’unités ; **Graph › Bars** (Barres) règle la largeur des barres et, sur les graphiques groupés, l’écart entre les groupes ; **Horizontal** couche les graphiques en colonnes et groupés, et **Values on bars** (Valeurs sur les barres) écrit la moyenne, n ou les deux au bout de chaque barre. Sur les graphiques groupés en points ou en barres, **Subjects** (Sujets) relie chaque sujet (une colonne de réplicats) d’une ligne à l’autre ; sur les graphiques XY de moyennes, **Error as a shaded band** (Erreur en bande ombrée) dessine l’erreur en bande autour de chaque courbe. Les graphiques de survie peuvent afficher le **Number at risk** (nombre de sujets à risque) sous l’axe X, et deux groupes d’un tableau en colonnes peuvent être tracés en **Estimation plot** (graphique d’estimation) : chaque valeur et, sur un second axe, la différence des moyennes avec son IC à 95 %.
2. **Réglages.** Les modifications s’appliquent immédiatement.
3. **Le graphique** reste visible pendant que vous travaillez.

### Couleurs

![Graph › Colour Schemes (Graphique › Jeux de couleurs), à côté du graphique.](img/colours.png)

1. **Jeux de couleurs.** Cliquez sur l’un d’eux : le graphique change aussitôt, car la fenêtre se place à côté du graphique. Les jeux marqués **colour-blind safe** (adapté aux daltoniens) restent faciles à distinguer pour les personnes atteintes de l’un des trois types courants de daltonisme ; le jeu par défaut, Okabe-Ito, en fait partie.
2. **Ce que voient les lecteurs daltoniens.** Les trois colonnes montrent chaque jeu tel que le voient les personnes atteintes de protanopie, de deutéranopie et de tritanopie.

Vos propres couleurs se saisissent dans la dernière ligne (#hex, séparées par des virgules). Dans **Format Graph › Data Sets** (Mettre en forme le graphique › Séries de données), chaque couleur est un petit carré qui montre la couleur telle qu’elle est dessinée. Cliquez dessus pour le sélecteur de couleur (0.5.18) : un carré pour la saturation et la luminosité, une barre de teinte et une barre **Opacity** (opacité, l’intensité **Strength** d’un remplissage), des champs **HEX**, **R**, **G**, **B** et **Opacity %**, **Copy** (copier), le **Colour scheme** du graphique (jeu de couleurs), une palette **Standard**, vos couleurs **Recent** (récentes) et celles que vous gardez avec **＋ Add** (**Saved**, enregistrées pour tous les projets ; clic droit pour en retirer une), et **Automatic** (retour au jeu de couleurs) ; un carré marqué A est automatique. La **pipette** prend une couleur n’importe où à l’écran, y compris dans d’autres programmes : survolez (une loupe montre les pixels et leur HEX), cliquez pour la prendre ; Échap ou un clic droit abandonne et laisse la couleur telle qu’elle était. Le même sélecteur règle toutes les couleurs de l’application : entrées de légende, notes, quadrillage et cadre de la légende. Sur les graphiques à barres, boîtes et violons, le remplissage et la bordure des barres viennent d’abord, puis la forme, la taille, le remplissage et la bordure des symboles, chacun réglé à part. Barres, boîtes et violons peuvent aussi avoir un motif (**Pattern** : rayures, hachures croisées, points…) dans une couleur au choix (**Pattern colour**, dont la fenêtre règle aussi l’intensité du motif) et une épaisseur (**Pattern lines**), utile quand il y a plus de groupes que de couleurs. Sur ces graphiques, les symboles ont aussi leur propre case **Filled** (rempli), la bordure des barres ainsi que le remplissage et la bordure des symboles ont une intensité (**Strength**), et le carré **Error bars** (barres d’erreur) règle la couleur des barres d’erreur (automatique : la couleur du jeu). Un trait marque le début de chaque groupe de réglages. Une bordure de symbole automatique suit le jeu de couleurs : changer le remplissage ne la change plus. **Reset all colours** (Réinitialiser les couleurs) remet toutes les couleurs au jeu choisi. Pour modifier plusieurs séries à la fois, cliquez sur leurs lettres (Ctrl+clic ou Maj+clic pour en ajouter, **All** pour toutes) : une modification de l’une s’applique alors à toutes. Sur les graphiques sans barres, **Symbol fill** (remplissage du symbole) donne aux symboles une couleur intérieure propre (automatique : la couleur du symbole), et un symbole qui n’est pas **Filled** (rempli) est transparent, comme ceux de vos entrées de légende (0.5.19). Vos propres entrées de légende ont aussi une couleur de **fill** (remplissage) pour leur symbole (0.6.3). Pendant que la pipette choisit, Échap ou un clic droit l’abandonne sans fermer de fenêtre ni ouvrir de menu. Sur un graphique à axe coupé, la légende se place dans l’ensemble du tracé, par-dessus la coupure, sans jamais l’élargir. Un jeu de données sur l’axe Y de droite conserve la coupure d’axe (0.5.20), et les notes d’un axe coupé se placent en unités des données sur toutes ses parties : une note dans la partie haute y reste, et un cadre ou une flèche peut franchir la coupure. Toute fenêtre se déplace en faisant glisser sa barre de titre.

### Travailler sur le graphique

- Survolez un point pour voir ses valeurs : sur une moyenne, la moyenne, n, l’écart-type et l’erreur-type ; sur une valeur seule (quand le graphique montre chaque valeur), cette valeur avec sa ligne et son réplicat dans le tableau.
- Boîtes à moustaches : **Format Graph › Whiskers** (Moustaches) fixe où finissent les moustaches : du minimum au maximum (par défaut), Tukey (1,5 × IQR, valeurs au-delà en points) ou percentiles.
- Faites glisser une note pour la déplacer ; double-cliquez dessus pour la modifier. Dans **Format Graph › Notes**, la colonne **Line** (trait) règle le trait d’une ligne, d’une flèche, d’un cadre ou d’une ligne à X : son style (continu, tirets, pointillés, tiret-point) et son épaisseur en points (0.6.5).
- **Below data** (sous les données) trace une note sous les données (au-dessus du fond et du quadrillage), et ▲ ▼ ordonnent les notes : les suivantes sont tracées par-dessus les précédentes (0.6.17).
- **Format Graph › Legend › Text size** (taille du texte) fixe la taille de la légende en points (le même réglage que **Graph › Text sizes**). Dans une mise en page, chaque taille de texte qu’un graphique fixe garde sa proportion avec la taille de police du graphique, si bien qu’une légende plus petite reste plus petite (0.6.18).
- Chaque graphique garde son texte, ses titres et sa légende dans son image : quand quelque chose dépasserait le bord (une légende extérieure, les étiquettes d’un graphique polaire ou 3D), le tracé rétrécit pour faire de la place, et une légende plus large que son tracé prend une police plus petite. Une légende à la **Best place** (meilleure place) qui couvrirait encore des données passe hors du tracé. Sur un **diagramme de Taylor**, **Format Graph › Data Sets** propose les **Correlation ticks** (graduations de corrélation ; vide : moins sur un petit graphique) et l’affichage de r et du RMSD dans la légende ; il suit les séries masquées, les symboles, la place de la légende, et le maximum et le pas de l’axe X (0.6.19).
- Faites un clic droit sur un point pour l’exclure.
- **Zoom to a Box** (Zoomer sur un cadre), **Pan** (Déplacer la vue) et **Region Tools** (Outils de zone) se trouvent dans le menu contextuel du graphique ; [[Ctrl]] et la molette de la souris zooment la vue.
- **Region Tools** (Outils de zone) : faites glisser sur une partie des courbes et la zone reste sur le graphique. Déplacez-la ou tirez ses bords ; son panneau suit pendant le glissement, avec **Statistics** (statistiques), **Integrate** (intégrer), **Quick Fit** (ajustement rapide : une droite ou n’importe quel modèle), **Quick Peaks** (pics rapides) et **FFT**. **Keep** (garder) en fait une analyse liée, limitée à cet intervalle de X.
- [[Esc]] (Échap) arrête **Zoom to a Box**, **Pan** et **Region Tools** où que soit le clavier, et sinon ferme la fenêtre du dessus (une à la fois ; cliquez sur une fenêtre pour la mettre au-dessus). Quand on fait glisser le bord d’une zone, son rectangle suit, et le pointeur devient une flèche de redimensionnement sur les bords (0.6.16).

### Des graphiques pour chaque type de données

![Comparaison de groupes : chaque valeur, moyenne et écart-type, avec les étoiles de significativité de l’ANOVA.](img/anova.png)

Sur un graphique de matrice, la première page de Format Graph est **Plot** (tracé) : l’aspect propre au graphique au lieu d’une liste de séries de données. Choisissez **One colour** (une seule couleur) ou la palette, l’**Opacity** (opacité), les lignes de grille, bordures de cellules ou bords des barres (une couleur à eux, ou aucune, et leur épaisseur), la **Grid density** (densité de la grille) des surfaces et maillages, si les cartes de contours sont remplies, en lignes seulement ou les deux avec **Values on the lines** (valeurs sur les lignes), la valeur de chaque cellule écrite sur une carte de chaleur, et la largeur des barres 3D. **Set X and Y Values…** (définir les valeurs X et Y) remplace les valeurs X et Y de la matrice par des pas égaux d’une première à une dernière valeur (0.6.12).

Les nuages 3D, les lignes 3D et les surfaces à partir de points d’un tableau à plusieurs variables ont aussi une page **Plot** : une couleur ou le jeu de couleurs (ou la palette de la quatrième variable), l’**Opacity** (opacité), les **Symbols** (symboles) et leur taille, leur bordure, les **Drop lines** (lignes au sol) de chaque point, l’épaisseur de la ligne, les bords des triangles, et l’affichage des **Measured points** (points mesurés) (0.6.13).

Les graphiques ternaires, à bulles, vectoriels, en coordonnées parallèles, les matrices de nuages et les nuages avec marges ont aussi une page **Plot** : une seule couleur, l’**Opacity** (opacité), les symboles et leur taille, la **Largest bubble** (plus grosse bulle, en points de diamètre), la bordure des symboles, l’**Arrow width** (largeur des flèches) et l’épaisseur des lignes, là où le graphique les utilise (0.6.14).

![Un tableau matrice représenté en carte de contours avec un ajustement de surface.](img/contour.png)

![Une étude de survie : courbes de Kaplan-Meier avec les sujets censurés marqués.](img/survival.png)

Les graphiques XY peuvent aussi être des graphiques polaires (**Format Graph › Graph › Polar**, Mettre en forme le graphique › Graphique › Polaire) ou en cascade, chaque courbe décalée au-dessus de la précédente (**Graph › Graph Style › Waterfall**, Graphique › Style de graphique › Cascade). Les tableaux à plusieurs variables peuvent être des diagrammes ternaires (les trois premières variables en parts de 100 %) des graphiques à bulles (X, Y, taille et couleur des bulles), des nuages de points 3D (X, Y, Z et couleur) ou des champs de vecteurs (flèches en X, Y avec leurs deux composantes) ; les tableaux groupés peuvent être des diagrammes en radar (les lignes sont les rayons), et leurs barres, points, boîtes à moustaches et violons peuvent être disposés par ligne ou par série (**Format Graph › Arrange** (Disposition) : par série, chaque série forme un bloc de ses lignes, son nom en dessous) ; les tableaux matrices peuvent être tracés en cartes de contours, cartes de chaleur, surfaces 3D ou maillages filaires. Partout où un graphique a une barre de couleurs (ceux-ci, les cartes de chaleur groupées, les graphiques à bulles, les nuages 3D, les lignes 3D et les champs de vecteurs), **Format Graph › Data Sets** règle sa **Colour map** (palette de couleurs) : douze au choix, ordonnées (Viridis, Magma, Inferno…), arc-en-ciel (Turbo) ou divergentes autour d’une valeur centrale (Cool–warm, Red–blue, Spectral), et **Reverse** (Inverser) retourne n’importe laquelle. **Colour bar** (barre de couleurs) place la barre à droite, à gauche, en haut ou en bas, dans un coin du graphique, ou la masque, la met **Horizontal** ou **Vertical** quand sa place le permet (place automatique ou coin), et règle sa longueur (en % du côté du graphique), son épaisseur (mm), son **écart** au graphique (mm ; négatif la rapproche), son propre titre, ses propres **graduations** (longueur, épaisseur, sens) et son contour. Les réglages de graduations de la page Graph sont ceux des axes (axes 3D compris), pas ceux de la barre. **Colour bar range** (étendue de la barre de couleurs) fixe les valeurs que couvrent les couleurs (vide : d’après les données) sur les cartes, les surfaces et tout autre graphique en couleurs ; **Beyond the range** (au-delà de l’étendue) dessine les valeurs au-dessus ou au-dessous dans la couleur de l’extrémité, les omet ou leur donne une couleur à part, et **Triangle ends** (extrémités en triangle) marque les bouts coupés sur la barre (0.5.22). Sur une carte de chaleur ou une carte de contours, la lecture sous la souris donne aussi Z (la valeur de la case sur une carte de chaleur, lue entre les points de la grille sur une carte de contours) ; les graphiques 3D n’affichent pas de lecture, car un X et un Y à plat sous la souris tromperaient.

Un graphique XY peut aussi tracer des séries de données d’autres tableaux XY, chacune avec ses propres valeurs X : **Format Graph › Data Sets › Add from Another Table…** (ajouter depuis un autre tableau) liste leurs séries, et la liste **From other tables** (d’autres tableaux) règle la couleur, le symbole, la taille et la ligne de chacune, ou la retire. Le graphique suit ces tableaux quand ils changent (0.6.15).

Distributions (0.5.15) : un tableau en colonnes peut être un **Raincloud** (une moitié de violon, une boîte et les points), un **Ridgeline** (la densité de chaque groupe sur sa propre ligne de base) ou des **Kernel densities** superposées ; un tableau à plusieurs variables une **Scatter matrix** (chaque paire de variables, les densités sur la diagonale et la corrélation r au-dessus), un **Scatter with marginal distributions** (histogrammes, boîtes ou densités sur les bords) ou une **2D density** (des contours sur les points). **Format Graph › Density** règle la largeur de bande (la règle de Scott multipliée par un facteur : plus grand, plus lisse), les marges et le recouvrement du ridgeline.

Les tableaux à plusieurs variables peuvent aussi être une **Clustered heat map** (carte de chaleur classée : lignes et variables réordonnées par classification hiérarchique, avec leurs dendrogrammes), un **Correlation plot** (cercles de taille et de couleur selon r, les valeurs sous la diagonale), des **Parallel coordinates** (coordonnées parallèles : chaque ligne traverse les variables, colorée par son titre) ou une **Wind rose** (rose des vents : direction en degrés, puis vitesse, en 16 secteurs). Dans **Format Graph › Data Sets**, **Y axis** place un jeu de données sur l’axe de gauche, de droite, ou sur un **troisième** ou **quatrième** axe plus à droite, de la couleur du jeu de données.

Autres diagrammes et 3D (0.5.17) : un tableau en colonnes peut être un **Venn diagram** (diagramme de Venn : deux ou trois jeux d’éléments, chaque valeur un élément comme un numéro de gène ; les aires des cercles sont les effectifs et chaque région affiche le sien) ou un **Taylor diagram** (diagramme de Taylor : le premier jeu est la référence, les autres des modèles, chacun à son écart type et sa corrélation, avec des arcs d’égal écart quadratique centré). Un tableau XY peut être des **3D ribbons** ou des **3D walls** (rubans ou murs 3D, chaque jeu à sa profondeur). **Analyze › Parametric Surface** (surface paramétrique) crée un tableau U, V, X, Y, Z à partir de trois équations et trace la surface ; la surface 3D d’une matrice peut surmonter sa **carte de contours** (**Format Graph › 3D look**).

### Graphiques 3D

Les surfaces 3D sont éclairées, ce qui rend leur forme lisible (décochez **Format Graph › Graph › Light shading**, ombrage, pour des couleurs plates), et **Shadows on the floor and walls** (ombres au sol et sur les parois) ajoute des contours remplis sous la surface et ses profils sur les parois du fond. Des points mesurés hors grille (X, Y et Z dans un tableau à plusieurs variables) donnent une **3D surface from points** (surface 3D à partir de points) : Datum Plot les relie par des triangles et montre les points sur la surface. **Tilt** et **turn** (inclinaison et rotation) règlent la vue. Les graduations secondaires (**Format Axes › Minor ticks**) marchent aussi sur les axes 3D, avec leur propre longueur. Les graduations 3D suivent le sens des graduations (celui du style du graphique, ou **Format Graph › Graph › Frame sides**, côtés du cadre : X et Y suivent le côté bas, Z le côté gauche) et partent de la ligne de l’axe (0.6.5). La page **Z Axis** (axe Z, 0.5.21) règle l’étendue, le titre, l’espacement des graduations principales et les graduations secondaires de Z ; tant qu’on n’y touche pas, Z suit l’axe Y comme avant. L’espacement des graduations principales (**Major tick spacing**) marche sur les trois axes 3D. Dans une mise en page, un long titre reste dans son panneau.

Autres graphiques 3D (**Graph › Graph Type**, Graphique › Type) : des **3D bars** (barres 3D) pour les tableaux groupés (une barre par ligne et par série, de la hauteur de la moyenne) et les matrices (une barre par cellule, colorée selon Z) ; une **3D line** (ligne 3D) passant par X, Y et Z dans l’ordre des lignes, pour des trajets et trajectoires, colorée par une quatrième variable s’il y en a une ; et **plusieurs surfaces dans un même graphique** : dans un tableau à plusieurs variables, chaque variable après X et Y devient sa propre surface, chacune de sa couleur, avec une légende.

**Graph › 3D View** (vue 3D) ouvre ces graphiques 3D dans une visionneuse dessinée par la carte graphique : faites glisser pour tourner, la molette pour zoomer, clic droit glissé pour déplacer. Les surfaces qui se croisent sont toujours bien dessinées, chaque pixel étant trié selon sa profondeur. **Use This View** (utiliser cette vue) donne au graphique l’angle affiché (inclinaison et rotation), repris par les exports, mises en page et impressions ; **Copy View** copie l’image affichée ; **Reset** revient à la vue du graphique.

**Graph Tools › 3D** (outils de graphique › 3D), à côté de **Format** dès que le graphique est en 3D, regroupe tout cela : **3D View**, **3D Type** (type 3D), des vues toutes prêtes (**Corner**, **Front**, **Side**, **Top** : coin, face, côté, dessus), **Turn Left**, **Turn Right**, **Tilt Up** et **Tilt Down** (tourner, incliner), **Light Shading** (ombrage), **Shadows** (ombres) et **Colour Map** (palette). Une **3D waterfall** (cascade 3D, tableaux matrice) trace une courbe par colonne, par exemple un spectre par instant, décalée en profondeur et colorée selon le titre de sa colonne. **File › Home › Examples** (Exemples) propose huit exemples 3D prêts à l’emploi (le bouton **3D**).

## Mises en page et export

### Mises en page

Une mise en page dispose plusieurs graphiques et du texte sur une même page : une figure à plusieurs panneaux pour une revue, un poster ou une diapositive.

**Linked Cursor** (curseur lié, dans la barre de la mise en page) : passez sur un panneau XY, et le même X est marqué sur chaque panneau XY avec la valeur de chaque jeu de données. Tant qu’il est actif, son bouton est mis en évidence (0.6.4).

**Font ▾** (police, dans la barre de la mise en page) : la police des textes et des lettres de panneau de la mise en page, et **Same font for all graphs** (même police pour tous les graphiques), qui dessine chaque panneau dans cette police sans changer les graphiques eux-mêmes. **Options › Font for new layouts** (police des nouvelles mises en page) fixe la police de départ d’une nouvelle mise en page. Déplacer ou redimensionner un panneau ne redessine que la page, si bien que les grandes mises en page restent rapides (0.6.6). **Font ▾ › Font Size** (taille de police) fixe la taille de police de la mise en page, la plus petite taille du texte de ses graphiques, et **Same size for all graphs** (même taille pour tous les graphiques) donne cette taille à chaque graphique ; **Panel Letter Size** (taille des lettres de panneau) fixe celle des lettres. Les **Options** contiennent la taille de départ des nouvelles mises en page (0.6.17).

![Une figure à deux panneaux (onglet Layout).](img/layout.png)

1. **Layout** (Mise en page). **New Layout** (Nouvelle mise en page), **Panel Letters** (Lettres des panneaux : A, a, (a)), **Arrange** (Disposer : aligner et dimensionner les panneaux), **Journal Figure** (Figure de revue : sur une ou deux colonnes d’une revue) et **Add Graph** (Ajouter un graphique).
2. **La page.** Faites glisser un panneau pour le déplacer ; faites glisser un coin pour le redimensionner. Faites un clic droit sur un panneau pour d’autres choix.

Le groupe **Templates** (Modèles) crée un **Poster** (Poster) ou une **Slide** (Diapositive). Le groupe **Export** (Exporter) enregistre la page.

Quand une mise en page est ouverte, l’onglet coloré **Layout Tools › Arrange** (Outils de mise en page › Disposer) ajoute **Add Graph** (Ajouter un graphique), **Add Text** (Ajouter du texte), **Grid** (Grille), **Bring to Front** (Mettre au premier plan), **Send to Back** (Mettre à l’arrière-plan), **Delete Item** (Supprimer l’élément), les boutons **Align to Page** (Aligner sur la page : gauche, centre, droite, haut, milieu, bas) pour le panneau sélectionné, **Journal Figure**, **Panel Letters** et les boutons d’export. Les **lettres des panneaux** suivent l’ordre des panneaux, et une nouvelle mise en page prend les graphiques dans l’ordre du navigateur. Clic droit sur un panneau › **Earlier in Order** (plus tôt dans l’ordre) ou **Later in Order** (plus tard) le déplace d’une place, avec sa lettre ; **Letters by Position** (lettres selon la place, aussi dans **Arrange**) les attribue de gauche à droite, de haut en bas. Pour zoomer sur la page : les boutons **−** et **＋**, [[Ctrl+=]] et [[Ctrl+−]], ou [[Ctrl]] et la molette ; [[Ctrl+0]] revient à 100 %. Chaque mise en page garde son propre zoom tant que l’application est ouverte (0.5.23). **Add Text** (ajouter du texte), ou un double-clic sur un texte, ouvre la fenêtre **Text** : les mots, **Size** (taille ; vide : celle de la page), **Rotation** (en degrés, dans le sens inverse des aiguilles d’une montre, autour du milieu de la boîte du texte ; **90°** pour une étiquette le long du bord), **Font** (police) et **Bold** (gras).

### Export

![File › Export : les formats.](img/export.png)

1. **File › Export** (Fichier › Exporter) exporte le graphique ouvert.
2. **Formats.** **PNG** pour les diapositives et le web ; **TIFF** (300–1200 dpi, en CMJN si demandé) pour les revues ; les formats vectoriels **SVG**, **PDF** et **EPS**, qui restent nets à toutes les tailles. Une carte de chaleur ou une surface de milliers de cellules donne un gros fichier vectoriel : cochez **Format Graph › Graph › Vector files** (Fichiers vectoriels) pour dessiner ces couches en pixels à la résolution de l’export, les axes, traits et textes restant vectoriels (désactivé tant que vous ne le cochez pas). **Copy picture** (Copier l’image) place le graphique dans le presse-papiers.

Autres façons de partager, dans **Tools** (Outils) :

- **Export All Graphs** (Exporter tous les graphiques) en une fois.
- **Workbook** (Classeur) : tous les tableaux et résultats, en feuilles d’un fichier .xlsx ou .ods.
- **Slides** (Diapositives) : chaque graphique sur sa propre diapositive, et une diapositive par résultat (.pptx ou .odp).
- **Document** : les informations du projet, chaque graphique avec sa légende, chaque résultat et le texte des méthodes (.docx ou .odt).

Choisissez le type de fichier dans la boîte d’enregistrement. Les fichiers .ods, .odt et .odp sont au format OpenDocument, la norme ouverte.

### Des graphiques modifiables depuis un document

**Graph › Copy Embedded** (Graphique › Copier en objet incorporé, ou clic droit sur un graphique) copie le graphique avec ses données. Collez-le dans un document, des diapositives ou un classeur sous Windows : il ressemble à l’image, et **un double-clic dessus l’ouvre dans Datum Plot**. Modifiez les données, les couleurs ou les axes, puis cliquez sur **Update** (Mettre à jour) dans la barre du haut (ou fermez la fenêtre et choisissez **Update and Close**, Mettre à jour et fermer) : le graphique du document change. Les données voyagent dans le document, si bien qu’un collègue équipé de Datum Plot peut aussi l’ouvrir.

- **Copy Picture** (Copier l’image) reste le choix simple : une image sans lien avec Datum Plot.
- Sur Mac ou dans un navigateur, le graphique incorporé s’affiche comme une image et ne peut pas être ouvert.
- Le document montre le premier graphique de la fenêtre.
- Dans un traitement de texte, collez avec **Paste Special › Datum Plot Graph Object** (Collage spécial ; un collage simple peut donner une image).
- Si un double-clic ne fait rien, **Help › Check Embedded Graphs** (Aide › Vérifier les graphiques incorporés) fait le test et dit ce qui ne va pas.

### Impression

**File › Print** (Fichier › Imprimer) imprime un graphique avec un en-tête et un pied de page, ou l’enregistre en PDF.

## La console Python et l’automatisation

### Console Python

La console Python exécute votre propre code Python sur les données du projet.

![Tools › Python Console.](img/console.png)

1. **Code.** Écrivez le code Python ici. Vos tableaux sont disponibles sous forme de DataFrames pandas : `tables` les liste, `table(0)` est le premier, `tables['Name']` en désigne un par son nom.
2. **Run** (Exécuter), ou [[Ctrl+Enter]].
3. **Sortie.** Ce que vous affichez avec print, la valeur de la dernière ligne et toute figure que vous tracez avec `plt`.
4. **How to use** (Mode d’emploi). Un court guide intégré à la console ; **Examples** (Exemples) insère du code fonctionnel comme point de départ.

Prêts à l’emploi : `np` (numpy), `pd` (pandas), `stats` (scipy.stats), `scipy` et `plt` (matplotlib). `new_table('Name', data)` ajoute un tableau au projet ; `result('Analysis name')` renvoie les valeurs d’une analyse. Les variables sont conservées d’une exécution à l’autre jusqu’à ce que vous cliquiez sur **Reset** (Réinitialiser).

> **Remarque.** La console exécute le code que vous écrivez, avec vos droits, comme n’importe quel script Python. Les projets ne contiennent jamais de code : ouvrir un projet reçu de quelqu’un d’autre n’exécute jamais rien.

### Automatisation

![L’onglet Tools.](img/tools-tab.png)

1. **Python.** **Python Console** (Console Python), **My Analyses** (Mes analyses : le code enregistré avec **Save As My Analysis**, Enregistrer comme mon analyse) et **Notebook** (Notebook : le projet sous forme de notebook Jupyter ; le code de chaque analyse s’exécute sur les séries qu’elle a utilisées, et celui qui demande d’abord des données est montré comme esquisse). **Study › Export Study** (exporter l’étude ; aussi dans File › Export) enregistre tout le projet comme étude : un .zip avec le projet, les données de chaque tableau (.csv), un manifeste des versions et des réglages et séries de chaque analyse avec leurs sommes de contrôle, chaque résultat tel qu’affiché et chaque graphique (.svg). **Replay Study** (rejouer l’étude) en ouvre une, vérifie les données, refait chaque analyse et liste ce qui concorde (✓), ce qui diffère (✗) et des remarques comme une version de bibliothèque changée ; les valeurs concordent à 1 pour 10 000 près. Sans fenêtre : `DatumPlot.exe --replay etude.zip` écrit la même liste à côté de l’étude et se termine par 0 quand tout concorde. Votre assistant IA peut faire les deux par l’AI Link.

- **Analysis Template** (Modèle d’analyse) reproduit sur d’autres tableaux les analyses d’un tableau (avec leurs options) et l’apparence de son graphique. Les séries de chaque analyse sont retrouvées dans les autres tableaux par leur nom (casse, espaces et unités entre parenthèses n’y changent rien), leur ordre peut donc différer ; la fenêtre montre d’avance ce que reçoit chaque tableau, et une analyse dont un tableau n’a pas les séries (ou les a en double) est ignorée, avec la raison. Les séries sans titre vont par position.
- **Batch Process** (Traitement par lots) prend un tableau modèle et de nombreux fichiers : chaque fichier devient un tableau avec ces analyses et un graphique, et les réponses sont regroupées dans une même liste. X est la colonne portant le titre X du modèle, où qu’elle soit dans chaque fichier (sinon la première), les séries sont retrouvées par nom, **Every sheet with numbers is a run** (chaque feuille avec des nombres est une série de mesures) prend aussi les autres feuilles d’un classeur, et le résumé donne l’état de chaque série (fait, fait avec avertissements, ignoré et pourquoi) à côté de sa réponse.

### AI Link

**Tools › AI Link** (lien IA) permet à votre propre assistant IA (Claude Desktop ou Claude Code, par MCP, avec votre propre compte) de lire et de modifier le projet ouvert.

1. **Turn on** (activer). Seuls les programmes de cet ordinateur peuvent atteindre le lien, avec une clé qui change à chaque fois. Il reste actif jusqu’à ce que vous le désactiviez.
2. **Add to Claude Desktop** (ajouter à Claude Desktop, une seule fois). Datum Plot enregistre **Datum Plot.mcpb** dans le dossier Téléchargements ; faites-le glisser sur Claude Desktop › Settings › Extensions et cliquez sur **Install**. Pour Claude Code, copiez la commande de la fenêtre et exécutez-la une fois.
3. **Demandez** dans une nouvelle conversation, par exemple *« Mets ces valeurs dans un tableau en colonnes avec un graphique »*.

Chaque modification de l’assistant s’affiche aussitôt, compte pour une étape d’**Undo** (annuler), et une note en bas indique ce qui a été fait. L’assistant n’enregistre jamais le projet sans que vous le demandiez et demande avant de supprimer. Il peut créer et remplir des tableaux, ajouter des analyses avec les options demandées (par exemple *« Compare ces groupes par une ANOVA à un facteur avec le test de Dunnett contre Control »*), vous lire leurs résultats et leurs vérifications, et définir des formules de colonne. Il met en forme les graphiques comme demandé (*« barres avec SEM, 85 mm de large, axe Y à partir de 0 »*), regarde le graphique obtenu pour vérifier son travail et l’enregistre comme image à l’endroit indiqué. Toutes les autres commandes ont aussi un outil : mises en page, import de fichiers de données, export du projet (classeur, diapositives, document, notebook), modèles, nouveau projet ou ouverture d’un projet ; l’assistant demande avant de remplacer un fichier ou un projet non enregistré.

## Fichiers

- **Save** (Enregistrer, [[Ctrl+S]]) conserve tout le projet dans un seul fichier `.dplot` : tableaux, analyses, graphiques et mises en page. L’enregistrement est atomique : un plantage ou un disque plein ne laisse jamais un fichier à moitié écrit.
- **Open** (Ouvrir, [[Ctrl+O]]) ouvre un fichier `.dplot` ; vous pouvez aussi double-cliquer dessus dans Windows.
- Datum Plot enregistre une copie de récupération toutes les quelques minutes (**File › Options**, Fichier › Options). S’il se ferme de façon inattendue, il propose de récupérer votre travail au démarrage suivant.
- **Undo** (Annuler) et **Redo** (Rétablir), [[Ctrl+Z]] et [[Ctrl+Y]], permettent de revenir sur chaque modification. Le **▾** à côté d’eux dans la barre d’accès rapide liste les dernières étapes par leur nom (comme *Typing*, saisie, ou *Format graph*, mise en forme du graphique) ; choisissez-en une pour revenir de plusieurs étapes d’un coup. **Save As** (Enregistrer sous) s’y trouve aussi.

## L’aide dans l’application

![L’onglet Help.](img/help-tab.png)

1. **Learn** (Apprendre). **Guide** (ce guide), **Getting Started** (Premiers pas), **Roadmap** (Feuille de route : ce que Datum Plot fera, et quand), **Glossary** (Glossaire), **What Is This Tool?** (Qu’est-ce que cet outil ?), **Statistics Guide** (Guide des statistiques), **Test Chooser** (Choix du test), **Shortcuts** (Raccourcis) et **Tell Me** (Dites-moi).
2. **Updates** (Mises à jour). **Check for Updates** (Rechercher des mises à jour).

![Help › Guide : choisir une langue.](img/guide-dialog.png)

1. **Langues.** English, 中文 or Français. Le guide est téléchargé depuis GitHub, vérifié par sa somme de contrôle, enregistré dans votre dossier Téléchargements, puis ouvert.

## Quel test choisir

| Votre question | Vos données | Analyse |
|---|---|---|
| Deux groupes diffèrent-ils ? | deux colonnes de valeurs | test t (Mann-Whitney si la distribution n’est pas normale) |
| Les mêmes éléments ont-ils changé ? | avant et après, appariés par ligne | test t apparié (Wilcoxon si la distribution n’est pas normale) |
| Trois groupes ou plus diffèrent-ils ? | des colonnes de valeurs | ANOVA à un facteur avec comparaisons multiples (Kruskal-Wallis si la distribution n’est pas normale) |
| Deux facteurs ont-ils un effet ? | tableau groupé | ANOVA à deux facteurs (à mesures répétées si les mêmes sujets sont mesurés plusieurs fois) |
| Les proportions sont-elles différentes ? | des effectifs | khi-deux ou test exact de Fisher |
| Quelle relation entre X et Y ? | XY | régression linéaire ou ajustement de courbe |
| Deux variables varient-elles ensemble ? | deux colonnes | corrélation |
| Lesquels de nombreux gènes ou protéines ont changé ? | tableau groupé, une ligne chacun, deux séries | tests t multiples et graphique en volcan |
| Deux méthodes concordent-elles ? | valeurs appariées | Bland-Altman |
| Deux évaluateurs concordent-ils ? | tableau de contingence de jugements appariés | Concordance (kappa de Cohen) |
| Les groupes diffèrent-ils une fois la covariable prise en compte ? | XY : covariable en X, une série par groupe | ANCOVA |
| Un test détecte-t-il bien une affection ? | valeurs des témoins et des cas | courbe ROC |
| Combien de temps avant un événement ? | temps avec événements et sujets censurés | Kaplan-Meier et test du log-rank |

> **Astuce.** **Analyze › Test Chooser** (Analyser › Choix du test) vous pose ces questions.

## Glossaire

| Terme | Signification |
|---|---|
| **Data set** (Série de données) | Une série de valeurs dans un tableau (une colonne, ou un groupe de colonnes de réplicats). |
| **Replicate** (Réplicat) | Une mesure répétée de la même chose. |
| **SD** (Écart-type) | Mesure de la dispersion des valeurs. |
| **SEM** (Erreur-type de la moyenne) | Précision avec laquelle la moyenne est connue (SD/√n). |
| **95% CI** (Intervalle de confiance à 95 %) | L’intervalle qui contient la vraie valeur avec une confiance de 95 %. |
| **P value** (Valeur P) | La probabilité d’observer une différence aussi grande s’il n’existait aucune différence réelle. |
| **Bayes factor (BF₁₀)** (Facteur de Bayes) | Combien de fois les données sont plus probables s’il y a une différence que s’il n’y en a pas ; au-dessus de 3, preuve modérée d’une différence ; en dessous de 1/3, preuve modérée d’absence de différence. |
| **R²** | La part de la variation expliquée par la droite ou la courbe ajustée. |
| **Censored** (Censuré) | Un sujet chez qui l’événement ne s’était pas encore produit lors du dernier suivi. |
| **Residual** (Résidu) | L’écart entre un point et la courbe ajustée. |

## Raccourcis et dépannage

### Raccourcis

| Touches | Action |
|---|---|
| [[Ctrl+S]] / [[Ctrl+Shift+S]] | Enregistrer / Enregistrer sous |
| [[Ctrl+O]] / [[Ctrl+N]] | Ouvrir / Nouveau |
| [[Ctrl+Z]] / [[Ctrl+Y]] | Annuler / Rétablir |
| [[Ctrl+C]] / [[Ctrl+V]] | Copier / coller (fonctionne avec les tableurs) |
| [[Ctrl+E]] | Exclure ou inclure des valeurs |
| [[Ctrl+D]] | Recopier vers le bas |
| [[Ctrl+C]] sur un graphique | Copier le graphique comme image |
| [[Ctrl+P]] | Imprimer |
| [[Ctrl+K]] | Dites-moi ce que vous voulez faire |
| [[F1]] | Tous les raccourcis |

### Dépannage

- **La barre d’état indique que le moteur graphique n’est pas disponible.** Cliquez sur **Tools › Restart Engine** (Outils › Redémarrer le moteur). Si le problème persiste, réinstallez Datum Plot depuis la page des versions (Releases) ; vos projets ne sont pas concernés.
- **Une analyse indique qu’elle ne peut pas être calculée.** Le message en donne la raison (trop peu de valeurs, valeurs identiques, X manquant). Corrigez les données ou choisissez d’autres séries de données avec **Change…** (Modifier…).
- **Un graphique n’affiche aucun point sur un axe logarithmique.** Les valeurs nulles ou négatives ne peuvent pas être tracées sur un axe logarithmique ; **Data › Check Data** (Données › Vérifier les données) les repère.
- **Autre problème.** L’étape concernée est refusée et votre projet reste tel quel ; les détails se trouvent dans `crash.log`, dans le dossier de données de l’application. Merci de le signaler via **Help › Report an Issue** (Aide › Signaler un problème).
