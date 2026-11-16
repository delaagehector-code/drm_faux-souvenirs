// Expérience de faux souvenirs (paradigme DRM) : la fausse reconnaissance d'un
// leurre critique augmente-t-elle avec le nombre d'associés étudiés (1 ou 6) ?
//
// PROVISOIRE : à ce stade du projet, le programme n'ouvre pas encore de
// fenêtre. Il charge le matériel et affiche dans le terminal les listes
// d'étude et de test d'un participant, pour pouvoir les relire :
//
//	go run . 1     (participant n° 1, version A)
//	go run . 2     (participant n° 2, version B)
package main

import (
	"fmt"
	"log"
	"os"
	"strconv"
)

func main() {
	subject := 1
	if len(os.Args) > 1 {
		n, err := strconv.Atoi(os.Args[1])
		if err != nil {
			log.Fatalf("numéro de participant %q invalide", os.Args[1])
		}
		subject = n
	}

	themes, newWords, err := loadMaterials()
	if err != nil {
		log.Fatal(err)
	}

	// La graine est le numéro du participant : relancer avec le même numéro
	// redonne exactement les mêmes listes.
	version := versionFor(subject)
	rng := newRNG(int64(subject))
	study := buildStudyList(themes, version, rng)
	test := buildTestList(themes, newWords, version, rng)

	fmt.Printf("Participant %d, version %s, graine %d\n", subject, version, subject)

	fmt.Printf("\nÉtude : %d mots\n", len(study))
	for i, it := range study {
		fmt.Printf("%3d  thème %2d  %d associé(s)  rang %d  %s\n", i+1, it.themeID, it.nAssoc, it.serialPos, it.word)
	}

	fmt.Printf("\nTest : %d mots\n", len(test))
	for i, it := range test {
		fmt.Printf("%3d  thème %2d  %-14s  %d  %s\n", i+1, it.themeID, it.itemType, it.nAssoc, it.word)
	}
}
