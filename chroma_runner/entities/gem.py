"""Collezionabili: gemme cromatiche e power-up.

* :class:`Gem` - gemma di un colore primario; raccolta, riempie l'inventario
  del giocatore.
* :class:`PowerUp` - "prisma" che carica lo scudo temporaneo (estensione
  ispirata al mockup di riferimento).
"""

from __future__ import annotations

import math

import pygame

from .. import assets, config
from ..perspective import Projection
from .entity import WorldEntity

_GEM_SIZE = 34.0     # semidimensione della gemma a scala 1
_PRISM_SIZE = 32.0   # semidimensione del prisma a scala 1
_FLOAT_H = 46.0      # altezza da terra a cui fluttua il collezionabile


class Gem(WorldEntity):
    """Gemma cromatica raccoglibile su una corsia.

    Attributes:
        color: Colore primario della gemma (``"red"``, ``"yellow"``,
            ``"blue"``).
    """

    def __init__(self, lane: int, z: float, color: str) -> None:
        '''
            Funzione: __init__
            Inizializza la gemma.
            Parametri formali:
                int lane -> Corsia su cui si trova.
                float z -> Profondita` virtuale iniziale.
                str color -> Colore primario della gemma.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        super().__init__(lane, z)
        self.color = color

    def draw(self, surface: pygame.Surface, projection: Projection) -> None:
        '''
            Funzione: draw
            Disegna la gemma fluttuante scalata in prospettiva.
            Parametri formali:
                pygame.Surface surface -> Superficie Pygame di destinazione.
                Projection projection -> Proiezione usata per trasformare corsia e profondita` in pixel.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        p = projection.project(config.LANE_OFFSETS[self.lane], self.z)
        if p.scale <= 0.01:
            return
        bob = math.sin(self.z * 0.6) * 6.0 * p.scale
        cy = p.y - _FLOAT_H * p.scale + bob
        assets.draw_gem(surface, p.x, cy, _GEM_SIZE * p.scale, self.color)


class PowerUp(WorldEntity):
    """Collezionabile power-up (prisma) che carica lo scudo."""

    def draw(self, surface: pygame.Surface, projection: Projection) -> None:
        '''
            Funzione: draw
            Disegna il prisma fluttuante scalato in prospettiva.
            Parametri formali:
                pygame.Surface surface -> Superficie Pygame di destinazione.
                Projection projection -> Proiezione usata per trasformare corsia e profondita` in pixel.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        p = projection.project(config.LANE_OFFSETS[self.lane], self.z)
        if p.scale <= 0.01:
            return
        bob = math.sin(self.z * 0.6 + 1.5) * 6.0 * p.scale
        cy = p.y - _FLOAT_H * p.scale + bob
        assets.draw_prism(surface, p.x, cy, _PRISM_SIZE * p.scale)
