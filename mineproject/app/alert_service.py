import logging

logger = logging.getLogger("AlertEngine")
logger.setLevel(logging.INFO)

class AlertDispatcher:
    @staticmethod
    def send_sms_alert(node_id: str, panel_id: str, risk_score: float, description: str) -> bool:
        message = (
            f"[MINE SAFETY ALERT] CRITICAL RISK on Node {node_id} (Panel: {panel_id})!\n"
            f"Subsidence Probability: {risk_score * 100:.1f}%\n"
            f"Status: {description}"
        )
        logger.warning(f"Simulating Automated Emergency SMS:\n{message}")
        return True

    @staticmethod
    def trigger_remote_buzzer(node_id: str) -> dict:
        return {
            "node_id": node_id,
            "command": "TRIGGER_PIEZO_BUZZER",
            "duration_seconds": 30
        }