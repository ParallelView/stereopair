; Installs for the current user, so Windows does not ask for an administrator.
[Setup]
AppId={{6E0B6B0D-6C5B-4A8F-9C0E-5A1F6D2B7C31}
AppName=Stereopair
AppVersion={#Version}
AppPublisher=ParallelView
AppPublisherURL=https://github.com/ParallelView/stereopair
DefaultDirName={localappdata}\Programs\Stereopair
DisableProgramGroupPage=yes
DisableDirPage=auto
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir=..\build
OutputBaseFilename=Stereopair-{#Version}-windows-setup
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\app\packaging\icon.ico
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Files]
Source: "..\build\win\Stereopair\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
Type: filesandordirs; Name: "{app}\app"

[Tasks]
Name: desktopicon; Description: "Add a desktop shortcut"

[Icons]
Name: "{autoprograms}\Stereopair"; Filename: "{app}\python\pythonw.exe"; Parameters: "-I ""{app}\app\desktop.py"""; WorkingDir: "{app}"; IconFilename: "{app}\app\packaging\icon.ico"; AppUserModelID: "Stereopair"
Name: "{autodesktop}\Stereopair"; Filename: "{app}\python\pythonw.exe"; Parameters: "-I ""{app}\app\desktop.py"""; WorkingDir: "{app}"; IconFilename: "{app}\app\packaging\icon.ico"; AppUserModelID: "Stereopair"; Tasks: desktopicon

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: "-I ""{app}\app\desktop.py"""; WorkingDir: "{app}"; Description: "Open Stereopair"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; The downloaded NVIDIA libraries and unsaved results. The model stays, because other apps can share it.
Type: filesandordirs; Name: "{localappdata}\Stereopair"
Type: filesandordirs; Name: "{app}"
