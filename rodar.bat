@echo off
cd /d "%~dp0"
echo ============================================================
echo  TELEGRAM INTEREST COLLECTOR - Iniciando...
echo ============================================================
echo.
echo Opcoes:
echo  1. Monitorar em tempo real (so novas mensagens)
echo  2. Escanear historico + monitorar (processa mensagens antigas)
echo  3. Ver estatisticas
echo  4. Sair
echo.
set /p opcao="Escolha (1-4): "

if "%opcao%"=="1" python main.py
if "%opcao%"=="2" python main.py --scan
if "%opcao%"=="3" python main.py --stats
if "%opcao%"=="4" exit

pause
