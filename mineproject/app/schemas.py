from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class NodeRegistration(BaseModel):
    node_id: str
    panel_id: str
    latitude: float
    longitude: float
    depth_meters: float

class ESP32TelemetryPayload(BaseModel):
    node_id: str = Field(..., example="NODE_PANEL_04_A")
    tilt_x: float = Field(..., example=0.12)
    tilt_y: float = Field(..., example=-0.05)
    tilt_z: float = Field(..., example=9.81)
    vibration_ppv: float = Field(..., description="Peak Particle Velocity (mm/s)", example=4.5)
    vibration_freq: float = Field(..., description="Dominant Frequency (Hz)", example=18.5)
    gas_ppm: float = Field(..., description="Combustible/Toxic Gas concentration", example=450.0)
    temperature_c: float = Field(..., example=32.4)
    timestamp: Optional[datetime] = None

class PredictionResponse(BaseModel):
    node_id: str
    risk_score: float
    alert_level: str
    is_machinery_noise: bool
    trigger_local_buzzer: bool
    recommended_action: str