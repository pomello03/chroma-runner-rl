"""Classe base per tutte le entita` che vivono sulla carreggiata.

Ostacoli, gate e gemme condividono la stessa logica di avanzamento lungo
l'asse di profondita` ``z``: sono generati lontano (``z`` grande) e si
avvicinano al giocatore man mano che il mondo scorre.  La collisione/raccolta
viene valutata quando l'entita` attraversa il piano del giocatore
(``z = COLLISION_Z``).
"""

from __future__ import annotations

import pygame

from .. import config
from ..perspective import Projection


class WorldEntity:
    """Entita` posizionata su una corsia a una certa profondita`.

    Attributes:
        lane: Indice di corsia occupata; ``None`` per entita` a schermo intero
            (i :class:`~chroma_runner.entities.obstacle.Gate`).
        z: Profondita` virtuale corrente.
        prev_z: Profondita` al frame precedente (per rilevare l'attraversamento
            del piano del giocatore).
        alive: ``False`` quando l'entita` va rimossa dalle liste.
        consumed: ``True`` dopo che collisione/raccolta e` gia` stata gestita,
            per evitare doppi conteggi.
    """

    def __init__(self, lane: int | None, z: float) -> None:
        '''
            Funzione: __init__
            Inizializza l'entita`.
            Parametri formali:
                int | None lane -> Corsia occupata (``None`` se occupa tutte le corsie).
                float z -> Profondita` virtuale iniziale (tipicamente ``MAX_DEPTH``).
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self.lane = lane
        self.z = z
        self.prev_z = z
        self.alive = True
        self.consumed = False

    def advance(self, dz: float) -> None:
        '''
            Funzione: advance
            Avvicina l'entita` al giocatore di ``dz`` unita` di profondita`.
            Parametri formali:
                float dz -> Quantita` di profondita` percorsa in questo frame (velocita` * delta-time).
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self.prev_z = self.z
        self.z -= dz
        if self.z < config.DESPAWN_Z:
            self.alive = False

    def crossed_player(self) -> bool:
        '''
            Funzione: crossed_player
            Indica se in questo frame l'entita` ha attraversato il giocatore.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                bool -> ``True`` se ``z`` e` passato da un valore ``> COLLISION_Z`` a un valore ``<=
                        COLLISION_Z``, cioe` l'entita` e` giunta all'altezza del giocatore.
        '''
        return self.prev_z > config.COLLISION_Z >= self.z

    # Le sottoclassi concrete implementano il disegno.
    def draw(self, surface: pygame.Surface, projection: Projection) -> None:  # pragma: no cover
        '''
            Funzione: draw
            Disegna l'entita` sulla superficie usando la proiezione data.
            Parametri formali:
                pygame.Surface surface -> Superficie ``pygame`` di destinazione.
                Projection projection -> Motore prospettico per convertire (corsia, z) in pixel.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        raise NotImplementedError
