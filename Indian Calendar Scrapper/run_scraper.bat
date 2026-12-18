@echo off
echo Indian Calendar Scraper
echo =======================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Python is not installed or not in PATH.
    echo Please install Python 3.6 or higher from https://www.python.org/downloads/
    pause
    exit /b 1
)

REM Check if required packages are installed
python -c "import requests, bs4" >nul 2>&1
if errorlevel 1 (
    echo Installing required packages...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo Failed to install required packages.
        echo Please install them manually: pip install requests beautifulsoup4 lxml
        pause
        exit /b 1
    )
)

echo.
echo Available options:
echo 1. Scrape current year (default)
echo 2. Scrape specific year
echo 3. Custom output file
echo.

set /p choice="Enter your choice (1-3) or press Enter for default: "

if "%choice%"=="1" (
    echo Scraping current year...
    python indian_calendar_scraper.py
) else if "%choice%"=="2" (
    set /p year="Enter year to scrape: "
    python indian_calendar_scraper.py %year%
) else if "%choice%"=="3" (
    set /p year="Enter year to scrape (optional, press Enter for current year): "
    set /p output="Enter output filename: "
    if "%year%"=="" (
        python indian_calendar_scraper.py %output%
    ) else (
        python indian_calendar_scraper.py %year% %output%
    )
) else (
    echo Scraping current year (default)...
    python indian_calendar_scraper.py
)

echo.
echo Scraping completed!
echo.
pause