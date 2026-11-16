package main

// Enregistrement des données : une ligne par événement (mot présenté, réponse
// donnée), toutes phases confondues, avec toujours les mêmes colonnes.

import "time"

// Colonnes du fichier de données. goxpyriment ajoute de lui-même une première
// colonne, subject_id, avec le numéro du participant.
var dataColumns = []string{
	"version",    // A ou B (contrebalancement)
	"warn",       // true si le participant a été averti du piège
	"phase",      // practice, study, distractor, test ou questions
	"trial",      // rang de l'événement dans sa phase, à partir de 1
	"theme_id",   // numéro du thème (pour un mot nouveau : thème du leurre apparié)
	"word",       // mot affiché (ou addition, ou nom de la question)
	"item_type",  // studied, critical_lure, new_unrelated, practice, addition, question
	"n_assoc",    // condition du thème : 1 ou 6 associés étudiés
	"serial_pos", // à l'étude : rang du mot dans son thème (1 = le plus fort)
	"response",   // old / new au test ; yes / no ailleurs ; texte libre
	"correct",    // true / false
	"rt_ms",      // temps de réaction, en millisecondes
	"timestamp",  // date et heure de l'événement
}

// Valeurs des colonnes « phase » et « response ».
const (
	phasePractice   = "practice"
	phaseStudy      = "study"
	phaseDistractor = "distractor"
	phaseTest       = "test"
	phaseQuestions  = "questions"

	responseOld = "old" // « vu »
	responseNew = "new" // « pas vu »
	responseYes = "yes"
	responseNo  = "no"

	na = "NA" // colonne sans objet pour cet événement
)

// event est une ligne du fichier de données. Les champs de type « any »
// reçoivent une valeur, ou na quand la colonne est sans objet.
type event struct {
	phase     string
	trial     int
	themeID   any
	word      string
	itemType  string
	nAssoc    any
	serialPos any
	response  any
	correct   any
	rtMs      any
}

// record ajoute une ligne aux données, datée de l'instant de l'appel.
func (s session) record(e event) {
	timestamp := time.Now().Format("2006-01-02 15:04:05.000")
	s.exp.Data.Add(s.version, s.warn, e.phase, e.trial, e.themeID, e.word, e.itemType,
		e.nAssoc, e.serialPos, e.response, e.correct, e.rtMs, timestamp)
}
