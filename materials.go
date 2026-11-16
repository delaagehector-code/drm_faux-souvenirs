package main

// Chargement et validation du matériel : les 24 thèmes DRM et les 24 mots
// nouveaux non reliés. Les deux fichiers CSV sont embarqués dans l'exécutable
// (go:embed), qui fonctionne donc seul, sans dossier stimuli/ à côté de lui.
//
// La validation est stricte : une ligne invalide provoque une erreur
// explicite. Une ligne ignorée en silence déséquilibrerait le plan.

import (
	_ "embed" // nécessaire pour //go:embed
	"encoding/csv"
	"fmt"
	"strconv"
	"strings"
	"unicode"
	"unicode/utf8"
)

//go:embed stimuli/drm_lists.csv
var drmListsCSV string

//go:embed stimuli/new_words.csv
var newWordsCSV string

const (
	nThemes = 24 // nombre de thèmes DRM
	nAssoc  = 6  // nombre d'associés par thème
)

// theme est un thème DRM : un leurre critique (jamais présenté à l'étude) et
// ses associés, du plus fort au plus faible.
type theme struct {
	id     int
	lure   string
	assoc  [nAssoc]string
	source string // référence des normes d'où vient le thème
}

// newWord est un mot nouveau non relié, apparié à un leurre critique en
// longueur et en fréquence.
type newWord struct {
	word      string
	length    int
	freq      float64 // fréquence dans Lexique383 (par million)
	matchedTo string  // leurre critique auquel il est apparié
}

// readCSV lit un CSV dont la première ligne doit être exactement header.
// Il renvoie les lignes de données.
func readCSV(name, data string, header []string) ([][]string, error) {
	reader := csv.NewReader(strings.NewReader(data))
	reader.FieldsPerRecord = len(header) // toute ligne d'une autre longueur est une erreur
	rows, err := reader.ReadAll()
	if err != nil {
		return nil, fmt.Errorf("%s : %w", name, err)
	}
	if len(rows) == 0 {
		return nil, fmt.Errorf("%s : fichier vide", name)
	}
	for i, col := range header {
		if rows[0][i] != col {
			return nil, fmt.Errorf("%s : colonne %d de l'en-tête : %q au lieu de %q", name, i+1, rows[0][i], col)
		}
	}
	return rows[1:], nil
}

// checkWord vérifie qu'un mot est affichable tel quel : non vide, uniquement
// des lettres, en minuscules.
func checkWord(word string) error {
	if word == "" {
		return fmt.Errorf("mot vide")
	}
	for _, r := range word {
		if !unicode.IsLetter(r) || !unicode.IsLower(r) {
			return fmt.Errorf("%q : seules les lettres minuscules sont admises", word)
		}
	}
	return nil
}

// letterCount compte les lettres d'un mot comme Lexique383 : on compte les
// caractères et non les octets (« comité » fait 6 lettres), et la ligature
// « œ » compte pour deux lettres (« sœur », écrit « soeur » dans Lexique, en
// fait 5).
func letterCount(word string) int {
	return utf8.RuneCountInString(word) + strings.Count(word, "œ")
}

// parseThemes lit le fichier des thèmes :
// theme_id,critical_lure,assoc1,…,assoc6,source
func parseThemes(data string) ([]theme, error) {
	const name = "drm_lists.csv"
	header := []string{"theme_id", "critical_lure", "assoc1", "assoc2", "assoc3", "assoc4", "assoc5", "assoc6", "source"}
	rows, err := readCSV(name, data, header)
	if err != nil {
		return nil, err
	}

	themes := make([]theme, 0, len(rows))
	for i, row := range rows {
		line := i + 2 // numéro de ligne dans le fichier (l'en-tête est la ligne 1)
		id, err := strconv.Atoi(row[0])
		if err != nil {
			return nil, fmt.Errorf("%s ligne %d : theme_id %q n'est pas un entier", name, line, row[0])
		}
		// Les identifiants doivent être 1, 2, 3… dans l'ordre : le
		// contrebalancement repose sur leur parité.
		if id != i+1 {
			return nil, fmt.Errorf("%s ligne %d : theme_id %d au lieu de %d", name, line, id, i+1)
		}
		t := theme{id: id, lure: row[1], source: row[8]}
		copy(t.assoc[:], row[2:8])
		for _, word := range row[1:8] {
			if err := checkWord(word); err != nil {
				return nil, fmt.Errorf("%s ligne %d : %w", name, line, err)
			}
		}
		if t.source == "" {
			return nil, fmt.Errorf("%s ligne %d : source vide", name, line)
		}
		themes = append(themes, t)
	}
	return themes, nil
}

// parseNewWords lit le fichier des mots nouveaux : word,length,freq,matched_to
func parseNewWords(data string) ([]newWord, error) {
	const name = "new_words.csv"
	rows, err := readCSV(name, data, []string{"word", "length", "freq", "matched_to"})
	if err != nil {
		return nil, err
	}

	words := make([]newWord, 0, len(rows))
	for i, row := range rows {
		line := i + 2
		if err := checkWord(row[0]); err != nil {
			return nil, fmt.Errorf("%s ligne %d : %w", name, line, err)
		}
		length, err := strconv.Atoi(row[1])
		if err != nil {
			return nil, fmt.Errorf("%s ligne %d : longueur %q n'est pas un entier", name, line, row[1])
		}
		if n := letterCount(row[0]); n != length {
			return nil, fmt.Errorf("%s ligne %d : %q a %d lettres, %d annoncées", name, line, row[0], n, length)
		}
		freq, err := strconv.ParseFloat(row[2], 64)
		if err != nil || freq < 0 {
			return nil, fmt.Errorf("%s ligne %d : fréquence %q invalide", name, line, row[2])
		}
		if err := checkWord(row[3]); err != nil {
			return nil, fmt.Errorf("%s ligne %d : matched_to : %w", name, line, err)
		}
		words = append(words, newWord{word: row[0], length: length, freq: freq, matchedTo: row[3]})
	}
	return words, nil
}

// checkMaterials vérifie la cohérence d'ensemble du matériel :
//   - il y a exactement nThemes thèmes et autant de mots nouveaux ;
//   - aucun mot n'apparaît deux fois (leurres, associés et mots nouveaux
//     confondus), donc aucun associé n'est le leurre d'un autre thème ;
//   - chaque leurre a exactement un mot nouveau apparié, de même longueur.
func checkMaterials(themes []theme, newWords []newWord) error {
	if len(themes) != nThemes {
		return fmt.Errorf("%d thèmes au lieu de %d", len(themes), nThemes)
	}
	if len(newWords) != nThemes {
		return fmt.Errorf("%d mots nouveaux au lieu de %d", len(newWords), nThemes)
	}

	seen := map[string]string{} // mot -> endroit où il a déjà été vu
	add := func(word, where string) error {
		if previous, ok := seen[word]; ok {
			return fmt.Errorf("le mot %q apparaît deux fois : %s et %s", word, previous, where)
		}
		seen[word] = where
		return nil
	}
	lureLength := map[string]int{}
	for _, t := range themes {
		where := fmt.Sprintf("thème %d", t.id)
		if err := add(t.lure, where); err != nil {
			return err
		}
		for _, a := range t.assoc {
			if err := add(a, where); err != nil {
				return err
			}
		}
		lureLength[t.lure] = letterCount(t.lure)
	}

	matched := map[string]bool{}
	for _, w := range newWords {
		if err := add(w.word, "mots nouveaux"); err != nil {
			return err
		}
		length, ok := lureLength[w.matchedTo]
		if !ok {
			return fmt.Errorf("mot nouveau %q : %q n'est pas un leurre critique", w.word, w.matchedTo)
		}
		if matched[w.matchedTo] {
			return fmt.Errorf("le leurre %q a plusieurs mots nouveaux appariés", w.matchedTo)
		}
		matched[w.matchedTo] = true
		if w.length != length {
			return fmt.Errorf("mot nouveau %q (%d lettres) apparié à %q (%d lettres)", w.word, w.length, w.matchedTo, length)
		}
	}
	return nil
}

// loadMaterials lit et valide le matériel embarqué dans l'exécutable.
func loadMaterials() ([]theme, []newWord, error) {
	themes, err := parseThemes(drmListsCSV)
	if err != nil {
		return nil, nil, err
	}
	newWords, err := parseNewWords(newWordsCSV)
	if err != nil {
		return nil, nil, err
	}
	if err := checkMaterials(themes, newWords); err != nil {
		return nil, nil, err
	}
	return themes, newWords, nil
}
