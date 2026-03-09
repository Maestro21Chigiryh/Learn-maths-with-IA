// Variables globales
let currentData = null;
let selectedTheme = null;
let themes = {};
let timerInterval = null;

// Mapping des catégories pour l'affichage
const categoryNames = {
    'calculs': '➕ Calculs',
    'logique': '🧠 Logique', 
    'geometrie': '📐 Géométrie',
    'mesures': '📏 Mesures',
    'nombres': '🔢 Nombres',
    'formule': '🧪 Formule mathématique'
};

// ===== GESTION DES THÈMES =====
async function loadThemes() {
    try {
        const response = await fetch('/get_themes');
        themes = await response.json();
        
        const themeGrid = document.getElementById('theme-grid');
        themeGrid.innerHTML = '';
        
        Object.entries(themes).forEach(([key, theme]) => {
            const themeCard = document.createElement('div');
            themeCard.className = 'theme-card';
            themeCard.dataset.theme = key;
            themeCard.onclick = () => selectTheme(key);
            
            themeCard.innerHTML = `
                <div class="theme-title">${theme.name}</div>
                <div class="theme-description">${theme.description}</div>
            `;
            
            themeGrid.appendChild(themeCard);
        });
    } catch (error) {
        console.error('Erreur lors du chargement des thèmes:', error);
    }
}

function selectTheme(themeKey) {
    // Désélectionner tous les thèmes
    document.querySelectorAll('.theme-card').forEach(card => {
        card.classList.remove('selected');
    });
    
    // Sélectionner le nouveau thème
    document.querySelector(`[data-theme="${themeKey}"]`).classList.add('selected');
    selectedTheme = themeKey;
    
    // Activer le bouton de génération
    document.getElementById('generate-quiz-btn').disabled = false;
}

// ===== GÉNÉRATION DU QUIZ =====
async function generateQuiz() {
    if (!selectedTheme) {
        alert('Veuillez sélectionner un thème');
        return;
    }

    const difficulty = document.getElementById('difficulty').value;
    const numQuestions = parseInt(document.getElementById('num-questions').value);
    
    // Afficher le loading
    document.getElementById('loading').classList.add('active');
    document.getElementById('generate-quiz-btn').disabled = true;
    
    try {
        const response = await fetch('/generate_quiz', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                theme: selectedTheme,
                difficulty: difficulty,
                num_questions: numQuestions
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            // Quiz généré avec succès
            await loadQuestion();
            document.getElementById('validation-info').innerText = `✅ ${result.message}`;
            
            // Masquer les cartes d'erreur si elles étaient affichées
            hideQuizResults();
        } else {
            throw new Error(result.error || 'Erreur lors de la génération');
        }
        
    } catch (error) {
        console.error('Erreur lors de la génération du quiz:', error);
        document.getElementById('validation-info').innerText = `❌ Erreur: ${error.message}`;
    } finally {
        // Masquer le loading
        document.getElementById('loading').classList.remove('active');
        document.getElementById('generate-quiz-btn').disabled = false;
    }
}

// ===== GESTION DU MINUTEUR =====
function startTimer(timeRemaining) {
    // Arrêter le minuteur précédent s'il existe
    if (timerInterval) {
        clearInterval(timerInterval);
    }
    
    const timerContainer = document.getElementById('timer-container');
    const timerDisplay = document.getElementById('timer-display');
    const timerProgress = document.getElementById('timer-progress');
    
    // Afficher le minuteur
    timerContainer.style.display = 'block';
    
    // Durée totale (60 secondes)
    const totalTime = 20;
    let currentTime = timeRemaining;
    
    // Fonction de mise à jour du minuteur
    function updateTimer() {
        if (currentTime <= 0) {
            // Temps écoulé
            timerDisplay.textContent = '0s';
            timerDisplay.className = 'timer-display expired';
            timerProgress.style.width = '0%';
            timerProgress.className = 'timer-progress expired';
            clearInterval(timerInterval);
            return;
        }
        
        // Mise à jour de l'affichage
        timerDisplay.textContent = `${currentTime}s`;
        
        // Calcul du pourcentage pour la barre de progression
        const percentage = (currentTime / totalTime) * 100;
        timerProgress.style.width = `${percentage}%`;
        
        // Changement de couleur selon le temps restant
        if (currentTime <= 10) {
            timerDisplay.className = 'timer-display warning';
            timerProgress.className = 'timer-progress warning';
        } else if (currentTime <= 30) {
            timerDisplay.className = 'timer-display caution';
            timerProgress.className = 'timer-progress caution';
        } else {
            timerDisplay.className = 'timer-display';
            timerProgress.className = 'timer-progress';
        }
        
        currentTime--;
    }
    
    // Mise à jour initiale
    updateTimer();
    
    // Démarrer l'intervalle
    timerInterval = setInterval(updateTimer, 1000);
}

function stopTimer() {
    if (timerInterval) {
        clearInterval(timerInterval);
        timerInterval = null;
    }
    
    // Masquer le minuteur
    document.getElementById('timer-container').style.display = 'none';
}

// ===== GESTION DE LA DÉTECTION =====
async function startDetection() {
    try {
        const res = await fetch('/start_detection');
        const data = await res.json();
        
        if (data.error) {
            alert(data.error);
            return;
        }
        
        console.log(data.message);
        await loadQuestion();
    } catch (error) {
        console.error('Erreur lors du démarrage de la détection:', error);
    }
}

async function stopDetection() {
    try {
        const res = await fetch('/stop_detection');
        const data = await res.json();
        console.log(data.message);
        
        // Arrêter le minuteur
        stopTimer();
        
        await loadQuestion();
    } catch (error) {
        console.error('Erreur lors de l\'arrêt de la détection:', error);
    }
}

// ===== CHARGEMENT DES QUESTIONS =====
async function loadQuestion() {
    try {
        const res = await fetch('/get_question');
        const data = await res.json();
        currentData = data;

        updateProgressInfo(data);
        updateCategoryBadge(data);
        updateQuestionDisplay(data);
        updatePredictionDisplay(data);
        updateResultDisplay(data);
        updateValidationInfo(data);
        updateScore(data);
        updateDetectionStatus(data);
        updateTimerDisplay(data);
        
    } catch (error) {
        console.error('Erreur lors du chargement de la question:', error);
        document.getElementById('validation-info').innerText = "Erreur de connexion";
    }
}

// ===== MISE À JOUR DE L'INTERFACE =====
function updateTimerDisplay(data) {
    if (data.detection_active && !data.answered && data.quiz_generated) {
        // Démarrer ou mettre à jour le minuteur
        if (data.time_remaining > 0) {
            startTimer(data.time_remaining);
        }
        
        // Vérifier si le temps est écoulé
        if (data.time_expired) {
            stopTimer();
            // Afficher un message de temps écoulé
            document.getElementById('validation-info').innerText = "⏰ Temps écoulé ! Passez à la question suivante.";
        }
    } else {
        // Arrêter le minuteur si la détection n'est pas active
        stopTimer();
    }
}

function updateProgressInfo(data) {
    if (data.quiz_generated && data.total_quiz_questions > 0) {
        document.getElementById('progress-info').style.display = 'block';
        document.getElementById('current-question-num').innerText = data.question_number;
        document.getElementById('total-questions-num').innerText = data.total_quiz_questions;
    } else {
        document.getElementById('progress-info').style.display = 'none';
    }
}

function updateCategoryBadge(data) {
    const categoryBadge = document.getElementById('category-badge');
    if (data.quiz_generated) {
        categoryBadge.textContent = categoryNames[data.category] || data.category;
    } else {
        categoryBadge.textContent = 'Aucun quiz généré';
    }
}

function updateQuestionDisplay(data) {
    // Afficher la question
    document.getElementById('question').innerText = data.question;
    
    // Afficher les options
    const optionsElement = document.getElementById('options');
    optionsElement.innerHTML = '';
    optionsElement.className = 'options-container';
    
    data.options.forEach((option) => {
        const optionEl = document.createElement('div');
        optionEl.className = 'option';
        optionEl.innerText = option;
        optionsElement.appendChild(optionEl);
    });
}

function updatePredictionDisplay(data) {
    let predictionText = data.last_prediction || "Aucun signe détecté";
    
    // Gérer le cas spécial du temps écoulé
    if (data.last_prediction === "TEMPS_EXPIRE") {
        predictionText = "⏰ Temps écoulé";
    }
    
    document.getElementById('prediction').innerText = predictionText;
}

function updateResultDisplay(data) {
    const resultEl = document.getElementById('result');
    const resultContainer = document.getElementById('result-container');
    const explanationEl = document.getElementById('explanation');
    
    if (data.answered) {
        if (data.time_expired && data.last_prediction === "TEMPS_EXPIRE") {
            // Cas du temps écoulé
            resultEl.innerHTML = "⏰ Temps écoulé !<br>Vous n'avez pas répondu à temps";
            resultContainer.className = 'result timeout';
        } else {
            // Cas normal de réponse
            const isCorrect = data.last_prediction === data.answer;
            if (isCorrect) {
                resultEl.innerHTML = "🎉 Excellente réponse !";
                resultContainer.className = 'result correct';
            } else {
                resultEl.innerHTML = `❌ Réponse incorrecte<br>La bonne réponse était: ${data.answer}`;
                resultContainer.className = 'result incorrect';
            }
        }
        
        // Afficher l'explication si disponible
        if (data.explanation) {
            explanationEl.innerText = `💡 ${data.explanation}`;
            explanationEl.style.display = 'block';
        }
    } else {
        resultEl.innerText = "Montrez votre réponse avec vos doigts";
        resultContainer.className = 'result';
        explanationEl.style.display = 'none';
    }
}

function updateValidationInfo(data) {
    const validationInfo = document.getElementById('validation-info');
    validationInfo.innerText = data.validation_info || "Placez votre main dans le cadre vert";
}

function updateScore(data) {
    document.getElementById('score').innerText = `Score: ${data.score}/${data.total_questions}`;
}

function updateDetectionStatus(data) {
    const statusElement = document.getElementById('detection-status');
    const startBtn = document.getElementById('start-btn');
    const stopBtn = document.getElementById('stop-btn');
    const nextBtn = document.getElementById('next-btn');
    
    if (data.detection_active) {
        statusElement.className = 'detection-status active';
        statusElement.innerHTML = '🟢 Détection ACTIVE';
        startBtn.style.display = 'none';
        stopBtn.style.display = 'inline-block';
    } else {
        statusElement.className = 'detection-status inactive';
        statusElement.innerHTML = '🔴 Détection INACTIVE';
        startBtn.style.display = 'inline-block';
        stopBtn.style.display = 'none';
    }
    
    // Désactiver "Question Suivante" si détection active et question non répondue
    if (currentData && data.detection_active && !currentData.answered) {
        nextBtn.disabled = true;
        nextBtn.style.opacity = '0.5';
        nextBtn.title = 'Répondez à la question ou arrêtez la détection';
    } else {
        nextBtn.disabled = false;
        nextBtn.style.opacity = '1';
        nextBtn.title = '';
    }
}

// ===== NAVIGATION DU QUIZ =====
async function nextQuestion() {
    // Arrêter la détection avant de passer à la suivante
    if (currentData && currentData.detection_active) {
        await stopDetection();
    }
    
    try {
        document.getElementById('validation-info').innerText = "Chargement de la prochaine question...";
        const response = await fetch('/next_question');
        const result = await response.json();
        
        if (result.status === 'quiz_completed') {
            // Quiz terminé - vérifier si l'utilisateur a réussi
            if (result.has_passed) {
                showQuizCompleted(result.final_score, result.total_questions, true);
            } else {
                showLearningCard(result.final_score, result.total_questions, result.theme_name);
            }
        } else {
            await loadQuestion();
        }
    } catch (error) {
        console.error('Erreur lors du passage à la question suivante:', error);
    }
}

function showQuizCompleted(finalScore, totalQuestions, hasSuccess = true) {
    const completedDiv = document.getElementById('quiz-completed');
    const finalScoreEl = document.getElementById('final-score');
    
    finalScoreEl.innerText = `${finalScore}/${totalQuestions}`;
    completedDiv.style.display = 'block';
    
    // Masquer les contrôles de question et la carte d'apprentissage
    document.getElementById('next-btn').style.display = 'none';
    document.getElementById('learning-card').style.display = 'none';
    
    // Arrêter le minuteur
    stopTimer();
}

function showLearningCard(finalScore, totalQuestions, themeName) {
    const learningCard = document.getElementById('learning-card');
    const failedThemeEl = document.getElementById('failed-theme');
    
    failedThemeEl.textContent = themeName;
    learningCard.style.display = 'block';
    
    // Masquer les autres éléments
    document.getElementById('quiz-completed').style.display = 'none';
    document.getElementById('next-btn').style.display = 'none';
    
    // Arrêter le minuteur
    stopTimer();
}

function hideQuizResults() {
    // Masquer toutes les cartes de résultat
    document.getElementById('quiz-completed').style.display = 'none';
    document.getElementById('learning-card').style.display = 'none';
    document.getElementById('next-btn').style.display = 'inline-block';
}

async function resetQuiz() {
    try {
        document.getElementById('validation-info').innerText = "Réinitialisation...";
        await fetch('/reset_quiz');
        
        // Arrêter le minuteur
        stopTimer();
        
        // Réinitialiser l'interface
        hideQuizResults();
        document.getElementById('progress-info').style.display = 'none';
        
        // Désélectionner les thèmes
        document.querySelectorAll('.theme-card').forEach(card => {
            card.classList.remove('selected');
        });
        selectedTheme = null;
        document.getElementById('generate-quiz-btn').disabled = true;
        
        await loadQuestion();
    } catch (error) {
        console.error('Erreur lors de la réinitialisation:', error);
    }
}

// ===== INITIALISATION =====
document.addEventListener('DOMContentLoaded', function() {
    loadThemes();
    loadQuestion();
});

// Actualisation automatique
setInterval(loadQuestion, 300);

// Gestion des erreurs d'image
document.getElementById('video').onerror = function() {
    document.getElementById('validation-info').innerText = "Erreur: Impossible de charger la vidéo";
};

// Nettoyage lors de la fermeture de la page
window.addEventListener('beforeunload', function() {
    if (timerInterval) {
        clearInterval(timerInterval);
    }
});