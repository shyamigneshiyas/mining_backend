import time
import requests
import pandas as pd
import sys
import random

BASE_URL = "http://localhost:8000"
DATASET_FILENAME = "ground_vibration_dataset.csv" 

NODES = [
    {"node_id": "NODE_PANEL_01_A", "panel_id": "PANEL_01", "latitude": 23.7957, "longitude": 86.4304, "depth_meters": 220.0},
]

def setup_nodes():
    print("[*] Registering Mine Sensor Nodes...")
    for node in NODES:
        res = requests.post(f"{BASE_URL}/api/v1/nodes/register", json=node)

def stream_real_data():
    setup_nodes()
    
    print(f"\n[*] Loading Kaggle dataset: {DATASET_FILENAME}...")
    try:
        dataset = pd.read_csv(DATASET_FILENAME)
        print(f"[*] SUCCESS! Loaded {len(dataset)} rows of real mine data.")
    except FileNotFoundError:
        print(f"\n[ERROR] Could not find '{DATASET_FILENAME}'.")
        sys.exit()

    print("[*] Starting Real-Time Telemetry Stream (Press Ctrl+C to stop)...\n")
    
    # Loop through your Kaggle dataset row by row
    for index, row in dataset.iterrows():
        try:
            # 1. Grab the exact data from your Kaggle columns
            ppv_val = float(row["PPV(mm/s)"])
            freq_val = float(row["Frequency(Hz)"])
            acc_x = float(row["Acc_X(m/s²)"])
            acc_y = float(row["Acc_Y(m/s²)"])
            acc_z = float(row["Acc_Z(m/s²)"])
            temp_c = float(row["Temperature(°C)"])
            
            # 2. Package it up to send to your FastAPI backend
            payload = {
                "node_id": "NODE_PANEL_01_A",
                "tilt_x": acc_x,
                "tilt_y": acc_y,
                "tilt_z": acc_z,
                "vibration_ppv": ppv_val, 
                "vibration_freq": freq_val, 
                "temperature_c": temp_c,
                # Your dataset doesn't have gas, so we simulate a safe baseline here
                "gas_ppm": random.uniform(200.0, 210.0) 
            }
            
            # 3. Send the data to the backend AI
            resp = requests.post(f"{BASE_URL}/api/v1/telemetry/ingest", json=payload)
            data = resp.json()
            
            # 4. Print the AI's prediction on your screen!
            print(f"[Row {index}] Alert: {data['alert_level']} | Risk: {data['risk_score']} | PPV: {ppv_val} mm/s | Freq: {freq_val} Hz")
            
            # Pause for 2 seconds before reading the next line
            time.sleep(2)
            
        except Exception as e:
            print(f"[ERROR] Something went wrong on row {index}: {e}")
            sys.exit()

if __name__ == "__main__":
    stream_real_data()