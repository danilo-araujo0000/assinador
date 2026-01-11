"""
Utilitário simples para duplicar e desligar tela
Uso: monitor_util.exe [duplicar|desligar]
"""
import sys
import os
import subprocess

def get_base_path():
    """Retorna o diretório base do executável ou script"""
    if getattr(sys, 'frozen', False):
        # Rodando como executável
        return os.path.dirname(sys.executable)
    else:
        # Rodando como script
        return os.path.dirname(os.path.abspath(__file__))

def executar_perfil(profile_filename):
    """Executa o MonitorSwitcherGUI com o perfil especificado"""
    base_dir = get_base_path()
    exe_path = os.path.join(base_dir, "monitormanager", "MonitorSwitcherGUI.exe")
    profile_path = os.path.join(base_dir, "monitormanager", profile_filename)

    if not os.path.exists(exe_path):
        print(f"ERRO: MonitorSwitcher não encontrado em: {exe_path}")
        return False

    if not os.path.exists(profile_path):
        print(f"ERRO: Perfil não encontrado: {profile_path}")
        return False

    try:
        cmd = [exe_path, f"-load:{profile_path}"]
        print(f"Executando: {' '.join(cmd)}")
        subprocess.Popen(cmd, shell=True)
        print("Comando executado com sucesso!")
        return True
    except Exception as e:
        print(f"ERRO ao executar MonitorSwitcher: {e}")
        return False

def main():
    if len(sys.argv) < 2:
        print("=== Utilitário de Controle de Monitor ===")
        print("Uso: monitor_util.exe [duplicar|desligar]")
        print()
        print("  duplicar  - Ativa o modo de duplicação de tela")
        print("  desligar  - Desliga a segunda tela")
        print()
        input("Pressione ENTER para sair...")
        return

    comando = sys.argv[1].lower()

    if comando == "duplicar":
        print("Duplicando tela...")
        success = executar_perfil("duplicartela.xml")
    elif comando == "desligar":
        print("Desligando tela...")
        success = executar_perfil("desligartela.xml")
    else:
        print(f"ERRO: Comando desconhecido '{comando}'")
        print("Use: duplicar ou desligar")
        input("Pressione ENTER para sair...")
        return

    if success:
        print()
        print("Operação concluída!")
    else:
        print()
        print("Operação falhou!")

    input("Pressione ENTER para sair...")

if __name__ == "__main__":
    main()
