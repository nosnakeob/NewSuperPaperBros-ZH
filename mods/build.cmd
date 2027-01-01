@echo off
setlocal
if not exist "%~1\mod-sdk\spm_mod_api.h" exit /b 2
if "%~2"=="" exit /b 2
if exist "%~2" exit /b 3
mkdir "%~2" || exit /b 4
pushd "%~2" || exit /b 5
for %%N in (Double Rumble) do (
  mkdir "SPM-%%N\code" || exit /b 6
  cl.exe /nologo /std:c11 /W3 /O2 /MT /LD /I"%~1\mod-sdk" "%~dp0%%N.c" /link /OUT:"SPM-%%N\code\%%N.dll" /IMPLIB:%%N.lib /Brepro || exit /b 7
)
popd
