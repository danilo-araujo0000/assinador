# Assinador de PDF

Aplicativo desktop para Windows que permite desenhar uma assinatura e inseri-la visualmente em um PDF. O aplicativo grava a assinatura como imagem; não aplica uma assinatura digital com certificado.

## Executar pelo código-fonte

Com Python 3 e Tkinter disponíveis no Windows, abra o terminal na pasta do repositório:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Para um primeiro teste, use uma cópia de um PDF sem dados reais:

1. Clique em **Adicionar Arquivos**, escolha o PDF e clique em **Iniciar assinatura**.
2. Marque a área da assinatura na página, desenhe e confirme.
3. Clique em **Salvar**. Confira a pasta de salvamento configurada, ou selecione um destino quando o aplicativo solicitar.
4. Reabra a saída em um leitor de PDF para conferir a página e a posição da imagem.

## Onde fica o PDF assinado

Em **Configurações → Pasta de Salvamento Padrão**, escolha uma pasta diferente da que contém os originais. Se essa pasta existir, o botão **Salvar** grava o resultado nela com o mesmo nome do PDF de entrada. Se a pasta não estiver configurada ou não existir, o aplicativo pede um destino.

**Para manter o original, não salve no mesmo caminho.** Um PDF já existente no destino também pode ser substituído. Para guardar várias cópias, escolha nomes diferentes na janela de salvamento.

## Gerar os executáveis

No Windows, com as dependências instaladas, o [`build.bat`](build.bat) usa o PyInstaller para empacotar `main.py` e o utilitário de monitor. A saída esperada fica em `dist\AssinadorPDF\`.

**Antes de rodar o build, preserve qualquer artefato que queira guardar:** o script apaga as pastas `build` e `dist` antes de empacotar novamente. Consulte a [nota do MonitorSwitcher](IMPORTANTE_MonitorSwitcher.txt) se for usar a troca automática de perfil de tela.
