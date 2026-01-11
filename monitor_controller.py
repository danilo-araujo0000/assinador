import os
import subprocess

class MonitorController:
    def __init__(self):
        # Base dir relative to this file
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.exe_path = os.path.join(base_dir, "monitormanager", "MonitorSwitcherGUI.exe")
        self.profiles_dir = os.path.join(base_dir, "monitormanager")

    def _run_command(self, profile_filename):
        profile_path = os.path.join(self.profiles_dir, profile_filename)
        if not os.path.exists(self.exe_path):
            print(f"MonitorSwitcher não encontrado em: {self.exe_path}")
            return
        
        if not os.path.exists(profile_path):
            print(f"Perfil não encontrado: {profile_path}")
            return

        try:
            # MonitorSwitcherGUI.exe -load:profile.xml
            cmd = [self.exe_path, f"-load:{profile_path}"]
            print(f"Executando: {' '.join(cmd)}")
            subprocess.Popen(cmd, shell=True) # Popen to not block the UI
        except Exception as e:
            print(f"Erro ao executar MonitorSwitcher: {e}")

    def activate_duplicate_mode(self):
        """Ativa o modo de duplicar tela (ao abrir o PDF)"""
        self._run_command("duplicartela.xml")

    def activate_disconnect_mode(self):
        """Ativa o modo de desligar tela (ao salvar o PDF)"""
        self._run_command("desligartela.xml")
