import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
import joblib
import os

class MineSubsidencePredictor:
    def __init__(self):
        self.model_path = "subsidence_fusion_model.joblib"
        self.model = None
        self._load_or_train_fallback()

    def _load_or_train_fallback(self):
        if os.path.exists(self.model_path):
            self.model = joblib.load(self.model_path)
        else:
            np.random.seed(42)
            X_normal = np.random.normal(loc=[0.05, 1.2, 200, 28], scale=[0.02, 0.5, 50, 2], size=(600, 4))
            y_normal = np.zeros(600)

            X_subsidence = np.random.normal(loc=[0.85, 12.0, 950, 42], scale=[0.25, 3.5, 200, 4], size=(200, 4))
            y_subsidence = np.ones(200)

            X = np.vstack([X_normal, X_subsidence])
            y = np.hstack([y_normal, y_subsidence])

            self.model = GradientBoostingClassifier(n_estimators=100, max_depth=4, random_state=42)
            self.model.fit(X, y)
            joblib.dump(self.model, self.model_path)

    @staticmethod
    def filter_machinery_noise(vibration_ppv: float, vibration_freq: float) -> tuple[float, bool]:
        if vibration_freq > 45.0 and vibration_ppv < 25.0:
            ppv_filtered = vibration_ppv * 0.15
            is_machinery_noise = True
        else:
            ppv_filtered = vibration_ppv
            is_machinery_noise = False
            
        return ppv_filtered, is_machinery_noise

    def evaluate_telemetry(self, tilt_x: float, tilt_y: float, tilt_z: float,
                           ppv: float, freq: float, gas_ppm: float, temp_c: float) -> dict:
        ppv_filtered, is_machinery_noise = self.filter_machinery_noise(ppv, freq)
        tilt_magnitude = np.sqrt(tilt_x**2 + tilt_y**2 + (tilt_z - 9.81)**2)

        feature_vector = np.array([[tilt_magnitude, ppv_filtered, gas_ppm, temp_c]])
        risk_probability = float(self.model.predict_proba(feature_vector)[0][1])

        if risk_probability >= 0.75 or (tilt_magnitude > 1.2 and ppv_filtered > 15.0):
            alert_level = "CRITICAL_RED"
            action = "EVACUATE PANEL IMMEDIATELY. Trigger local alarms and dispatch rescue protocol."
            trigger_buzzer = True
        elif risk_probability >= 0.45 or tilt_magnitude > 0.4:
            alert_level = "WARNING_YELLOW"
            action = "Panel structural instability detected. Inspect pillar convergence."
            trigger_buzzer = False
        else:
            alert_level = "NORMAL_GREEN"
            action = "Operating within safety tolerances."
            trigger_buzzer = False

        return {
            "risk_score": round(risk_probability, 4),
            "alert_level": alert_level,
            "is_machinery_noise": is_machinery_noise,
            "trigger_buzzer": trigger_buzzer,
            "recommended_action": action
        }

predictor = MineSubsidencePredictor()