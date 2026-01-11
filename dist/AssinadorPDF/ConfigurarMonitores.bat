@echo off
echo ====================================
echo  Configurador de Perfis de Monitor
echo ====================================
echo.
echo Este utilitario abrira o MonitorSwitcherGUI
echo para voce configurar novos perfis de monitor.
echo.
echo PASSOS:
echo 1. Configure os monitores como desejar
echo 2. Clique em "Save Profile"
echo 3. Salve como "duplicartela.xml" ou "desligartela.xml"
echo 4. Os arquivos serao salvos automaticamente no local correto
echo.
pause

cd "_internal\monitormanager"
start "" "MonitorSwitcherGUI.exe"
