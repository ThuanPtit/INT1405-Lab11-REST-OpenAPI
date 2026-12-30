@echo off
chcp 65001 > nul
title LAB 11 - RESTFUL WEB SERVICE & OPENAPI
cd /d "%~dp0"
echo ====================================================================
echo   DANG CHAY DEMO REST API /api/v1/orders (HTTP THAT)
echo ====================================================================
echo.
python run_demo.py
echo.
echo ====================================================================
echo   DANG CHAY BO KIEM THU TU DONG (UNIT TESTS)
echo ====================================================================
echo.
python test_lab11.py
echo.
echo ====================================================================
echo   HOAN TAT. NHAN PHIM BAT KY DE DONG CUA SO.
echo ====================================================================
pause > nul
