@echo off
chcp 65001 > nul
echo ========================================
echo   画像圧縮ツール - 初回セットアップ
echo ========================================
echo.
echo Windows Defenderの警告について：
echo このツールは安全ですが、署名がないため警告が出ます。
echo.
echo 【対処方法】
echo 1. Windows Defender が警告を出したら
echo 2. 「詳細情報」をクリック
echo 3. 「実行」ボタンをクリック
echo.
echo 準備ができたらEnterキーを押してください...
pause > nul

echo.
echo ImageCompressor.exe を起動します...
start ImageCompressor.exe

echo.
echo 次回からは ImageCompressor.exe を直接ダブルクリックできます。
echo.
timeout /t 3
