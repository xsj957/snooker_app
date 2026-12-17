Get-CimInstance Win32_Process -Filter "Name='python.exe'" | ForEach-Object {
  "{0} :: {1}" -f $_.ProcessId, $_.CommandLine
}
"WPSvisible=" + @(Get-Process wps -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 }).Count
