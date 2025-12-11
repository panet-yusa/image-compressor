@echo off
REM Nuitka Build Script for ImageCompressor
REM Requirements: pip install nuitka zstandard (and project requirements)

REM Use local venv if available
set PYTHON=.\.venv\Scripts\python.exe
if not exist %PYTHON% (
    echo Local venv not found, using global python...
    set PYTHON=python
)

echo Using Python: %PYTHON%
echo Building ImageCompressor (Standalone Mode for AV safety)...

%PYTHON% -m nuitka ^
    --standalone ^
    --windows-disable-console ^
    --enable-plugin=tk-inter ^
    --include-package=tkinterdnd2 ^
    --output-dir=dist_nuitka ^
    --output-filename=ImageCompressor.exe ^
    --assume-yes-for-downloads ^
    --file-description="Image Compressor Tool" ^
    --company-name="Private Tools" ^
    --product-name="Image Compressor" ^
    --product-version="1.0.0.0" ^
    --copyright="Copyright (c) 2024" ^
    main.py

REM Check if build succeeded by looking for the output file
if exist "dist_nuitka\main.dist\ImageCompressor.exe" (
    echo.
    echo ========================================================
    echo Build Seems Successful! (Found ImageCompressor.exe)
    echo ========================================================
    
    REM Prepare distribution folder
    if exist "dist_nuitka\ImageCompressor" (
        echo Removing old distribution folder...
        rmdir /s /q "dist_nuitka\ImageCompressor"
    )
    
    REM Wait for file locks to release
    timeout /t 2 /nobreak >nul
    
    echo Renaming output folder...
    move "dist_nuitka\main.dist" "dist_nuitka\ImageCompressor"
    
    if exist "配布用README.txt" (
        echo Copying README...
        copy "配布用README.txt" "dist_nuitka\ImageCompressor\README.txt" >nul
    )

    echo.
    echo Creating ZIP archive...
    if exist "ImageCompressor_v1.0.zip" del "ImageCompressor_v1.0.zip"
    powershell -Command "Compress-Archive -Path 'dist_nuitka\ImageCompressor' -DestinationPath 'ImageCompressor_v1.0.zip' -Force"

    echo.
    echo ========================================================
    echo SUCCESS!
    echo Generated ZIP: %~dp0ImageCompressor_v1.0.zip
    echo Folder: %~dp0dist_nuitka\ImageCompressor
    echo ========================================================
    
    REM Open explorer to show the file
    start explorer /select,"%~dp0ImageCompressor_v1.0.zip"
    
    exit /b 0
) else (
    echo.
    echo ========================================================
    echo Build Failed! ImageCompressor.exe not found.
    echo Check the output above.
    echo ========================================================
    pause
    exit /b 1
)
