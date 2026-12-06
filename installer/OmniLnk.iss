[Setup]
AppId=OmniLnk
AppName=OmniLnk
AppVersion=1.1.1
DefaultDirName={localappdata}\Programs\OmniLnk
DefaultGroupName=OmniLnk
PrivilegesRequired=lowest
OutputDir=..\release
OutputBaseFilename=OmniLnk_Setup
SetupIconFile=..\assets\omnilnk.ico
UninstallDisplayIcon={app}\OmniLnk.exe
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
[Files]
Source: "..\dist\OmniLnk\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\OmniLnk"; Filename: "{app}\OmniLnk.exe"
Name: "{autodesktop}\OmniLnk"; Filename: "{app}\OmniLnk.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\OmniLnk.exe"; Description: "Launch OmniLnk"; Flags: nowait postinstall skipifsilent
