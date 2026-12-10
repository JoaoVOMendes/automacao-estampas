@echo off
title Central Autonoma de Estampas
cd /d "%~dp0"
echo Iniciando Painel Independente de Estampas na porta 5050...
start http://localhost:5050
python server.py
pause
