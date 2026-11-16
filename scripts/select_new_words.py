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
  3. Un mot peut être apparié à un leurre s'il est dans le vivier, s'il a la
     même longueur et la même catégorie, et si sa fréquence est à moins de
     FREQ_RATIO_MAX (rapport) de celle du leurre.
  4. Tirage : parmi les mots possibles, on prend les N_CLOSEST plus proches en
     fréquence et on en tire un au hasard. Le tirage de chaque leurre a sa
     propre graine (SEED et le leurre) : modifier un thème ne change donc pas
     les mots appariés aux autres.
  5. Appariements validés : VALIDATED_MATCH fige les appariements relus et
     validés le 16 novembre 2026. Ils viennent d'un premier tirage (graine
     2026, visible dans l'historique Git du script), sauf celui de « harpe »,
     choisi à la main (voir RATIO_EXCEPTION). Le script vérifie que chacun
     respecte toujours la règle 3 et s'arrête avec une erreur sinon. Seuls les
     leurres absents de VALIDATED_MATCH sont tirés au hasard (règle 4).
  6. DISPLAY_FORM donne la graphie affichée quand elle diffère de celle de
     Lexique383 (« sœur », que Lexique écrit « soeur »). La colonne `length`
     reste la longueur selon Lexique, où « œ » compte pour deux lettres.

Usage :  py scripts/select_new_words.py
Sortie : stimuli/new_words.csv  (word, length, freq, matched_to)
"""

import csv
import math
import random
import re
import urllib.request
from pathlib import Path

import pandas as pd

from build_drm_lists import LEXIQUE, LEXIQUE_URL, NORMS, same_family  # mêmes règles de famille

ROOT = Path(__file__).resolve().parent.parent
LISTS = ROOT / "stimuli" / "drm_lists.csv"
OUT = ROOT / "stimuli" / "new_words.csv"

SEED = 2026            # graine du tirage au hasard
N_CLOSEST = 10         # on tire parmi les 10 mots les plus proches en fréquence
FREQ_RATIO_MAX = 1.25  # la fréquence du contrôle est entre freq/1,25 et freq*1,25

# Appariements relus et validés le 16 novembre 2026 : leurre -> mot nouveau.
VALIDATED_MATCH = {
    "gomme": "torse", "raisin": "impact", "couleur": "adresse", "repos": "geste",
    "nuage": "mille", "bougie": "comité", "porte": "salut", "écharpe": "retrait",
    "justice": "volonté", "chaise": "taille", "féroce": "fiable", "harpe": "loupe",
    "roue": "pile", "savon": "tonne", "sucre": "style", "livre": "soeur",
    "mort": "fils", "bouton": "mesure", "amour": "merci", "commerce": "solitude",
    "méthode": "colline", "église": "excuse",
}

# Écart de fréquence plus large admis pour un leurre, avec la raison.
RATIO_EXCEPTION = {
    # « harpe » est rare dans les sous-titres de films (1,14 par million) : les
    # mots de fréquence voisine sont peu connus (henné, otite, aorte…). On
    # prend « loupe », connu de tous et un peu plus fréquent (1,71 par
    # million, soit un rapport de 1,5).
    "harpe": 1.6,
}

# Mots écartés après relecture d'un tirage, avec la raison.
MANUAL_EXCLUDED = {
    "escroc": "justice, commerce (argent)",
    "société": "commerce (économie)",
    "boule": "roue (rond)",
    "caresse": "amour, harpe (doux, douceur)",
    "audience": "justice (tribunal)",
    "respect": "justice (loi, droit)",
    "effort": "méthode (travail)",
    "oublié": "évoque la tâche de mémoire elle-même",
    "rock": "harpe (musique)",
    "toast": "sucre (café, thé, gâteau)",
    "maman": "amour",
    "gorge": "écharpe (foulard)",
    "merdier": "vulgaire",
    "bourré": "raisin (vin) ; familier",
    "vodka": "raisin (vin)",
    "smoking": "vêtement : écharpe, bouton (veste, chemise)",
    "henné": "trop rare, peu connu",
    "pureté": "savon (propreté)",
}

# Graphie affichée quand elle diffère de celle de Lexique383.
DISPLAY_FORM = {"soeur": "sœur"}

SIMPLE_WORD = re.compile(r"[a-zàâäçéèêëîïôöùûü]+")


def load_pool():
    """Renvoie le vivier : DataFrame (ortho, cgram, freq, length)."""
    if not LEXIQUE.exists():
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

    # Les mots déjà validés ne sont pas disponibles pour les tirages.
    used = {VALIDATED_MATCH[lure] for lure in lures if lure in VALIDATED_MATCH}
    rows = []
    for t in themes:
        lure = t["critical_lure"]
        cgram, freq = lure_info.loc[lure, "cgram"], lure_info.loc[lure, "freq"]
        ratio = RATIO_EXCEPTION.get(lure, FREQ_RATIO_MAX)
        possible = pool[(pool["length"] == len(lure)) & (pool["cgram"] == cgram)
                        & (pool["freq"] >= freq / ratio) & (pool["freq"] <= freq * ratio)]
        if lure in VALIDATED_MATCH:
            origin = "validé"
            match = possible[possible["ortho"] == VALIDATED_MATCH[lure]]
            if match.empty:
                raise SystemExit(f"« {VALIDATED_MATCH[lure]} » ne respecte plus les critères "
                                 f"pour le leurre « {lure} »")
            pick = match.iloc[0]
        else:
            origin = "tiré"
            cand = possible[~possible["ortho"].isin(used)].copy()
            cand["dist"] = (cand["freq"] / freq).map(lambda x: abs(math.log(x)))
            cand = cand.sort_values(["dist", "ortho"]).head(N_CLOSEST)
            if cand.empty:
                raise SystemExit(f"Aucun mot apparié possible pour « {lure} »")
            rng = random.Random(f"{SEED}:{lure}")
            pick = cand.iloc[rng.randrange(len(cand))]
            used.add(pick["ortho"])
        word = DISPLAY_FORM.get(pick["ortho"], pick["ortho"])
        rows.append([word, int(pick["length"]), pick["freq"], lure])
        print(f"{lure:<10} ({cgram}, {freq:>7.2f})  ->  {word:<10} ({pick['freq']:>7.2f})  {origin}")

    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["word", "length", "freq", "matched_to"])
        w.writerows(rows)
    print(f"-> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
