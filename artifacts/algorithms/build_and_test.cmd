@echo off
setlocal
rem Run in a Visual Studio Developer Command Prompt with C++ tools installed.
cd /d "%~dp0"
if not exist build mkdir build
cl /nologo /EHsc /std:c++17 /W4 /O2 enhanced\CoursePlanner.cpp /Fe:build\CoursePlanner.exe /Fo:build\CoursePlanner.obj
if errorlevel 1 exit /b 1
cl /nologo /EHsc /std:c++17 /W4 /O2 tests\GraphTests.cpp /Fe:build\GraphTests.exe /Fo:build\GraphTests.obj
if errorlevel 1 exit /b 1
build\GraphTests.exe
if errorlevel 1 exit /b 1
echo Run build\CoursePlanner.exe and load data\sample_courses.csv.
