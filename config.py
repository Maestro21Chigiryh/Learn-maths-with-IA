import os
from dataclasses import dataclass
from typing import Dict, Any

@dataclass
class AppConfig:
    """Configuration de l'application."""
    
    # Gemini API
    GEMINI_API_KEY: str = "AIzaSyA63kE24oIGMvSTD4pshah92K4Dn5FaDC0"
    GEMINI_MODEL: str = "gemini-2.0-flash"
    
    # Modèle de détection
    MODEL_PATH: str = "model/sign_model.h5"
    IMAGE_SIZE: tuple = (64, 64)
    LABELS: Dict[int, str] = None
    
    # Validation des signes
    VALIDATION_THRESHOLD: float = 0.80
    VALIDATION_DURATION: int = 6
    
    # Flask
    DEBUG: bool = True
    HOST: str = "0.0.0.0"
    PORT: int = 5000
    
    # Dossiers
    TEMPLATE_FOLDER: str = "templates"
    STATIC_FOLDER: str = "static"
    ERROR_FOLDER: str = "errors"
    
    def __post_init__(self):
        """Initialisation après création de l'objet."""
        if self.LABELS is None:
            self.LABELS = {0: "1", 1: "2", 2: "3"}
        
        # Créer les dossiers nécessaires
        os.makedirs(self.ERROR_FOLDER, exist_ok=True)
        os.makedirs(self.TEMPLATE_FOLDER, exist_ok=True)
        os.makedirs(self.STATIC_FOLDER, exist_ok=True)