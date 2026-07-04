# pisca-foto

App que roda invisível no Windows e, em intervalos aleatórios, pisca uma imagem
aleatória em tela cheia. Projeto de arte cibernética. Controlado por um ícone
discreto na bandeja (ON/OFF).

## Instalar (a partir do código)

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Rodar

- Silencioso (sem console): dê dois cliques em `run.vbs`.
- Ou: `pythonw -m pisca_foto`

## Configurar

Edite `config.ini` (criado automaticamente ao lado do app na primeira execução):

```ini
[pisca]
pasta_imagens     = imagens
intervalo_min_seg = 300      ; 5 min
intervalo_max_seg = 1800     ; 30 min
duracao_flash_ms  = 200      ; tempo que a imagem fica na tela
iniciar_ativo     = true     ; comeca em ON ou OFF
ajuste            = fit      ; fit | stretch | center
```

Coloque as imagens na pasta `imagens/` (ou use "Abrir pasta de imagens" no
menu da bandeja). Formatos: png, jpg, jpeg, bmp, gif, webp. Depois de mexer na
pasta ou no `config.ini`, use "Recarregar imagens e config".

## Menu da bandeja

Status ON/OFF · Ativar/Pausar · Piscar agora · Abrir pasta de imagens ·
Recarregar imagens e config · Iniciar com o Windows · Sair.

## Gerar o .exe (PyInstaller)

```bash
pip install pyinstaller
pyinstaller --noconfirm --windowed --onefile --name pisca-foto pisca_foto/__main__.py
```

O executável fica em `dist/pisca-foto.exe`. Coloque ao lado dele a pasta
`imagens/` e (opcional) um `config.ini`; se não houver `config.ini`, ele é
criado com os defaults na primeira execução. `--windowed` garante que não
aparece console.

## Iniciar com o Windows

Use "Iniciar com o Windows" no menu da bandeja. Ele cria/remove um
`pisca-foto.bat` na pasta de Inicialização do usuário
(`shell:startup`) que lança o app ao logar.

## Logs

Erros e eventos ficam em `pisca-foto.log`, ao lado do app. Nada aparece em
janela/popup.
