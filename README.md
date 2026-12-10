# Faux souvenirs : un associé ou six ? (paradigme DRM)


Après avoir lu *lit, sieste, sommeil, fatigue, dormir, calme*, beaucoup de gens
jurent avoir vu le mot *repos*, qui n'était pas dans la liste. C'est l'illusion
de Deese, Roediger et McDermott (DRM ; Deese, 1959 ; Roediger & McDermott,
1995). Cette expérience, programmée en Go avec
[goxpyriment](https://github.com/chrplr/goxpyriment), pose deux questions :

1. Retrouve-t-on l'effet en français ? Autrement dit, les participants
   disent-ils « vu » à ces mots non présentés (les leurres critiques) plus
   souvent qu'à des mots nouveaux sans rapport ?
2. Le nombre d'associés étudiés compte-t-il ? Un leurre est-il plus souvent
   « reconnu » après six de ses associés qu'après un seul ?

Robinson et Roediger (1997) ont montré, en anglais, que les faux souvenirs
augmentent avec le nombre d'associés étudiés. Si chaque associé lu active un
peu le leurre et que ces activations s'additionnent, on attend plus de fausses
reconnaissances avec 6 associés qu'avec 1.

---

## Matériel

Les 24 thèmes viennent de deux recueils de normes d'associations verbales en
français : Ferrand et Alario (1998, 366 noms concrets) et Ferrand (2001, 260
mots abstraits). Le leurre est le mot-stimulus des normes ; ses six associés
sont les réponses les plus fréquentes, dans l'ordre des normes.

| Leurre | Associés (du plus fort au plus faible) |
|--------|----------------------------------------|
| bougie | lumière, feu, flamme, cire, anniversaire, chandelle |
| repos | sieste, sommeil, fatigue, dormir, calme, lit |
| justice | loi, droit, tribunal, balance, juge, égalité |
| … | 21 autres thèmes : [`stimuli/drm_lists.csv`](stimuli/drm_lists.csv) |

Le script [`scripts/build_drm_lists.py`](scripts/build_drm_lists.py) applique
ces critères :
- au moins 6 associés, chacun donné par au moins 4 % des personnes interrogées ;
- des mots simples, sans nom propre, d'au moins 5 occurrences par million dans
  Lexique 3.83 (New et al., 2004) ;
- aucun mot commun à deux thèmes, ni de la même famille que le leurre (pas de
  *sifflet* pour *siffler*).

Les quelques exclusions faites à la main y sont notées avec leur raison.

Chaque leurre a aussi son mot nouveau ([`stimuli/new_words.csv`](stimuli/new_words.csv)) :
même longueur, fréquence proche (à 25 % près, sauf une exception notée dans le
script) et aucun lien avec les thèmes. Si les participants disent « vu » au
leurre plus souvent qu'à ce mot, la fréquence ou la longueur n'y sont pour rien.

Les PDF des normes et la base Lexique restent hors du dépôt, pour des raisons de
droits d'auteur. Les scripts de `scripts/` les lisent dans un dossier `sources/`
local et produisent les fichiers de `normes/` et de `stimuli/`.

---

## Plan expérimental

Un seul facteur, intra-participant : le nombre d'associés étudiés par thème.

| Facteur | Niveaux |
|---------|---------|
| Associés étudiés | 1 (le plus fort) ou 6 |
| Thèmes par condition | 12 |

Avec un numéro de participant impair (version A), les thèmes impairs sont
présentés avec 1 associé et les thèmes pairs avec 6. Un numéro pair (version B)
inverse les deux. Sur l'ensemble des participants, chaque thème passe donc par
les deux conditions.

L'ordre des thèmes à l'étude et celui des 72 mots du test sont tirés au hasard
pour chaque participant. Le numéro du participant sert de graine (il est noté
dans le fichier `-info.txt`), si bien qu'une session peut être reproduite à
l'identique.

---

## Déroulement

La passation dure une dizaine de minutes :

```
Consentement → Entraînement → Étude → Additions → Test → Questions
               3 mots         84 mots  1 minute    72 mots
               4 essais       1 s + 0,5 s blanc
```

1. Entraînement : 3 mots à retenir, puis 4 essais de test.
2. Étude : après une croix de fixation, 84 mots, un par seconde, séparés par un
   écran vide de 500 ms. Les associés d'un même thème se suivent, du plus fort
   au plus faible.
3. Additions : pendant une minute, le participant juge si des additions
   (« 3 + 5 = 8 ») sont justes (J) ou fausses (F), ce qui l'empêche de se
   répéter les derniers mots.
4. Test : 72 mots, un à la fois, affichés jusqu'à la réponse (F = « pas vu »,
   J = « vu »), sans retour juste/faux.

   | Type d'item | Nombre |
   |-------------|--------|
   | Leurres critiques (non présentés) | 24 (12 par condition) |
   | Mots étudiés (le 1er associé de chaque thème) | 24 (12 par condition) |
   | Mots nouveaux appariés | 24 |

5. Questions : « Avez-vous noté des mots ? » (O/N), puis « Avez-vous remarqué
   quelque chose de particulier ? » (réponse libre).
6. Explication du but de l'expérience.

L'option `-warn`, désactivée par défaut, prévient le participant du piège avant
l'étude. Sa valeur est enregistrée dans les données, et les participants
avertis sont analysés à part.

---

## Faire passer l'expérience

Le participant télécharge le programme de son système sur la
[page des versions](https://github.com/delaagehector-code/drm_faux-souvenirs/releases),
le lance par un double-clic et tape dans « Subject ID » le numéro que lui a
donné l'expérimentateur. Rien à installer. À la fin, il renvoie uniquement le
fichier `.csv` du dossier `goxpy_data`, car le fichier `-info.txt` contient le
nom de son ordinateur.

Sur Mac, la première fois : Réglages Système → Confidentialité et sécurité →
« Ouvrir quand même ».

Depuis le code source (Go 1.27 ou plus récent) :

```bash
go run . -s 1        # participant 1, plein écran
go run . -w -s 1     # dans une fenêtre, pour tester
go test ./...        # vérifie le matériel et les listes
```

| Option | Par défaut | Rôle |
|--------|------------|------|
| `-s` | (dialogue) | Numéro du participant (entier) ; sa parité fixe la version A ou B |
| `-w` | non | Fenêtre au lieu du plein écran |
| `-d` | `-1` | Écran à utiliser |
| `-warn` | non | Avertir le participant du piège avant l'étude |

---

## Données

Chaque session produit un fichier `.csv`, avec une ligne par événement (mot
présenté, réponse) :

| Colonne | Contenu |
|---------|---------|
| `subject_id` | Numéro du participant |
| `version` | A ou B |
| `warn` | `true` si le participant a été averti |
| `phase` | `practice`, `study`, `distractor`, `test`, `questions` |
| `trial` | Rang dans la phase |
| `theme_id` | Thème (pour un mot nouveau : thème du leurre apparié) |
| `word` | Mot affiché |
| `item_type` | `studied`, `critical_lure`, `new_unrelated`… |
| `n_assoc` | Condition du thème : 1 ou 6 |
| `serial_pos` | À l'étude, rang du mot dans son thème |
| `response` | `old` (« vu ») / `new` (« pas vu ») au test |
| `correct` | Réponse correcte ou non |
| `rt_ms` | Temps de réponse en millisecondes |
| `timestamp` | Date et heure |

Les fichiers des participants vont dans [`data/`](data/). Ils ne contiennent
aucune donnée nominative.

---

## Analyse

```bash
pip install -r analysis/requirements.txt
python analysis/analyse.py
```

Le script [`analysis/analyse.py`](analysis/analyse.py) procède en quatre temps.

1. Il ignore les fichiers incomplets ; si un participant a deux fichiers, seul
   le premier fichier complet compte.
2. Il exclut, comme annoncé avant la passation, les participants qui ont noté
   des mots et ceux qui ne disent pas plus souvent « vu » aux mots étudiés
   qu'aux mots nouveaux.
3. Il calcule, pour chaque participant, la proportion de « vu » dans chaque
   condition.
4. Il fait les tests :
   - test principal : leurres avec 6 associés contre 1 (test t apparié) ;
   - test secondaire : leurres contre mots nouveaux (test t apparié), complété
     par le d′ des leurres par rapport aux mots nouveaux (correction de Hautus,
     1995) ;
   - taille d'effet : d de Cohen pour données appariées (dz) ;
   - en complément, une régression logistique mixte sur les leurres, avec le
     participant et le thème en effets aléatoires.

---

## Résultats

Sur 21 participants (11 en version A, 10 en version B), un a déclaré
avoir noté des mots et a été exclu ; le second critère n'a exclu personne. Les
analyses portent donc sur 20 participants.

![Proportion de réponses « vu » par condition](analysis/figures/proportion_vu.png)

*Proportion de réponses « vu » par type de mot et condition. Lignes grises : un
participant. Points noirs : moyenne et intervalle de confiance à 95 %.*

| Type de mot | Condition | « Vu » | IC 95 % |
|-------------|-----------|--------|---------|
| Leurres | 1 associé | 0,29 | [0,20 ; 0,37] |
| Leurres | 6 associés | 0,47 | [0,38 ; 0,55] |
| Mots étudiés | 1 associé | 0,70 | [0,63 ; 0,78] |
| Mots étudiés | 6 associés | 0,72 | [0,65 ; 0,79] |
| Mots nouveaux | — | 0,14 | [0,09 ; 0,18] |

### Effet du nombre d'associés (test principal)

Après 6 associés, les leurres sont plus souvent « reconnus » qu'après un seul :
différence de 0,18, IC 95 % [0,09 ; 0,26], t(19) = 4,40, p = 0,0003,
dz = 0,98. La régression mixte donne un rapport de cotes de 2,46 [1,87 ; 3,24]
en faveur de la condition 6 associés. Pour les mots réellement étudiés, la
condition ne change presque rien (0,70 contre 0,72).

### Existence de l'effet (test secondaire)

Les leurres reçoivent plus de « vu » que les mots nouveaux : différence de 0,24
[0,17 ; 0,31], t(19) = 7,13, p < 0,0001, dz = 1,60. Leur d′ par rapport aux
mots nouveaux vaut 0,80 [0,55 ; 1,05], bien au-dessus de 0 (t(19) = 6,70,
p < 0,0001) ; il est de 0,55 avec 1 associé et de 1,04 avec 6. Celui des mots
étudiés tourne autour de 1,7.

![Proportion de « vu » à chaque leurre](analysis/figures/leurres_par_theme.png)

*Une ligne par thème. Cercle vide : leurre présenté après 1 associé ; cercle
plein : après 6. Chaque point repose sur une dizaine de participants.*

Certains leurres piègent la plupart des participants, d'autres presque
personne, comme dans les normes anglaises (Stadler et al., 1999).

### Temps de réponse et réponses libres

En prenant la médiane de chaque participant puis la moyenne sur les
participants, on obtient 1012 ms pour dire « vu » à un mot étudié, 1219 ms pour
un faux souvenir, 1294 ms pour rejeter un leurre et 1030 ms pour rejeter un mot
nouveau.

À la question libre, 11 participants sur 21 disent avoir remarqué que les mots
étaient groupés par thème.

---

## Discussion

L'illusion DRM apparaît bien avec des listes françaises construites à partir
des normes de Ferrand. Les participants disent « vu » à près d'un leurre sur
deux après 6 associés, plus de trois fois plus souvent qu'à un mot nouveau de même
fréquence et de même longueur. Ce taux reste en dessous de ceux obtenus avec
les listes classiques de 15 mots (54 % chez Meade et al., 2007 ; 60 % chez
Chang et al., 2025), ce qui est cohérent : nos listes sont plus courtes.

Le nombre d'associés compte. Passer de 1 à 6 associés augmente les fausses
reconnaissances de 18 points, et la régression mixte confirme l'effet une fois
prises en compte les différences entre participants et entre thèmes. Le
résultat rejoint celui de Robinson et Roediger (1997) en anglais : chaque
associé étudié active un peu le leurre, et ces activations s'additionnent.
L'effet ne vient pas d'une tendance générale à dire « vu » dans la condition
6 associés, puisque les mots réellement étudiés sont reconnus aussi bien dans
les deux conditions (0,70 et 0,72).

Un seul associé suffit déjà à produire des fausses reconnaissances : le d′ des
leurres vaut 0,55 dans cette condition, au-dessus de 0. Il faut rester prudent
sur ce point. Les leurres sont des mots familiers et très associés, et une
partie de l'écart avec les mots nouveaux peut tenir à eux, malgré
l'appariement en fréquence et en longueur. Une condition « 0 associé », où le
leurre est testé sans qu'aucun de ses associés n'ait été étudié, permettrait
de trancher.

Les thèmes varient beaucoup. Après 6 associés, *justice*, *bougie* et *nuage*
piègent plus des trois quarts des participants, *chaise* presque personne.
Quelques thèmes (*gloire*, *méthode*, *harpe*, *féroce*) donnent même un taux
un peu plus élevé avec 1 associé qu'avec 6, mais chaque point ne repose que
sur une dizaine de personnes. Stadler et al. (1999) observaient la même
dispersion entre listes anglaises.

Les temps de réponse vont dans le même sens. Un faux souvenir prend environ
200 ms de plus qu'une reconnaissance correcte (1219 contre 1012 ms), et rejeter
un leurre est la réponse la plus lente (1294 ms contre 1030 ms pour un mot
nouveau). Le leurre semble créer une hésitation, comme chez Meade et al.
(2007), où rejeter un leurre prenait plus de temps quand sa liste venait
d'être étudiée.

Enfin, 11 participants sur 21 ont remarqué que les mots étaient groupés par
thème. Avec plus de participants, on pourrait comparer leurs fausses
reconnaissances à celles des participants qui n'ont rien remarqué.

### Limites

- Avec une vingtaine de participants, l'expérience peut détecter un effet du
  nombre d'associés de taille moyenne à grande, mais pas un petit effet.
- Les participants passent l'expérience sur leur propre ordinateur, sans
  contrôle de l'environnement (distractions, taille d'écran) ; la prise de
  notes n'est vérifiée que par une question.
- Le test oui/non ne distingue pas « je m'en souviens » de « ça me dit quelque
  chose » (remember/know).
- Dans chaque condition, un thème n'est vu que par la moitié des participants.
  De plus, le nombre d'associés se confond avec la longueur de la série de mots
  du thème.

---

## Organisation du dépôt

```
main.go, lists.go, phases.go,      programme de l'expérience (Go)
materials.go, data.go, *_test.go
stimuli/     listes de mots utilisées par le programme
normes/      normes extraites des articles et thèmes candidats
scripts/     extraction des normes et choix des mots (Python)
data/        fichiers des participants
analysis/    analyse et figures
```

---

## Références

Chang, M., Brainerd, C. J., Bialer, D. M., & Liu, X. (2025). How gist and
association affect false memory: False recognition and gist rating norms.
*Behavior Research Methods*, 57(6), 159.
https://doi.org/10.3758/s13428-025-02681-8

Deese, J. (1959). On the prediction of occurrence of particular verbal
intrusions in immediate recall. *Journal of Experimental Psychology*, 58(1),
17-22. https://doi.org/10.1037/h0046671

Ferrand, L. (2001). Normes d'associations verbales pour 260 mots « abstraits ».
*L'Année psychologique*, 101(4), 683-721. https://doi.org/10.3406/psy.2001.29575

Ferrand, L., & Alario, F.-X. (1998). Normes d'associations verbales pour 366
noms d'objets concrets. *L'Année psychologique*, 98(4), 659-709.
https://doi.org/10.3406/psy.1998.28564

Hautus, M. J. (1995). Corrections for extreme proportions and their biasing
effects on estimated values of d′. *Behavior Research Methods, Instruments, &
Computers*, 27(1), 46-51. https://doi.org/10.3758/BF03203619

Meade, M. L., Watson, J. M., Balota, D. A., & Roediger, H. L. (2007). The roles
of spreading activation and retrieval mode in producing false recognition in
the DRM paradigm. *Journal of Memory and Language*, 56, 305-320.
https://doi.org/10.1016/j.jml.2006.07.007

New, B., Pallier, C., Brysbaert, M., & Ferrand, L. (2004). Lexique 2 : A new
French lexical database. *Behavior Research Methods, Instruments, & Computers*,
36(3), 516-524. https://doi.org/10.3758/BF03195598

Robinson, K. J., & Roediger, H. L. (1997). Associative processes in false recall
and false recognition. *Psychological Science*, 8(3), 231-237.
https://doi.org/10.1111/j.1467-9280.1997.tb00417.x

Roediger, H. L., & McDermott, K. B. (1995). Creating false memories:
Remembering words not presented in lists. *Journal of Experimental Psychology:
Learning, Memory, and Cognition*, 21(4), 803-814.
https://doi.org/10.1037/0278-7393.21.4.803

Stadler, M. A., Roediger, H. L., & McDermott, K. B. (1999). Norms for word lists
that create false memories. *Memory & Cognition*, 27(3), 494-500.
https://doi.org/10.3758/BF03211543
