
from flask import Flask, render_template, Response, jsonify, request
import requests
from quiz_generator import QuizGenerator
from camera_detection import CameraDetector

app = Flask(__name__)

# Initialiser les composants
quiz_gen = QuizGenerator()
camera = CameraDetector()

# Connecter les composants (injection de dépendance)
camera.set_quiz_generator(quiz_gen)

@app.route('/')
def index():
    """Page principale de l'application."""
    return render_template('index.html')

@app.route('/video')
def video():
    """Stream vidéo en temps réel."""
    return Response(
        camera.generate_frames(), 
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )

# ===== ROUTES POUR LE QUIZ =====
@app.route('/get_themes')
def get_themes():
    """Retourne la liste des thèmes disponibles."""
    return jsonify(quiz_gen.get_themes())

@app.route('/generate_quiz', methods=['POST'])
def generate_quiz():
    """Génère un nouveau quiz avec l'IA Gemini."""
    data = request.get_json()
    result = quiz_gen.generate_quiz(
        theme=data.get('theme', 'calculs'),
        difficulty=data.get('difficulty', 'facile'),
        num_questions=data.get('num_questions', 5)
    )
    return jsonify(result)

@app.route('/get_question')
def get_question():
    """Retourne l'état actuel du quiz."""
    state = quiz_gen.get_current_state()
    # Ajouter les informations de détection
    state['detection_active'] = camera.detection_active
    state['validation_info'] = camera.validation_info
    return jsonify(state)

@app.route('/next_question')
def next_question():
    """Passe à la question suivante."""
    return jsonify(quiz_gen.next_question())

@app.route('/reset_quiz')
def reset_quiz():
    """Réinitialise complètement le quiz."""
    camera.reset_detection()
    return jsonify(quiz_gen.reset_quiz())

# ===== ROUTES POUR LA DÉTECTION =====
@app.route('/start_detection')
def start_detection():
    """Active la détection de signes."""
    return jsonify(camera.start_detection())

@app.route('/stop_detection')
def stop_detection():
    """Désactive la détection de signes."""
    return jsonify(camera.stop_detection())

# ===== GESTION D'ERREURS =====
@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Route non trouvée"}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Erreur interne du serveur"}), 500

@app.route('/learn')
def learn():
    return render_template('learn.html')


@app.route('/search_lesson', methods=['POST'])
def search_lesson():
    data = request.get_json()
    query = data.get('query', '')

    # Contexte spécifique : mathématiques pour enfants
    prompt = (
        "Tu es un assistant éducatif spécialisé en mathématiques pour les enfants de 6 à 10 ans.\n"
        "Ta mission est d'expliquer de manière simple, ludique et claire.\n"
        f"Voici la demande de l'utilisateur : {query}\n"
        "Donne une réponse sous forme de mini-leçon adaptée à un enfant."
    )

    try:
        response = requests.post(
            'http://localhost:11434/api/generate',
            json={"model": "llama3", "prompt": prompt, "stream": False}
        )
        response.raise_for_status()
        result = response.json()
        return jsonify({"lesson": result.get('response', 'Pas de réponse trouvée.')})
    except Exception as e:
        return jsonify({"lesson": f"Erreur lors de la requête Olama : {str(e)}"}), 500



if __name__ == '__main__':
    print("🚀 Démarrage de l'application LEARN MATHS avec IA")
    print("📹 Caméra: Initialisation...")
    print("🤖 IA Gemini: Prête pour générer des quiz")
    print("🌐 Interface web: http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)