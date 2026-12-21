@echo off
rem Lance la surveillance des clips Medal sans fenêtre (journal : watcher.log).
cd /d "%~dp0"
start "" pythonw -u -c "import sys, runpy; sys.stdout = sys.stderr = open('watcher.log', 'a', encoding='utf-8', buffering=1); runpy.run_path('medal_watcher.py', run_name='__main__')"
