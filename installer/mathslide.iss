; 엠클래스수학과학전문학원 설치 스크립트 (Inno Setup 6) - build.ps1 로 만든다
#define AppName "엠클래스수학과학전문학원"
#define AppVersion GetDateTimeString('yyyy.mm.dd', '', '')

[Setup]
AppId={{C3A1F0D2-6B7E-4E0B-9D53-8E2B4A7F9C16}
AppName={#AppName}
AppVersion={#AppVersion}
; 올린 PDF와 필기를 프로그램 폴더에 저장하므로 관리자 권한이 필요 없는 사용자 폴더에 설치한다
DefaultDirName={localappdata}\Programs\MathSlide
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist
OutputBaseFilename=MathSlide_Setup
SetupIconFile=..\mathslide\static\icon.ico
UninstallDisplayIcon={app}\mathslide\static\icon.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "korean"; MessagesFile: "compiler:Languages\Korean.isl"

[Tasks]
Name: "desktopicon"; Description: "바탕 화면에 바로 가기 만들기"; GroupDescription: "추가 작업:"

[Files]
Source: "build\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\python\python.exe"; Parameters: """{app}\mathslide\server.py"""; WorkingDir: "{app}"; IconFilename: "{app}\mathslide\static\icon.ico"; Flags: runminimized
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\python\python.exe"; Parameters: """{app}\mathslide\server.py"""; WorkingDir: "{app}"; IconFilename: "{app}\mathslide\static\icon.ico"; Flags: runminimized; Tasks: desktopicon

[Run]
Filename: "{app}\python\python.exe"; Parameters: """{app}\mathslide\server.py"""; WorkingDir: "{app}"; Description: "지금 실행"; Flags: nowait postinstall skipifsilent runminimized

[UninstallDelete]
; 파이썬이 실행 중에 만든 캐시만 지운다. 올린 PDF와 필기(mathslide\projects)는 남긴다
Type: filesandordirs; Name: "{app}\mathslide\__pycache__"
Type: filesandordirs; Name: "{app}\python\Lib"
