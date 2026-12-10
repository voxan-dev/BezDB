@echo off
rem Uploads the game data of the local site (data, icons, objects, models, ui, maps, mcp) to the R2 bucket.
rem Needs rclone.exe next to this file (or in PATH) and an rclone remote called "r2" (see RELEASE.md).
rem Only changed files are sent; files deleted locally are deleted in the bucket too (sync).
setlocal
set SITE=D:\__03__Dev\jabbithole-data-reloaded-users-free\bezdb-work\site
set BUCKET=r2:datacube-data
for %%D in (data icons objects models ui maps mcp) do (
  echo === %%D
  rclone sync "%SITE%\%%D" "%BUCKET%/%%D" --exclude "m_old/**" --exclude "geo_old/**" --exclude "old-gear/**" --exclude "gearcache/**" --transfers 32 --checkers 64 --fast-list --progress
  if errorlevel 1 goto :fail
)
echo Fertig.
goto :eof
:fail
echo Upload abgebrochen (Fehler oben).
exit /b 1
