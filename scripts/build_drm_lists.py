"""Construit les thèmes DRM candidats à partir des normes d'associations.

Entrées :
  - normes/association_norms.csv  (produit par scripts/extract_norms.py)
  - sources/Lexique383.tsv        (New et al., http://www.lexique.org ;
                                   téléchargé automatiquement s'il est absent)

Principe (celui de Roediger & McDermott, 1995) : le leurre critique est un mot
test des normes, et ses associés sont les réponses les plus fréquentes à ce
mot, par pourcentage décroissant.

Règles, toutes fixes :

  1. Ordre des associés : pourcentage décroissant ; les ex æquo sont départagés
     par leur ordre d'apparition dans le tableau de l'article.
  2. Une réponse est écartée si :
       - ce n'est pas un mot simple (espace, trait d'union, apostrophe) ;
       - c'est un nom propre (majuscule dans l'article) ;
       - elle est absente de Lexique383 ou trop rare (fréquence < FREQ_MIN) ;
       - ce n'est pas une forme de base (lemme) dans Lexique383 : on écarte
         ainsi les formes fléchies (« suédoises », « mouillée », « lavé ») ;
       - c'est une forme du leurre (voir same_family) ;
       - c'est une forme d'un associé déjà retenu dans le même thème ;
       - elle figure dans EXCLUDED_ASSOCIATES (mots qui n'ont pas de sens
         affichés seuls, ou qui rendent le piège trop évident).
     On prend alors la réponse suivante.
  3. Un thème est candidat s'il lui reste au moins N_ASSOC associés, si le
     dernier d'entre eux atteint PCT_MIN_LAST % des réponses (pour que les
     associés n° 2 à 6 soient de vrais associés, et pas des réponses données
     par une ou deux personnes), si son leurre est lui-même un mot courant, et
     si son entrée dans les normes n'a aucune anomalie d'extraction signalée.
  4. Classement : les candidats sont classés par pourcentage cumulé décroissant
     des N_ASSOC associés. Deux thèmes sont compatibles s'ils n'ont aucun mot
     en commun (leurres compris, au sens de same_family) ; en particulier,
     aucun associé n'est le leurre d'un autre thème.
  5. Sélection : les N_THEMES thèmes retenus sont listés dans SELECTED_LURES.
     Cette liste a été obtenue en parcourant le classement de haut en bas et
     en retenant chaque thème compatible avec les précédents, puis en écartant
     à la main quatre thèmes (raisons dans REJECTED_LURES), remplacés par les
     suivants du classement. Elle est figée ici pour qu'une correction sur un
     thème ne modifie pas les autres par ricochet. Le script vérifie que
     chaque thème retenu remplit toujours les critères 1 à 4, et s'arrête avec
     un message d'erreur sinon.

Fréquence d'un mot : la plus grande valeur, sur ses entrées « lemme » dans
Lexique383, de freqlemfilms2 et freqlemlivres (fréquence du lemme, par million).

Usage :  py scripts/build_drm_lists.py
Sorties :
  - normes/drm_candidates.csv : tous les candidats, classés, avec les
    pourcentages ; la colonne `selected` vaut 1 pour les N_THEMES retenus ;
  - stimuli/drm_lists.csv : les N_THEMES thèmes retenus, au format lu par le
    programme de l'expérience (theme_id = rang du thème, par pourcentage
    cumulé décroissant, parmi les thèmes retenus).
"""

import csv
import re
import unicodedata
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
NORMS = ROOT / "normes" / "association_norms.csv"
LEXIQUE = ROOT / "sources" / "Lexique383.tsv"
LEXIQUE_URL = "http://www.lexique.org/databases/Lexique383/Lexique383.tsv"
OUT = ROOT / "normes" / "drm_candidates.csv"
LISTS = ROOT / "stimuli" / "drm_lists.csv"

N_ASSOC = 6     # nombre d'associés par thème
N_THEMES = 24   # nombre de thèmes à retenir
FREQ_MIN = 5.0  # fréquence minimale (occurrences par million) d'un mot « courant »
PCT_MIN_LAST = 4.0  # pourcentage minimal du dernier associé retenu

# Les 24 thèmes retenus (liste arrêtée le 16 novembre 2026).
SELECTED_LURES = [
    "gomme", "raisin", "couleur", "repos", "nuage", "bougie", "porte", "écharpe",
    "justice", "chaise", "féroce", "harpe", "roue", "savon", "sucre", "livre",
    "mort", "bouton", "amour", "commerce", "méthode", "église", "gloire", "renard",
]

# Thèmes que le classement automatique retenait et qui ont été écartés à la
# main (décisions du 16 novembre 2026), avec la raison.
REJECTED_LURES = {
    "fantasme": "contenu sexuel (sexe, sexuel), gênant pour les participants",
    "ail": "liste faible : « persil » (10,1 %) est écarté car trop rare, restent « pique » et « vampire »",
    "coutume": "plus que 5 associés une fois « us » écarté (voir EXCLUDED_ASSOCIATES)",
    "désordre": "plus que 5 associés une fois « ordre » écarté (voir EXCLUDED_ASSOCIATES)",
}

# Associés écartés à la main (décision du 16 novembre 2026), avec la raison.
# Clé : (leurre, associé). L'associé est remplacé par la réponse suivante des
# normes, l'ordre par force étant conservé.
EXCLUDED_ASSOCIATES = {
    # fragment de l'expression « us et coutumes », sans sens affiché seul
    ("coutume", "us"): "fragment de « us et coutumes »",
    # fragment de l'expression « petit commerce »
    ("commerce", "petit"): "fragment de « petit commerce »",
    # le leurre est un dérivé de ce mot : le piège deviendrait trop évident
    ("désordre", "ordre"): "le leurre en est dérivé",
}

SOURCE_LABEL = {"FA1998": "Ferrand & Alario (1998)", "F2001": "Ferrand (2001)"}
SIMPLE_WORD = re.compile(r"[a-zàâäçéèêëîïôöùûü]+")


def strip_accents(word):
    return "".join(c for c in unicodedata.normalize("NFD", word) if unicodedata.category(c) != "Mn")


def same_family(a, b):
    """Vrai si a et b sont deux formes ou deux dérivés proches d'un même mot.
    Deux cas, après suppression des accents :
      - l'un est le début de l'autre, avec au plus 3 lettres de plus
        (chat/chatte, vol/voleur, ami/amis, zèbre/zébré) ;
      - ils ont le même début sur au moins 4 lettres et ne diffèrent qu'à
        partir de la dernière lettre du plus court (sifflet/siffler,
        police/policier, ranger/rangement).
    La règle est volontairement large : elle peut écarter deux mots sans
    rapport (table/tableau), ce qui est sans conséquence ici."""
    a, b = strip_accents(a), strip_accents(b)
    short, long_ = sorted((a, b), key=len)
    if len(long_) - len(short) > 3:  # trop différents en longueur (entrée/entreprise)
        return False
    if long_.startswith(short):
        return True
    common = 0
    while common < len(short) and short[common] == long_[common]:
        common += 1
    return common >= 4 and common >= len(short) - 1


def load_lexique():
    """Renvoie {mot: fréquence (max films/livres)} pour les formes de base (lemmes)."""
    if not LEXIQUE.exists():
        print(f"Téléchargement de {LEXIQUE_URL} …")
        LEXIQUE.parent.mkdir(exist_ok=True)
        urllib.request.urlretrieve(LEXIQUE_URL, LEXIQUE)
    lex = pd.read_csv(LEXIQUE, sep="\t", usecols=["ortho", "islem", "freqlemfilms2", "freqlemlivres"],
                      keep_default_na=False)
    lex = lex[lex["islem"].astype(str) == "1"].copy()
    lex["freq"] = lex[["freqlemfilms2", "freqlemlivres"]].astype(float).max(axis=1)
    return lex.groupby("ortho")["freq"].max().to_dict()


def restore_accents(word, freq):
    """Les mots tests sont imprimés avec une majuscule (1998) ou en capitales
    (2001), parfois sans accent (« Ane », « COLERE »). Si le mot n'existe pas
    tel quel dans Lexique, on prend le mot de Lexique le plus fréquent qui lui
    est identique aux accents près. Renvoie None s'il n'y en a pas."""
    if word in freq:
        return word
    key = strip_accents(word)
    matches = [w for w in freq if len(w) == len(word) and strip_accents(w) == key]
    return max(matches, key=freq.get) if matches else None


def build_theme(stimulus, rows, freq):
    """Renvoie le thème (dict) ou None s'il ne remplit pas les critères."""
    lure = restore_accents(stimulus, freq)
    if lure is None or not SIMPLE_WORD.fullmatch(lure) or freq[lure] < FREQ_MIN:
        return None
    rows = sorted(rows, key=lambda r: (-float(r["percent"]), int(r["order"])))
    assoc = []
    for r in rows:
        word = r["response"]
        if not SIMPLE_WORD.fullmatch(word) or r["response_raw"][0].isupper():
            continue
        if freq.get(word, 0) < FREQ_MIN:
            continue
        if (lure, word) in EXCLUDED_ASSOCIATES:
            continue
        if same_family(word, lure) or any(same_family(word, a[0]) for a in assoc):
            continue
        assoc.append((word, float(r["percent"])))
        if len(assoc) == N_ASSOC:
            break
    if len(assoc) < N_ASSOC or assoc[-1][1] < PCT_MIN_LAST:
        return None
    return {
        "lure": lure,
        "assoc": assoc,
        "cumul": round(sum(p for _, p in assoc), 1),
        "source": rows[0]["source"],
        "page_pdf": rows[0]["page_pdf"],
    }


def compatible(theme, selected):
    """Vrai si le thème ne partage aucun mot avec les thèmes déjà retenus."""
    words = [theme["lure"]] + [w for w, _ in theme["assoc"]]
    for other in selected:
        other_words = [other["lure"]] + [w for w, _ in other["assoc"]]
        if any(same_family(a, b) for a in words for b in other_words):
            return False
    return True


def main():
    freq = load_lexique()
    with open(NORMS, encoding="utf-8", newline="") as f:
        norms = list(csv.DictReader(f))

    # Regroupe les réponses par mot test (un même mot peut figurer dans les deux articles).
    entries = {}
    for r in norms:
        entries.setdefault((r["source"], r["stimulus"]), []).append(r)

    themes, n_anomalies = [], 0
    for (source, stimulus), rows in entries.items():
        if any(r["anomalies"] for r in rows):
            n_anomalies += 1
            continue
        theme = build_theme(stimulus, rows, freq)
        if theme:
            themes.append(theme)
    themes.sort(key=lambda t: (-t["cumul"], t["lure"]))

    # Sélection : les thèmes de SELECTED_LURES, dans l'ordre du classement.
    # On vérifie qu'ils remplissent toujours les critères.
    by_lure = {t["lure"]: t for t in themes}
    if len(SELECTED_LURES) != N_THEMES or len(set(SELECTED_LURES)) != N_THEMES:
        raise SystemExit(f"SELECTED_LURES doit contenir {N_THEMES} leurres différents")
    for lure in SELECTED_LURES:
        if lure not in by_lure:
            raise SystemExit(f"Le thème « {lure} » ne remplit plus les critères (moins de "
                             f"{N_ASSOC} associés valides, ou anomalie d'extraction)")
    selected = []
    for t in themes:
        t["selected"] = int(t["lure"] in SELECTED_LURES)
        if t["selected"]:
            if not compatible(t, selected):
                raise SystemExit(f"Le thème « {t['lure']} » partage un mot avec un autre thème retenu")
            selected.append(t)

    print(f"{len(entries)} mots tests ; {n_anomalies} écartés pour anomalie d'extraction ; "
          f"{len(themes)} thèmes avec {N_ASSOC} associés valides ; {len(selected)} retenus.")

    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        header = ["selected", "critical_lure"]
        for i in range(1, N_ASSOC + 1):
            header += [f"assoc{i}", f"pct{i}"]
        w.writerow(header + ["cumul_pct", "source", "page_pdf"])
        for t in themes:
            row = [t["selected"], t["lure"]]
            for word, pct in t["assoc"]:
                row += [word, pct]
            w.writerow(row + [t["cumul"], SOURCE_LABEL[t["source"]], t["page_pdf"]])
    print(f"-> {OUT.relative_to(ROOT)}")

    LISTS.parent.mkdir(exist_ok=True)
    with open(LISTS, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["theme_id", "critical_lure"] + [f"assoc{i}" for i in range(1, N_ASSOC + 1)] + ["source"])
        for theme_id, t in enumerate(selected, start=1):
            w.writerow([theme_id, t["lure"]] + [word for word, _ in t["assoc"]] + [SOURCE_LABEL[t["source"]]])
    print(f"-> {LISTS.relative_to(ROOT)}")

    # Affiche les thèmes retenus, puis les réserves : les thèmes suivants du
    # classement qui restent compatibles avec la sélection et entre eux.
    pool = list(selected)
    for t in themes:
        if t["lure"] in REJECTED_LURES:
            continue
        if t["selected"] or compatible(t, pool):
            if not t["selected"]:
                pool.append(t)
            tag = "retenu " if t["selected"] else "réserve"
            assoc = ", ".join(f"{w} {p:g}" for w, p in t["assoc"])
            print(f"{tag} {t['lure']:<12} {t['cumul']:>5}  {t['source']:<7} p.{t['page_pdf']:<3} {assoc}")


if __name__ == "__main__":
    main()
