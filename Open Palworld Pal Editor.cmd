@echo off
setlocal
py -3.12 -B -c "import PIL, tkinter" >nul 2>&1
if errorlevel 1 (
 echo Install 64-bit Python 3.12 with Tcl/Tk and Python Launcher.
 echo Then run: py -3.12 -m pip install Pillow
 pause
 exit /b 1
)
py -3.12 -B "%~dp0Palworld Pal Editor.pyw" %*
if errorlevel 1 pause
