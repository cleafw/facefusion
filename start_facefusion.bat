@echo off
chcp 65001 >nul
title FaceFusion CUDA GPU
cd /d "%~dp0"

set "PATH=E:\Environment\FFmpeg\bin;E:\Environment\Conda\miniconda3;E:\Environment\Conda\miniconda3\Scripts;D:\Leaf\AI_Work\Project\MyProject\GPT-SoVITS;C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.6\bin;E:\Environment\Python310\Lib\site-packages\torch\lib;%PATH%"
set "PYTHON=E:\Environment\Conda\miniconda3\python.exe"
set "PYTHONUNBUFFERED=1"
set "PYTHONIOENCODING=utf-8"

rem Local UI should not go through system SOCKS/HTTP proxy.
rem A dead or filtering proxy makes HuggingFace / Gradio hang with no output.
set "ALL_PROXY="
set "all_proxy="
set "HTTP_PROXY="
set "HTTPS_PROXY="
set "http_proxy="
set "https_proxy="

where ffmpeg >nul 2>nul
if errorlevel 1 (
    echo ERROR: ffmpeg not found in PATH.
    echo Expected under E:\Environment\FFmpeg\bin. Press any key to close...
    pause >nul
    exit /b 1
)

echo Starting FaceFusion with CUDA GPU acceleration...
echo Language: zh  ^|  UI: http://127.0.0.1:7860  ^|  AI API: http://127.0.0.1:7861/api/status
echo Loading CUDA, models and Gradio UI. First start is slower; wait for "Running on local URL".
echo.

"%PYTHON%" -u facefusion.py run --open-browser --ai-http --execution-providers cuda --download-providers huggingface --language zh

if errorlevel 1 (
    echo.
    echo FaceFusion exited with an error. Press any key to close...
    pause >nul
)
