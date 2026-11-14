# Projet HSS : expérience de faux souvenirs (paradigme DRM) avec goxpyriment

> Prompt à donner à Claude Code, lancé dans le dossier du dépôt `drm-faux-souvenirs`.
> Le professeur recommande de sauvegarder ce prompt dans un fichier `description.md` du dépôt.

## 1. Contexte

Je suis Hector de Laage, élève de 3e année à l'École polytechnique. Ce projet valide le séminaire HSS_51H05 « Approches expérimentales de la cognition » de Christophe Pallier (NeuroSpin), auteur de la bibliothèque goxpyriment.

Je travaille sous **Windows**, dans **VS Code** et PowerShell. Go et Git sont installés et configurés (`user.name`, `user.email`). Le dossier courant est mon dépôt GitHub public `drm-faux-souvenirs`, déjà relié à GitHub (`origin`, branche `main`). Il contient déjà `go.mod` et `go.sum` (module créé avec `go mod init`), et j'ai lancé `go get github.com/chrplr/goxpyriment`. Vérifie au début l'état réel du dépôt (`git status`, `git remote -v`, `go version`, contenu de `go.mod`).

Je suis aussi le projet dans une conversation Claude séparée, qui lit le dépôt GitHub. **Pousse donc ton travail sur GitHub à la fin de chaque étape validée**, avec mon accord, pour qu'il puisse être relu.

Je débute en Go : explique brièvement ce que tu fais, et garde un code simple et lisible, inspiré des exemples officiels.

## 2. Ce que demande le professeur (consignes officielles)

Consignes de validation (forum Moodle « Validation du cours »), option 2 :

- Programmer une expérience cognitive, la faire passer à **une dizaine de personnes au minimum** et analyser les résultats.
- Créer un dépôt GitHub qui contient :
  - le **code source *portable*** du programme expérimental, qui doit pouvoir s'installer et s'exécuter facilement sur n'importe quel ordinateur ;
  - un **document en markdown** qui décrit le but de l'expérience et les résultats. Tout peut tenir dans le `README.md`, ou dans un notebook Python ou R.
- Utiliser **GitHub Pages** pour que le rapport soit facile à lire.
- La note tient surtout compte de la **clarté**.

Guide « Howto-projects » (cours 6) :

- Viser la **science reproductible** : programmation lettrée (notebooks qui mêlent code et texte) et contrôle de version (Git). Il faut garder une trace de chaque étape, de la sélection du matériel jusqu'à l'analyse finale, et pas seulement les résultats.
- L'exemple de référence est https://chrplr.github.io/PCBS-LexicalDecision/. Sa structure à imiter : préparation des stimuli à l'aide de scripts reproductibles (base **Lexique**, https://www.lexique.org), création de la liste des essais, passation, analyse. L'analyse comprend une partie descriptive (moyennes par participant et par condition, graphique) et une partie inférentielle (tests t, ANOVA intra-sujet ou modèle mixte).
- Autre exemple d'analyse du professeur : https://github.com/chrplr/mental-rotation-analysis, avec les données individuelles dans `./data` et un notebook Python (ou R).

Réponse du professeur sur mon projet (12 nov. 2026) :

- Le projet est validé.
- La manipulation entre groupes (avertir ou non du piège) l'intéresse, mais elle demanderait trop de participants.
- Il conseille une manipulation **intra-sujet du nombre d'associés par liste**, mais pas 4 contre 12 : 12, c'est trop, et cela limite le nombre de leurres possibles alors qu'il faut **le plus de mesures possible**. Il propose **1 contre 6**.

## 3. Hypothèse et plan expérimental

**Question.** Dans le paradigme DRM (Deese, 1959 ; Roediger & McDermott, 1995), on étudie des mots associés à un « leurre critique » jamais présenté (lit, rêve, nuit… pour *sommeil*). Au test, ce leurre est souvent « reconnu » à tort. Le taux de fausse reconnaissance du leurre critique augmente-t-il avec le nombre d'associés étudiés ? La référence est Robinson & Roediger (1997), qui ont fait varier le nombre d'associés de 3 à 15.

**Hypothèse.** La fausse reconnaissance des leurres critiques est plus élevée après 6 associés qu'après 1 seul. Après 1 associé, elle devrait rester proche du taux de fausses alarmes sur des mots nouveaux non reliés.

**Plan.** Un seul facteur intra-sujet, le nombre d'associés étudiés : **1 contre 6**.

- **24 thèmes** DRM. Chacun a un leurre critique et au moins 6 associés, classés par force d'association décroissante.
- Pour chaque participant, **12 thèmes sont en condition « 1 associé »** (on présente seulement l'associé n° 1, le plus fort) et **12 en condition « 6 associés »** (associés n° 1 à 6).
- **Contrebalancement** en 2 versions, A et B, où l'attribution des thèmes aux conditions est inversée. La version est choisie selon la parité du numéro de participant (option `-s`) et enregistrée dans les données.

**Déroulé d'une passation (environ 10 à 12 min) :**

1. **Consentement et instructions** en français. Il s'agit d'une tâche de mémoire : « des mots vont défiler, essayez de les retenir ». Il ne faut **pas** révéler le piège.
2. **Entraînement** très court : 1 mini-liste de 3 mots hors thèmes, puis 4 essais de test, pour apprendre les touches.
3. **Phase d'étude** : 12 + 72 = **84 mots**. Les thèmes sont présentés en **blocs**, dans un ordre aléatoire. Dans chaque thème, les associés apparaissent par **force décroissante**, comme dans le DRM classique. Chaque mot est centré, en minuscules, et reste **1 000 ms** à l'écran, suivi de **500 ms** d'écran vide, avec une croix de fixation au début. Toutes les durées sont des constantes faciles à modifier.
4. **Tâche distractrice** d'environ 60 s, pour empêcher la répétition mentale et l'effet de récence. Exemple : vérifier des additions simples (« 7 + 5 = 13 ? »), avec des réponses au clavier enregistrées.
5. **Test de reconnaissance** « vu / pas vu » : **72 items** en ordre aléatoire, chacun affiché jusqu'à la réponse. Touches **F = pas vu** et **J = vu**, toujours rappelées à l'écran. On enregistre la réponse et le temps de réaction. Les items se répartissent ainsi :
   - les **24 leurres critiques**, 12 par condition ;
   - **24 mots étudiés** : l'associé n° 1 de chaque thème, ce qui donne 12 par condition, appariés ;
   - **24 mots nouveaux non reliés** aux thèmes, appariés aux leurres critiques en longueur et en fréquence (Lexique383). Ils servent de ligne de base des fausses alarmes.
6. **Questions finales** : « Avez-vous noté ou répété des mots par écrit ? » (oui/non), puis « Avez-vous remarqué quelque chose de particulier dans les listes ? » (texte libre, si goxpyriment le permet facilement ; sinon, oui/non). Si le texte libre est trop compliqué, garde une version simple et signale-le.
7. **Débriefing** : expliquer le principe des faux souvenirs DRM et remercier le participant.

Option à prévoir sans l'activer par défaut : un drapeau `-warn` qui ajoute avant l'étude un avertissement explicite sur le piège. Cette variante entre groupes pourra servir d'extension si j'ai beaucoup de participants. Elle est enregistrée dans les données.

## 4. Matériel (point le plus délicat)

- **N'invente pas de normes d'association.** Les listes doivent venir de sources publiées et citées dans le README. Pistes à vérifier :
  - des listes DRM françaises publiées ;
  - les normes d'associations verbales de Ferrand & Alario (1998, *L'Année psychologique*) ;
  - le *Dictionnaire des associations verbales du français* (Debrenne) ;
  - des traductions des listes de Roediger & McDermott (1995) ou de Stadler, Roediger & McDermott (1999), vérifiées avec des normes françaises.
- Si tu n'as pas accès à ces sources, **arrête-toi et demande-moi**. Je peux fournir des fichiers. Ne remplis jamais les listes « au jugé » sans le signaler clairement.
- Contraintes sur les listes :
  - pas de doublons de mots entre thèmes ;
  - aucun associé n'est le leurre d'un autre thème ;
  - mots courants, sans accents problématiques pour l'affichage (vérifie que la police affiche bien é, è, à, ç…).
- Pour les mots nouveaux non reliés, écris un **script Python reproductible** (`scripts/select_new_words.py`). Il télécharge ou lit `Lexique383.tsv`, puis sélectionne des noms appariés aux leurres en longueur et en fréquence (`freqfilms2` ou `freqlivres`) et sans lien avec les thèmes. Ses paramètres et sa graine aléatoire sont fixés et documentés.
- Format des fichiers, **embarqués dans le binaire** avec `//go:embed` comme dans l'exemple `Lexical_decision_French` :
  - `stimuli/drm_lists.csv` : `theme_id,critical_lure,assoc1,…,assoc6,source` ;
  - `stimuli/new_words.csv` : `word,length,freq,matched_to`.
- **Valide strictement le CSV au chargement**, comme dans `Lexical_decision_French` : une ligne invalide doit provoquer une erreur explicite, jamais être ignorée en silence.

## 5. Code avec goxpyriment

- Commence par **lire la documentation et les exemples** de goxpyriment avant d'écrire du code :
  - `docs/CreatingYourOwnExperiment.md`, `docs/GettingStarted.md`, `docs/API.md` ;
  - les exemples `examples/Lexical_decision_French`, `examples/Stroop_task`, `examples/Memory-Scanning` et `demo_text_input`.

  Ils sont dans le dépôt https://github.com/chrplr/goxpyriment, ou dans le cache des modules Go (`go env GOMODCACHE`). Utilise uniquement des fonctions qui existent réellement dans l'API, et vérifie leurs signatures.
- Structure attendue, à l'image des exemples :
  - `control.NewExperimentFromFlags(...)` puis `defer exp.End()` ;
  - `exp.AddDataVariableNames(...)` ;
  - `exp.Run(func() error {...})`, avec `exp.ShowInstructions`, `exp.ShowTimed`, `exp.ShowAndGetRT`, `exp.Data.Add` et `exp.Data.Save()` **après chaque phase** ;
  - `stimuli.NewTextLine` et `stimuli.NewFixCross` ;
  - `design.ShuffleList` ;
  - pour finir, `exp.ShowEndMessage`, et la gestion de `control.IsEndLoop(err)`.
- Les drapeaux standards doivent fonctionner : `-w` (fenêtre), `-s <id>` (participant), `-d` (écran). On teste avec `go run . -w -s 1`.
- **Une ligne de données par événement**, avec les colonnes : `subject`, `version`, `warn`, `phase` (practice/study/distractor/test/questions), `trial`, `theme_id`, `word`, `item_type` (studied/critical_lure/new_unrelated/practice), `n_assoc` (1/6/NA), `serial_pos`, `response` (old/new), `correct`, `rt_ms`, `timestamp`. Les données sont écrites par goxpyriment dans `~/goxpy_data/`.
- La randomisation dépend du numéro de participant, et la graine est enregistrée pour pouvoir rejouer exactement une session.
- Le code doit être simple, commenté et organisé en petites fonctions : chargement du matériel, construction des listes d'étude et de test, phases. Ajoute des **tests Go** (`go test`) pour la construction des listes : nombre d'items par type et par condition, absence de doublons, contrebalancement correct.
- **Portabilité** : `go build` doit produire un exécutable autonome. Documente dans le README la compilation pour Windows, macOS et Linux (`GOOS`/`GOARCH`). Si c'est simple, prévois aussi une version navigateur (WASM) selon `docs/WASM.md` ; c'est facultatif.

## 6. Analyse et rapport

- Arborescence :
  - `data/` : fichiers CSV des participants, anonymisés, identifiés seulement par leur numéro ;
  - `analysis/analysis.ipynb` : notebook Python (pandas, scipy, statsmodels, matplotlib), exécuté de bout en bout ;
  - `analysis/requirements.txt`.
- **Exclusions**, annoncées à l'avance dans le rapport : participants qui ont noté des mots ; participants dont le taux de reconnaissance des mots étudiés n'est pas supérieur au taux de fausses alarmes sur les mots nouveaux non reliés (signe qu'ils ne font pas la tâche).
- **Partie descriptive** : par participant et par condition, calculer :
  - P(« vu ») pour les leurres critiques (1 contre 6) ;
  - P(« vu ») pour les mots étudiés (hits) ;
  - P(« vu ») pour les mots nouveaux non reliés.

  Graphique : moyennes avec intervalles de confiance à 95 %, et une ligne par participant entre les conditions 1 et 6.
- **Partie inférentielle** :
  - test principal : test t apparié sur les fausses reconnaissances des leurres, 6 contre 1 ;
  - test secondaire : leurres contre mots nouveaux non reliés ;
  - taille d'effet (d de Cohen pour mesures appariées) ;
  - en complément : régression logistique à effets mixtes (participants et thèmes en effets aléatoires), si c'est faisable, et d′ de la théorie de la détection du signal.
- Les données de test : génère un script de **données simulées** qui permet de vérifier tout le pipeline d'analyse avant d'avoir de vrais participants. Il doit être clairement marqué comme simulation et ne jamais être mélangé aux vraies données.
- **README.md = rapport** (il sera rendu par GitHub Pages) :
  - titre ;
  - question et contexte théorique (DRM, Robinson & Roediger 1997) ;
  - hypothèse ;
  - méthode : participants, matériel et sources, procédure avec durées, plan ;
  - comment installer et lancer l'expérience ;
  - analyse ;
  - résultats avec figures ;
  - discussion et limites ;
  - références ;
  - lien vers le notebook (exporté aussi en HTML ou en markdown pour Pages).

  Rédigé en français, clair et concis, car la clarté est le critère principal.
- Explique-moi comment activer GitHub Pages (Settings > Pages > Deploy from branch `main`, dossier `/`, ou dossier `docs/`) et vérifie que le rendu est propre.

## 7. Éthique

Écran de consentement au début : participation volontaire, données anonymes, droit d'arrêter avec Échap. Aucune donnée nominative dans les fichiers. Débriefing à la fin.

## 8. Façon de travailler

1. Commence par **lire** la documentation et les exemples, puis propose-moi un **plan court** : arborescence, fichiers, étapes. Attends mon accord avant de coder.
2. Avance par **petites étapes vérifiables** :
   - matériel et validation ;
   - construction des listes, avec tests ;
   - phases de l'expérience ;
   - données ;
   - analyse sur des données simulées ;
   - README.

   Après chaque étape, lance `go vet`, `go test` et `go build`, puis dis-moi quoi tester avec `go run . -w -s 1`.
3. Fais des **commits Git** réguliers, avec des messages clairs en français. Propose un `git push` à la fin de chaque étape validée, et ne le fais qu'avec mon accord.
4. Pose-moi une question dès qu'un choix change le plan expérimental. Ne modifie jamais le plan (1 contre 6, 24 thèmes, contrebalancement) sans mon accord.
5. Sauvegarde ce prompt dans `description.md`.
