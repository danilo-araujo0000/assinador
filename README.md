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

## Marcar rapidamente a área de assinatura

- Dê um clique duplo sobre uma região livre da página para criar uma caixa de tamanho padrão, centralizada no ponto clicado. O contorno vermelho tracejado indica a área selecionada; clique em **Assinar** para abrir o desenho.
- Em **Configurações → Tamanho Padrão da Caixa**, informe a largura (50 a 1000) e depois a altura (20 a 1000). A alteração só é salva após confirmar as duas medidas.
- Para escolher uma área de outro tamanho, arraste o mouse sobre a página antes de clicar em **Assinar**. Confira se a caixa está inteiramente dentro da página e não cobre texto importante.

Se já houver uma assinatura no ponto clicado, o clique duplo seleciona essa imagem em vez de criar uma nova área.

## Ajustar a aparência da assinatura

Antes de iniciar o desenho, use o menu **Configurações**:

- **Espessura da Caneta:** de 1 a 20, para controlar a largura do traço.
- **Nível de Suavização:** de 1 (sem suavização) a 5 (máxima).
- **Cor da Assinatura:** preto ou azul.

Esses ajustes são usados ao abrir a próxima área de desenho. Durante o desenho, **Limpar (F6)** apaga o traço atual para refazê-lo; **Cancelar** fecha a área sem inserir a assinatura. Use **Confirmar** para inserir a imagem na área marcada e depois salve o PDF. Confira o resultado em uma cópia de teste antes de usar documentos reais.

## Corrigir uma assinatura antes de salvar

- Dê um clique duplo sobre a imagem da assinatura já inserida para selecioná-la. Um contorno azul com quatro alças nos cantos indica a seleção.
- Para reposicioná-la, arraste a imagem selecionada. Para alterar seu tamanho, arraste uma das alças azuis. A largura e a altura podem mudar independentemente; confira a proporção do traço.
- Para remover a assinatura selecionada, pressione **Delete**. Se precisar refazer o desenho, marque novamente a área e clique em **Assinar**.

Essas correções valem para as imagens inseridas na sessão, antes do salvamento. Para evitar alterações acidentais, confira a página e os limites da área escolhida e salve uma nova cópia do PDF.

## Onde fica o PDF assinado

Em **Configurações → Pasta de Salvamento Padrão**, escolha uma pasta diferente da que contém os originais. Se essa pasta existir, o botão **Salvar** grava o resultado nela com o mesmo nome do PDF de entrada. Se a pasta não estiver configurada ou não existir, o aplicativo pede um destino.

**Para manter o original, não salve no mesmo caminho.** Um PDF já existente no destino também pode ser substituído. Para guardar várias cópias, escolha nomes diferentes na janela de salvamento.

## Trabalhar com vários PDFs

É possível adicionar mais de um PDF na tela inicial. Na tela de assinatura, as setas ao lado do nome do arquivo alternam entre os documentos; o contador indica qual está aberto. As assinaturas inseridas permanecem associadas a cada documento durante a sessão.

- **Salvar** gera somente o PDF atualmente aberto. Para salvar todos separadamente, navegue até cada arquivo e salve um por vez. Confira os nomes de destino, especialmente se os originais tiverem o mesmo nome em pastas diferentes.
- **Imprimir** reúne todos os PDFs carregados, na ordem da lista inicial, incluindo as assinaturas inseridas na sessão. O aplicativo envia um PDF temporário à impressão (ou o abre para impressão manual, se necessário) e retorna à tela inicial. Essa ação não substitui o salvamento dos arquivos individuais.
- Antes de clicar em **Fechar** ou **Imprimir**, salve cada documento que precisar conservar.

## Gerar os executáveis

No Windows, com as dependências instaladas, o [`build.bat`](build.bat) usa o PyInstaller para empacotar `main.py` e o utilitário de monitor. A saída esperada fica em `dist\AssinadorPDF\`.

**Antes de rodar o build, preserve qualquer artefato que queira guardar:** o script apaga as pastas `build` e `dist` antes de empacotar novamente. Consulte a [nota do MonitorSwitcher](IMPORTANTE_MonitorSwitcher.txt) se for usar a troca automática de perfil de tela.
