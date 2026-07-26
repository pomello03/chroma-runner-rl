"""Schermate a schermo intero: login, menu, record, pausa, game over.

La classe :class:`Screens` e` puramente presentazionale: riceve lo stato da
disegnare e lo rappresenta.  La gestione dell'input testuale del login e`
delegata alla classe di supporto :class:`LoginForm`, che mantiene i campi
digitati e reagisce agli eventi da tastiera.
"""

from __future__ import annotations

import pygame

from .. import assets, colors, config
from ..classifica import Classifica

_TEXT = (236, 240, 252)
_MUTED = (150, 158, 182)
_ACCENT = (120, 220, 255)
_TITLE_COLORS = ("red", "orange", "yellow", "green", "blue", "purple")


class LoginForm:
    """Stato e logica di input della schermata di login.

    Attributes:
        username: Testo del campo nome utente.
        password: Testo del campo password.
        active: Indice del campo attivo (0 = username, 1 = password).
        error: Messaggio di errore da mostrare (stringa vuota se assente).
    """

    def __init__(self) -> None:
        '''
            Funzione: __init__
            Inizializza un form vuoto con il campo username attivo.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self.username: str = ""
        self.password: str = ""
        self.active: int = 0
        self.error: str = ""

    def reset(self) -> None:
        '''
            Funzione: reset
            Azzera i campi mantenendo il form pronto per un nuovo tentativo.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self.username = ""
        self.password = ""
        self.active = 0
        self.error = ""

    def handle_key(self, event: pygame.event.Event) -> str | None:
        '''
            Funzione: handle_key
            Aggiorna il form in base a un evento ``KEYDOWN``.
            Parametri formali:
                pygame.event.Event event -> Evento tastiera di Pygame.
            Valore di ritorno:
                str | None -> ``"submit"`` se l'utente ha confermato (Invio), altrimenti ``None``.
        '''
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            return "submit"
        if event.key == pygame.K_TAB:
            self.active ^= 1
            return None
        if event.key in (pygame.K_UP, pygame.K_DOWN):
            self.active ^= 1
            return None
        if event.key == pygame.K_BACKSPACE:
            if self.active == 0:
                self.username = self.username[:-1]
            else:
                self.password = self.password[:-1]
            return None
        # Caratteri stampabili (lettere, cifre, simboli), lunghezza limitata.
        ch = event.unicode
        if ch and ch.isprintable() and ch not in ("\t", "\r", "\n"):
            if self.active == 0 and len(self.username) < 16:
                self.username += ch
            elif self.active == 1 and len(self.password) < 24:
                self.password += ch
        return None


class Screens:
    """Renderizza le schermate a schermo intero del gioco."""

    def __init__(self) -> None:
        '''
            Funzione: __init__
            Prepara font e sfondo condivisi dalle schermate.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self.bg = assets.make_background(seed=21)
        self.f_title = assets.font(74)
        self.f_big = assets.font(40)
        self.f_med = assets.font(26)
        self.f_small = assets.font(20)
        self.f_tiny = assets.font(16)

    # ------------------------------------------------------------------ #
    # Utilita` comuni
    # ------------------------------------------------------------------ #
    def _backdrop(self, surface: pygame.Surface) -> None:
        '''
            Funzione: _backdrop
            Disegna lo sfondo stellato comune a tutte le schermate.
            Parametri formali:
                pygame.Surface surface -> Superficie Pygame su cui comporre lo sfondo.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        surface.blit(self.bg, (0, 0))
        veil = pygame.Surface(config.WINDOW_SIZE, pygame.SRCALPHA)
        veil.fill((6, 8, 18, 120))
        surface.blit(veil, (0, 0))

    def _center(self, surface: pygame.Surface, font: pygame.font.Font, text: str,
                y: int, color: tuple[int, int, int] = _TEXT) -> None:
        '''
            Funzione: _center
            Disegna una riga di testo centrata orizzontalmente.
            Parametri formali:
                pygame.Surface surface -> Superficie di destinazione.
                pygame.font.Font font -> Font da usare.
                str text -> Testo da disegnare.
                int y -> Ordinata della riga.
                tuple[int, int, int] color -> Colore del testo.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        img = font.render(text, True, color)
        surface.blit(img, (config.WIDTH // 2 - img.get_width() // 2, y))

    def _title(self, surface: pygame.Surface, y: int) -> None:
        '''
            Funzione: _title
            Disegna il logo "CHROMA RUNNER" con lettere multicolori.
            Parametri formali:
                pygame.Surface surface -> Superficie Pygame su cui disegnare il titolo.
                int y -> Coordinata verticale del titolo.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        text = "CHROMA RUNNER"
        widths = [self.f_title.size(c)[0] for c in text]
        total = sum(widths)
        x = config.WIDTH // 2 - total // 2
        ci = 0
        for ch, w in zip(text, widths):
            if ch == " ":
                x += w
                continue
            color = colors.rgb(_TITLE_COLORS[ci % len(_TITLE_COLORS)])
            surface.blit(self.f_title.render(ch, True, color), (x, y))
            x += w
            ci += 1

    # ------------------------------------------------------------------ #
    # Schermate
    # ------------------------------------------------------------------ #
    def draw_login(self, surface: pygame.Surface, form: LoginForm, usernames: list[str]) -> None:
        '''
            Funzione: draw_login
            Disegna la schermata di autenticazione.
            Parametri formali:
                pygame.Surface surface -> Superficie di destinazione.
                LoginForm form -> Stato corrente del form di login.
                list[str] usernames -> Nomi utente disponibili (mostrati come suggerimento).
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self._backdrop(surface)
        self._title(surface, 70)
        self._center(surface, self.f_med, "ACCESSO GIOCATORE", 190, _ACCENT)

        self._input_box(surface, "UTENTE", form.username, 260, form.active == 0)
        self._input_box(surface, "PASSWORD", "*" * len(form.password), 340, form.active == 1)

        if form.error:
            self._center(surface, self.f_small, form.error, 410, (233, 69, 96))

        self._center(surface, self.f_tiny, "TAB per cambiare campo   -   INVIO per accedere", 470, _MUTED)
        self._center(surface, self.f_tiny, "Utenti disponibili: " + ", ".join(usernames), 500, _MUTED)

    def _input_box(self, surface: pygame.Surface, label: str, value: str, y: int, active: bool) -> None:
        '''
            Funzione: _input_box
            Disegna un campo di input con etichetta.
            Parametri formali:
                pygame.Surface surface -> Superficie di destinazione.
                str label -> Etichetta del campo.
                str value -> Contenuto da mostrare (gia` mascherato per le password).
                int y -> Ordinata del campo.
                bool active -> Se ``True`` il campo e` evidenziato come attivo.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        w, h = 360, 48
        x = config.WIDTH // 2 - w // 2
        surface.blit(self.f_tiny.render(label, True, _MUTED), (x, y - 22))
        box = pygame.Rect(x, y, w, h)
        pygame.draw.rect(surface, (18, 20, 34), box, border_radius=8)
        pygame.draw.rect(surface, _ACCENT if active else (60, 64, 82), box, width=2, border_radius=8)
        caret = "_" if active else ""
        surface.blit(self.f_med.render(value + caret, True, _TEXT), (x + 12, y + 8))

    def draw_menu(self, surface: pygame.Surface, username: str, best: int) -> None:
        '''
            Funzione: draw_menu
            Disegna il menu principale.
            Parametri formali:
                pygame.Surface surface -> Superficie di destinazione.
                str username -> Nome dell'utente autenticato.
                int best -> Miglior punteggio storico.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self._backdrop(surface)
        self._title(surface, 90)
        self._center(surface, self.f_med, f"Pilota: {username}", 210, _ACCENT)
        self._center(surface, self.f_small, f"Record personale del sistema: {best:06d}", 250, (255, 209, 102))

        self._center(surface, self.f_big, "INVIO  >  GIOCA", 320, _TEXT)
        self._center(surface, self.f_small, "H  >  Classifica record        ESC  >  Esci", 380, _MUTED)

        legend = [
            "A / D  o  ← →   cambio corsia",
            "W / ↑  salta box basso        S / ↓  scivola sotto box alto",
            "J  Swap colore        K  Fuse colori        P  pausa",
        ]
        for i, line in enumerate(legend):
            self._center(surface, self.f_tiny, line, 450 + i * 26, _MUTED)

    def draw_scores(self, surface: pygame.Surface, classifica: Classifica) -> None:
        '''
            Funzione: draw_scores
            Disegna il tabellone dei record (fino a 10 voci).
            Parametri formali:
                pygame.Surface surface -> Superficie di destinazione.
                Classifica classifica -> Classifica da cui leggere i record.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self._backdrop(surface)
        self._center(surface, self.f_big, "HIGH SCORE", 70, _ACCENT)
        entries = classifica.top(10)
        if not entries:
            self._center(surface, self.f_med, "Nessun record registrato", 260, _MUTED)
        else:
            y = 150
            for i, entry in enumerate(entries):
                rank = f"{i + 1:02d}"
                name = str(entry.get("name", "----"))[:12].ljust(12)
                score = int(entry.get("score", 0))
                dist = int(entry.get("distance", 0))
                color = (255, 209, 102) if i == 0 else _TEXT
                line = f"{rank}  {name}  {score:06d}  ({dist} m)"
                self._center(surface, self.f_med, line, y, color)
                y += 38
        self._center(surface, self.f_tiny, "INVIO o ESC per tornare al menu", 540, _MUTED)

    def draw_pause(self, surface: pygame.Surface) -> None:
        '''
            Funzione: draw_pause
            Disegna l'overlay di pausa sopra la scena di gioco congelata.
            Parametri formali:
                pygame.Surface surface -> Superficie Pygame gia` contenente la scena congelata.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        veil = pygame.Surface(config.WINDOW_SIZE, pygame.SRCALPHA)
        veil.fill((6, 8, 18, 170))
        surface.blit(veil, (0, 0))
        self._center(surface, self.f_title, "PAUSA", config.HEIGHT // 2 - 80, _ACCENT)
        self._center(surface, self.f_med, "P  >  riprendi        M  >  menu", config.HEIGHT // 2 + 20, _TEXT)

    def draw_game_over(self, surface: pygame.Surface, score: int, best: int,
                       rank: int, classifica: Classifica) -> None:
        '''
            Funzione: draw_game_over
            Disegna la schermata di fine partita con esito e record.
            Parametri formali:
                pygame.Surface surface -> Superficie di destinazione.
                int score -> Punteggio della partita appena conclusa.
                int best -> Miglior punteggio storico.
                int rank -> Posizione ottenuta in classifica (<= 0 se fuori dai record).
                Classifica classifica -> Classifica da mostrare.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self._backdrop(surface)
        self._center(surface, self.f_title, "GAME OVER", 70, (233, 69, 96))
        self._center(surface, self.f_big, f"Punteggio: {score:06d}", 180, _TEXT)
        self._center(surface, self.f_med, f"Record: {best:06d}", 232, (255, 209, 102))
        if 0 < rank <= 10:
            self._center(surface, self.f_med, f"Nuovo record! Posizione #{rank}", 274, (94, 214, 122))

        # Mini classifica.
        y = 330
        self._center(surface, self.f_small, "-- TOP RECORD --", y, _ACCENT)
        y += 32
        for i, entry in enumerate(classifica.top(5)):
            name = str(entry.get("name", "----"))[:12]
            line = f"{i + 1:02d}  {name}  {int(entry.get('score', 0)):06d}"
            self._center(surface, self.f_small, line, y, _TEXT)
            y += 28

        self._center(surface, self.f_tiny, "INVIO  >  rigioca        M  >  menu", 552, _MUTED)
