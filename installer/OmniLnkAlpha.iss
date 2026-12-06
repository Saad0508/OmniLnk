[Setup]
AppId=OmniLnkAlpha
AppName=OmniLnkAlpha
AppVersion=2.0.0-alpha.2
AppPublisher=Saad Siddiqui
AppPublisherURL=https://github.com/Saad0508/OmniLnk
VersionInfoCompany=Saad Siddiqui
VersionInfoDescription=OmniLnkAlpha Windows Installer
VersionInfoVersion=2.0.0.2
DefaultDirName={localappdata}\Programs\OmniLnkAlpha
DefaultGroupName=OmniLnkAlpha
PrivilegesRequired=lowest
OutputDir=..\release
OutputBaseFilename=OmniLnkAlpha_Setup
SetupIconFile=..\assets\omnilnk.ico
UninstallDisplayIcon={app}\OmniLnkAlpha.exe
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
[Files]
Source: "..\dist\OmniLnkAlpha\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\OmniLnkAlpha"; Filename: "{app}\OmniLnkAlpha.exe"
Name: "{autodesktop}\OmniLnkAlpha"; Filename: "{app}\OmniLnkAlpha.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\OmniLnkAlpha.exe"; Description: "Launch OmniLnkAlpha"; Flags: nowait postinstall skipifsilent
