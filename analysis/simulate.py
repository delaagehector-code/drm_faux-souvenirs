"""Fabrique des données SIMULÉES pour tester analyse.py avant la passation.

Ces données sont fausses : elles vont dans analysis/simulation/ (ignoré par
Git), jamais dans data/. Les fichiers ont le même format que ceux du programme
(mêmes colonnes) ; seules les phases d'étude, de test et les questions sont
simulées.

Le script crée aussi trois cas pièges, pour vérifier que l'analyse les gère :
- le participant 5 dit avoir noté des mots (à exclure) ;
- le participant 7 a deux fichiers complets (on garde le premier) ;
- le participant 12 a un fichier incomplet (à ignorer).

Usage : py analysis/simulate.py
"""

import csv
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "analysis" / "simulation"
SEED = 2026
N_SUBJECTS = 20

# Probabilité moyenne de répondre « vu » (choix arbitraires pour la simulation,
# proches des ordres de grandeur de la littérature DRM).
P_OLD = {
    ("critical_lure", 1): 0.25,
    ("critical_lure", 6): 0.50,
    ("studied", 1): 0.70,
    ("studied", 6): 0.75,
    ("new_unrelated", 0): 0.10,
}
SD_SUBJECT = 0.6  # variabilité entre participants (échelle logit)
SD_THEME = 0.5  # variabilité entre thèmes (échelle logit)

COLUMNS = ["subject_id", "version", "warn", "phase", "trial", "theme_id", "word",
           "item_type", "n_assoc", "serial_pos", "response", "correct", "rt_ms", "timestamp"]
NOTICED = ["non", "pas vraiment", "les mots étaient liés entre eux", "rien de spécial",
           "certains mots allaient ensemble"]


def logit(p):
    return math.log(p / (1 - p))


def n_assoc_for(theme_id, version):
    """Même règle que lists.go : version A = thèmes impairs à 1 associé."""
    return 1 if (theme_id % 2 == 1) == (version == "A") else 6


def load_stimuli():
    with open(ROOT / "stimuli" / "drm_lists.csv", encoding="utf-8") as f:
        themes = list(csv.DictReader(f))
    with open(ROOT / "stimuli" / "new_words.csv", encoding="utf-8") as f:
        new_words = {row["matched_to"]: row["word"] for row in csv.DictReader(f)}
    return themes, new_words


def simulate_subject(subject, themes, new_words, theme_effect, rng, complete=True):
    """Renvoie les lignes du fichier d'un participant simulé."""
    version = "A" if subject % 2 == 1 else "B"
    u = rng.gauss(0, SD_SUBJECT)  # tendance propre du participant à dire « vu »
    rows = []

    def add(phase, trial, theme_id, word, item_type, n_assoc, serial_pos, response):
        rows.append([subject, version, "false", phase, trial, theme_id, word, item_type,
                     n_assoc, serial_pos, response, "NA", "NA", "NA"])

    # Étude : les thèmes dans un ordre aléatoire, 1 ou 6 associés chacun.
    order = themes[:]
    rng.shuffle(order)
    trial = 0
    for t in order:
        tid = int(t["theme_id"])
        n = n_assoc_for(tid, version)
        for pos in range(1, n + 1):
            trial += 1
            add("study", trial, tid, t[f"assoc{pos}"], "studied", n, pos, "NA")
    if not complete:
        return rows  # le participant s'arrête après l'étude

    # Test : leurre, premier associé et mot nouveau de chaque thème, mélangés.
    items = []
    for t in themes:
        tid = int(t["theme_id"])
        n = n_assoc_for(tid, version)
        items.append((tid, t["critical_lure"], "critical_lure", n))
        items.append((tid, t["assoc1"], "studied", n))
        items.append((tid, new_words[t["critical_lure"]], "new_unrelated", 0))
    rng.shuffle(items)
    for trial, (tid, word, item_type, n) in enumerate(items, start=1):
        x = logit(P_OLD[(item_type, n)]) + u + theme_effect[(tid, item_type)]
        old = rng.random() < 1 / (1 + math.exp(-x))
        add("test", trial, tid, word, item_type, n if n else "NA", "NA", "old" if old else "new")

    noted = "yes" if subject == 5 else "no"
    add("questions", 1, "NA", "noted_words", "question", "NA", "NA", noted)
    add("questions", 2, "NA", "noticed", "question", "NA", "NA", rng.choice(NOTICED))
    return rows


def write(subject, minute, rows):
    name = f"DRM-faux-souvenirs_sub-{subject:03d}_date-20990101-12{minute:02d}00.csv"
    with open(OUT / name, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(rows)


def main():
    rng = random.Random(SEED)
    themes, new_words = load_stimuli()
    OUT.mkdir(parents=True, exist_ok=True)
    for old_file in OUT.glob("*.csv"):
        old_file.unlink()

    # Effet de chaque thème (certains leurres sont plus « attirants » que d'autres).
    theme_effect = {(int(t["theme_id"]), kind): rng.gauss(0, SD_THEME)
                    for t in themes for kind in ("critical_lure", "studied", "new_unrelated")}

    for subject in range(1, N_SUBJECTS + 1):
        complete = subject != 12
        write(subject, subject, simulate_subject(subject, themes, new_words, theme_effect, rng, complete))
    # Le participant 7 relance l'expérience : second fichier, plus tardif.
    write(7, 59, simulate_subject(7, themes, new_words, theme_effect, rng))

    (OUT / "LISEZMOI.txt").write_text(
        "DONNÉES SIMULÉES (fausses), produites par analysis/simulate.py.\n"
        "Elles servent uniquement à tester analyse.py. Ne pas les mélanger avec data/.\n",
        encoding="utf-8")
    print(f"{N_SUBJECTS + 1} fichiers simulés écrits dans {OUT}")


if __name__ == "__main__":
    main()
