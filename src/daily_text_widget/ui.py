"""
Interface gráfica (Tkinter): janela sem moldura, arrastável, com o texto do dia.
"""

from __future__ import annotations

import logging
import queue
import threading
import tkinter as tk
import tkinter.font as tkfont
from collections.abc import Callable
from datetime import date

from . import config
from .errors import DailyTextError
from .models import DailyText
from .service import DailyTextService
from .state import ReadTracker

log = logging.getLogger(__name__)


def pick_font_family(root: tk.Misc) -> str:
    """Fonte forçada (se existir) ou a primeira de `FONT_PREFERENCES` instalada."""
    installed = {name.lower(): name for name in tkfont.families(root)}
    forced = [config.FONT_OVERRIDE] if config.FONT_OVERRIDE else []
    for candidate in (*forced, *config.FONT_PREFERENCES):
        if candidate.lower() in installed:
            return installed[candidate.lower()]
    return tkfont.nametofont("TkDefaultFont", root=root).actual("family")


class CheckButton(tk.Canvas):
    """Botão redondo com um visto, desenhado em vetores (não depende de glifos da fonte).

    Círculo vazio = por ler; círculo verde preenchido = lido.
    """

    SIZE = 28

    def __init__(self, master: tk.Misc, command: Callable[[], None]) -> None:
        super().__init__(
            master,
            width=self.SIZE,
            height=self.SIZE,
            bg=config.COLOR_BG,
            highlightthickness=0,
            cursor="hand2",
        )
        self._command = command
        self._checked = False
        self._hover = False
        self.bind("<Enter>", lambda _e: self._set_hover(True))
        self.bind("<Leave>", lambda _e: self._set_hover(False))
        self.bind("<ButtonRelease-1>", lambda _e: self._command())
        self._draw()

    def set_checked(self, checked: bool) -> None:
        self._checked = checked
        self._draw()

    def _set_hover(self, hover: bool) -> None:
        self._hover = hover
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        pad, size = 3, self.SIZE
        if self._checked:
            self.create_oval(
                pad, pad, size - pad, size - pad, fill=config.COLOR_SUCCESS, outline=""
            )
            tick = config.COLOR_BG
        else:
            tick = config.COLOR_SUCCESS if self._hover else config.COLOR_MUTED
            self.create_oval(pad, pad, size - pad, size - pad, outline=tick, width=2)
        self.create_line(
            9, 14.5, 12.5, 18, 19.5, 10.5,
            fill=tick, width=2.4, capstyle="round", joinstyle="round",
        )  # fmt: skip


class DailyTextWindow(tk.Tk):
    def __init__(
        self,
        service: DailyTextService,
        tracker: ReadTracker,
        force_first_load: bool = False,
    ) -> None:
        super().__init__()
        self._service = service
        self._tracker = tracker
        self._results: queue.Queue[tuple[str, object]] = queue.Queue()
        self._loading = False
        self._shown_day = date.today()
        self._read = tracker.is_read(self._shown_day)
        self._drag_offset = (0, 0)
        self._unmanaged = False  # True se a janela ignora o gestor de janelas (override-redirect)

        self._setup_window()
        self._setup_widgets()
        self._setup_menu()
        self._update_read_ui()

        self.refresh(force=force_first_load)
        self.after(config.QUEUE_POLL_MS, self._poll_results)
        self.after(config.DAY_CHECK_MS, self._check_new_day)
        self.after(config.KEEP_ON_TOP_MS, self._keep_on_top)

    # ---------------------------------------------------------------- setup
    def _setup_window(self) -> None:
        self.title("Texto do dia")
        self._make_frameless()
        self.attributes("-alpha", config.WINDOW_ALPHA)
        self.configure(bg=config.COLOR_BG)
        x = self.winfo_screenwidth() - config.WINDOW_WIDTH - config.WINDOW_MARGIN
        y = config.WINDOW_MARGIN * 2
        self.geometry(f"{config.WINDOW_WIDTH}x{config.WINDOW_MIN_HEIGHT}+{x}+{y}")

    def _make_frameless(self) -> None:
        """Remove a barra de título.

        - Windows/macOS: override-redirect (a janela sai do controlo do sistema).
        - Linux: janela gerida pelo gestor de janelas, do tipo "splash" (sem moldura). Assim
          o gestor aplica a ordem normal das janelas e respeita o "sempre por cima".
          Uma janela override-redirect fica fora dessa ordem e, em muitos ambientes de
          trabalho, não pode ser coberta por outras.
        """
        if not config.USE_OVERRIDE_REDIRECT:
            try:
                self.attributes("-type", "splash")
                return
            except tk.TclError:
                log.warning('Tipo de janela "splash" indisponível; a usar override-redirect.')
        self.overrideredirect(True)
        self._unmanaged = True

    def _setup_widgets(self) -> None:
        family = pick_font_family(self)
        log.debug("Fonte escolhida: %s", family)

        self._header = tk.Frame(self, bg=config.COLOR_BG)
        self._header.pack(fill="x", padx=20, pady=(16, 10))
        self._heading = tk.Label(
            self._header,
            bg=config.COLOR_BG,
            fg=config.COLOR_HEADING,
            font=(family, 13, "bold"),
            anchor="w",
            justify="left",
        )
        self._heading.pack(side="left", fill="x", expand=True)
        self._check = CheckButton(self._header, command=self._toggle_read)
        self._check.pack(side="right", padx=(10, 0))

        self._divider = tk.Frame(self, bg=config.COLOR_DIVIDER, height=1)
        self._divider.pack(fill="x", padx=20)

        self._text = tk.Text(
            self,
            bg=config.COLOR_BG,
            fg=config.COLOR_BODY,
            bd=0,
            highlightthickness=0,
            wrap="word",
            padx=20,
            pady=14,
            cursor="arrow",
            font=(family, 11),
            spacing2=5,  # espaço entre linhas do mesmo parágrafo
            spacing3=12,  # espaço depois de cada parágrafo
        )
        self._text.pack(fill="both", expand=True)
        self._text.tag_configure(
            "scripture", foreground=config.COLOR_SCRIPTURE, font=(family, 12, "italic")
        )
        self._text.tag_configure("commentary", foreground=config.COLOR_BODY)

        for widget in (self, self._header, self._heading, self._divider, self._text):
            widget.bind("<ButtonPress-1>", self._on_drag_start)
            widget.bind("<B1-Motion>", self._on_drag)
            widget.bind("<Button-3>", self._show_menu)  # botão direito
            widget.bind("<Button-2>", self._show_menu)  # macOS

    def _setup_menu(self) -> None:
        self._menu = tk.Menu(self, tearoff=0)
        self._menu.add_command(label="Atualizar", command=lambda: self.refresh(force=True))
        self._menu.add_command(
            label="", command=self._toggle_read
        )  # texto definido em _update_read_ui
        self._menu.add_separator()
        self._menu.add_command(label="Fechar", command=self.destroy)

    # --------------------------------------------------------------- eventos
    def _on_drag_start(self, event: tk.Event) -> str:
        self._drag_offset = (event.x_root - self.winfo_x(), event.y_root - self.winfo_y())
        return "break"  # evita seleção de texto

    def _on_drag(self, event: tk.Event) -> str:
        dx, dy = self._drag_offset
        self.geometry(f"+{event.x_root - dx}+{event.y_root - dy}")
        return "break"

    def _show_menu(self, event: tk.Event) -> None:
        self._menu.tk_popup(event.x_root, event.y_root)

    # ------------------------------------------------- lido / por ler + camadas
    def _toggle_read(self) -> None:
        self._read = not self._read
        if self._read:
            self._tracker.mark_read(self._shown_day)
        else:
            self._tracker.mark_unread()
        self._update_read_ui()

    def _update_read_ui(self) -> None:
        """Sincroniza botão, menu e camada da janela com o estado lido/por ler."""
        self._check.set_checked(self._read)
        label = "Marcar como não lido" if self._read else "Marcar como lido"
        self._menu.entryconfigure(1, label=label)
        self._apply_layering()

    def _apply_layering(self) -> None:
        """Por ler: sempre por cima de tudo. Lido: janela normal, que outras podem cobrir.

        Marcar como lido só retira o "sempre por cima"; a janela não é enviada para o fundo.
        """
        try:
            self.attributes("-topmost", not self._read)
        except tk.TclError:  # alguns gestores de janelas não suportam
            log.debug("topmost não suportado")
        if not self._read:
            self.lift()

    def _keep_on_top(self) -> None:
        # Só necessário em janelas override-redirect, que o gestor de janelas não controla.
        if self._unmanaged and not self._read:
            self.lift()
        self.after(config.KEEP_ON_TOP_MS, self._keep_on_top)

    # ----------------------------------------------------------------- dados
    def refresh(self, force: bool = False) -> None:
        """Pede o texto de hoje numa thread, para não bloquear a janela."""
        if self._loading:
            return
        self._loading = True
        self._shown_day = date.today()
        self._render("Texto do dia", commentary="A carregar…")
        threading.Thread(target=self._worker, args=(self._shown_day, force), daemon=True).start()

    def _worker(self, day: date, force: bool) -> None:
        try:
            self._results.put(("ok", self._service.get(day, force=force)))
        except DailyTextError as exc:
            self._results.put(("error", str(exc)))
        except Exception as exc:  # noqa: BLE001 - a thread nunca deve morrer em silêncio
            log.exception("Erro inesperado")
            self._results.put(("error", f"Erro inesperado: {exc}"))

    def _poll_results(self) -> None:
        try:
            kind, payload = self._results.get_nowait()
        except queue.Empty:
            pass
        else:
            self._loading = False
            if kind == "ok":
                self._show_text(payload)  # type: ignore[arg-type]
            else:
                self._render("Não foi possível carregar", commentary=str(payload))
        self.after(config.QUEUE_POLL_MS, self._poll_results)

    def _show_text(self, text: DailyText) -> None:
        # O estado "lido" é por dia: se o dia mudou, volta a "por ler".
        self._read = self._tracker.is_read(text.day)
        self._update_read_ui()
        self._render(text.heading, text.scripture, text.commentary)

    def _check_new_day(self) -> None:
        if date.today() != self._shown_day:
            self.refresh()
        self.after(config.DAY_CHECK_MS, self._check_new_day)

    # ------------------------------------------------------------ apresentação
    def _render(self, heading: str, scripture: str = "", commentary: str = "") -> None:
        self._heading.config(text=heading)
        self._text.config(state="normal")
        self._text.delete("1.0", "end")
        if scripture:
            self._text.insert("end", scripture, "scripture")
        if commentary:
            if scripture:
                self._text.insert("end", "\n")
            self._text.insert("end", commentary.replace("\n\n", "\n"), "commentary")
        self._text.config(state="disabled")
        self.after_idle(self._fit_height)

    def _fit_height(self) -> None:
        """Ajusta a altura da janela ao conteúdo (com scroll se passar do máximo)."""
        self.update_idletasks()
        counted = self._text.count("1.0", "end-1c", "ypixels")
        content = counted[0] if counted else 0
        text_chrome = 2 * 14  # pady do Text
        fixed = self._header.winfo_reqheight() + 26 + 1  # cabeçalho + margens + divisória
        wanted = content + text_chrome + fixed + 4
        limit = int(self.winfo_screenheight() * config.WINDOW_MAX_HEIGHT_RATIO)
        height = max(config.WINDOW_MIN_HEIGHT, min(wanted, limit))
        self.geometry(f"{config.WINDOW_WIDTH}x{height}")


def run(service: DailyTextService, tracker: ReadTracker, force_first_load: bool = False) -> None:
    DailyTextWindow(service, tracker, force_first_load).mainloop()
