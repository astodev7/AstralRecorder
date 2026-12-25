# Astral Recorder v1.4.0
Gravador e reprodutor de mouse e teclado para Windows 10/11, feito por astodev.

## Instalar, executar e compilar
1. Instale o Python 3.12+ (python.org).
2. Rode `instalar.bat` e depois `executar.bat`.
3. `compilar.bat` roda os testes e gera `dist\AstralRecorder.exe`, que dispensa Python.

Atalhos padrão: F6 grava, F7 pausa/continua, F8 para a gravação ou a reprodução, F9 reproduz, ESC interrompe. Repetições: 0 = infinito.
Dados em `%APPDATA%\AstralRecorder`. Na primeira abertura, os dados da versão anterior são copiados e os originais ficam intactos.

## Validar no seu PC
Grave e reproduza cliques, arrasto, rolagem, Ctrl+C/V e acentos; teste atalhos minimizado, ESC em loop infinito,
ícone do `.exe` e da barra de tarefas e uma gravação de 30 minutos.

## Limitações
- Programas abertos como administrador exigem o app também como administrador.
- Coordenadas absolutas: mudar resolução, escala ou monitores desalinha cliques.
- Acentos com tecla morta podem falhar; teclas de atalhos ativos não são gravadas.
- A gravação inclui senhas digitadas, em JSON sem criptografia.
- Antivírus pode alertar sobre o executável.
- Macros muito grandes podem pausar a tela ao salvar ou carregar; notificações só aparecem dentro da janela.
- Ícone recriável com `tools/make_icon.py` (requer Pillow).
