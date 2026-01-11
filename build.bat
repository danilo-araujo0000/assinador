@echo off
echo ===================================
echo   Gerando Executaveis - Assinador PDF
echo ===================================
echo.

REM Verifica se o PyInstaller está instalado
python -c "import PyInstaller" 2>nul
if errorlevel 1 (
    echo PyInstaller nao encontrado. Instalando...
    pip install pyinstaller
    echo.
)

echo Limpando builds anteriores...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
echo.

echo Gerando executaveis...
pyinstaller build_exe.spec
echo.

if exist dist\AssinadorPDF (
    echo ===================================
    echo   Build concluido com sucesso!
    echo ===================================
    echo.
    echo Executaveis gerados em: dist\AssinadorPDF\
    echo.
    echo - AssinadorPDF.exe : Aplicativo principal
    echo - MonitorUtil.exe  : Utilitario de controle de monitor
    echo.
    echo Para duplicar tela: MonitorUtil.exe duplicar
    echo Para desligar tela: MonitorUtil.exe desligar
    echo.
) else (
    echo ===================================
    echo   ERRO: Build falhou!
    echo ===================================
)

pause
