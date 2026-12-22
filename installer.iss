[Setup]
AppName=JARVIS AI Desktop Assistant
AppVersion=2.0.0
AppPublisher=ClickLytics
DefaultDirName={localappdata}\Programs\JARVIS
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
OutputDir=release
OutputBaseFilename=JARVIS-Setup
WizardStyle=modern

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"

[Files]
Source: "dist\JARVIS.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{userprograms}\JARVIS"; Filename: "{app}\JARVIS.exe"
Name: "{userdesktop}\JARVIS"; Filename: "{app}\JARVIS.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\JARVIS.exe"; Description: "Launch JARVIS"; Flags: postinstall nowait skipifsilent
