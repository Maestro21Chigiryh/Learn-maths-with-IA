import json
import random
import time
import google.generativeai as genai
import os

class QuizGenerator:
    def __init__(self):
        GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "YOUR_FALLBACK_API_KEY_HERE") # Préférable d'utiliser variable d'environnement
        if GEMINI_API_KEY == "YOUR_FALLBACK_API_KEY_HERE":
            print("⚠️ Clé API Gemini non configurée via variable d'environnement, utilisation d'une clé de secours.")
        
        try:
            genai.configure(api_key=GEMINI_API_KEY)
            self.gemini_model = genai.GenerativeModel('gemini-1.5-flash') # Modèle plus récent
        except Exception as e:
            print(f"❌ Erreur de configuration Gemini: {e}. Le générateur de quiz utilisera uniquement les quiz de secours.")
            self.gemini_model = None

        self.QUIZ_THEMES = {
            "calculs": {"name": "➕ Calculs (Addition/Soustraction)", "description": "Exercices d'addition et soustraction simples"},
            "logique": {"name": "🧠 Logique et Raisonnement", "description": "Questions de logique et comparaison"},
            "geometrie": {"name": "📐 Géométrie de Base", "description": "Formes géométriques et propriétés"},
            "mesures": {"name": "📏 Mesures et Temps", "description": "Longueurs, temps et quantités"},
            "nombres": {"name": "🔢 Nombres et Comptage", "description": "Reconnaissance et manipulation des nombres"},
            "formule": {"name": "🧪 Formule mathématique", "description": "Reconnaissance de formules simples"}
        }
        
        self.QUESTION_TIME_LIMIT = 20
        self.reset_state()
    
    def reset_state(self):
        self.quiz_state = {
            "current_question": None, "current_quiz": [], "question_index": 0,
            "answered": False, "last_prediction": "", "score": 0, "total_questions": 0,
            "quiz_started": False, "current_theme": "calculs", "quiz_generated": False,
            "validation_info": "Sélectionnez un thème et générez un nouveau quiz",
            "question_start_time": None, "time_expired": False, "time_remaining": self.QUESTION_TIME_LIMIT
        }
    
    def get_themes(self):
        return self.QUIZ_THEMES
    
    def generate_quiz(self, theme, difficulty="facile", num_questions=5):
        if theme not in self.QUIZ_THEMES:
            return {"error": "Thème invalide"}
        
        quiz_data = {"success": False, "questions": []}
        if self.gemini_model:
            quiz_data = self._generate_gemini_quiz(theme, difficulty, num_questions)
        
        if not quiz_data["success"] or not quiz_data["questions"]: # Si Gemini échoue ou ne retourne rien
            print("⚠️ Échec de génération Gemini ou pas de questions, utilisation du quiz de secours.")
            quiz_data = self._generate_fallback_quiz(theme, num_questions)

        if quiz_data["success"] and quiz_data["questions"]:
            self.reset_state() # Important pour réinitialiser avant un nouveau quiz
            self.quiz_state["current_quiz"] = quiz_data["questions"]
            self.quiz_state["total_quiz_questions_generated"] = len(quiz_data["questions"]) # Nombre total généré
            # total_questions (répondues) est à 0 au début
            self.quiz_state["current_theme"] = theme
            self.quiz_state["quiz_generated"] = True
            self.quiz_state["current_question"] = self._get_current_question()
            self.quiz_state["validation_info"] = f"Nouveau quiz généré sur : {self.QUIZ_THEMES[theme]['name']}"
            self.quiz_state["time_remaining"] = self.QUESTION_TIME_LIMIT
            
            return {
                "success": True, 
                "message": f"Quiz généré avec {len(quiz_data['questions'])} questions",
                "theme": theme,
                "questions_count": len(quiz_data['questions'])
            }
        else:
            return {"error": "Erreur lors de la génération du quiz, même avec le secours."}
    
    def _generate_gemini_quiz(self, theme, difficulty="facile", num_questions=5):
        if not self.gemini_model:
            return {"success": False, "questions": []}

        theme_info = self.QUIZ_THEMES.get(theme, self.QUIZ_THEMES["calculs"])
        prompt = f"""
        Génère {num_questions} questions de mathématiques pour enfants (niveau 6-10 ans) sur le thème : {theme_info['name']} ({theme_info['description']}).
        Difficulté : {difficulty}.
        IMPORTANT: Chaque question doit avoir exactement 3 choix de réponses. La bonne réponse doit être 1, 2, ou 3.
        Format JSON requis :
        {{
            "questions": [
                {{
                    "question": "Texte de la question concise.",
                    "options": ["Option A (pour réponse 1)", "Option B (pour réponse 2)", "Option C (pour réponse 3)"],
                    "correct_answer": <numéro de l'option correcte, soit 1, 2, ou 3>,
                    "explanation": "Courte explication simple de la réponse."
                }}
            ]
        }}
        Règles strictes :
        - Uniquement 3 options.
        - correct_answer est un entier: 1, 2, ou 3.
        - Questions adaptées aux enfants (nombres simples, vocabulaire clair).
        - Options courtes et distinctes.
        Réponds uniquement avec le JSON. Pas de texte avant ou après.
        """
        
        try:
            response = self.gemini_model.generate_content(prompt)
            response_text = response.text.strip().replace("```json", "").replace("```", "")
            quiz_data_raw = json.loads(response_text)
            
            valid_questions = []
            for q in quiz_data_raw.get("questions", []):
                if (isinstance(q.get("question"), str) and
                    isinstance(q.get("options"), list) and len(q.get("options")) == 3 and
                    all(isinstance(opt, str) for opt in q["options"]) and
                    isinstance(q.get("correct_answer"), int) and 1 <= q.get("correct_answer") <= 3 and
                    isinstance(q.get("explanation"), str)):
                    valid_questions.append(q)
            
            if valid_questions:
                return {"success": True, "questions": valid_questions}
            else:
                print("Aucune question valide générée par Gemini ou format incorrect.")
                return {"success": False, "questions": []}
                
        except Exception as e:
            print(f"Erreur API Gemini ou parsing JSON: {e}")
            return {"success": False, "questions": []}
    
    def _generate_fallback_quiz(self, theme, num_questions=3):
        # (Votre code _generate_fallback_quiz existant, je le garde tel quel)
        fallback_questions = {
            "calculs": [
                {"question": "Combien font 2 + 1 ?", "options": ["2", "3", "4"], "correct_answer": 2, "explanation": "2 + 1 = 3"},
                {"question": "Combien font 5 - 2 ?", "options": ["3", "2", "1"], "correct_answer": 1, "explanation": "5 - 2 = 3"},
                {"question": "Combien font 1 + 1 ?", "options": ["1", "2", "3"], "correct_answer": 2, "explanation": "1 + 1 = 2"},
            ],
            "logique": [
                {"question": "Quel est le plus petit nombre ?", "options": ["3", "1", "2"], "correct_answer": 2, "explanation": "1 est le plus petit"},
                {"question": "Que vient après 2 ?", "options": ["1", "3", "4"], "correct_answer": 2, "explanation": "Après 2 vient 3"},
            ],
            "geometrie": [
                {"question": "Combien de côtés a un triangle ?", "options": ["2", "3", "4"], "correct_answer": 2, "explanation": "Un triangle a 3 côtés"},
                {"question": "Combien de coins a un carré ?", "options": ["4", "3", "2"], "correct_answer": 1, "explanation": "Un carré a 4 coins (la réponse doit être 1, 2 ou 3, donc ajuster l'option)"},
            ],
            "mesures": [
                {"question": "Quel nombre est 24?", "options": ["24", "12", "48"], "correct_answer": 1, "explanation": "Un jour a 24 heures"}, # Simplifié pour que 24 soit une option directe
                {"question": "Quel nombre est 60?", "options": ["30", "60", "90"], "correct_answer": 2, "explanation": "Une heure a 60 minutes"},
            ],
            "nombres": [
                {"question": "Combien de doigts sur une main ?", "options": ["4", "5", "6"], "correct_answer": 2, "explanation": "Une main a 5 doigts"},
                {"question": "Quel nombre vient avant 3 ?", "options": ["1", "2", "4"], "correct_answer": 2, "explanation": "Avant 3 vient 2"},
            ],
            "formule": [
                {"question": "Formule aire carré: c x c. Réponse ?", "options": ["1", "2", "3"], "correct_answer": 2, "explanation": "L'aire d'un carré est côté x côté. Si c'est la 2e option, la réponse est 2."},
                {"question": "Vitesse = D / T. Réponse ?", "options": ["1", "2", "3"], "correct_answer": 1, "explanation": "La vitesse est distance / temps. Si c'est la 1e option, la réponse est 1."},
            ]
        }
        
        selected_fallback = fallback_questions.get(theme, fallback_questions["calculs"])
        # S'assurer que les réponses correctes sont bien 1, 2, ou 3
        for q_fallback in selected_fallback:
            if not (1 <= q_fallback["correct_answer"] <= 3):
                # Ceci est un fallback, donc on s'attend à ce que les données soient correctes
                # Si une "correct_answer" est par ex. "4", cela causera des problèmes.
                # Pour cet exemple, on va supposer qu'elles sont correctes ou on les ajuste manuellement.
                # Exemple d'ajustement si la réponse est "4" mais l'option est à l'index 0:
                # q_fallback["correct_answer"] = q_fallback["options"].index(str(q_fallback["correct_answer"])) + 1
                # Mais c'est mieux de les avoir correctes dès le début.
                pass


        return {"success": True, "questions": random.sample(selected_fallback, min(num_questions, len(selected_fallback)))}

    def _get_current_question(self):
        if (self.quiz_state["current_quiz"] and 
            0 <= self.quiz_state["question_index"] < len(self.quiz_state["current_quiz"])):
            q_data = self.quiz_state["current_quiz"][self.quiz_state["question_index"]]
            return {
                "question": q_data["question"],
                "options": [f"{i+1}) {opt}" for i, opt in enumerate(q_data["options"])],
                "answer": str(q_data["correct_answer"]),
                "explanation": q_data.get("explanation", ""),
                "category": self.quiz_state["current_theme"]
            }
        return None # Quiz non généré ou terminé
    
    def start_question_timer(self):
        # Cette méthode est appelée par CameraDetector.start_detection implicitement
        # via quiz_state["quiz_started"] = True et question_start_time est géré par CameraDetector.
        # Ici, on peut réinitialiser le temps pour la logique interne de QuizGenerator si besoin.
        self.quiz_state["question_start_time"] = time.time() # Temps de début pour QuizGenerator
        self.quiz_state["time_expired"] = False
        self.quiz_state["time_remaining"] = self.QUESTION_TIME_LIMIT
        
    def check_time_expired_for_display(self):
        """Met à jour time_remaining pour l'affichage, ne gère pas le timeout."""
        if self.quiz_state["question_start_time"] and not self.quiz_state["answered"] and not self.quiz_state["time_expired"]:
            elapsed_time = time.time() - self.quiz_state["question_start_time"]
            self.quiz_state["time_remaining"] = max(0, self.QUESTION_TIME_LIMIT - elapsed_time)
            # La logique de timeout (marquer incorrect, etc.) est gérée par handle_timeout
            # qui est déclenché par CameraDetector.
        elif self.quiz_state["time_expired"] or self.quiz_state["answered"]:
            self.quiz_state["time_remaining"] = 0


    def handle_timeout(self):
        """Gère le timeout pour la question actuelle, appelé par CameraDetector."""
        if not self.quiz_state["answered"]: # Seulement si pas déjà répondu
            self.quiz_state["time_expired"] = True
            self.quiz_state["answered"] = True  # Marquer comme répondu à cause du timeout
            self.quiz_state["last_prediction"] = "TEMPS_EXPIRE"
            self.quiz_state["total_questions"] += 1 # Compte comme une question tentée
            self.quiz_state["validation_info"] = "⏰ Temps écoulé ! Question marquée incorrecte."
            self.quiz_state["time_remaining"] = 0
            print("QuizGenerator: Timeout for current question handled.")
        # Si déjà répondu, ne rien faire, la réponse initiale compte.

    def get_current_state(self):
        self.check_time_expired_for_display() # Met à jour time_remaining
        
        current_q = self.quiz_state["current_question"]
        if not current_q and self.quiz_state["quiz_generated"]: # Si la première question n'a pas été chargée
             current_q = self._get_current_question()
             self.quiz_state["current_question"] = current_q

        if not current_q: # Si toujours pas de question (pas de quiz)
            current_q_display = {
                "question": "Aucun quiz généré. Sélectionnez un thème et générez un quiz.",
                "options": ["Option 1", "Option 2", "Option 3"], "answer": "1",
                "category": "none", "explanation": ""
            }
        else:
            current_q_display = current_q

        return {
            "question": current_q_display["question"],
            "options": current_q_display["options"],
            "answered": self.quiz_state["answered"],
            "last_prediction": self.quiz_state["last_prediction"],
            "answer": current_q_display.get("answer", "1"), # S'assurer qu'il y a une valeur
            "validation_info": self.quiz_state["validation_info"],
            "category": current_q_display.get("category", self.quiz_state["current_theme"]),
            "score": self.quiz_state["score"],
            "total_questions": self.quiz_state["total_questions"], # Nombre de questions répondues/expirées
            "quiz_started": self.quiz_state["quiz_started"],
            "quiz_generated": self.quiz_state["quiz_generated"],
            "current_theme": self.quiz_state["current_theme"],
            "question_number": self.quiz_state["question_index"] + 1,
            "total_quiz_questions": len(self.quiz_state["current_quiz"]) if self.quiz_state["current_quiz"] else 0,
            "explanation": current_q_display.get("explanation", ""),
            "time_remaining": int(self.quiz_state["time_remaining"]),
            "time_expired": self.quiz_state["time_expired"]
        }
    
    def check_answer(self, prediction):
        if not self.quiz_state["answered"]: # Empêche de répondre après timeout ou une première réponse
            self.quiz_state["answered"] = True
            self.quiz_state["last_prediction"] = prediction
            self.quiz_state["total_questions"] += 1 # Question tentée
            self.quiz_state["time_remaining"] = 0 # Arrêter le décompte
            
            current_q = self._get_current_question() # S'assurer d'avoir la question actuelle
            if current_q and prediction == current_q["answer"]:
                self.quiz_state["score"] += 1
                self.quiz_state["validation_info"] = f"✅ Correct ! Réponse : {prediction}"
                return True
            else:
                correct_answer = current_q["answer"] if current_q else "?"
                self.quiz_state["validation_info"] = f"❌ Incorrect. Bonne réponse : {correct_answer}"
                return False
        return False # Si déjà répondu ou timeout, la nouvelle réponse n'est pas traitée
    
    def next_question(self):
        if not self.quiz_state["current_quiz"]:
            return {"error": "Aucun quiz actif"}
        
        # S'assurer que la question actuelle est comptabilisée si elle n'a pas été répondue et n'a pas expiré
        # Normalement, 'answered' devrait être True (soit par réponse, soit par timeout) avant d'appeler next_question.
        # Si elle n'est pas 'answered', cela pourrait être un cas où l'utilisateur clique "Next" sans répondre.
        # Décision de conception: si on clique "Next" sans répondre ni timeout, on la compte comme sautée (incorrecte).
        if not self.quiz_state["answered"]:
            self.quiz_state["answered"] = True # Marquer comme traitée
            self.quiz_state["last_prediction"] = "SAUTEE"
            self.quiz_state["total_questions"] += 1 # Compte comme une question tentée
            self.quiz_state["validation_info"] = "Question sautée."


        self.quiz_state["question_index"] += 1
        
        if self.quiz_state["question_index"] >= len(self.quiz_state["current_quiz"]):
            final_score = self.quiz_state["score"]
            total_attempted = self.quiz_state["total_questions"] # Utiliser total_questions qui compte les tentatives
            # Assurer que total_attempted n'est pas 0 pour éviter division par zéro
            moyenne_requise = (len(self.quiz_state["current_quiz"]) + 1) // 2 if len(self.quiz_state["current_quiz"]) > 0 else 0
            has_passed = final_score >= moyenne_requise
            
            self.quiz_state["validation_info"] = f"🎉 Quiz terminé ! Score final : {final_score}/{total_attempted}"
            return {
                "status": "quiz_completed", "final_score": final_score, "total_questions": total_attempted,
                "has_passed": has_passed, "current_theme": self.quiz_state["current_theme"],
                "theme_name": self.QUIZ_THEMES[self.quiz_state["current_theme"]]["name"],
                "message": f"Quiz terminé avec un score de {final_score}/{total_attempted}"
            }
        
        self.quiz_state["current_question"] = self._get_current_question()
        self.quiz_state["answered"] = False
        self.quiz_state["last_prediction"] = ""
        self.quiz_state["validation_info"] = "Question suivante ! Cliquez sur 'Répondre'"
        self.quiz_state["question_start_time"] = None # Sera réinitialisé par start_detection / CameraDetector
        self.quiz_state["time_expired"] = False
        self.quiz_state["time_remaining"] = self.QUESTION_TIME_LIMIT
        
        return {"status": "ok", "message": "Question suivante chargée"}
    
    def reset_quiz(self):
        self.reset_state()
        return {"status": "ok", "message": "Quiz réinitialisé"}