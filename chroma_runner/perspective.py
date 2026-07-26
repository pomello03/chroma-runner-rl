"""Motore prospettico pseudo-3D.

Implementa la proiezione di punti dallo spazio "mondo" (corsia + profondita`
``z``) allo spazio schermo (pixel), secondo la formula richiesta dalla
traccia::

        S = d / (d + z)

Il fattore di scala ``S`` viene poi usato per interpolare l'ordinata verticale
(dalla linea d'orizzonte al piano vicino), l'ascissa delle corsie (che
convergono verso il punto di fuga) e la dimensione degli sprite.

La classe :class:`Projection` isola completamente questa matematica dal resto
del gioco: entita`, HUD e track la usano senza doversi occupare dei dettagli
geometrici.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import config


@dataclass(frozen=True)
class ProjectedPoint:
    """Risultato immutabile della proiezione di un punto del mondo.

    Attributes:
        x: Ascissa a schermo (pixel).
        y: Ordinata a schermo (pixel).
        scale: Fattore di scala ``S`` (1 sul piano vicino, ~0 all'orizzonte).
    """

    x: float
    y: float
    scale: float


class Projection:
    """Converte coordinate (corsia, z) in coordinate schermo.

    L'oggetto e` privo di stato mutabile: raccoglie soltanto i parametri
    geometrici letti da :mod:`chroma_runner.config` e offre metodi puri.
    """

    def __init__(self) -> None:
        '''
            Funzione: __init__
            Inizializza il motore con i parametri camera di :mod:`config`.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self.vanish_x: float = config.VANISH_X
        self.horizon_y: float = config.HORIZON_Y
        self.ground_y: float = config.GROUND_Y
        self.focal_d: float = config.FOCAL_D

    def scale_at(self, z: float) -> float:
        '''
            Funzione: scale_at
            Calcola il fattore di scala ``S`` a una data profondita`. Applica direttamente ``S = d / (d +
            z)``.  Per ``z`` prossimo o inferiore a ``-d`` il denominatore verrebbe annullato: viene quindi
            imposto un limite inferiore per evitare divisioni per zero e scale abnormi quando l'entita`
            "supera" la camera.
            Parametri formali:
                float z -> Profondita` virtuale dell'entita`.
            Valore di ritorno:
                float -> Il fattore di scala ``S`` (> 0).
        '''
        denom = self.focal_d + z
        if denom < 0.5:
            denom = 0.5
        return self.focal_d / denom

    def project(self, lane_offset: float, z: float) -> ProjectedPoint:
        '''
            Funzione: project
            Proietta un punto del mondo sullo schermo.
            Parametri formali:
                float lane_offset -> Scostamento orizzontale (a z = 0) rispetto al punto di fuga; per le
                                     corsie corrisponde a :data:`chroma_runner.config.LANE_OFFSETS`.
                float z -> Profondita` virtuale del punto.
            Valore di ritorno:
                ProjectedPoint -> Un :class:`ProjectedPoint` con ascissa, ordinata e scala.
        '''
        s = self.scale_at(z)
        x = self.vanish_x + lane_offset * s
        y = self.horizon_y + (self.ground_y - self.horizon_y) * s
        return ProjectedPoint(x=x, y=y, scale=s)
