[Setup]
AppId={{7E3B1C52-4A8D-4F6E-9C21-EA5D0D0A1001}
AppName=Easy Downloader
AppVersion=1.0.0
DefaultDirName={localappdata}\Programs\Easy Downloader
DisableDirPage=no
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=Easy_Downloader_Setup
SetupIconFile=app.ico
UninstallDisplayIcon={app}\app.ico
UninstallDisplayName=Easy Downloader
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Files]
Source: "server.pyw"; DestDir: "{app}"; Flags: ignoreversion
Source: "setup_env.cmd"; DestDir: "{app}"; Flags: ignoreversion
Source: "stop_server.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "spotify_login.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "app.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "Easy Downloader Extension\*"; DestDir: "{app}\Easy Downloader Extension"; Flags: ignoreversion recursesubdirs

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "Easy Downloader"; ValueData: """{app}\venv\Scripts\pythonw.exe"" ""{app}\server.pyw"""; Flags: uninsdeletevalue

[Run]
Filename: "{cmd}"; Parameters: "/c ""{app}\setup_env.cmd"""; WorkingDir: "{app}"; Flags: runhidden waituntilterminated; StatusMsg: "Installing Python environment (may take a few minutes)..."
Filename: "{app}\venv\Scripts\pythonw.exe"; Parameters: """{app}\server.pyw"""; WorkingDir: "{app}"; Flags: nowait runhidden
Filename: "{win}\explorer.exe"; Parameters: """{app}\Easy Downloader Extension"""; Description: "Open extension folder (Load unpacked)"; Flags: postinstall nowait skipifsilent

[UninstallRun]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\stop_server.ps1"""; Flags: runhidden waituntilterminated; RunOnceId: "StopEasyDownloader"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\venv"
Type: filesandordirs; Name: "{app}"
Type: filesandordirs; Name: "{localappdata}\Easy Downloader"
