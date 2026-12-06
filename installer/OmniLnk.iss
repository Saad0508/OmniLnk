[Setup]
AppId=OmniLnk
AppName=OmniLnk
AppVersion=1.2.1-preview
AppPublisher=Saad Siddiqui
AppPublisherURL=https://github.com/Saad0508/OmniLnk
VersionInfoCompany=Saad Siddiqui
VersionInfoDescription=OmniLnk Windows Installer
VersionInfoVersion=1.2.1.0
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
