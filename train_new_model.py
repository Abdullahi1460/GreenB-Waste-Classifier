from ultralytics import YOLO

def train_model():
    print("🚀 Starting training on your new dataset...")
    # Load a pre-trained small YOLOv8 model
    model = YOLO('yolov8n.pt')
    
    # Train the model using your updated data.yaml
    results = model.train(
        data='config/data.yaml',
        epochs=20,          # You can increase this for better accuracy
        imgsz=640,
        batch=16,
        project='training_outputs',
        name='my_new_dataset_model'
    )
    
    print("\n✅ Training complete! Your new model is saved in: training_outputs/my_new_dataset_model/weights/best.pt")

if __name__ == '__main__':
    train_model()
