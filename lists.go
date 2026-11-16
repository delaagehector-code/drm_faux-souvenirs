package main

// Construction des listes d'un participant : la liste d'étude (84 mots) et la
// liste de test (72 mots).
//
// Plan : un facteur intra-sujet, le nombre d'associés étudiés par thème
// (1 ou 6). Douze thèmes sont dans chaque condition. Deux versions, A et B,
// inversent l'attribution des thèmes aux conditions (contrebalancement).

import "math/rand"

const (
	versionA = "A" // thèmes impairs : 1 associé ; thèmes pairs : 6 associés
	versionB = "B" // l'inverse

	// Types d'items au test.
	typeStudied = "studied"       // mot étudié (l'associé n° 1 du thème)
	typeLure    = "critical_lure" // leurre critique, jamais étudié
	typeNew     = "new_unrelated" // mot nouveau sans lien avec les thèmes
)

// studyItem est un mot présenté pendant la phase d'étude.
type studyItem struct {
	themeID   int
	word      string
	nAssoc    int // condition du thème : 1 ou 6 associés étudiés
	serialPos int // rang du mot dans son thème (1 = associé le plus fort)
}

// testItem est un mot présenté au test de reconnaissance.
type testItem struct {
	themeID  int // pour un mot nouveau : thème du leurre auquel il est apparié
	word     string
	itemType string // typeStudied, typeLure ou typeNew
	nAssoc   int    // condition du thème : 1 ou 6 ; 0 pour un mot nouveau (sans objet)
}

// versionFor donne la version du participant : A si son numéro est impair,
// B s'il est pair.
func versionFor(subject int) string {
	if subject%2 != 0 {
		return versionA
	}
	return versionB
}

// nAssocFor donne le nombre d'associés étudiés pour un thème dans une version.
func nAssocFor(themeID int, version string) int {
	odd := themeID%2 != 0
	if odd == (version == versionA) {
		return 1
	}
	return nAssoc
}

// shuffle mélange une liste sur place avec le générateur rng. On n'utilise pas
// design.ShuffleList de goxpyriment : il repose sur le générateur global de
// Go, qu'on ne peut plus initialiser avec une graine, alors qu'une session
// doit pouvoir être rejouée à l'identique.
func shuffle[T any](rng *rand.Rand, list []T) {
	rng.Shuffle(len(list), func(i, j int) {
		list[i], list[j] = list[j], list[i]
	})
}

// newRNG crée le générateur aléatoire d'une session à partir de sa graine.
func newRNG(seed int64) *rand.Rand {
	return rand.New(rand.NewSource(seed))
}

// buildStudyList construit la liste d'étude. Les thèmes se suivent par blocs,
// dans un ordre tiré au hasard ; dans chaque thème, les associés gardent leur
// ordre, du plus fort au plus faible.
func buildStudyList(themes []theme, version string, rng *rand.Rand) []studyItem {
	order := make([]theme, len(themes))
	copy(order, themes) // on mélange une copie, pas le matériel lui-même
	shuffle(rng, order)

	var items []studyItem
	for _, t := range order {
		n := nAssocFor(t.id, version)
		for pos := 0; pos < n; pos++ {
			items = append(items, studyItem{themeID: t.id, word: t.assoc[pos], nAssoc: n, serialPos: pos + 1})
		}
	}
	return items
}

// buildTestList construit la liste de test, dans un ordre tiré au hasard :
// pour chaque thème, son leurre critique et son associé n° 1 (toujours
// étudié, quelle que soit la condition), plus tous les mots nouveaux.
func buildTestList(themes []theme, newWords []newWord, version string, rng *rand.Rand) []testItem {
	themeOfLure := map[string]int{}
	var items []testItem
	for _, t := range themes {
		n := nAssocFor(t.id, version)
		items = append(items,
			testItem{themeID: t.id, word: t.lure, itemType: typeLure, nAssoc: n},
			testItem{themeID: t.id, word: t.assoc[0], itemType: typeStudied, nAssoc: n},
		)
		themeOfLure[t.lure] = t.id
	}
	for _, w := range newWords {
		items = append(items, testItem{themeID: themeOfLure[w.matchedTo], word: w.word, itemType: typeNew})
	}
	shuffle(rng, items)
	return items
}
