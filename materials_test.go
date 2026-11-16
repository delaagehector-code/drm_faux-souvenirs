package main

import (
	"strings"
	"testing"
)

const themesHeader = "theme_id,critical_lure,assoc1,assoc2,assoc3,assoc4,assoc5,assoc6,source\n"

// Le matériel embarqué doit se charger sans erreur.
func TestEmbeddedMaterialsAreValid(t *testing.T) {
	themes, newWords, err := loadMaterials()
	if err != nil {
		t.Fatal(err)
	}
	if len(themes) != nThemes || len(newWords) != nThemes {
		t.Errorf("%d thèmes et %d mots nouveaux, %d attendus de chaque", len(themes), len(newWords), nThemes)
	}
}

func TestParseThemesAcceptsAccents(t *testing.T) {
	themes, err := parseThemes(themesHeader + "1,écharpe,froid,hiver,chaud,foulard,bonnet,chaleur,Source\n")
	if err != nil {
		t.Fatal(err)
	}
	if len(themes) != 1 || themes[0].lure != "écharpe" || themes[0].assoc[5] != "chaleur" {
		t.Errorf("thème mal lu : %+v", themes)
	}
}

// Une ligne invalide doit être refusée, jamais ignorée.
func TestParseThemesRejectsBadRows(t *testing.T) {
	cases := map[string]string{
		"en-tête incorrect":      "id,critical_lure,assoc1,assoc2,assoc3,assoc4,assoc5,assoc6,source\n",
		"champ manquant":         themesHeader + "1,gomme,effacer,crayon,papier,erreur,école,Source\n",
		"identifiant non entier": themesHeader + "un,gomme,effacer,crayon,papier,erreur,école,dessin,Source\n",
		"identifiant hors suite": themesHeader + "2,gomme,effacer,crayon,papier,erreur,école,dessin,Source\n",
		"associé vide":           themesHeader + "1,gomme,effacer,,papier,erreur,école,dessin,Source\n",
		"majuscule":              themesHeader + "1,Gomme,effacer,crayon,papier,erreur,école,dessin,Source\n",
		"espace dans un mot":     themesHeader + "1,gomme,effacer,en ciel,papier,erreur,école,dessin,Source\n",
		"source vide":            themesHeader + "1,gomme,effacer,crayon,papier,erreur,école,dessin,\n",
		"fichier vide":           "",
	}
	for name, data := range cases {
		if _, err := parseThemes(data); err == nil {
			t.Errorf("%s : accepté à tort", name)
		}
	}
}

// Les lettres accentuées comptent pour une lettre, la ligature « œ » pour deux.
func TestParseNewWordsCountsLetters(t *testing.T) {
	words, err := parseNewWords("word,length,freq,matched_to\ncomité,6,18.72,bougie\nsœur,5,184.99,livre\n")
	if err != nil {
		t.Fatal(err)
	}
	if len(words) != 2 || words[0].length != 6 || words[1].word != "sœur" || words[1].length != 5 {
		t.Errorf("mots mal lus : %+v", words)
	}
}

func TestParseNewWordsRejectsBadRows(t *testing.T) {
	const header = "word,length,freq,matched_to\n"
	cases := map[string]string{
		"en-tête incorrect":    "mot,length,freq,matched_to\n",
		"champ manquant":       header + "torse,5,3.82\n",
		"longueur non entière": header + "torse,cinq,3.82,gomme\n",
		"longueur fausse":      header + "torse,6,3.82,gomme\n",
		"fréquence invalide":   header + "torse,5,rare,gomme\n",
		"fréquence négative":   header + "torse,5,-1,gomme\n",
		"mot vide":             header + ",0,3.82,gomme\n",
		"apparié à rien":       header + "torse,5,3.82,\n",
	}
	for name, data := range cases {
		if _, err := parseNewWords(data); err == nil {
			t.Errorf("%s : accepté à tort", name)
		}
	}
}

// checkMaterials doit repérer les incohérences entre thèmes et mots nouveaux.
func TestCheckMaterialsRejectsInconsistencies(t *testing.T) {
	themes, newWords, err := loadMaterials()
	if err != nil {
		t.Fatal(err)
	}
	// Chaque cas modifie une copie du matériel valide.
	cases := map[string]func(th []theme, nw []newWord) ([]theme, []newWord){
		"un thème en moins": func(th []theme, nw []newWord) ([]theme, []newWord) {
			return th[:len(th)-1], nw
		},
		"un mot nouveau en moins": func(th []theme, nw []newWord) ([]theme, []newWord) {
			return th, nw[:len(nw)-1]
		},
		"associé commun à deux thèmes": func(th []theme, nw []newWord) ([]theme, []newWord) {
			th[1].assoc[3] = th[0].assoc[0]
			return th, nw
		},
		"associé qui est le leurre d'un autre thème": func(th []theme, nw []newWord) ([]theme, []newWord) {
			th[1].assoc[3] = th[0].lure
			return th, nw
		},
		"mot nouveau présent dans un thème": func(th []theme, nw []newWord) ([]theme, []newWord) {
			nw[0].word = th[5].assoc[2]
			return th, nw
		},
		"mot nouveau apparié à un mot qui n'est pas un leurre": func(th []theme, nw []newWord) ([]theme, []newWord) {
			nw[0].matchedTo = "inconnu"
			return th, nw
		},
		"deux mots nouveaux pour le même leurre": func(th []theme, nw []newWord) ([]theme, []newWord) {
			nw[1].matchedTo = nw[0].matchedTo
			return th, nw
		},
		"longueur différente de celle du leurre": func(th []theme, nw []newWord) ([]theme, []newWord) {
			nw[0].length++
			return th, nw
		},
	}
	for name, modify := range cases {
		th := append([]theme(nil), themes...)
		nw := append([]newWord(nil), newWords...)
		th, nw = modify(th, nw)
		if err := checkMaterials(th, nw); err == nil {
			t.Errorf("%s : accepté à tort", name)
		}
	}
}

// Les messages d'erreur doivent dire où est le problème.
func TestErrorsNameTheLine(t *testing.T) {
	_, err := parseThemes(themesHeader +
		"1,gomme,effacer,crayon,papier,erreur,école,dessin,Source\n" +
		"2,Raisin,vin,sec,colère,fruit,vigne,jus,Source\n")
	if err == nil || !strings.Contains(err.Error(), "ligne 3") {
		t.Errorf("l'erreur devrait citer la ligne 3 : %v", err)
	}
}
