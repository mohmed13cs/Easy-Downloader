Get-CimInstance Win32_Process |
  Where-Object { $_.Name -match '^pythonw?\.exe$' -and $_.CommandLine -like '*server.pyw*' } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Remove-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name 'Easy Downloader' -ErrorAction SilentlyContinue
