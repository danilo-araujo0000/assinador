import json
import os

CONFIG_FILE = "config.json"

# --- CONFIGURAÇÕES ---
# (Cores e estilos)
BG_COLOR = "#1e1e1e"
FG_COLOR = "#d4d4d4"
ACCENT_COLOR = "#007acc"
BTN_BG = "#252526"
BTN_FG = "#ffffff"

class ConfigManager:
    @staticmethod
    def load_config():
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r") as f:
                    return json.load(f)
            except Exception as e:
                print(f"Erro ao carregar config: {e}")
        return {}

    @staticmethod
    def save_config(data):
        try:
            with open(CONFIG_FILE, "w") as f:
                json.dump(data, f)
        except Exception as e:
            print(f"Erro ao salvar config: {e}")
