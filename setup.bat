@echo off
cd /d "%~dp0"
echo ============================================================
echo  TELEGRAM INTEREST COLLECTOR - Setup
echo ============================================================
echo.

:: Verificar Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERRO: Python nao encontrado! Instale em python.org
    pause
    exit /b 1
)

:: Instalar dependencias
echo Instalando dependencias...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERRO ao instalar dependencias!
    pause
    exit /b 1
)

:: Copiar .env se nao existir
if not exist .env (
    copy .env.example .env
    echo.
    echo IMPORTANTE: Edite o arquivo .env com suas credenciais!
    echo  1. Abra o arquivo .env
    echo  2. Preencha API_ID e API_HASH (obtenha em my.telegram.org/apps)
    echo  3. Preencha seu numero de telefone (ex: +5511999999999)
    echo.
    notepad .env
)

echo.
echo Setup concluido! Execute: python main.py
echo.
pause
