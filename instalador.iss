[Setup]
AppName=Gestão de Vendas
AppVersion=1.0
DefaultDirName={autopf}\GestaoDeVendas
DefaultGroupName=Gestão de Vendas
OutputDir=instalador_saida
OutputBaseFilename=Instalador_GestaoDeVendas
SetupIconFile=icone.ico
UninstallDisplayIcon={app}\GestaoDeVendas.exe
Compression=lzma
SolidCompression=yes

[Files]
Source: "dist\GestaoDeVendas\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "icone.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Gestão de Vendas"; Filename: "{app}\GestaoDeVendas.exe"; IconFilename: "{app}\icone.ico"
Name: "{autodesktop}\Gestão de Vendas"; Filename: "{app}\GestaoDeVendas.exe"; IconFilename: "{app}\icone.ico"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na Área de Trabalho"; GroupDescription: "Atalhos adicionais:"; Flags: unchecked

[Run]
Filename: "{app}\GestaoDeVendas.exe"; Description: "Abrir Gestão de Vendas"; Flags: nowait postinstall skipifsilent