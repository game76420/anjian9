@echo off
chcp 65001 >nul
cd /d %~dp0
where pythonw >nul 2>nul && start "" pythonw "按鍵精靈9.py" && exit
where pyw >nul 2>nul && start "" pyw -3 "按鍵精靈9.py" && exit
echo 找不到 Python，請先安裝 Python 3（勾選 Add to PATH），再重新執行。
pause
