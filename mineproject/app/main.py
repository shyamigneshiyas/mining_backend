from fastapi import FastAPI, Depends, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import datetime
import json
from typing import List

from .database import engine, get_db, Base
from .models import MineNode, TelemetryLog, AlertHistory
from .schemas import ESP32TelemetryPayload, NodeRegistration, PredictionResponse
from .ml_engine import predictor
from .alert_service import AlertDispatcher

Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Mine Subsidence Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            await connection.send_text(json.dumps(message))

manager = ConnectionManager()

@app.post("/api/v1/nodes/register")
def register_sensor_node(node: NodeRegistration, db: Session = Depends(get_db)):
    db_node = db.query(MineNode).filter(MineNode.node_id == node.node_id).first()
    if db_node:
        db_node.panel_id = node.panel_id
        db_node.latitude = node.latitude
        db_node.longitude = node.longitude
        db_node.depth_meters = node.depth_meters
        db_node.last_seen = datetime.utcnow()
    else:
        db_node = MineNode(**node.model_dump(), last_seen=datetime.utcnow())
        db.add(db_node)
    db.commit()
    return {"status": "success", "message": f"Node {node.node_id} registered successfully."}

@app.get("/api/v1/nodes/gis-map")
def get_live_gis_nodes(db: Session = Depends(get_db)):
    nodes = db.query(MineNode).all()
    gis_features = []
    for n in nodes:
        latest_telemetry = db.query(TelemetryLog).filter(
            TelemetryLog.node_id == n.node_id
        ).order_by(TelemetryLog.timestamp.desc()).first()

        gis_features.append({
            "node_id": n.node_id,
            "panel_id": n.panel_id,
            "coordinates": {"lat": n.latitude, "lon": n.longitude},
            "depth_meters": n.depth_meters,
            "status": n.status,
            "risk_score": latest_telemetry.predicted_risk_score if latest_telemetry else 0.0,
            "alert_level": latest_telemetry.alert_level if latest_telemetry else "NORMAL_GREEN"
        })
    return {"total_nodes": len(gis_features), "nodes": gis_features}

@app.post("/api/v1/telemetry/ingest", response_model=PredictionResponse)
async def ingest_esp32_telemetry(payload: ESP32TelemetryPayload, db: Session = Depends(get_db)):
    node = db.query(MineNode).filter(MineNode.node_id == payload.node_id).first()
    panel_id = node.panel_id if node else "UNKNOWN_PANEL"

    inference = predictor.evaluate_telemetry(
        tilt_x=payload.tilt_x, tilt_y=payload.tilt_y, tilt_z=payload.tilt_z,
        ppv=payload.vibration_ppv, freq=payload.vibration_freq,
        gas_ppm=payload.gas_ppm, temp_c=payload.temperature_c
    )

    log_entry = TelemetryLog(
        node_id=payload.node_id, timestamp=payload.timestamp or datetime.utcnow(),
        tilt_x=payload.tilt_x, tilt_y=payload.tilt_y, tilt_z=payload.tilt_z,
        vibration_ppv=payload.vibration_ppv, vibration_freq=payload.vibration_freq,
        gas_ppm=payload.gas_ppm, temperature_c=payload.temperature_c,
        machinery_noise_detected=inference["is_machinery_noise"],
        predicted_risk_score=inference["risk_score"], alert_level=inference["alert_level"]
    )
    db.add(log_entry)

    sms_sent = False
    if inference["alert_level"] == "CRITICAL_RED":
        sms_sent = AlertDispatcher.send_sms_alert(
            node_id=payload.node_id, panel_id=panel_id,
            risk_score=inference["risk_score"], description=inference["recommended_action"]
        )
        alert_log = AlertHistory(
            node_id=payload.node_id, panel_id=panel_id, risk_score=inference["risk_score"],
            alert_level=inference["alert_level"], description=inference["recommended_action"],
            sms_dispatched=sms_sent, buzzer_triggered=inference["trigger_buzzer"]
        )
        db.add(alert_log)

    db.commit()

    await manager.broadcast({
        "node_id": payload.node_id, "panel_id": panel_id,
        "risk_score": inference["risk_score"], "alert_level": inference["alert_level"],
        "is_machinery_noise": inference["is_machinery_noise"], "timestamp": datetime.utcnow().isoformat()
    })

    return PredictionResponse(
        node_id=payload.node_id, risk_score=inference["risk_score"],
        alert_level=inference["alert_level"], is_machinery_noise=inference["is_machinery_noise"],
        trigger_local_buzzer=inference["trigger_buzzer"], recommended_action=inference["recommended_action"]
    )

@app.websocket("/ws/mine-live")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)