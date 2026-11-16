package main

// Les phases d'une passation, dans l'ordre : consentement, entraînement,
// étude, tâche distractrice, test de reconnaissance, questions, débriefing.
//
// L'affichage est volontairement sobre : texte blanc sur fond noir, police par
// défaut, mots centrés, aucun retour sur les réponses.

import (
	"fmt"
	"math/rand"
	"strings"
	"time"

	"github.com/chrplr/goxpyriment/apparatus"
	"github.com/chrplr/goxpyriment/control"
	"github.com/chrplr/goxpyriment/stimuli"
)

// ---------------------------------------------------------------------------
// Textes affichés
// ---------------------------------------------------------------------------

const (
	textConsent = "Expérience sur la mémoire des mots\n\n" +
		"Cette expérience dure environ 10 minutes.\n" +
		"Votre participation est volontaire.\n" +
		"Vos réponses sont anonymes : seul un numéro est enregistré.\n\n" +
		"Vous pouvez arrêter à tout moment en appuyant sur la touche Échap.\n\n" +
		"Si vous acceptez de participer, appuyez sur la barre d'espace."

	textPracticeStudy = "Entraînement\n\n" +
		"Des mots vont apparaître un par un au centre de l'écran.\n" +
		"Lisez-les attentivement et essayez de les retenir.\n\n" +
		"Ne notez rien par écrit.\n\n" +
		"Appuyez sur la barre d'espace pour voir 3 mots d'exemple."

	textPracticeTest = "Des mots vont maintenant apparaître un par un.\n" +
		"Pour chacun, indiquez si vous venez de le voir ou non.\n\n" +
		"Vous avez vu ce mot : appuyez sur J\n" +
		"Vous n'avez pas vu ce mot : appuyez sur F\n\n" +
		"Placez vos index sur les touches F et J.\n\n" +
		"Appuyez sur la barre d'espace pour commencer."

	textStudy = "L'entraînement est terminé.\n\n" +
		"Vous allez maintenant voir une longue série de mots,\n" +
		"présentés un par un pendant environ 2 minutes.\n\n" +
		"Lisez chaque mot attentivement et essayez de le retenir.\n" +
		"Votre mémoire de ces mots sera testée ensuite.\n\n" +
		"Appuyez sur la barre d'espace pour commencer."

	textWarning = "Une précision avant de commencer.\n\n" +
		"Les mots que vous allez voir sont regroupés par thèmes.\n" +
		"Au test, certains mots seront très proches de ces thèmes\n" +
		"sans avoir été présentés : on croit souvent, à tort, les avoir vus.\n\n" +
		"Essayez de ne pas tomber dans ce piège : répondez « vu »\n" +
		"seulement si vous êtes sûr d'avoir vu le mot lui-même.\n\n" +
		"Appuyez sur la barre d'espace pour commencer."

	textDistractor = "Petite pause de calcul.\n\n" +
		"Pendant une minute, des additions vont apparaître.\n" +
		"Pour chacune, indiquez si le résultat affiché est juste.\n\n" +
		"Le résultat est juste : appuyez sur J\n" +
		"Le résultat est faux : appuyez sur F\n\n" +
		"Répondez aussi vite et aussi correctement que possible.\n\n" +
		"Appuyez sur la barre d'espace pour commencer."

	textTest = "Test de mémoire\n\n" +
		"Des mots vont apparaître un par un.\n" +
		"Pour chacun, indiquez s'il faisait partie de la longue série\n" +
		"de mots que vous avez lue tout à l'heure.\n\n" +
		"Vous avez vu ce mot : appuyez sur J\n" +
		"Vous n'avez pas vu ce mot : appuyez sur F\n\n" +
		"Prenez le temps qu'il vous faut pour répondre.\n\n" +
		"Appuyez sur la barre d'espace pour commencer."

	textQuestions = "Le test est terminé.\n\n" +
		"Il reste deux questions rapides.\n\n" +
		"Appuyez sur la barre d'espace pour continuer."

	textQuestionNotes = "Pendant la présentation des mots,\n" +
		"en avez-vous noté par écrit ?\n\n" +
		"O = oui      N = non"

	textQuestionNoticed = "Avez-vous remarqué quelque chose de particulier dans les listes de mots ? " +
		"Écrivez votre réponse, puis appuyez sur Entrée."

	textDebriefing = "Merci !\n\n" +
		"Cette expérience porte sur les faux souvenirs.\n" +
		"Les mots étaient regroupés par thèmes : par exemple\n" +
		"sieste, sommeil, fatigue, dormir, calme et lit pour le thème « repos ».\n" +
		"Le mot central du thème (ici, repos) n'était jamais présenté.\n\n" +
		"Au test, on croit souvent reconnaître ce mot alors qu'on ne l'a pas vu.\n" +
		"Nous cherchons à savoir si cette illusion est plus fréquente\n" +
		"quand on a étudié six mots du thème plutôt qu'un seul.\n\n" +
		"Merci de ne pas en parler aux personnes qui n'ont pas encore participé.\n\n" +
		"Appuyez sur une touche pour quitter."

	reminderTest     = "F = pas vu      J = vu"
	reminderAddition = "F = faux      J = juste"
)

// Mots de l'entraînement, sans lien avec les thèmes de l'expérience.
var (
	practiceStudyWords = []string{"bateau", "jardin", "montre"}
	practiceTestWords  = []practiceItem{
		{"jardin", true}, {"cheval", false}, {"fleur", false}, {"bateau", true},
	}
)

type practiceItem struct {
	word    string
	studied bool
}

// ---------------------------------------------------------------------------
// Affichage
// ---------------------------------------------------------------------------

// wordScreen affiche un mot au centre de l'écran et, en dessous, un rappel
// des touches. Il réunit deux lignes de texte en un seul stimulus, pour
// qu'elles apparaissent au même instant.
type wordScreen struct {
	stimuli.BaseVisual
	word     *stimuli.TextLine
	reminder *stimuli.TextLine
}

func (w *wordScreen) Draw(screen *apparatus.Screen) error {
	if err := w.word.Draw(screen); err != nil {
		return err
	}
	return w.reminder.Draw(screen)
}

func (w *wordScreen) Present(screen *apparatus.Screen, clear, update bool) error {
	return stimuli.PresentDrawable(w, screen, clear, update)
}

// newReminder crée la ligne de rappel des touches, en bas de l'écran.
func (s session) newReminder(text string) *stimuli.TextLine {
	_, height := s.exp.DrawArea()
	return stimuli.NewTextLine(text, 0, -0.35*height, s.exp.ForegroundColor)
}

// showWord affiche un mot pendant wordMs, puis un écran vide pendant blankMs.
func (s session) showWord(word string) error {
	stim := stimuli.NewTextLine(word, 0, 0, s.exp.ForegroundColor)
	defer stim.Unload()
	if err := s.exp.ShowTimed(stim, wordMs); err != nil {
		return err
	}
	return s.exp.Blank(blankMs)
}

// askOldNew affiche un mot avec le rappel des touches et attend la réponse
// F ou J, sans limite de temps. Il renvoie vrai pour J et le temps de
// réaction en millisecondes. timeoutMs = -1 : pas de limite ; sinon, answered
// vaut faux si le délai est écoulé sans réponse.
func (s session) askKeys(word string, reminder *stimuli.TextLine, timeoutMs int) (isJ bool, rtMs int64, answered bool, err error) {
	stim := &wordScreen{
		word:     stimuli.NewTextLine(word, 0, 0, s.exp.ForegroundColor),
		reminder: reminder,
	}
	defer stim.word.Unload()
	key, rt, err := s.exp.ShowAndGetRT(stim, []control.Keycode{keyNew, keyOld}, timeoutMs)
	if err != nil {
		return false, 0, false, err
	}
	if key == 0 { // délai écoulé
		return false, 0, false, nil
	}
	return key == keyOld, rt, true, nil
}

// oldNew traduit une réponse en valeur de la colonne « response ».
func oldNew(old bool) string {
	if old {
		return responseOld
	}
	return responseNew
}

func yesNo(yes bool) string {
	if yes {
		return responseYes
	}
	return responseNo
}

// ---------------------------------------------------------------------------
// Phases
// ---------------------------------------------------------------------------

// consent affiche l'écran de consentement.
func (s session) consent() error {
	return s.exp.ShowInstructions(textConsent)
}

// practice fait étudier 3 mots puis en teste 4, pour apprendre les touches.
func (s session) practice() error {
	if err := s.exp.ShowInstructions(textPracticeStudy); err != nil {
		return err
	}
	if err := s.exp.Blank(blankMs); err != nil {
		return err
	}
	for i, word := range practiceStudyWords {
		s.record(event{phase: phasePractice, trial: i + 1, themeID: na, word: word, itemType: "practice",
			nAssoc: na, serialPos: i + 1, response: na, correct: na, rtMs: na})
		if err := s.showWord(word); err != nil {
			return err
		}
	}

	if err := s.exp.ShowInstructions(textPracticeTest); err != nil {
		return err
	}
	reminder := s.newReminder(reminderTest)
	defer reminder.Unload()
	for i, item := range practiceTestWords {
		if err := s.exp.Blank(testBlankMs); err != nil {
			return err
		}
		old, rt, _, err := s.askKeys(item.word, reminder, -1)
		if err != nil {
			return err
		}
		s.record(event{phase: phasePractice, trial: len(practiceStudyWords) + i + 1, themeID: na, word: item.word,
			itemType: "practice", nAssoc: na, serialPos: na, response: oldNew(old), correct: old == item.studied, rtMs: rt})
	}
	return nil
}

// study présente la liste d'étude : une croix de fixation, puis chaque mot
// pendant wordMs, suivi d'un écran vide de blankMs.
func (s session) study(items []studyItem) error {
	if s.warn {
		if err := s.exp.ShowInstructions(textWarning); err != nil {
			return err
		}
	}
	if err := s.exp.ShowInstructions(textStudy); err != nil {
		return err
	}

	fixation := stimuli.NewFixCross(25, 2, s.exp.ForegroundColor)
	if err := s.exp.ShowTimed(fixation, fixationMs); err != nil {
		return err
	}
	if err := s.exp.Blank(blankMs); err != nil {
		return err
	}

	for i, item := range items {
		s.record(event{phase: phaseStudy, trial: i + 1, themeID: item.themeID, word: item.word, itemType: typeStudied,
			nAssoc: item.nAssoc, serialPos: item.serialPos, response: na, correct: na, rtMs: na})
		if err := s.showWord(item.word); err != nil {
			return err
		}
	}
	return nil
}

// addition est une addition à vérifier : « 7 + 5 = 13 ».
type addition struct {
	text    string
	correct bool // vrai si le résultat affiché est juste
}

// buildAdditions prépare les additions de la tâche distractrice, plus qu'il
// n'en faut pour une minute. Le résultat affiché est juste une fois sur deux ;
// sinon il s'écarte de 1 ou 2 du vrai résultat.
func buildAdditions(rng *rand.Rand) []addition {
	const n = 100
	list := make([]addition, n)
	for i := range list {
		a, b := 2+rng.Intn(8), 2+rng.Intn(8) // deux nombres de 2 à 9
		shown := a + b
		correct := rng.Intn(2) == 0
		if !correct {
			errors := []int{-2, -1, 1, 2}
			shown += errors[rng.Intn(len(errors))]
		}
		list[i] = addition{text: fmt.Sprintf("%d + %d = %d", a, b, shown), correct: correct}
	}
	return list
}

// distractor fait vérifier des additions pendant distractorMs, pour empêcher
// de se répéter les derniers mots étudiés.
func (s session) distractor(additions []addition) error {
	if err := s.exp.ShowInstructions(textDistractor); err != nil {
		return err
	}
	reminder := s.newReminder(reminderAddition)
	defer reminder.Unload()

	start := time.Now()
	for i, a := range additions {
		remaining := distractorMs - int(time.Since(start).Milliseconds())
		if remaining <= 0 {
			break
		}
		saidCorrect, rt, answered, err := s.askKeys(a.text, reminder, remaining)
		if err != nil {
			return err
		}
		if !answered { // la minute s'est terminée pendant cette addition
			break
		}
		s.record(event{phase: phaseDistractor, trial: i + 1, themeID: na, word: a.text, itemType: "addition",
			nAssoc: na, serialPos: na, response: yesNo(saidCorrect), correct: saidCorrect == a.correct, rtMs: rt})
	}
	return nil
}

// test présente les mots du test de reconnaissance. Chaque mot reste affiché
// jusqu'à la réponse. Aucun retour n'est donné.
func (s session) test(items []testItem) error {
	if err := s.exp.ShowInstructions(textTest); err != nil {
		return err
	}
	reminder := s.newReminder(reminderTest)
	defer reminder.Unload()

	for i, item := range items {
		if err := s.exp.Blank(testBlankMs); err != nil {
			return err
		}
		old, rt, _, err := s.askKeys(item.word, reminder, -1)
		if err != nil {
			return err
		}
		var nAssoc any = na // sans objet pour un mot nouveau
		if item.nAssoc != 0 {
			nAssoc = item.nAssoc
		}
		// La bonne réponse est « vu » pour les mots étudiés seulement.
		correct := old == (item.itemType == typeStudied)
		s.record(event{phase: phaseTest, trial: i + 1, themeID: item.themeID, word: item.word, itemType: item.itemType,
			nAssoc: nAssoc, serialPos: na, response: oldNew(old), correct: correct, rtMs: rt})
	}
	return nil
}

// questions pose les deux questions finales : une question oui / non, puis
// une question à réponse libre.
func (s session) questions() error {
	if err := s.exp.ShowInstructions(textQuestions); err != nil {
		return err
	}

	// Question 1 : le participant a-t-il noté des mots ? (critère d'exclusion)
	box := s.exp.FittedTextBox(textQuestionNotes)
	defer box.Unload()
	if err := s.exp.Show(box); err != nil {
		return err
	}
	key, err := s.exp.Keyboard.WaitKeys([]control.Keycode{keyYes, keyNo}, -1)
	if err != nil {
		return err
	}
	s.record(event{phase: phaseQuestions, trial: 1, themeID: na, word: "noted_words", itemType: "question",
		nAssoc: na, serialPos: na, response: yesNo(key == keyYes), correct: na, rtMs: na})

	// Question 2 : réponse libre, validée par Entrée.
	width, _ := s.exp.DrawArea()
	input := stimuli.NewTextInput(textQuestionNoticed, control.FPoint{X: 0, Y: 0}, 0.8*width,
		control.Black, control.Gray, s.exp.ForegroundColor)
	answer, err := input.Get(s.exp.Screen, s.exp.Keyboard)
	if err != nil {
		return err
	}
	answer = strings.Join(strings.Fields(answer), " ") // une seule ligne, espaces normalisés
	s.record(event{phase: phaseQuestions, trial: 2, themeID: na, word: "noticed", itemType: "question",
		nAssoc: na, serialPos: na, response: answer, correct: na, rtMs: na})
	return nil
}

// debriefing explique le but de l'expérience et remercie le participant.
func (s session) debriefing() error {
	return s.exp.ShowEndMessage(textDebriefing)
}
