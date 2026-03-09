import os
import numpy as np
import matplotlib.pyplot as plt
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.image import load_img, img_to_array
import cv2
import random

# Configuration
MODEL_PATH = 'model/sign_model.h5'
DATASET_PATH = 'data'
IMAGE_SIZE = (64, 64)
CLASSES = ['1', '2', '3']  # Adjust based on your dataset

def load_and_preprocess_image(image_path):
    img = load_img(image_path, target_size=IMAGE_SIZE)
    img_array = img_to_array(img)
    img_array = img_array / 255.0  # Normalize
    img_array = np.expand_dims(img_array, axis=0)
    return img_array

def main():
    # Load model
    try:
        model = load_model(MODEL_PATH)
        print(f"Model loaded from {MODEL_PATH}")
        model.summary()
    except Exception as e:
        print(f"Error loading model: {e}")
        return

    # Check if the model is predicting the same class for everything
    test_images = []
    for class_name in CLASSES:
        class_dir = os.path.join(DATASET_PATH, class_name)
        if os.path.isdir(class_dir):
            image_files = [f for f in os.listdir(class_dir) if f.endswith(('.jpg', '.jpeg', '.png'))]
            if image_files:
                # Select random images from each class
                for _ in range(5):  # 5 random images per class
                    if image_files:
                        img_file = random.choice(image_files)
                        test_images.append((os.path.join(class_dir, img_file), class_name))
                        image_files.remove(img_file)

    if not test_images:
        print("No test images found!")
        return

    print(f"Testing {len(test_images)} images...")
    
    # Create figure for visualization
    fig, axes = plt.subplots(len(test_images), 2, figsize=(12, 3*len(test_images)))
    
    # Process each test image
    class_counts = {c: 0 for c in CLASSES}
    accuracies = []
    
    for i, (img_path, true_class) in enumerate(test_images):
        # Load and preprocess image
        img_array = load_and_preprocess_image(img_path)
        
        # Predict
        prediction = model.predict(img_array, verbose=0)
        pred_class_idx = np.argmax(prediction[0])
        pred_class = CLASSES[pred_class_idx]
        confidence = prediction[0][pred_class_idx]
        
        # Update stats
        class_counts[pred_class] += 1
        is_correct = (pred_class == true_class)
        accuracies.append(1 if is_correct else 0)
        
        # Display results
        print(f"Image: {os.path.basename(img_path)}")
        print(f"  True class: {true_class}")
        print(f"  Predicted: {pred_class} with confidence {confidence:.2f}")
        print(f"  {'✓ Correct' if is_correct else '✗ Wrong'}")
        
        # Visualize
        orig_img = cv2.imread(img_path)
        orig_img = cv2.cvtColor(orig_img, cv2.COLOR_BGR2RGB)
        
        # Plot original image
        axes[i, 0].imshow(orig_img)
        axes[i, 0].set_title(f"True: {true_class}")
        axes[i, 0].axis('off')
        
        # Plot prediction confidence
        bars = axes[i, 1].bar(CLASSES, prediction[0], color=['green' if j == pred_class_idx else 'gray' for j in range(len(CLASSES))])
        axes[i, 1].set_ylim(0, 1)
        axes[i, 1].set_title(f"Prediction: {pred_class} ({confidence:.2f})")
        
        # Add text annotations to bars
        for bar in bars:
            height = bar.get_height()
            axes[i, 1].text(bar.get_x() + bar.get_width()/2., height,
                         f'{height:.2f}', ha='center', va='bottom')
    
    plt.tight_layout()
    plt.savefig('prediction_analysis.png')
    print(f"Saved visualization to prediction_analysis.png")
    
    # Print summary
    print("\nPrediction Summary:")
    print(f"Overall accuracy: {sum(accuracies)/len(accuracies):.2f}")
    print("Class distribution of predictions:")
    for class_name, count in class_counts.items():
        print(f"  Class {class_name}: {count} images ({count/len(test_images)*100:.1f}%)")
    
    # Check if model is biased toward one class
    max_class = max(class_counts, key=class_counts.get)
    if class_counts[max_class] > 0.7 * len(test_images):
        print(f"\n⚠️ WARNING: Model appears biased toward class '{max_class}' ({class_counts[max_class]/len(test_images)*100:.1f}%)")
        print("Suggestions:")
        print("1. Retrain the model with improved data augmentation")
        print("2. Balance your dataset better")
        print("3. Try a more complex model architecture")
        print("4. Increase regularization to prevent overfitting")
    
    print("\nNext steps:")
    print("1. Run 'python train_model.py' to train an improved model")
    print("2. Then run 'python app.py' to test with webcam")

if __name__ == "__main__":
    main()