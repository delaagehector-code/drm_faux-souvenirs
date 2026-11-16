package main

import (
	"reflect"
	"strconv"
	"strings"
	"testing"
)

// Les mots de l'entraînement ne doivent figurer nulle part dans le matériel.
func TestPracticeWordsAreNotInMaterials(t *testing.T) {
	themes, newWords := mustLoad(t)
	used := map[string]bool{}
	for _, th := range themes {
		used[th.lure] = true
		for _, a := range th.assoc {
			used[a] = true
		}
	}
	for _, w := range newWords {
		used[w.word] = true
	}

	studied := map[string]bool{}
	for _, word := range practiceStudyWords {
		studied[word] = true
		if used[word] {
			t.Errorf("le mot d'entraînement %q figure dans le matériel", word)
		}
	}
	for _, item := range practiceTestWords {
		if used[item.word] {
			t.Errorf("le mot d'entraînement %q figure dans le matériel", item.word)
		}
		if item.studied != studied[item.word] {
			t.Errorf("mot d'entraînement %q : studied = %v, mais étudié = %v", item.word, item.studied, studied[item.word])
		}
	}
}

// Chaque addition doit être annoncée juste ou fausse à bon escient.
func TestAdditionsAreLabelledCorrectly(t *testing.T) {
	additions := buildAdditions(newRNG(1))
	nCorrect := 0
	for _, a := range additions {
		// Le texte a la forme « 7 + 5 = 13 ».
		fields := strings.Fields(a.text)
		if len(fields) != 5 || fields[1] != "+" || fields[3] != "=" {
			t.Fatalf("addition mal formée : %q", a.text)
		}
		x, _ := strconv.Atoi(fields[0])
		y, _ := strconv.Atoi(fields[2])
		shown, _ := strconv.Atoi(fields[4])
		if (x+y == shown) != a.correct {
			t.Errorf("%q annoncée correct = %v", a.text, a.correct)
		}
		if a.correct {
			nCorrect++
		}
	}
	// À peu près autant d'additions justes que de fausses.
	if nCorrect < len(additions)/4 || nCorrect > 3*len(additions)/4 {
		t.Errorf("%d additions justes sur %d", nCorrect, len(additions))
	}
	if !reflect.DeepEqual(additions, buildAdditions(newRNG(1))) {
		t.Error("la même graine ne redonne pas les mêmes additions")
	}
}

// Le fichier de données a une colonne par champ enregistré.
func TestDataColumns(t *testing.T) {
	want := []string{"version", "warn", "phase", "trial", "theme_id", "word", "item_type",
		"n_assoc", "serial_pos", "response", "correct", "rt_ms", "timestamp"}
	if !reflect.DeepEqual(dataColumns, want) {
		t.Errorf("colonnes %v, %v attendues", dataColumns, want)
	}
}
