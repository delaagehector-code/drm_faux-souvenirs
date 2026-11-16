// Expérience de faux souvenirs (paradigme DRM) : la fausse reconnaissance d'un
// leurre critique augmente-t-elle avec le nombre d'associés étudiés (1 ou 6) ?
//
// Lancement pendant le développement :
//
//	go run . -w -s 1        fenêtre, participant n° 1 (version A)
//	go run . -s 2           plein écran, participant n° 2 (version B)
//	go run . -s 3 -warn     variante avec avertissement sur le piège
//
// Les données sont écrites dans le dossier goxpy_data du dossier personnel.
package main

import (
	"flag"
	"fmt"
	"log"

	"github.com/chrplr/goxpyriment/control"
)

// Réglages de l'expérience. Toutes les durées sont en millisecondes.
const (
	fontSize = 32 // taille de la police par défaut

	fixationMs   = 1000  // croix de fixation au début de l'étude
	wordMs       = 1000  // durée d'affichage de chaque mot à l'étude
	blankMs      = 500   // écran vide après chaque mot à l'étude
	distractorMs = 60000 // durée totale de la tâche d'additions
	testBlankMs  = 500   // écran vide entre deux mots du test

	// Touches de réponse.
	keyNew = control.K_F // F = « pas vu » (ou « faux » pour une addition)
	keyOld = control.K_J // J = « vu » (ou « vrai » pour une addition)
	keyYes = control.K_O // O = oui (questions finales)
	keyNo  = control.K_N // N = non
)

// session regroupe ce qui est propre à une passation.
type session struct {
	exp     *control.Experiment
	version string // versionA ou versionB
	warn    bool   // vrai si le participant est averti du piège (option -warn)
}

func main() {
	// Les options propres à l'expérience se déclarent avant
	// NewExperimentFromFlags, qui lit toute la ligne de commande.
	warn := flag.Bool("warn", false, "avertir le participant du piège avant l'étude (variante entre groupes)")

	// Le matériel est vérifié avant d'ouvrir la fenêtre.
	themes, newWords, err := loadMaterials()
	if err != nil {
		log.Fatal(err)
	}

	exp := control.NewExperimentFromFlags("DRM-faux-souvenirs", control.Black, control.White, fontSize)
	defer exp.End()

	// Le numéro du participant fixe la version (parité) et la graine du
	// générateur aléatoire : relancer avec le même numéro redonne exactement
	// les mêmes listes, dans le même ordre.
	subject := exp.SubjectNumber()
	seed := int64(subject)
	rng := newRNG(seed)
	s := session{exp: exp, version: versionFor(subject), warn: *warn}

	study := buildStudyList(themes, s.version, rng)
	test := buildTestList(themes, newWords, s.version, rng)
	additions := buildAdditions(rng)

	// Ces lignes vont dans le fichier -info.txt qui accompagne les données.
	exp.AddExperimentInfo(fmt.Sprintf("seed: %d", seed))
	exp.AddExperimentInfo(fmt.Sprintf("version: %s", s.version))
	exp.AddExperimentInfo(fmt.Sprintf("warn: %t", s.warn))
	exp.AddDataVariableNames(dataColumns)

	err = exp.Run(func() error {
		// Chaque phase enregistre ses données sur le disque en se terminant :
		// une passation interrompue garde les phases déjà faites.
		phases := []func() error{
			s.consent,
			s.practice,
			func() error { return s.study(study) },
			func() error { return s.distractor(additions) },
			func() error { return s.test(test) },
			s.questions,
			s.debriefing,
		}
		for _, phase := range phases {
			if err := phase(); err != nil {
				return err
			}
			if err := exp.Data.Save(); err != nil {
				return err
			}
		}
		return control.EndLoop // fin normale de l'expérience
	})
	if err != nil && !control.IsEndLoop(err) {
		exp.Fatal("erreur pendant l'expérience : %v", err)
	}
}
