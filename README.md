# Astral Recorder v1.4.0

**A simple macro recorder you can trust.**

O Astral Recorder é um gravador e reprodutor de ações do mouse e teclado para Windows 10 e Windows 11, desenvolvido por **astodev**.

Criado com o objetivo de oferecer uma alternativa simples, acessível e transparente para automatizar tarefas repetitivas.

---

## ✨ Funcionalidades

- Gravação de movimentos e cliques do mouse.
- Gravação de entradas do teclado.
- Reprodução automatizada de macros.
- Controle de velocidade e quantidade de repetições.
- Pausa, retomada e interrupção da reprodução.
- Atalhos globais configuráveis.
- Armazenamento local de macros e configurações.
- Interface intuitiva com identidade visual própria.

## 📥 Instalação e execução

### Requisitos

- Windows 10 ou Windows 11.
- Python 3.12 ou superior.
- Conexão com a internet durante a instalação das dependências.

### Como instalar

1. Baixe ou clone este repositório.
2. Extraia os arquivos, caso tenha baixado o ZIP.
3. Execute `instalar.bat`.
4. Aguarde a instalação das dependências.
5. Execute `executar.bat` para abrir o Astral Recorder.

**Importante:** é necessário executar `instalar.bat` antes da primeira utilização. Depois disso, basta abrir `executar.bat` sempre que quiser utilizar o programa, desde que o ambiente virtual permaneça intacto.

### Gerar o executável

Execute `compilar.bat` para realizar os testes e gerar o executável em:

`dist\AstralRecorder.exe`

O executável compilado não exige que o usuário tenha Python instalado.

---

## ⌨️ Atalhos padrão

| Atalho | Função |
|---|---|
| F6 | Iniciar gravação |
| F7 | Pausar ou continuar |
| F8 | Parar gravação ou reprodução |
| F9 | Iniciar reprodução |
| ESC | Interromper a operação |

**Repetições:** o valor `0` representa repetição infinita.

## 💾 Armazenamento de dados

As macros e configurações são armazenadas localmente no computador, em:

`%APPDATA%\AstralRecorder`

Na primeira abertura, os dados de versões anteriores são copiados para o novo local de armazenamento, preservando os arquivos originais.

## 🔒 Privacidade e segurança

A privacidade do usuário é importante.

- O Astral Recorder não coleta nem transmite dados pessoais ou informações de uso para servidores externos.
- As gravações e configurações são armazenadas localmente no computador.
- O programa não possui finalidade de monitoramento de terceiros.
- Os arquivos das macros são armazenados em formato JSON, sem criptografia.

### ⚠️ Cuidado com informações sensíveis

**Nunca digite senhas, dados bancários, documentos, informações pessoais ou qualquer outro conteúdo sensível enquanto a gravação estiver ativa.**

O Astral Recorder registra as entradas do teclado, incluindo o conteúdo digitado. Portanto, informações sensíveis podem acabar salvas nos arquivos das macros.

Tenha cuidado ao compartilhar, exportar ou armazenar macros gravadas.

### Alertas de antivírus

Por monitorar eventos de teclado e mouse, o Astral Recorder pode receber detecções genéricas de ferramentas de segurança, incluindo serviços como o VirusTotal.

Algumas dessas detecções podem ser falsos positivos relacionados ao comportamento de gravação do aplicativo. Entretanto, nenhum alerta deve ser ignorado automaticamente.

O código-fonte está disponível neste repositório para inspeção. Recomendamos baixar o programa exclusivamente pelas fontes oficiais.

---

## ⚖️ Política de uso

O Astral Recorder foi desenvolvido para automatizar tarefas legítimas e repetitivas, respeitando a privacidade e a segurança de outras pessoas.

Ao utilizar o programa, você concorda em:

- Utilizá-lo apenas para finalidades legítimas e autorizadas.
- Não utilizá-lo para roubo de informações, espionagem ou captura não autorizada de dados.
- Não utilizá-lo para fraudes, atividades maliciosas ou qualquer prática ilegal.
- Respeitar os termos de serviço das plataformas e aplicativos nos quais utilizar o programa.
- Assumir a responsabilidade pelas macros criadas e executadas.

**O desenvolvedor não incentiva nem se responsabiliza pelo uso malicioso ou não autorizado do software.**

## ⚙️ Limitações conhecidas

- Aplicativos executados como administrador podem exigir que o Astral Recorder também seja executado como administrador.
- A reprodução utiliza coordenadas absolutas. Alterações de resolução, escala ou disposição dos monitores podem afetar a precisão dos cliques.
- Caracteres acentuados que utilizam teclas mortas podem apresentar falhas de gravação ou reprodução.
- Algumas teclas utilizadas por atalhos globais ativos não são gravadas.
- Macros muito grandes podem causar pausas temporárias na interface durante operações de salvamento ou carregamento.
- As notificações são exibidas dentro da janela do aplicativo.

## 🧪 Testes e validação

Para verificar o funcionamento do aplicativo, recomendamos testar:

- Gravação e reprodução de cliques.
- Movimentos e arrastos do mouse.
- Rolagem.
- Combinações como `Ctrl+C` e `Ctrl+V`.
- Caracteres acentuados.
- Atalhos globais com a janela minimizada.
- Interrupção com ESC durante repetições infinitas.
- Ícone do executável e da barra de tarefas.
- Gravações prolongadas.

## 🛠️ Tecnologias

- Python 3.12+
- PySide6
- pynput
- PyInstaller

## 💬 Suporte e contato

Encontrou um problema, tem uma dúvida ou deseja sugerir alguma melhoria?

Entre em contato pelo Discord:

**Discord: astov7**

Relatos de bugs e sugestões também são bem-vindos através da seção Issues deste repositório.

---

## ✦ Sobre o projeto

O Astral Recorder é um projeto independente desenvolvido por **astodev**, com foco em simplicidade, confiabilidade e transparência.

Se você gostou do projeto, considere deixar uma ⭐ no repositório.

**Feito por astodev.**
