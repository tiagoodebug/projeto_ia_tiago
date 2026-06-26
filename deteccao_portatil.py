import cv2
from ultralytics import YOLO
import requests # Biblioteca para falar com a API

model = YOLO('yolov8n.pt')
cap = cv2.VideoCapture(0)

print("YOLO conectado à API. A iniciar webcam...")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret: break

    results = model(frame, conf=0.6) # Filtro de 60% de certeza
    annotated_frame = results[0].plot()

    # Se o YOLO encontrar algum objeto no frame
    if len(results[0].boxes) > 0:
        for box in results[0].boxes:
            # Pega no nome do objeto detetado (ex: "person", "cell phone", "bottle")
            id_classe = int(box.cls[0])
            nome_objeto = results[0].names[id_classe]
            
            # Envia para o FastAPI guardar na Base de Dados
            try:
                url_api = f"http://127.0.0.1:8000/salvar/{nome_objeto}"
                response = requests.post(url_api)
                print(f"Enviado para a BD: {nome_objeto} -> {response.json()['status']}")
            except Exception as e:
                print("Erro ao ligar ao FastAPI. O servidor está ligado?")

    cv2.imshow('YOLO + FastAPI Pipeline', annotated_frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()