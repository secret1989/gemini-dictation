[Setup]
AppId={{8D6B4A2E-5F1C-4C9B-9E3A-7A2D1F0B6C84}
AppName=Gemini Dictation
AppVersion=1.1.1
AppPublisher=Gemini Dictation
DefaultDirName={localappdata}\Programs\GeminiDictation
DefaultGroupName=Gemini Dictation
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=dist
OutputBaseFilename=GeminiDictation-Setup
SetupIconFile=app_icon.ico
UninstallDisplayIcon={app}\GeminiDictation.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &Desktop shortcut"; GroupDescription: "Additional icons:"; Flags: checkedonce

[Files]
Source: "dist\GeminiDictation.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "app_icon.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Gemini Dictation"; Filename: "{app}\GeminiDictation.exe"; IconFilename: "{app}\app_icon.ico"
Name: "{autodesktop}\Gemini Dictation"; Filename: "{app}\GeminiDictation.exe"; IconFilename: "{app}\app_icon.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\GeminiDictation.exe"; Description: "Launch Gemini Dictation now"; Flags: nowait postinstall skipifsilent
