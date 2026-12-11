; Inno Setup script. Compile with ISCC.exe after PyInstaller:  ISCC build\installer.iss
#define AppVer "1.0.0"
[Setup]
AppId={{48995CDF-B73F-416E-93A6-4196C66DF3C3}
AppName=EngInventory
AppVersion={#AppVer}
DefaultDirName={autopf}\EngInventory
DefaultGroupName=EngInventory
OutputDir=..\dist_installer
OutputBaseFilename=EngInventory_Setup_{#AppVer}
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; (Inno Setup older than 6.3: use 'x64' instead of 'x64compatible')
SetupIconFile=..\assets\icons\app.ico
UninstallDisplayIcon={app}\EngInventory.exe
[Tasks]
Name: "desktopicon"; Description: "Create a &desktop icon"; Flags: unchecked
[Files]
Source: "..\dist\EngInventory\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
[Icons]
Name: "{group}\EngInventory"; Filename: "{app}\EngInventory.exe"
Name: "{autodesktop}\EngInventory"; Filename: "{app}\EngInventory.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\EngInventory.exe"; Description: "Launch EngInventory"; Flags: nowait postinstall skipifsilent
