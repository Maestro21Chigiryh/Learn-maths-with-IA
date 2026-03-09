import cv2
import numpy as np
import tensorflow as tf
import mediapipe as mp
import time
import os
from typing import Optional, Tuple, Dict, Any

class CameraDetector:
    
    def __init__(self):
        # Configuration du modèle
        self.model_path = 'model/model.h5'
        self.model = self._load_model()
        self.labels = {0: "1", 1: "2", 2: "3"}
        self.image_size = (64, 64)
        
        # Initialisation de MediaPipe
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        self.mp_draw = mp.solutions.drawing_utils
        
        # État de détection
        self.detection_active = False
        self.prediction_start_time = None
        self.current_label = ""
        self.validation_info = "Générez un quiz pour commencer"
        
        # Minuteur pour les questions
        self.question_start_time = None
        self.QUESTION_TIME_LIMIT = 20  # 20 secondes par question
        self.time_expired = False
        self.timeout_handled = False
        
        # Seuils de validation
        self.VALIDATION_THRESHOLD = 0.50
        self.VALIDATION_DURATION = 6
        
        # Référence au générateur de quiz
        self.quiz_generator = None
        
        # Créer le dossier d'erreurs
        os.makedirs("errors", exist_ok=True)
        
        # Statistiques
        self.frame_count = 0
        self.detection_count = 0
        self.hand_detected = False
        
        # Variables pour la gestion des erreurs de streaming
        self.last_frame_time = time.time()
        self.frame_skip_count = 0
        self.max_frame_skip = 30
    
    def _load_model(self) -> tf.keras.Model:
        try:
            if not os.path.exists(self.model_path):
                raise FileNotFoundError(f"Modèle non trouvé: {self.model_path}")
            
            model = tf.keras.models.load_model(self.model_path)
            print(f"✅ Modèle chargé avec succès: {self.model_path}")
            return model
        except Exception as e:
            print(f"❌ Erreur lors du chargement du modèle: {e}")
            raise
    
    def set_quiz_generator(self, quiz_gen):
        self.quiz_generator = quiz_gen
        print("🔗 Quiz generator connecté au détecteur")
    
    def extract_hand_roi(self, frame: np.ndarray) -> Tuple[Optional[np.ndarray], Tuple[int, int, int, int]]:
        try:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.hands.process(rgb_frame)
            
            if results.multi_hand_landmarks:
                hand_landmarks = results.multi_hand_landmarks[0]
                h, w, c = frame.shape
                x_coords = [landmark.x * w for landmark in hand_landmarks.landmark]
                y_coords = [landmark.y * h for landmark in hand_landmarks.landmark]
                
                x_min, x_max = int(min(x_coords)), int(max(x_coords))
                y_min, y_max = int(min(y_coords)), int(max(y_coords))
                
                margin = 30
                x_min = max(0, x_min - margin)
                y_min = max(0, y_min - margin)
                x_max = min(w, x_max + margin)
                y_max = min(h, y_max + margin)
                
                roi = frame[y_min:y_max, x_min:x_max]
                
                if roi.size > 0:
                    self.hand_detected = True
                    return roi, (x_min, y_min, x_max - x_min, y_max - y_min)
            
            self.hand_detected = False
            return None, (0, 0, 0, 0)
            
        except Exception as e:
            print(f"Erreur dans extract_hand_roi: {e}")
            self.hand_detected = False
            return None, (0, 0, 0, 0)
    
    def predict(self, roi: np.ndarray) -> Tuple[str, float, np.ndarray]:
        try:
            img = cv2.resize(roi, self.image_size)
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            img = img.astype('float32') / 255.0
            img = np.expand_dims(img, axis=0)
            
            preds = self.model.predict(img, verbose=0)[0]
            pred_index = np.argmax(preds)
            confidence = float(preds[pred_index])
            label = self.labels[pred_index]
            
            return label, confidence, preds
            
        except Exception as e:
            print(f"Erreur lors de la prédiction: {e}")
            return "Error", 0.0, np.zeros(len(self.labels))
    
    def start_detection(self) -> Dict[str, Any]:
        if not self.quiz_generator or not self.quiz_generator.quiz_state["quiz_generated"]:
            return {"error": "Aucun quiz généré"}
        
        self.detection_active = True
        if self.quiz_generator: # Assurer que quiz_generator est défini
            self.quiz_generator.quiz_state["quiz_started"] = True # Indiquer que le quiz a démarré
        self.validation_info = "Détection activée ! Montrez votre réponse"
        
        self.question_start_time = time.time()
        self.time_expired = False
        self.timeout_handled = False
        
        self.prediction_start_time = None
        self.current_label = ""
        
        print("🟢 Détection activée avec minuteur")
        return {"status": "ok", "message": "Détection activée"}
    
    def stop_detection(self) -> Dict[str, Any]:
        self.detection_active = False
        self.prediction_start_time = None
        self.current_label = ""
        self.validation_info = "Détection désactivée"
        self.question_start_time = None # Arrêter le timer logique ici
        # self.time_expired = False # Ne pas réinitialiser time_expired ici si le temps EST écoulé
        # self.timeout_handled = False # Idem
        
        print("🔴 Détection désactivée")
        return {"status": "ok", "message": "Détection désactivée"}
    
    def reset_detection(self):
        self.detection_active = False
        self.prediction_start_time = None
        self.current_label = ""
        self.validation_info = "Détection réinitialisée"
        self.frame_count = 0
        self.detection_count = 0
        self.hand_detected = False
        self.question_start_time = None
        self.time_expired = False
        self.timeout_handled = False
        self.frame_skip_count = 0
        print("🔄 Détection complètement réinitialisée")
    
    def handle_timeout(self):
        if not self.timeout_handled:
            self.timeout_handled = True
            self.time_expired = True
            self.detection_active = False # Important: arrêter la détection
            self.validation_info = "⏰ Temps écoulé ! Réponse incorrecte"
            
            self.prediction_start_time = None
            self.current_label = ""
            
            print("⏰ CameraDetector: Timeout géré proprement")
    
    def get_remaining_time(self) -> float:
        if self.question_start_time is None or self.time_expired: # Si expiré, temps restant = 0
            return 0
        
        elapsed = time.time() - self.question_start_time
        remaining = max(0, self.QUESTION_TIME_LIMIT - elapsed)
        return remaining
    
    def check_time_limit(self) -> bool:
        if self.question_start_time is None or self.time_expired: # Ne pas revérifier si déjà expiré
            return self.time_expired # Retourne True si déjà expiré
        
        elapsed = time.time() - self.question_start_time
        if elapsed >= self.QUESTION_TIME_LIMIT: # Pas besoin de "and not self.time_expired" ici grâce à la garde au début
            self.handle_timeout()
            
            if self.quiz_generator:
                self.quiz_generator.handle_timeout() # Notifier le quiz generator
            
            return True
        return False
    
    def refresh_camera_state(self):
        """Tente de rafraîchir l'état de la caméra et MediaPipe. Utilisé avec prudence."""
        print("INFO: Tentative de rafraîchissement de l'état de la caméra...")
        try:
            if hasattr(self, 'hands') and self.hands:
                self.hands.close()
            
            self.hands = self.mp_hands.Hands(
                static_image_mode=False,
                max_num_hands=1,
                min_detection_confidence=0.7,
                min_tracking_confidence=0.5
            )
            
            self.frame_skip_count = 0
            self.last_frame_time = time.time()
            
            print("📹 État caméra rafraîchi")
            
        except Exception as e:
            print(f"Erreur lors du refresh caméra: {e}")
    
    def generate_frames(self):
        cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            print("❌ Impossible d'ouvrir la caméra")
            # Tenter un yield pour que le navigateur affiche une erreur au lieu de juste planter
            error_frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(error_frame, "Erreur Camera", (50, 240), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255),2)
            ret, buffer = cv2.imencode('.jpg', error_frame)
            if ret:
                frame_bytes = buffer.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            return # Arrêter le générateur
        
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        cap.set(cv2.CAP_PROP_FPS, 30)
        
        print("📹 Caméra initialisée avec MediaPipe Hand Detection")
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    print("❌ Impossible de lire la frame")
                    self.frame_skip_count += 1
                    
                    if self.frame_skip_count > self.max_frame_skip:
                        print("🔄 Trop de frames ratées, tentative de refresh de la caméra...")
                        # self.refresh_camera_state() # Attention, peut être instable
                        # Au lieu de refresh, on peut simplement arrêter pour éviter des problèmes plus graves
                        print("❌ Trop de frames ratées, arrêt du stream.")
                        break # Sortir de la boucle pour nettoyer
                    time.sleep(0.05) # Petite pause avant de réessayer
                    continue

                self.frame_count += 1
                self.frame_skip_count = 0
                self.last_frame_time = time.time()
                
                # Vérifier le temps limite. check_time_limit appelle handle_timeout si nécessaire.
                time_expired_this_frame = self.check_time_limit()
                
                # MODIFICATION CLÉ: Ne pas appeler refresh_camera_state ici.
                # La désactivation de la détection par handle_timeout est suffisante.
                # Le flux vidéo doit continuer à s'afficher même si le temps est écoulé.
                # if time_expired_this_frame and self.timeout_handled:
                #    print("DEBUG: Timer expired, refresh_camera_state was here (removed).")
                #    # self.refresh_camera_state() # CET APPEL CAUSAIT LE FREEZE

                hand_roi, (roi_x, roi_y, roi_w, roi_h) = self.extract_hand_roi(frame)
                label, confidence, raw_preds = "No Hand", 0.0, np.zeros(len(self.labels))
                
                if hand_roi is not None:
                    label, confidence, raw_preds = self.predict(hand_roi)
                    now = time.time()
                    
                    # Processus de détection seulement si actif, pas de timeout, et quiz generator existe
                    if self.detection_active and self.quiz_generator and not self.time_expired:
                        self._process_detection(label, confidence, now)
                else:
                    if self.detection_active and not self.time_expired:
                        self.prediction_start_time = None
                        self.current_label = ""
                        if self.quiz_generator: # Vérifier si quiz_generator est défini
                            self.validation_info = "Montrez votre main pour répondre"

                self._draw_interface(frame, roi_x, roi_y, roi_w, roi_h, label, confidence, raw_preds)

                try:
                    ret_encode, buffer = cv2.imencode('.jpg', frame)
                    if ret_encode:
                        frame_bytes = buffer.tobytes()
                        yield (b'--frame\r\n'
                               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                    else:
                        print("⚠️ Erreur d'encodage frame")
                        time.sleep(0.01) # Petite pause si l'encodage échoue
                        continue
                        
                except Exception as encode_error:
                    print(f"⚠️ Erreur encodage: {encode_error}")
                    time.sleep(0.01)
                    continue
                
                # Limiter le framerate si la boucle est trop rapide (optionnel)
                # time.sleep(1/30) # Pour ~30 FPS

        except GeneratorExit:
            print("🛑 Stream vidéo fermé par le client (GeneratorExit).")
        except Exception as e:
            print(f"❌ Erreur majeure dans le streaming: {e}")
        finally:
            self._cleanup_resources(cap)
    
    def _cleanup_resources(self, cap):
        print("INFO: Tentative de nettoyage des ressources caméra...")
        try:
            if cap and cap.isOpened():
                print("INFO: Libération de VideoCapture...")
                cap.release()
            
            if hasattr(self, 'hands') and self.hands: # Vérifier si self.hands existe
                print("INFO: Fermeture de MediaPipe Hands...")
                self.hands.close()
                
            try:
                cv2.destroyAllWindows()
            except Exception as e_cv:
                print(f"INFO: Erreur mineure destroyAllWindows (normal sans GUI serveur): {e_cv}")
                
            print("✅ Ressources caméra nettoyées")
            
        except Exception as e:
            print(f"⚠️ Erreur lors du nettoyage: {e}")
    
    def _process_detection(self, label: str, confidence: float, now: float):
        if not self.quiz_generator or self.time_expired or not self.detection_active:
            return # Ne rien faire si pas de quiz, temps écoulé, ou détection inactive
            
        quiz_state = self.quiz_generator.quiz_state
        
        if not quiz_state["answered"] and self.hand_detected: # Seulement si pas déjà répondu
            if confidence > self.VALIDATION_THRESHOLD:
                self.detection_count += 1
                
                if label == self.current_label:
                    if self.prediction_start_time:
                        duration = now - self.prediction_start_time
                        remaining_validation = self.VALIDATION_DURATION - duration
                        
                        if remaining_validation > 0:
                            self.validation_info = f"Maintenir le signe {label} encore {remaining_validation:.1f}s"
                        else:
                            self.quiz_generator.check_answer(label) # quiz_generator gère l'état 'answered'
                            self.validation_info = f"✅ Réponse enregistrée: {label}"
                            # Laisser QuizGenerator gérer si la détection doit s'arrêter ou non
                            # Si une réponse est validée, on peut arrêter la détection pour cette question.
                            self.detection_active = False 
                            self.question_start_time = None # Arrêter le minuteur de la question
                    else:
                        self.prediction_start_time = now
                        self.validation_info = f"Signe {label} détecté, maintenir..."
                else:
                    self.current_label = label
                    self.prediction_start_time = now
                    self.validation_info = f"Détection de {label}... Maintenez la position"
            else:
                self.prediction_start_time = None
                self.current_label = ""
                self.validation_info = f"Signal trop faible ({confidence:.2f}) - Améliorez votre signe"
                
        elif self.detection_active and not self.hand_detected and not self.time_expired and not quiz_state["answered"]:
            self.validation_info = "Montrez votre main dans le champ de vision"
        elif not self.detection_active and quiz_state.get("quiz_started", False) and not self.time_expired and not quiz_state["answered"]:
            self.validation_info = "Cliquez sur 'Répondre' pour activer la détection"
        elif not quiz_state.get("quiz_started", False):
            if quiz_state.get("quiz_generated", False):
                self.validation_info = "Quiz prêt ! Cliquez sur 'Répondre'"
            else:
                self.validation_info = "Générez un quiz pour commencer"
    
    def _draw_interface(self, frame: np.ndarray, roi_x: int, roi_y: int, roi_w: int, roi_h: int,
                      label: str, confidence: float, raw_preds: np.ndarray):
        frame_height, frame_width = frame.shape[:2]
        
        if self.hand_detected and roi_w > 0 and roi_h > 0:
            color = (128, 128, 128)
            thickness = 2
            if self.detection_active and not self.time_expired:
                if confidence > self.VALIDATION_THRESHOLD:
                    color = (0, 255, 0)
                    thickness = 4
                else:
                    color = (0, 165, 255)
                    thickness = 3
            cv2.rectangle(frame, (roi_x, roi_y), (roi_x + roi_w, roi_y + roi_h), color, thickness)
            cv2.putText(frame, "MAIN DETECTEE", (roi_x, roi_y - 10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        
        if self.detection_active and self.question_start_time and not self.time_expired:
            remaining_time = self.get_remaining_time()
            timer_text = f"Temps: {int(remaining_time)}s"
            timer_color = (0, 255, 0)
            if remaining_time <= 5: timer_color = (0, 0, 255) # Rouge pour les 5 dernières secondes
            elif remaining_time <= 10: timer_color = (0, 255, 255) # Jaune pour 10-5 secondes
            
            text_size = cv2.getTextSize(timer_text, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)[0]
            timer_x = frame_width - text_size[0] - 10
            cv2.putText(frame, timer_text, (timer_x, 50), cv2.FONT_HERSHEY_SIMPLEX, 
                       0.8, timer_color, 2)
        
        status_text = 'INACTIF - Cliquez sur "Répondre"'
        status_color = (128, 128, 128)
        if self.time_expired:
            status_text = 'TEMPS ÉCOULÉ'
            status_color = (0, 0, 255)
        elif self.detection_active:
            if self.hand_detected:
                status_text = f'ACTIF - Main: {label} ({confidence:.2f})'
                status_color = (0, 255, 0)
            else:
                status_text = 'ACTIF - Aucune main détectée'
                status_color = (0, 165, 255)
        
        cv2.putText(frame, status_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 
                   0.7, status_color, 2)
        
        hand_status = "✅ Main détectée" if self.hand_detected else "❌ Pas de main"
        hand_color = (0, 255, 0) if self.hand_detected else (0, 0, 255)
        cv2.putText(frame, hand_status, (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 
                   0.6, hand_color, 2)
        
        if self.hand_detected and raw_preds is not None and len(raw_preds) == len(self.labels):
            scores_text_parts = [f"{self.labels[i]}:{raw_preds[i]:.2f}" for i in range(len(self.labels))]
            scores_text = f"Confiance - {'  '.join(scores_text_parts)}"
            cv2.putText(frame, scores_text, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 
                       0.5, (255, 255, 255), 1)
        
        if self.quiz_generator:
            quiz_state = self.quiz_generator.quiz_state
            score_text = f"Score: {quiz_state['score']}/{quiz_state['total_questions']}"
            cv2.putText(frame, score_text, (10, frame_height - 60), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            if quiz_state["current_quiz"]:
                progress_text = f"Question: {quiz_state['question_index'] + 1}/{len(quiz_state['current_quiz'])}"
                cv2.putText(frame, progress_text, (10, frame_height - 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            
            theme_text = f"Thème: {self.QUIZ_THEMES.get(quiz_state.get('current_theme', 'aucun'), {}).get('name', quiz_state.get('current_theme', 'Aucun').capitalize())}"
            cv2.putText(frame, theme_text, (10, frame_height - 90), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        stats_text = f"Frames: {self.frame_count} | Détections: {self.detection_count}"
        if self.frame_skip_count > 0:
            stats_text += f" | Erreurs: {self.frame_skip_count}"
        
        text_size_stats = cv2.getTextSize(stats_text, cv2.FONT_HERSHEY_SIMPLEX, 0.4, 1)[0]
        cv2.putText(frame, stats_text, (frame_width - text_size_stats[0] - 10, 80), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)
        
        if (self.detection_active and self.prediction_start_time and 
            self.current_label and self.hand_detected and roi_w > 0 and not self.time_expired):
            
            progress = min(1.0, (time.time() - self.prediction_start_time) / self.VALIDATION_DURATION)
            bar_width, bar_height = roi_w, 10
            bar_x, bar_y = roi_x, roi_y + roi_h + 10
            
            cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_width, bar_y + bar_height), 
                         (64, 64, 64), -1)
            
            progress_width = int(bar_width * progress)
            color_prog = (0, 255, 0) if progress < 1.0 else (0, 255, 255)
            cv2.rectangle(frame, (bar_x, bar_y), (bar_x + progress_width, bar_y + bar_height), 
                         color_prog, -1)
            
            progress_text_val = f"Validation: {progress*100:.0f}%"
            cv2.putText(frame, progress_text_val, (bar_x, bar_y + bar_height + 20), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color_prog, 1)
    
    # Helper pour _draw_interface pour accéder aux thèmes depuis quiz_generator si besoin
    @property
    def QUIZ_THEMES(self):
        if self.quiz_generator:
            return self.quiz_generator.QUIZ_THEMES
        return {} # Retourne un dict vide si quiz_generator n'est pas défini