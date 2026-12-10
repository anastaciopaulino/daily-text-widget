# daily-text-widget

Widget de desktop, feito em Python/Tkinter, que mostra o **texto do dia** da
[Biblioteca On-line da Torre de Vigia](https://wol.jw.org/pt/wol/h/r5/lp-t).

![status](https://img.shields.io/badge/python-3.10%2B-blue) ![license](https://img.shields.io/badge/license-MIT-green)

## Funcionalidades

- Janela sem moldura, ligeiramente transparente, que se **arrasta** pelo ecrã e
  ajusta a altura ao tamanho do texto.
- **Botão de "lido"** (círculo com visto, no canto da janela):
  - *por ler* → a janela fica **sempre por cima** das outras;
  - *lido* → a janela passa a comportar-se como um widget normal, que as outras
    janelas podem cobrir.
  - O estado é guardado por dia: no dia seguinte volta a "por ler".
- Menu com o botão direito: **Atualizar**, **Marcar como lido/não lido** e **Fechar**.
- **Cache em disco**: só faz um pedido ao site por dia e continua a mostrar o
  último texto guardado quando estás sem internet.
- Atualiza sozinho quando o dia muda.
- Modo terminal (`--print`), útil para testar e para usar sem interface gráfica.

## Requisitos

- Python 3.10 ou superior
- Tkinter (já vem com o Python no Windows e no macOS; no Linux:
  `sudo apt install python3-tk`)

## Instalação

```bash
git clone https://github.com/anastaciopaulino/daily-text-widget.git
cd daily-text-widget
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e .
```

## Utilização

```bash
daily-text-widget              # abre o widget
daily-text-widget --print      # mostra o texto no terminal
daily-text-widget --refresh    # ignora o cache e vai buscar ao site
daily-text-widget --inspect    # lista caracteres especiais do texto (diagnóstico)
daily-text-widget -v           # mensagens de diagnóstico
python -m daily_text_widget    # equivalente ao primeiro comando
```

### Arrancar com o sistema

- **Windows:** cria um atalho para `pythonw -m daily_text_widget` na pasta
  `shell:startup`.
- **Linux:** cria um ficheiro `.desktop` em `~/.config/autostart/` com
  `Exec=/caminho/para/.venv/bin/daily-text-widget`.
- **macOS:** Definições → Geral → Itens de Início de Sessão.

## Como funciona

```
src/daily_text_widget/
├── __main__.py   # linha de comandos e ponto de entrada
├── config.py     # URL, caminhos, cores e tamanhos
├── models.py     # DailyText (dataclass)
├── scraper.py    # pedido HTTP + extração do HTML (BeautifulSoup)
├── text_utils.py # limpeza de caracteres e diagnóstico
├── cache.py      # cache JSON em disco
├── state.py      # estado "lido hoje" (ReadTracker)
├── jsonio.py     # escrita atómica de JSON
├── service.py    # decide entre cache e rede
├── ui.py         # janela Tkinter e botão de "lido"
└── errors.py     # NetworkError, ParseError
```

O fluxo é: `ui` → `service` → (`cache` ou `scraper`). A interface não sabe de
onde vêm os dados e o scraper não sabe nada de cache ou de janelas, por isso
cada camada pode ser testada isoladamente.

A página do site mostra vários dias seguidos. O scraper procura o título com a
data pedida (ex.: "10 de dezembro") e lê os parágrafos até ao fim do bloco
desse dia.

> Se o site mudar o HTML e aparecer "O HTML do site pode ter mudado", a função
> a ajustar é `parse_daily_text` em `scraper.py`.

## Problemas com símbolos ou fontes

O texto passa por uma limpeza (`text_utils.normalize_text`) que remove caracteres
invisíveis e de uso privado e troca espaços especiais por espaços normais. O
widget também escolhe a primeira fonte instalada de `FONT_PREFERENCES`
(`config.py`).

Se ainda vires símbolos estranhos no lugar de aspas ou outros sinais:

1. Corre `daily-text-widget --inspect` para ver os códigos Unicode exatos.
2. Instala uma fonte com boa cobertura Unicode (ex.: Noto Sans ou DejaVu Sans).
3. Como último recurso, põe `ASCII_QUOTES = True` em `config.py`.

## Desenvolvimento

```bash
pip install -e ".[dev]"
pytest                  # testes (não precisam de internet)
ruff check . && ruff format .
```

Os testes usam uma página de exemplo em `tests/fixtures/` com texto fictício.
A interface gráfica não tem testes automáticos.

## Aviso

Este é um projeto pessoal e **não tem qualquer afiliação** com a Watch Tower
Bible and Tract Society of Pennsylvania. O conteúdo exibido pertence aos seus
detentores; este repositório contém apenas o código e **não inclui nem
redistribui** os textos. Usa o widget com moderação: ele faz no máximo um pedido
por dia graças ao cache. Consulta os termos de uso do site.

## Licença

[MIT](LICENSE) — vale apenas para o código.
