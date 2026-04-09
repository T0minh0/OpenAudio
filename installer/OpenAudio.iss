; Inno Setup Script for OpenAudio Transcriber
; Requires Inno Setup 6

[Setup]
AppId={{E8A3F1B2-7C4D-4E5F-9A6B-1D2E3F4A5B6C}
AppName=OpenAudio Transcriber
AppVersion=1.0.0
AppVerName=OpenAudio Transcriber 1.0.0
AppPublisher=OpenAudio
DefaultDirName={autopf}\OpenAudio Transcriber
DefaultGroupName=OpenAudio Transcriber
DisableProgramGroupPage=yes
OutputDir=..\build\installer
OutputBaseFilename=OpenAudio-Setup-1.0.0
SetupIconFile=..\resources\icon.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\OpenAudio.exe
PrivilegesRequired=admin
LicenseFile=
MinVersion=10.0

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\OpenAudio\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\OpenAudio Transcriber"; Filename: "{app}\OpenAudio.exe"
Name: "{group}\Uninstall OpenAudio Transcriber"; Filename: "{uninstallexe}"
Name: "{autodesktop}\OpenAudio Transcriber"; Filename: "{app}\OpenAudio.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\OpenAudio.exe"; Description: "{cm:LaunchProgram,OpenAudio Transcriber}"; Flags: nowait postinstall skipifsilent
