# pisca-foto — Design

**Data:** 2026-07-02
**Status:** Aprovado (design)

## Contexto

Aplicação Python para uso principalmente no Windows, parte de um projeto de
arte cibernética. Objetivo: rodar de forma "invisível" em background e,
esporadicamente, em intervalos aleatórios configuráveis, dar um *flash
subliminar em tela cheia* de uma imagem aleatória tirada de uma pasta.

O único elemento visível durante a execução é um ícone discreto na bandeja do
sistema (system tray), que mostra o estado (ON/OFF) e permite controlar o app.

## Requisitos

1. Roda em background sem janela e sem console visível.
2. Ícone na bandeja mostrando status (Rodando/Pausado) e permitindo alternar.
3. Flash subliminar: imagem em tela cheia por um tempo curto configurável,
   depois some.
4. Intervalo entre flashes: aleatório dentro de uma faixa `[min, max]`
   configurável.
5. A cada flash, mostra UMA imagem sorteada aleatoriamente da pasta.
6. Pasta dedicada para as imagens; gerenciamento (adicionar/remover/trocar)
   feito pelo Explorer do Windows, com atalhos no menu da bandeja para abrir a
   pasta e recarregar a lista.
7. Arquivo de configuração simples (`config.ini`) editável à mão.
8. Empacotamento como `.exe` único (PyInstaller) e opção de início automático
   com o Windows.

Fora de escopo: editor de imagens embutido; seleção de múltiplos monitores;
sequências de várias imagens por flash; transições/fade.

## Arquitetura

Ponto técnico central: evitar conflito entre o loop de eventos da interface
gráfica e o loop do ícone de bandeja.

- **Thread principal → tkinter.** Uma janela-raiz escondida (`root.withdraw()`)
  governa todo o agendamento via `root.after()` e é a única a desenhar na tela.
  Isso garante que toda operação gráfica ocorre numa única thread (tkinter não é
  thread-safe).
- **Thread secundária (daemon) → pystray.** O ícone da bandeja roda em thread
  separada. Os itens de menu apenas alteram estado compartilhado ou agendam uma
  ação na thread do tkinter via `root.after_idle()` — nunca desenham
  diretamente.
- **Flash.** Uma janela `Toplevel` borderless (`overrideredirect(True)`),
  `topmost`, em tela cheia, fundo preto, com a imagem centralizada preservando
  proporção (modo `fit`). Fica visível por `duracao_flash_ms` e é destruída.
  Como é `overrideredirect`, não aparece na barra de tarefas.

### Comunicação entre threads

- `AppState` (objeto compartilhado): flag `enabled` (ON/OFF) e referências
  necessárias (config, pool de imagens, root do tkinter).
- Toggle na bandeja → atualiza `enabled` e usa `root.after_idle()` para
  reagendar ou cancelar o próximo flash na thread do tkinter.
- "Piscar agora" e "Recarregar" também são despachados via `root.after_idle()`.

## Componentes

| Arquivo | Responsabilidade |
|---|---|
| `config.py` | Ler/validar `config.ini` com defaults; expor objeto de config tipado. |
| `image_pool.py` | Listar imagens da pasta (extensões suportadas), sortear uma aleatória, recarregar. |
| `flasher.py` | Criar/exibir/destruir a janela de flash (tkinter + Pillow); aplicar modo de ajuste. |
| `scheduler.py` | Sortear próximo intervalo em `[min,max]` e reagendar via `root.after`; cancelar quando OFF. |
| `tray.py` | Ícone da bandeja: status ON/OFF, toggle, "piscar agora", abrir pasta, recarregar, sair. |
| `main.py` | Amarra tudo: cria root tkinter escondido, inicia thread da bandeja, entra no mainloop. |
| `autostart.py` | Registrar/remover início automático no Windows (atalho na pasta Startup). |

## Formato do `config.ini`

```ini
[pisca]
pasta_imagens     = imagens
intervalo_min_seg = 300      ; 5 min
intervalo_max_seg = 1800     ; 30 min
duracao_flash_ms  = 200      ; tempo que a imagem fica na tela
iniciar_ativo     = true     ; começa em ON ou OFF
ajuste            = fit      ; fit (mantém proporção) | stretch | center
```

Validação: se o arquivo não existir, cria com defaults. Valores inválidos caem
no default e são logados. Garante `intervalo_min_seg <= intervalo_max_seg`.

## Menu da bandeja

- **Status: ● Rodando (ON) / ○ Pausado (OFF)** — item informativo no topo.
- **Ativar / Pausar** — toggle do estado.
- **Piscar agora** — dispara um flash imediato (teste/performance).
- **Abrir pasta de imagens** — abre a pasta no Explorer.
- **Recarregar imagens e config** — relê `config.ini` e a lista de imagens.
- **Iniciar com o Windows** — item marcável (liga/desliga autostart).
- **Sair** — encerra o app.

## Tratamento de erros

- Pasta sem imagens → não pisca; ícone continua ON mas ocioso; sem crash.
- Falha ao abrir uma imagem específica → pula, registra em `pisca-foto.log`,
  sem popup.
- Config inválido → usa defaults e loga.
- Log discreto em arquivo (`pisca-foto.log`), nunca em janela.

## Empacotamento e execução

- Python 3, dependências: `Pillow`, `pystray`.
- Execução silenciosa via `pythonw.exe`; incluir launcher `.bat`/`.vbs`.
- `.exe` único via **PyInstaller** (modo `--windowed --onefile`), com a pasta
  `imagens/` e o `config.ini` ao lado do executável (não embutidos, para
  permitir edição pelo usuário).
- **Autostart**: cria um atalho na pasta `shell:startup` do usuário apontando
  para o `.exe` (ou para o launcher). Controlável pelo menu da bandeja.

## Estratégia de testes

Como boa parte depende de GUI/SO Windows, focar testes nas partes puras:

- `config.py`: parsing, defaults, validação de faixa e valores inválidos.
- `image_pool.py`: filtragem por extensão, sorteio, comportamento com pasta
  vazia, recarga após mudança de arquivos.
- `scheduler.py`: cálculo do próximo intervalo dentro de `[min,max]` (injetar
  fonte de aleatoriedade), lógica de cancelamento/reagendamento.

Partes de GUI (`flasher`, `tray`) e integração final serão validadas
manualmente no Windows.
