package main

import (
	"reflect"
	"testing"
)

// mustLoad charge le matériel embarqué ou arrête le test.
func mustLoad(t *testing.T) ([]theme, []newWord) {
	t.Helper()
	themes, newWords, err := loadMaterials()
	if err != nil {
		t.Fatal(err)
	}
	return themes, newWords
}

func TestVersionFollowsSubjectParity(t *testing.T) {
	cases := map[int]string{1: versionA, 3: versionA, 17: versionA, 2: versionB, 10: versionB, 0: versionB}
	for subject, want := range cases {
		if got := versionFor(subject); got != want {
			t.Errorf("participant %d : version %s, %s attendue", subject, got, want)
		}
	}
}

// Dans chaque version, 12 thèmes ont 1 associé et 12 en ont 6, et les deux
// versions sont l'inverse l'une de l'autre.
func TestCounterbalancing(t *testing.T) {
	themes, _ := mustLoad(t)
	for _, version := range []string{versionA, versionB} {
		count := map[int]int{}
		for _, th := range themes {
			count[nAssocFor(th.id, version)]++
		}
		if count[1] != nThemes/2 || count[nAssoc] != nThemes/2 {
			t.Errorf("version %s : %d thèmes à 1 associé et %d à %d, %d attendus de chaque",
				version, count[1], count[nAssoc], nAssoc, nThemes/2)
		}
	}
	for _, th := range themes {
		a, b := nAssocFor(th.id, versionA), nAssocFor(th.id, versionB)
		if a == b {
			t.Errorf("thème %d : même condition (%d) dans les deux versions", th.id, a)
		}
	}
	if nAssocFor(1, versionA) != 1 || nAssocFor(2, versionA) != nAssoc {
		t.Error("version A : les thèmes impairs doivent avoir 1 associé, les pairs 6")
	}
}

func TestStudyList(t *testing.T) {
	themes, _ := mustLoad(t)
	byID := map[int]theme{}
	lures := map[string]bool{}
	for _, th := range themes {
		byID[th.id] = th
		lures[th.lure] = true
	}

	for _, version := range []string{versionA, versionB} {
		items := buildStudyList(themes, version, newRNG(1))

		// 12 thèmes × 1 mot + 12 thèmes × 6 mots = 84 mots.
		if want := nThemes/2 + nThemes/2*nAssoc; len(items) != want {
			t.Fatalf("version %s : %d mots à l'étude, %d attendus", version, len(items), want)
		}

		seenWord := map[string]bool{}
		finished := map[int]bool{} // thèmes dont le bloc est terminé
		perTheme := map[int]int{}
		for i, it := range items {
			if seenWord[it.word] {
				t.Errorf("version %s : %q est présenté deux fois", version, it.word)
			}
			seenWord[it.word] = true
			if lures[it.word] {
				t.Errorf("version %s : le leurre %q est présenté à l'étude", version, it.word)
			}
			if it.nAssoc != nAssocFor(it.themeID, version) {
				t.Errorf("version %s : %q a la condition %d", version, it.word, it.nAssoc)
			}
			// Les mots d'un thème se suivent, dans l'ordre des associés.
			if finished[it.themeID] {
				t.Errorf("version %s : le thème %d n'est pas présenté en un seul bloc", version, it.themeID)
			}
			perTheme[it.themeID]++
			if it.serialPos != perTheme[it.themeID] {
				t.Errorf("version %s : %q a le rang %d, %d attendu", version, it.word, it.serialPos, perTheme[it.themeID])
			}
			if it.word != byID[it.themeID].assoc[it.serialPos-1] {
				t.Errorf("version %s : %q n'est pas l'associé n° %d du thème %d", version, it.word, it.serialPos, it.themeID)
			}
			if i+1 == len(items) || items[i+1].themeID != it.themeID {
				finished[it.themeID] = true
			}
		}

		// Chaque thème est présent, avec le bon nombre de mots.
		for _, th := range themes {
			if perTheme[th.id] != nAssocFor(th.id, version) {
				t.Errorf("version %s : thème %d : %d mots, %d attendus", version, th.id, perTheme[th.id], nAssocFor(th.id, version))
			}
		}
	}
}

func TestTestList(t *testing.T) {
	themes, newWords := mustLoad(t)

	for _, version := range []string{versionA, versionB} {
		rng := newRNG(1)
		studied := map[string]bool{}
		for _, it := range buildStudyList(themes, version, rng) {
			studied[it.word] = true
		}
		items := buildTestList(themes, newWords, version, rng)

		if len(items) != 3*nThemes {
			t.Fatalf("version %s : %d mots au test, %d attendus", version, len(items), 3*nThemes)
		}

		type cell struct {
			itemType string
			nAssoc   int
		}
		count := map[cell]int{}
		seenWord := map[string]bool{}
		for _, it := range items {
			count[cell{it.itemType, it.nAssoc}]++
			if seenWord[it.word] {
				t.Errorf("version %s : %q est testé deux fois", version, it.word)
			}
			seenWord[it.word] = true
			// Seuls les items « étudiés » ont été vus à l'étude.
			if studied[it.word] != (it.itemType == typeStudied) {
				t.Errorf("version %s : %q (%s) : étudié = %v", version, it.word, it.itemType, studied[it.word])
			}
			if it.itemType != typeNew && it.nAssoc != nAssocFor(it.themeID, version) {
				t.Errorf("version %s : %q a la condition %d", version, it.word, it.nAssoc)
			}
			if it.themeID < 1 || it.themeID > nThemes {
				t.Errorf("version %s : %q a le thème %d", version, it.word, it.themeID)
			}
		}

		// 12 items par type et par condition ; 24 mots nouveaux sans condition.
		want := map[cell]int{
			{typeLure, 1}: nThemes / 2, {typeLure, nAssoc}: nThemes / 2,
			{typeStudied, 1}: nThemes / 2, {typeStudied, nAssoc}: nThemes / 2,
			{typeNew, 0}: nThemes,
		}
		if !reflect.DeepEqual(count, want) {
			t.Errorf("version %s : répartition %v, %v attendue", version, count, want)
		}
	}
}

// La même graine redonne exactement les mêmes listes ; une autre graine donne
// un autre ordre.
func TestListsAreReproducible(t *testing.T) {
	themes, newWords := mustLoad(t)
	build := func(seed int64) ([]studyItem, []testItem) {
		rng := newRNG(seed)
		return buildStudyList(themes, versionA, rng), buildTestList(themes, newWords, versionA, rng)
	}
	study1, test1 := build(7)
	study2, test2 := build(7)
	if !reflect.DeepEqual(study1, study2) || !reflect.DeepEqual(test1, test2) {
		t.Error("la même graine ne redonne pas les mêmes listes")
	}
	study3, test3 := build(8)
	if reflect.DeepEqual(study1, study3) || reflect.DeepEqual(test1, test3) {
		t.Error("deux graines différentes donnent les mêmes listes")
	}
}

// Construire les listes ne doit pas modifier le matériel.
func TestBuildingListsLeavesMaterialsUntouched(t *testing.T) {
	themes, newWords := mustLoad(t)
	before := append([]theme(nil), themes...)
	rng := newRNG(3)
	buildStudyList(themes, versionB, rng)
	buildTestList(themes, newWords, versionB, rng)
	if !reflect.DeepEqual(before, themes) {
		t.Error("l'ordre des thèmes a été modifié")
	}
}
