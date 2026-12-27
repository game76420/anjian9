@echo off
rem Build native components (helper/elf runner/COM bridge/native dll/diag exe). Pure ASCII.
rem Tries MSVC cl, then zig cc, then MinGW gcc.
setlocal
cd /d %~dp0
where cl >nul 2>nul
if %errorlevel%==0 (
  cl /nologo /O2 /Fe:qm_helper.exe qm_helper.c advapi32.lib && cl /nologo /O2 /Fe:qm_com_bridge32.exe qm_com_bridge32.c ole32.lib oleaut32.lib && cl /nologo /O2 /EHsc /LD /Fe:qm_native.dll qm_native.cpp user32.lib gdi32.lib && rc /nologo qm_elf_runner.rc && cl /nologo /O2 /EHsc /utf-8 /DUNICODE /D_UNICODE /Fe:qm_elf_runner.exe qm_elf_runner.cpp qm_elf_runner.res user32.lib advapi32.lib comctl32.lib gdi32.lib shell32.lib /link /SUBSYSTEM:WINDOWS && cl /nologo /O2 /EHsc /utf-8 /DUNICODE /D_UNICODE /Fe:..\qm_diag.exe qm_diag.cpp user32.lib gdi32.lib shell32.lib advapi32.lib
  if %errorlevel%==0 goto ok
  echo FAILED: cl build error
  exit /b 1
)
where zig >nul 2>nul
if %errorlevel%==0 (
  zig cc -target x86_64-windows-gnu -O2 -s -o qm_helper.exe qm_helper.c -ladvapi32 && zig cc -target x86-windows-gnu -O2 -s -o qm_com_bridge32.exe qm_com_bridge32.c -lole32 -loleaut32 && zig c++ -target x86_64-windows-gnu -O2 -s -shared -o qm_native.dll qm_native.cpp -luser32 -lgdi32 && zig c++ -target x86_64-windows-gnu -O2 -s -DUNICODE -D_UNICODE -o qm_elf_runner.exe qm_elf_runner.cpp qm_elf_runner.rc -luser32 -ladvapi32 -lcomctl32 -lgdi32 -lshell32 -Wl,--subsystem,windows && zig c++ -target x86_64-windows-gnu -O2 -s -municode -DUNICODE -D_UNICODE -o ..\qm_diag.exe qm_diag.cpp -luser32 -lgdi32 -lshell32 -ladvapi32 -lcomctl32 -Wl,--subsystem,windows
  if %errorlevel%==0 goto ok
  echo FAILED: zig build error
  exit /b 1
)
where gcc >nul 2>nul
if %errorlevel%==0 (
  gcc -O2 -s -o qm_helper.exe qm_helper.c -ladvapi32 && gcc -m32 -O2 -s -o qm_com_bridge32.exe qm_com_bridge32.c -lole32 -loleaut32 && g++ -O2 -s -shared -o qm_native.dll qm_native.cpp -luser32 -lgdi32 && windres qm_elf_runner.rc -O coff -o qm_elf_runner_res.o && g++ -O2 -s -mwindows -DUNICODE -D_UNICODE -o qm_elf_runner.exe qm_elf_runner.cpp qm_elf_runner_res.o -luser32 -ladvapi32 -lcomctl32 -lgdi32 -lshell32 && g++ -O2 -s -municode -DUNICODE -D_UNICODE -o ..\qm_diag.exe qm_diag.cpp -luser32 -lgdi32 -lshell32 -ladvapi32 -lcomctl32 -Wl,--subsystem,windows
  if %errorlevel%==0 goto ok
  echo FAILED: gcc build error
  exit /b 1
)
echo FAILED: no C compiler found (install MSVC Build Tools, zig, or MinGW)
exit /b 1
:ok
for %%F in (qm_helper.exe qm_elf_runner.exe qm_com_bridge32.exe qm_native.dll ..\qm_diag.exe) do echo SUCCESS: %%~fF %%~zF bytes
endlocal
