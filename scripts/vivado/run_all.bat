@echo off
setlocal enabledelayedexpansion

REM Vivado Windows 11 one-shot runner (H05 simulation + H06 implementation)
REM Usage: run from repo root: scripts\vivado\run_all.bat
REM Optional override: set VIVADO=C:\Xilinx\Vivado\2024.1\bin\vivado.bat

cd /d "%~dp0..\.."
if not exist "AGENTS.md" (
    echo [ERROR] AGENTS.md not found in repo root.
    exit /b 1
)

REM Check for spaces in repo path (xsim -testplusarg splits on spaces)
set "REPO_DIR=%CD%"
if not "%REPO_DIR%"=="%REPO_DIR: =%" (
    echo [ERROR] Repo path contains spaces: %REPO_DIR%
    echo         Move the repo to a path without spaces or non-ASCII chars, e.g. C:\DSP-CMA
    exit /b 1
)

REM Auto-detect vivado.bat
if not defined VIVADO (
    for /f "delims=" %%I in ('where vivado.bat 2^>nul') do (
        if not defined VIVADO set "VIVADO=%%I"
    )
)
if not defined VIVADO (
    for %%D in (C D E F) do (
        for %%R in (Xilinx AMD) do (
            if exist "%%D:\%%R\Vivado" (
                for /d %%V in ("%%D:\%%R\Vivado\*") do (
                    if exist "%%V\bin\vivado.bat" set "VIVADO=%%V\bin\vivado.bat"
                )
            )
            if exist "%%D:\%%R\20*" (
                for /d %%V in ("%%D:\%%R\20*") do (
                    if exist "%%V\Vivado\bin\vivado.bat" set "VIVADO=%%V\Vivado\bin\vivado.bat"
                )
            )
        )
    )
)

if not defined VIVADO (
    echo [ERROR] vivado.bat not found. Set it manually and rerun:
    echo         set VIVADO=C:\Xilinx\Vivado\2024.1\bin\vivado.bat
    echo         scripts\vivado\run_all.bat
    exit /b 1
)

echo ==================================================
echo Vivado: %VIVADO%
echo Repo:   %REPO_DIR%
echo ==================================================

if not exist "results\vivado_logs" mkdir "results\vivado_logs"

echo == [1/2] Vivado xsim simulation (using real DSP48E2 primitive) ==
for %%T in (mult bfly tb32 tb64) do (
    echo --- Running sim: %%T ---
    call "%VIVADO%" -mode batch -nojournal -log "results\vivado_logs\sim_%%T.log" -source scripts/vivado/run_sim.tcl -tclargs %%T
    if errorlevel 1 (
        echo [FAIL] Sim %%T failed. See results\vivado_logs\sim_%%T.log
        exit /b 1
    )
)

echo == [2/2] Vivado OOC synth + implementation (xcvu13p, 250 MHz) ==
for %%M in (fft32_top fft64_top) do (
    echo --- Running impl: %%M ---
    call "%VIVADO%" -mode batch -nojournal -log "results\vivado_logs\impl_%%M.log" -source scripts/vivado/run_impl.tcl -tclargs %%M
    if errorlevel 1 (
        echo [FAIL] Impl %%M failed. See results\vivado_logs\impl_%%M.log
        exit /b 1
    )
)

echo ==================================================
echo [PASS] All simulations and implementations completed!
echo Copy back these folders:
echo   results\vivado_sim\
echo   results\vivado_impl_fft32_top\
echo   results\vivado_impl_fft64_top\
echo   results\vivado_logs\
echo ==================================================
exit /b 0
