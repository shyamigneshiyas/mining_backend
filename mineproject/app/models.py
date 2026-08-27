from sqlalchemy import Column, Integer, Float, String, DateTime, Boolean
from datetime import datetime
from .database import Base

class MineNode(Base):
    __tablename__ = "mine_nodes"

    node_id = Column(String(50), primary_key=True, index=True)
    panel_id = Column(String(50), index=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    depth_meters = Column(Float, nullable=False)
    status = Column(String(20), default="ACTIVE")
    last_seen = Column(DateTime, default=datetime.utcnow)

class TelemetryLog(Base):
    __tablename__ = "telemetry_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    node_id = Column(String(50), index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    tilt_x = Column(Float)
    tilt_y = Column(Float)
    tilt_z = Column(Float)
    vibration_ppv = Column(Float)
    vibration_freq = Column(Float)
    gas_ppm = Column(Float)
    temperature_c = Column(Float)
    machinery_noise_detected = Column(Boolean, default=False)
    predicted_risk_score = Column(Float)
    alert_level = Column(String(20))

class AlertHistory(Base):
    __tablename__ = "alert_history"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    node_id = Column(String(50), index=True)
    panel_id = Column(String(50))
    timestamp = Column(DateTime, default=datetime.utcnow)
    risk_score = Column(Float)
    alert_level = Column(String(20))
    description = Column(String(255))
    sms_dispatched = Column(Boolean, default=False)
    buzzer_triggered = Column(Boolean, default=False)