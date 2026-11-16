"""Sélectionne les 24 mots nouveaux non reliés du test de reconnaissance.

Chaque leurre critique reçoit un mot « contrôle » jamais étudié, de même
longueur, de même catégorie grammaticale et de fréquence voisine, sans lien
avec les thèmes. Ces mots donnent le taux de fausses alarmes de base.

Entrées :
  - stimuli/drm_lists.csv          (les 24 thèmes)
  - normes/association_norms.csv   (pour écarter les mots liés aux thèmes)
  - sources/Lexique383.tsv         (New et al., http://www.lexique.org ;
                                    téléchargé automatiquement s'il est absent)

Règles, toutes fixes :

  1. Vivier : les formes de base (lemmes) de Lexique383 qui sont des noms ou
     des adjectifs, écrites uniquement en lettres, avec une seule entrée de
     ce type (pas d'homographes). Fréquence = freqlemfilms2 (par million).
  2. Sont retirés du vivier :
       - tous les mots des 24 thèmes (leurres et associés) et les mots de la
         même famille (voir same_family dans build_drm_lists.py) ;
       - toutes les réponses données aux 24 leurres dans les normes, même
         celles qui ne sont pas dans les listes ;
       - tous les mots tests des normes dont une réponse est un mot des thèmes ;
       - les mots de MANUAL_EXCLUDED (liens de sens repérés à la relecture).
  3. Pour chaque leurre, dans l'ordre des theme_id : on garde les mots de même
     longueur et de même catégorie dont la fréquence est à moins de
     FREQ_RATIO_MAX (rapport) de celle du leurre, on prend les N_CLOSEST plus
     proches en fréquence, et on en tire un au hasard (graine SEED). Un mot
     tiré n'est plus disponible pour les leurres suivants.

Usage :  py scripts/select_new_words.py
Sortie : stimuli/new_words.csv  (word, length, freq, matched_to)
"""

import csv
import math
import random
import re
from pathlib import Path

import pandas as pd

from build_drm_lists import LEXIQUE, LEXIQUE_URL, NORMS, same_family  # mêmes règles de famille

ROOT = Path(__file__).resolve().parent.parent
LISTS = ROOT / "stimuli" / "drm_lists.csv"
OUT = ROOT / "stimuli" / "new_words.csv"

SEED = 2026            # graine du tirage au hasard
N_CLOSEST = 10         # on tire parmi les 10 mots les plus proches en fréquence
FREQ_RATIO_MAX = 1.25  # la fréquence du contrôle est entre freq/1,25 et freq*1,25

# Mots écartés après relecture du tirage, avec la raison. Le script est
# relancé après chaque ajout ; le tirage reste entièrement reproductible.
MANUAL_EXCLUDED = {
    "escroc": "justice, commerce (argent)",
    "société": "commerce (économie), coutume (culture)",
    "boule": "roue (rond)",
    "caresse": "amour, harpe (doux, douceur)",
    "audience": "justice (tribunal)",
    "respect": "justice (loi, droit), coutume",
    "effort": "méthode (travail)",
    "oublié": "évoque la tâche de mémoire elle-même",
    "rock": "harpe (musique)",
    "toast": "sucre (café, thé, gâteau)",
    "maman": "amour",
    "gorge": "écharpe (foulard)",
    "merdier": "désordre (bazar, bordel) ; vulgaire",
    "bourré": "raisin (vin) ; familier",
    "vodka": "raisin (vin)",
    "smoking": "vêtement : écharpe, bouton (veste, chemise)",
}

SIMPLE_WORD = re.compile(r"[a-zàâäçéèêëîïôöùûü]+")


def load_pool():
    """Renvoie le vivier : DataFrame (ortho, cgram, freq, length)."""
    if not LEXIQUE.exists():
        import urllib.request
        print(f"Téléchargement de {LEXIQUE_URL} …")
        LEXIQUE.parent.mkdir(exist_ok=True)
        urllib.request.urlretrieve(LEXIQUE_URL, LEXIQUE)
    lex = pd.read_csv(LEXIQUE, sep="\t", keep_default_na=False,
                      usecols=["ortho", "cgram", "islem", "freqlemfilms2"])
    lex = lex[(lex["islem"].astype(str) == "1") & lex["cgram"].isin(["NOM", "ADJ"])].copy()
    lex["freq"] = lex["freqlemfilms2"].astype(float)
    lex = lex[lex["ortho"].map(lambda w: bool(SIMPLE_WORD.fullmatch(w)))]
    lex["length"] = lex["ortho"].str.len()
    return lex[["ortho", "cgram", "freq", "length"]]


def main():
    with open(LISTS, encoding="utf-8", newline="") as f:
        themes = list(csv.DictReader(f))
    with open(NORMS, encoding="utf-8", newline="") as f:
        norms = list(csv.DictReader(f))

    lures = [t["critical_lure"] for t in themes]
    theme_words = set(lures)
    for t in themes:
        theme_words.update(t[f"assoc{i}"] for i in range(1, 7))

    # Mots liés aux thèmes d'après les normes.
    related = set(theme_words)
    for r in norms:
        words = set(r["response"].split()) | {r["response"]}
        if r["stimulus"] in lures or any(same_family(r["stimulus"], lure) for lure in lures):
            related.update(words)            # réponse donnée à un leurre
        if words & theme_words:
            related.add(r["stimulus"])       # mot test qui évoque un mot des thèmes
    related.update(MANUAL_EXCLUDED)

    pool = load_pool()
    # Le leurre garde la catégorie de son entrée la plus fréquente (nom ou adjectif).
    lure_info = (pool[pool["ortho"].isin(lures)].sort_values("freq", ascending=False)
                 .drop_duplicates("ortho").set_index("ortho"))
    # Pas d'homographes parmi les contrôles.
    pool = pool[~pool["ortho"].duplicated(keep=False)]
    pool = pool[~pool["ortho"].map(
        lambda w: w in related or any(same_family(w, t) for t in theme_words))]

    rng = random.Random(SEED)
    used, rows = set(), []
    for t in themes:
        lure = t["critical_lure"]
        cgram, freq = lure_info.loc[lure, "cgram"], lure_info.loc[lure, "freq"]
        cand = pool[(pool["length"] == len(lure)) & (pool["cgram"] == cgram)
                    & (pool["freq"] >= freq / FREQ_RATIO_MAX) & (pool["freq"] <= freq * FREQ_RATIO_MAX)
                    & ~pool["ortho"].isin(used)].copy()
        cand["dist"] = (cand["freq"] / freq).map(lambda x: abs(math.log(x)))
        cand = cand.sort_values(["dist", "ortho"]).head(N_CLOSEST)
        if cand.empty:
            raise SystemExit(f"Aucun mot apparié possible pour « {lure} »")
        pick = cand.iloc[rng.randrange(len(cand))]
        used.add(pick["ortho"])
        rows.append([pick["ortho"], int(pick["length"]), pick["freq"], lure])
        print(f"{lure:<10} ({cgram}, {freq:>7.2f})  ->  {pick['ortho']:<10} ({pick['freq']:>7.2f})"
              f"   parmi {len(cand)} candidats")

    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["word", "length", "freq", "matched_to"])
        w.writerows(rows)
    print(f"-> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
