"""Heads-Up Display (HUD) mostrato durante la partita.

La classe :class:`HUD` disegna tutte le informazioni sovrimpresse al gioco:
punteggio e record, vite residue, livello di difficolta`, barra del power-up,
il pannello cromatico (colore corrente, inventario, pulsanti Swap/Fuse) e
l'indicatore del prossimo gate.  Non contiene logica di gioco: legge lo stato
di :class:`~chroma_runner.entities.player.Player` e
:class:`~chroma_runner.world.track.Track` e lo rappresenta.
"""

from __future__ import annotations

import pygame

from .. import assets, colors, config, difficulty
from ..entities.player import Player
from ..world.track import Track

_TEXT = (236, 240, 252)
_MUTED = (150, 158, 182)
_PANEL = (18, 20, 34)


class HUD:
    """Disegna l'interfaccia sovrimpressa durante il gioco."""

    def __init__(self) -> None:
        '''
            Funzione: __init__
            Prepara i font riutilizzati dalla HUD.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self.f_small = assets.font(18)
        self.f_med = assets.font(24)
        self.f_big = assets.font(40)
        self.f_label = assets.font(15)

    def draw(self, surface: pygame.Surface, player: Player, track: Track, best: int) -> None:
        '''
            Funzione: draw
            Disegna l'intera HUD.
            Parametri formali:
                pygame.Surface surface -> Superficie di destinazione.
                Player player -> Avatar del giocatore.
                Track track -> Stato del mondo (punteggio, livello, gate).
                int best -> Miglior punteggio storico da mostrare.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self._draw_score(surface, track.score, best)
        self._draw_level(surface, track.distance)
        self._draw_lives(surface, player)
        self._draw_powerup(surface, player)
        self._draw_color_panel(surface, player)
        self._draw_next_gate(surface, player, track)

    # ------------------------------------------------------------------ #
    # Sezioni della HUD
    # ------------------------------------------------------------------ #
    def _draw_score(self, surface: pygame.Surface, score: int, best: int) -> None:
        '''
            Funzione: _draw_score
            Disegna punteggio corrente (a sinistra) e record (a destra).
            Parametri formali:
                pygame.Surface surface -> Superficie Pygame di destinazione.
                int score -> Punteggio della partita in corso.
                int best -> Miglior punteggio persistito.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self._label(surface, "SCORE", (24, 16), _MUTED)
        surface.blit(self.f_big.render(f"{score:06d}", True, _TEXT), (24, 34))
        best_txt = self.f_med.render(f"BEST {best:06d}", True, (255, 209, 102))
        surface.blit(best_txt, (config.WIDTH - best_txt.get_width() - 24, 20))

    def _draw_level(self, surface: pygame.Surface, distance: float) -> None:
        '''
            Funzione: _draw_level
            Disegna il livello di difficolta` corrente al centro in alto.
            Parametri formali:
                pygame.Surface surface -> Superficie Pygame di destinazione.
                float distance -> Distanza usata per ricavare livello e nome.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        level = difficulty.level_for(distance)
        name = difficulty.level_name(distance)
        txt = self.f_small.render(f"LV.{level}  {name}", True, (120, 220, 255))
        surface.blit(txt, (config.WIDTH // 2 - txt.get_width() // 2, 22))

    def _draw_lives(self, surface: pygame.Surface, player: Player) -> None:
        '''
            Funzione: _draw_lives
            Disegna le vite residue come una fila di batterie.
            Parametri formali:
                pygame.Surface surface -> Superficie Pygame di destinazione.
                Player player -> Giocatore da cui leggere le vite residue.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self._label(surface, "LIVES", (24, 84), _MUTED)
        for i in range(config.START_LIVES):
            x = 24 + i * 34
            y = 104
            body = pygame.Rect(x, y, 26, 14)
            alive = i < player.lives
            pygame.draw.rect(surface, (40, 44, 60), body, border_radius=3)
            if alive:
                pygame.draw.rect(surface, (94, 214, 122), body.inflate(-4, -4), border_radius=2)
            pygame.draw.rect(surface, (12, 14, 22), body, width=2, border_radius=3)
            pygame.draw.rect(surface, (40, 44, 60), (x + 26, y + 4, 4, 6))  # polo +

    def _draw_powerup(self, surface: pygame.Surface, player: Player) -> None:
        '''
            Funzione: _draw_powerup
            Disegna la barra di carica del power-up (scudo).
            Parametri formali:
                pygame.Surface surface -> Superficie Pygame di destinazione.
                Player player -> Giocatore da cui leggere carica e timer dello scudo.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        x = config.WIDTH - 224
        y = 62
        self._label(surface, "POWER-UP", (x, y - 18), _MUTED)
        bar = pygame.Rect(x, y, 200, 16)
        pygame.draw.rect(surface, (40, 44, 60), bar, border_radius=4)
        frac = player.powerup_charge / config.POWERUP_CHARGE_MAX
        if player.shield_active:
            pygame.draw.rect(surface, (120, 210, 255), bar.inflate(-4, -4), border_radius=3)
            s = self.f_small.render("SHIELD!", True, (12, 14, 22))
            surface.blit(s, (bar.centerx - s.get_width() // 2, bar.y - 1))
        elif frac > 0:
            fill = bar.inflate(-4, -4)
            fill.width = int(fill.width * min(1.0, frac))
            pygame.draw.rect(surface, (255, 224, 96), fill, border_radius=3)
        pygame.draw.rect(surface, (12, 14, 22), bar, width=2, border_radius=4)

    def _draw_color_panel(self, surface: pygame.Surface, player: Player) -> None:
        '''
            Funzione: _draw_color_panel
            Disegna colore corrente, inventario e i pulsanti Swap/Fuse. I comandi sono collocati negli
            angoli inferiori (come i tasti A/D del mockup) per non sovrapporsi all'avatar quando corre sulle
            corsie laterali o scivola.
            Parametri formali:
                pygame.Surface surface -> Superficie Pygame di destinazione.
                Player player -> Giocatore da cui leggere colore e inventario.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        y = config.HEIGHT - 72

        # Angolo sinistro: colore corrente, slot inventario e pulsante Swap.
        self._swatch(surface, 24, y, 46, player.current_color, "COLOR")
        held = player.inventory[-1] if player.inventory else None
        self._swatch(surface, 80, y + 8, 30, held, "STORE")
        self._button(surface, 128, y, "SWAP", "J", enabled=bool(player.inventory))

        # Angolo destro: pulsante Fuse.
        fusable = bool(player.inventory) and colors.fuse(player.current_color, player.inventory[-1]) is not None
        self._button(surface, config.WIDTH - 112, y, "FUSE", "K", enabled=fusable)

    def _draw_next_gate(self, surface: pygame.Surface, player: Player, track: Track) -> None:
        '''
            Funzione: _draw_next_gate
            Segnala colore e stato del gate piu` vicino in arrivo.
            Parametri formali:
                pygame.Surface surface -> Superficie Pygame di destinazione.
                Player player -> Giocatore di cui confrontare il colore corrente.
                Track track -> Mondo da cui individuare il gate imminente.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        upcoming = [g for g in track.gates if g.z > config.COLLISION_Z]
        if not upcoming:
            return
        gate = min(upcoming, key=lambda g: g.z)
        cx = config.WIDTH // 2
        y = 52
        self._label(surface, "NEXT GATE", (cx - 40, y - 4), _MUTED)
        sw = pygame.Rect(cx - 10, y + 14, 20, 20)
        pygame.draw.rect(surface, colors.rgb(gate.color), sw, border_radius=4)
        pygame.draw.rect(surface, (12, 14, 22), sw, width=2, border_radius=4)
        ok = player.current_color == gate.color
        mark = "OK" if ok else "SWAP/FUSE!"
        color = (94, 214, 122) if ok else (233, 69, 96)
        t = self.f_small.render(mark, True, color)
        surface.blit(t, (cx - t.get_width() // 2, y + 38))

    # ------------------------------------------------------------------ #
    # Primitive di disegno riutilizzabili
    # ------------------------------------------------------------------ #
    def _label(self, surface: pygame.Surface, text: str, pos: tuple[int, int], color: tuple[int, int, int]) -> None:
        '''
            Funzione: _label
            Disegna una piccola etichetta di testo.
            Parametri formali:
                pygame.Surface surface -> Superficie di destinazione.
                str text -> Testo dell'etichetta.
                tuple[int, int] pos -> Coordinate (x, y) dell'angolo alto-sinistro.
                tuple[int, int, int] color -> Colore del testo.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        surface.blit(self.f_label.render(text, True, color), pos)

    def _swatch(self, surface: pygame.Surface, x: int, y: int, size: int, color_name: str | None, label: str) -> None:
        '''
            Funzione: _swatch
            Disegna un campione di colore con etichetta.
            Parametri formali:
                pygame.Surface surface -> Superficie di destinazione.
                int x -> Ascissa dell'angolo alto-sinistro.
                int y -> Ordinata dell'angolo alto-sinistro.
                int size -> Lato del campione.
                str | None color_name -> Nome del colore da mostrare (``None`` = slot vuoto).
                str label -> Etichetta sotto il campione.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        rect = pygame.Rect(x, y, size, size)
        if color_name is None:
            pygame.draw.rect(surface, (40, 44, 60), rect, border_radius=6)
            pygame.draw.line(surface, _MUTED, rect.topleft, rect.bottomright, 2)
        else:
            pygame.draw.rect(surface, colors.rgb(color_name), rect, border_radius=6)
        pygame.draw.rect(surface, (12, 14, 22), rect, width=2, border_radius=6)
        lbl = self.f_label.render(label, True, _MUTED)
        surface.blit(lbl, (x + size // 2 - lbl.get_width() // 2, y + size + 2))

    def _button(self, surface: pygame.Surface, x: int, y: int, text: str, key: str, *, enabled: bool) -> None:
        '''
            Funzione: _button
            Disegna un pulsante-comando con tasto associato.
            Parametri formali:
                pygame.Surface surface -> Superficie di destinazione.
                int x -> Ascissa dell'angolo alto-sinistro.
                int y -> Ordinata dell'angolo alto-sinistro.
                str text -> Nome del comando (es. ``"SWAP"``).
                str key -> Tasto associato (es. ``"J"``).
                bool enabled -> Se ``False`` il pulsante e` mostrato spento.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        rect = pygame.Rect(x, y, 88, 46)
        fill = (46, 52, 74) if enabled else (28, 30, 42)
        border = (120, 220, 255) if enabled else (60, 64, 82)
        pygame.draw.rect(surface, fill, rect, border_radius=8)
        pygame.draw.rect(surface, border, rect, width=2, border_radius=8)
        t = self.f_med.render(text, True, _TEXT if enabled else _MUTED)
        surface.blit(t, (rect.centerx - t.get_width() // 2, rect.y + 4))
        k = self.f_label.render(f"[{key}]", True, border)
        surface.blit(k, (rect.centerx - k.get_width() // 2, rect.bottom - 18))
