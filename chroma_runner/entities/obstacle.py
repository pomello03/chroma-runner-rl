"""Ostacoli della carreggiata: box fisici e gate cromatici.

Gerarchia (come da specifica):

* :class:`Obstacle` - classe base astratta per le insidie stradali.
* :class:`BoxObstacle` - ostacolo fisico di corsia, differenziato in *basso*
  (da saltare) o *alto* (sotto cui scivolare).
* :class:`Gate` - barriera cromatica a schermo intero, superabile solo se il
  colore corrente del giocatore coincide con quello del gate.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame

from .. import colors, config
from ..perspective import Projection
from .entity import WorldEntity

if TYPE_CHECKING:
    from .player import Player

# Dimensioni "mondo" (a scala 1, sul piano vicino) degli ostacoli.
_BOX_W = 120.0
_BOX_H = 78.0
_HIGH_GAP = 92.0     # spazio libero sotto il box alto (per la scivolata)
_GATE_H = 300.0      # altezza della barriera cromatica


class Obstacle(WorldEntity):
    """Classe base per gli ostacoli stradali.

    Attributes:
        color: Nome del colore associato (usato dai gate; per i box e` solo
            estetico).
    """

    def __init__(self, lane: int | None, z: float, color: str = "red") -> None:
        '''
            Funzione: __init__
            Inizializza l'ostacolo.
            Parametri formali:
                int | None lane -> Corsia occupata (``None`` per ostacoli a schermo intero).
                float z -> Profondita` virtuale iniziale.
                str color -> Colore associato all'ostacolo.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        super().__init__(lane, z)
        self.color = color

    def is_cleared_by(self, player: Player) -> bool:  # pragma: no cover - override
        '''
            Funzione: is_cleared_by
            Indica se lo stato del giocatore consente di superare l'ostacolo.
            Parametri formali:
                Player player -> L'istanza :class:`~chroma_runner.entities.player.Player`.
            Valore di ritorno:
                bool -> ``True`` se l'ostacolo viene evitato senza subire danno.
        '''
        raise NotImplementedError


class BoxObstacle(Obstacle):
    """Ostacolo fisico di corsia, di tipo ``"low"`` o ``"high"``.

    * ``"low"``: poggia a terra e si supera **saltando** (:class:`PlayerState`
      ``JUMP``).
    * ``"high"``: e` sospeso in alto e si supera **scivolando** (:class:`
      PlayerState` ``SLIDE``).

    In entrambi i casi cambiare corsia e` un'alternativa valida.
    """

    def __init__(self, lane: int, z: float, kind: str) -> None:
        '''
            Funzione: __init__
            Inizializza il box.
            Parametri formali:
                int lane -> Corsia occupata.
                float z -> Profondita` virtuale iniziale.
                str kind -> ``"low"`` (da saltare) oppure ``"high"`` (da scivolare).
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        color = "red" if kind == "low" else "yellow"
        super().__init__(lane, z, color)
        self.kind = kind

    def is_cleared_by(self, player: Player) -> bool:
        '''
            Funzione: is_cleared_by
            Verifica se il giocatore evita il box. Il box e` superato se il giocatore e` su un'altra corsia
            oppure se esegue la manovra corretta (salto per i box bassi, scivolata per quelli alti).
            Parametri formali:
                Player player -> L'avatar da controllare.
            Valore di ritorno:
                bool -> ``True`` se non c'e` collisione.
        '''
        from .player import PlayerState  # import locale per evitare cicli
        if player.lane != self.lane:
            return True
        if self.kind == "low":
            return player.state is PlayerState.JUMP
        return player.state is PlayerState.SLIDE

    def draw(self, surface: pygame.Surface, projection: Projection) -> None:
        '''
            Funzione: draw
            Disegna il box scalato in prospettiva sulla propria corsia.
            Parametri formali:
                pygame.Surface surface -> Superficie Pygame su cui disegnare il box.
                Projection projection -> Proiezione usata per collocare e scalare il box.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        p = projection.project(config.LANE_OFFSETS[self.lane], self.z)
        if p.scale <= 0.01:
            return
        w = _BOX_W * p.scale
        h = _BOX_H * p.scale
        base = colors.rgb(self.color)
        if self.kind == "low":
            rect = pygame.Rect(int(p.x - w / 2), int(p.y - h), int(w), int(h))
        else:
            gap = _HIGH_GAP * p.scale
            rect = pygame.Rect(int(p.x - w / 2), int(p.y - gap - h), int(w), int(h))
            # Montanti che sorreggono il box alto.
            leg_w = max(1, int(w * 0.12))
            pygame.draw.rect(surface, (60, 64, 78), (rect.x, rect.bottom, leg_w, int(gap)))
            pygame.draw.rect(surface, (60, 64, 78), (rect.right - leg_w, rect.bottom, leg_w, int(gap)))
        self._draw_metal_box(surface, rect, base)

    @staticmethod
    def _draw_metal_box(surface: pygame.Surface, rect: pygame.Rect, base: tuple[int, int, int]) -> None:
        '''
            Funzione: _draw_metal_box
            Disegna un box metallico con bordi a strisce di pericolo.
            Parametri formali:
                pygame.Surface surface -> Superficie di destinazione.
                pygame.Rect rect -> Rettangolo del box.
                tuple[int, int, int] base -> Colore di base del box.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        if rect.width < 2 or rect.height < 2:
            return
        light = tuple(min(255, c + 45) for c in base)
        dark = tuple(max(0, c - 55) for c in base)
        pygame.draw.rect(surface, base, rect)
        pygame.draw.rect(surface, light, (rect.x, rect.y, rect.width, max(2, rect.height // 5)))
        pygame.draw.rect(surface, dark, (rect.x, rect.bottom - max(2, rect.height // 5), rect.width, max(2, rect.height // 5)))
        # Bande di pericolo diagonali.
        stripe = max(2, rect.width // 8)
        previous_clip = surface.get_clip()
        surface.set_clip(previous_clip.clip(rect))
        try:
            for i in range(-rect.height, rect.width, stripe * 2):
                pygame.draw.line(
                    surface,
                    (18, 18, 24),
                    (rect.x + i, rect.y),
                    (rect.x + i + rect.height, rect.bottom),
                    max(1, stripe // 3),
                )
        finally:
            surface.set_clip(previous_clip)
        pygame.draw.rect(surface, (12, 14, 22), rect, width=max(1, rect.width // 22))


class Gate(Obstacle):
    """Barriera cromatica a schermo intero.

    Occupa tutte le corsie: non si evita cambiando corsia ne` con salti o
    scivolate.  L'unico modo per superarla e` avere il **colore corrente**
    uguale al colore del gate (eventualmente ottenuto tramite Fuse).
    """

    def __init__(self, z: float, color: str) -> None:
        '''
            Funzione: __init__
            Inizializza il gate.
            Parametri formali:
                float z -> Profondita` virtuale iniziale.
                str color -> Colore richiesto per il superamento.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        super().__init__(None, z, color)

    def is_cleared_by(self, player: Player) -> bool:
        '''
            Funzione: is_cleared_by
            Il gate e` superato solo col colore corrente corrispondente.
            Parametri formali:
                Player player -> L'avatar da controllare.
            Valore di ritorno:
                bool -> ``True`` se ``player.current_color == self.color``.
        '''
        return player.current_color == self.color

    def draw(self, surface: pygame.Surface, projection: Projection) -> None:
        '''
            Funzione: draw
            Disegna la barriera cromatica traslucida su tutta la carreggiata.
            Parametri formali:
                pygame.Surface surface -> Superficie Pygame su cui disegnare il gate.
                Projection projection -> Proiezione usata per collocare e scalare il gate.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        p = projection.project(0.0, self.z)
        if p.scale <= 0.01:
            return
        margin = config.NEAR_LANE_SPACING * 0.9
        left = projection.vanish_x + (config.LANE_OFFSETS[0] - margin) * p.scale
        right = projection.vanish_x + (config.LANE_OFFSETS[-1] + margin) * p.scale
        height = _GATE_H * p.scale
        rect = pygame.Rect(int(left), int(p.y - height), int(right - left), int(height))
        if rect.width < 2 or rect.height < 2:
            return

        base = colors.rgb(self.color)
        # Muro di energia semitrasparente.
        wall = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        wall.fill((*base, 90))
        surface.blit(wall, rect.topleft)
        # Telaio luminoso.
        frame = max(2, int(10 * p.scale))
        pygame.draw.rect(surface, base, rect, width=frame)
        light = tuple(min(255, c + 60) for c in base)
        pygame.draw.rect(surface, light, rect.inflate(-frame, -frame), width=max(1, frame // 2))
        # Scariche elettriche animate lungo l'architrave (fase dipendente da z).
        arc_y = rect.top + frame
        step = max(8, rect.width // 12)
        phase = self.z
        for x in range(rect.left, rect.right, step):
            jitter = int(math.sin(x * 0.15 + phase) * height * 0.05)
            pygame.draw.line(surface, light, (x, arc_y), (x + step // 2, arc_y + jitter), max(1, frame // 3))
