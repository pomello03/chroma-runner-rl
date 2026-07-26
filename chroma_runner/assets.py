"""Generazione procedurale della grafica (pixel-art) e dei font.

Per garantire un progetto **autocontenuto** e privo di dipendenze esterne
(nessun file PNG/TTF da distribuire), tutta la grafica di *Chroma Runner* e`
disegnata a runtime con le primitive di ``pygame`` a partire da forme
geometriche.  Questo modulo raccoglie le funzioni di disegno riutilizzabili
(sfondo stellato, gemme, ostacoli, gate, avatar) e la gestione dei font.

Le funzioni operano su ``pygame.Surface`` con canale alfa; possono essere
invocate anche senza una finestra aperta (utile per i test), poiche` disegnano
su superfici off-screen.
"""

from __future__ import annotations

import math
import random

import pygame

from . import colors, config

# Cache dei font per dimensione, per evitare ricostruzioni ripetute.
_FONT_CACHE: dict[int, pygame.font.Font] = {}


def font(size: int) -> pygame.font.Font:
    '''
        Funzione: font
        Restituisce (con cache) un font monospazio grassetto in stile retro. Viene usato un font
        monospazio di sistema se disponibile, con fallback sul font di default di Pygame: entrambi sono
        sempre presenti su Linux, quindi non introducono dipendenze da file esterni.
        Parametri formali:
            int size -> Dimensione in punti del font.
        Valore di ritorno:
            pygame.font.Font -> L'oggetto ``pygame.font.Font`` richiesto.
    '''
    if not pygame.font.get_init():
        pygame.font.init()
    cached = _FONT_CACHE.get(size)
    if cached is not None:
        try:
            cached.get_height()
        except pygame.error:
            # pygame.quit() invalida gli oggetti Font, ma non la cache Python.
            _FONT_CACHE.pop(size, None)
    if size not in _FONT_CACHE:
        try:
            fnt = pygame.font.SysFont("dejavusansmono,consolas,couriernew,monospace", size, bold=True)
        except Exception:  # pragma: no cover - fallback difensivo
            fnt = pygame.font.Font(None, size)
        _FONT_CACHE[size] = fnt
    return _FONT_CACHE[size]


def make_background(seed: int = 7) -> pygame.Surface:
    '''
        Funzione: make_background
        Costruisce lo sfondo spaziale (gradiente + nebulosa + stelle).
        Parametri formali:
            int seed -> Seme del generatore pseudo-casuale, per uno sfondo riproducibile.
        Valore di ritorno:
            pygame.Surface -> Una ``Surface`` opaca delle dimensioni della finestra.
    '''
    surf = pygame.Surface(config.WINDOW_SIZE)
    rng = random.Random(seed)

    # Gradiente verticale dal blu notte profondo verso un viola tenue.
    top = (10, 12, 28)
    bottom = (28, 18, 48)
    for y in range(config.HEIGHT):
        t = y / config.HEIGHT
        col = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        pygame.draw.line(surf, col, (0, y), (config.WIDTH, y))

    # Macchie di nebulosa semitrasparenti.
    nebula_colors = ((80, 40, 120), (30, 70, 130), (120, 40, 80))
    for _ in range(14):
        nx = rng.randint(0, config.WIDTH)
        ny = rng.randint(0, config.HEIGHT // 2)
        radius = rng.randint(60, 190)
        blob = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        base = rng.choice(nebula_colors)
        for r in range(radius, 0, -6):
            alpha = int(16 * (1 - r / radius))
            pygame.draw.circle(blob, (*base, alpha), (radius, radius), r)
        surf.blit(blob, (nx - radius, ny - radius))

    # Campo stellare a tre profondita`.
    for _ in range(220):
        sx = rng.randint(0, config.WIDTH)
        sy = rng.randint(0, config.HEIGHT)
        depth = rng.random()
        shade = int(120 + 135 * depth)
        size = 1 if depth < 0.7 else 2
        pygame.draw.rect(surf, (shade, shade, shade), (sx, sy, size, size))

    return surf


def _pixel_block(
    surf: pygame.Surface,
    rect: pygame.Rect,
    color: tuple[int, int, int],
    *,
    outline: tuple[int, int, int] | None = (12, 14, 22),
    highlight: bool = True,
) -> None:
    '''
        Funzione: _pixel_block
        Disegna un blocco in stile pixel con bordo e lumeggiatura.
        Parametri formali:
            pygame.Surface surf -> Superficie di destinazione.
            pygame.Rect rect -> Rettangolo del blocco.
            tuple[int, int, int] color -> Colore di riempimento.
            tuple[int, int, int] | None outline -> Colore del bordo (``None`` per nessun bordo).
            bool highlight -> Se ``True`` aggiunge una banda chiara in alto e una scura in basso per
                              dare volume.
        Valore di ritorno:
            None -> La funzione non restituisce alcun valore.
    '''
    pygame.draw.rect(surf, color, rect)
    if highlight and rect.height > 6:
        light = tuple(min(255, c + 45) for c in color)
        dark = tuple(max(0, c - 55) for c in color)
        pygame.draw.rect(surf, light, (rect.x, rect.y, rect.width, max(2, rect.height // 6)))
        pygame.draw.rect(
            surf, dark,
            (rect.x, rect.bottom - max(2, rect.height // 6), rect.width, max(2, rect.height // 6)),
        )
    if outline is not None:
        pygame.draw.rect(surf, outline, rect, width=max(1, rect.width // 26))


def draw_gem(surf: pygame.Surface, cx: float, cy: float, size: float, color_name: str) -> None:
    '''
        Funzione: draw_gem
        Disegna una gemma cromatica a forma di rombo sfaccettato.
        Parametri formali:
            pygame.Surface surf -> Superficie di destinazione.
            float cx -> Ascissa del centro.
            float cy -> Ordinata del centro.
            float size -> Semi-altezza/semilarghezza della gemma in pixel.
            str color_name -> Nome del colore (per la terna RGB).
        Valore di ritorno:
            None -> La funzione non restituisce alcun valore.
    '''
    if size < 2:
        return
    base = colors.rgb(color_name)
    light = tuple(min(255, c + 60) for c in base)
    dark = tuple(max(0, c - 60) for c in base)
    top = (cx, cy - size)
    bottom = (cx, cy + size)
    left = (cx - size * 0.72, cy)
    right = (cx + size * 0.72, cy)
    pygame.draw.polygon(surf, dark, [top, right, bottom, left])
    pygame.draw.polygon(surf, base, [top, right, bottom])
    pygame.draw.polygon(surf, light, [top, left, (cx, cy)])
    pygame.draw.polygon(surf, (250, 250, 255), [top, (cx - size * 0.2, cy - size * 0.35), (cx, cy - size * 0.1)])
    pygame.draw.polygon(surf, (10, 12, 22), [top, right, bottom, left], width=max(1, int(size // 7)))


def draw_prism(surf: pygame.Surface, cx: float, cy: float, size: float) -> None:
    '''
        Funzione: draw_prism
        Disegna il collezionabile power-up (un fulmine dentro un esagono).
        Parametri formali:
            pygame.Surface surf -> Superficie di destinazione.
            float cx -> Ascissa del centro.
            float cy -> Ordinata del centro.
            float size -> Semidimensione in pixel.
        Valore di ritorno:
            None -> La funzione non restituisce alcun valore.
    '''
    if size < 2:
        return
    pts = [
        (cx, cy - size), (cx + size * 0.87, cy - size * 0.5),
        (cx + size * 0.87, cy + size * 0.5), (cx, cy + size),
        (cx - size * 0.87, cy + size * 0.5), (cx - size * 0.87, cy - size * 0.5),
    ]
    pygame.draw.polygon(surf, (40, 48, 78), pts)
    pygame.draw.polygon(surf, (120, 200, 255), pts, width=max(1, int(size // 6)))
    bolt = [
        (cx + size * 0.15, cy - size * 0.6), (cx - size * 0.25, cy + size * 0.05),
        (cx + size * 0.05, cy + size * 0.05), (cx - size * 0.15, cy + size * 0.6),
        (cx + size * 0.3, cy - size * 0.1), (cx, cy - size * 0.1),
    ]
    pygame.draw.polygon(surf, (255, 224, 96), bolt)
