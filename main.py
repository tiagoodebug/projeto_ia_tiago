import sqlite3
import cv2
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from ultralytics import YOLO

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

ia = YOLO('yolov8n.pt')
ia_ativa = False
webcam = None

# Variaveis de ajuste
sensibilidade = 0.4
tempo_memoria = 15

# Rastreamento
registados = set()
sumidos = {}

traducao = {
    "person": "Pessoa", "cell phone": "Telemóvel", "laptop": "Computador",
    "bottle": "Garrafa", "cup": "Chávena", "chair": "Cadeira",
    "backpack": "Mochila", "book": "Livro", "clock": "Relógio"
}

def acesso_bd():
    return sqlite3.connect("deteccoes.db")

# Iniciar base de dados
db = acesso_bd()
sql = db.cursor()
sql.execute("create table if not exists registos (id integer primary key autoincrement, objeto text, data_hora text)")
db.commit()
db.close()

def gravar_evento(item):
    db = acesso_bd()
    sql = db.cursor()
    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sql.execute("insert into registos (objeto, data_hora) values (?, ?)", (item, agora))
    db.commit()
    db.close()

@app.get("/dados")
def carregar_dados(filtro: str = "tudo", categoria: str = "todos"):
    db = acesso_bd()
    sql = db.cursor()
    
    sql.execute("select count(*) from registos")
    total = sql.fetchone()[0]
    
    sql.execute("select objeto, count(*) from registos group by objeto")
    contagem = {row[0]: row[1] for row in sql.fetchall()}
    
    sql.execute("select objeto, data_hora from registos order by id desc")
    historico = sql.fetchall()
    db.close()
    
    lista_final = []
    tempo_atual = datetime.now()
    
    for obj, dt_str in historico:
        dt_reg = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
        if filtro == "hoje" and dt_reg.date() != tempo_atual.date(): continue
        if filtro == "hora" and (tempo_atual - dt_reg).total_seconds() > 3600: continue
        if categoria != "todos" and obj != categoria: continue
        lista_final.append({"objeto": obj, "data_hora": dt_str})
        
    return {
        "total": total,
        "lista": lista_final[:50],
        "contagem": contagem,
        "ajustes": {"conf": sensibilidade, "paciencia": tempo_memoria}
    }

@app.post("/ia/ligar")
def iniciar_ia():
    global webcam, ia_ativa
    ia_ativa = True
    registados.clear()
    sumidos.clear()
    if webcam is None or not webcam.isOpened():
        webcam = cv2.VideoCapture(0)
    return {"status": "ok"}

@app.post("/ia/parar")
def parar_ia():
    global webcam, ia_ativa
    ia_ativa = False
    if webcam is not None:
        webcam.release()
        webcam = None
    return {"status": "ok"}

@app.post("/config/ajustar")
def configurar(conf: float, pac: int):
    global sensibilidade, tempo_memoria
    sensibilidade, tempo_memoria = conf, pac
    return {"status": "ok"}

@app.post("/config/limpar")
def reset_bd():
    db = acesso_bd()
    sql = db.cursor()
    sql.execute("delete from registos")
    db.commit()
    db.close()
    return {"status": "ok"}

def capturar_video():
    global webcam
    while ia_ativa and webcam is not None:
        ok, frame = webcam.read()
        if not ok: break
        res = ia.track(frame, persist=True, tracker="bytetrack.yaml", conf=sensibilidade, verbose=False)
        frame_ia = res[0].plot()
        ids_agora = set()
        if res[0].boxes and res[0].boxes.id is not None:
            lista_ids = res[0].boxes.id.int().tolist()
            classes = res[0].boxes.cls.int().tolist()
            ids_agora = set(lista_ids)
            for r_id, cls in zip(lista_ids, classes):
                nome_pt = traducao.get(res[0].names[cls], res[0].names[cls])
                if r_id in sumidos: del sumidos[r_id]
                if r_id not in registados:
                    gravar_evento(nome_pt)
                    registados.add(r_id)
        for id_antigo in list(registados):
            if id_antigo not in ids_agora:
                sumidos[id_antigo] = sumidos.get(id_antigo, 0) + 1
                if sumidos[id_antigo] > tempo_memoria:
                    registados.remove(id_antigo)
                    del sumidos[id_antigo]
        _, img_encoded = cv2.imencode('.jpg', frame_ia)
        yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + img_encoded.tobytes() + b'\r\n')

@app.get("/stream")
def stream():
    return StreamingResponse(capturar_video(), media_type="multipart/x-mixed-replace; boundary=frame")

app.mount("/", StaticFiles(directory="static", html=True), name="static")