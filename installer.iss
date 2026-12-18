#define AppName "SecurePass"
#define AppVersion "2.6.3"
#define AppPublisher "Samieian"
#define AppExeName "SecurePass.exe"

[Setup]
AppId={{B1E8841D-34AA-46E4-823C-CACB9D2FC14D}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={localappdata}\Programs\SecurePass
DefaultGroupName=SecurePass
OutputDir=installer-output
OutputBaseFilename=SecurePass-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupIconFile=SecurePass.ico
UninstallDisplayIcon={app}\SecurePass.ico
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
UninstallDisplayName=SecurePass
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no
SetupLogging=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Files]
Source: "dist\{#AppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "SecurePass.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\SecurePass"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\SecurePass.ico"; IconIndex: 0; WorkingDir: "{app}"; AppUserModelID: "Samieian.SecurePass.Desktop"
Name: "{autodesktop}\SecurePass"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\SecurePass.ico"; IconIndex: 0; WorkingDir: "{app}"; AppUserModelID: "Samieian.SecurePass.Desktop"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Launch SecurePass"; Flags: nowait postinstall skipifsilent
