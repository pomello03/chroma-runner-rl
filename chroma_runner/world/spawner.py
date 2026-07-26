"""Generatore procedurale di ostacoli, gate e gemme.

Lo :class:`Spawner` distribuisce le entita` lungo la carreggiata rispettando
un vincolo fondamentale: **ogni sequenza generata deve essere risolvibile**,
sia spazialmente (esiste sempre almeno una corsia percorribile) sia
logicamente (prima di ogni gate cromatico vengono rese disponibili le gemme
necessarie a comporre il colore richiesto).

Modello di generazione
-----------------------
Il generatore lavora su una "frontiera" ``_frontier``: la posizione assoluta
(in unita` di profondita`) del prossimo elemento da collocare, sempre davanti
al giocatore.  Ad ogni aggiornamento, finche` la frontiera rientra nel raggio
di spawn (:data:`~chroma_runner.config.MAX_DEPTH`), viene emesso un "segmento"
e la frontiera avanzata.  Ogni segmento e` un blocco coerente e gia`
risolvibile:

* *cluster di gemme* - colori liberi da raccogliere;
* *ondata di ostacoli* - box su una o due corsie, mai su tutte e tre;
* *sfida gate* - le gemme "ricetta" seguite dalla barriera cromatica.
"""

from __future__ import annotations

import random

from .. import colors, config
from ..entities import BoxObstacle, Gate, Gem, PowerUp

# Distanze (in unita` z) interne ai segmenti.
_GEM_STEP = 15.0        # passo tra gemme successive di uno stesso blocco
_GATE_LEAD = 18.0       # anticipo del gate rispetto all'ultima gemma ricetta
_POWERUP_EVERY = 4      # un power-up ogni N segmenti (circa)


class Spawner:
    """Algoritmo di generazione procedurale delle entita` di gioco."""

    def __init__(self, rng: random.Random | None = None) -> None:
        '''
            Funzione: __init__
            Inizializza lo spawner.
            Parametri formali:
                random.Random | None rng -> Generatore pseudo-casuale iniettabile (utile per rendere i test
                                            deterministici); se ``None`` ne viene creato uno nuovo.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self.rng = rng if rng is not None else random.Random()
        # Prima frontiera: appena dentro il raggio di spawn.
        self._frontier: float = config.MAX_DEPTH
        self._segment_count: int = 0

    def reset(self) -> None:
        '''
            Funzione: reset
            Riporta lo spawner allo stato iniziale (nuova partita).
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self._frontier = config.MAX_DEPTH
        self._segment_count = 0

    # ------------------------------------------------------------------ #
    # Ciclo principale di generazione
    # ------------------------------------------------------------------ #
    def update(
        self,
        distance: float,
        gems: list[Gem],
        obstacles: list[BoxObstacle],
        gates: list[Gate],
        powerups: list[PowerUp],
    ) -> None:
        '''
            Funzione: update
            Genera i segmenti che entrano nel raggio di spawn.
            Parametri formali:
                float distance -> Distanza assoluta gia` percorsa dal giocatore.
                list[Gem] gems -> Lista sincronizzata delle gemme (mutata in-place).
                list[BoxObstacle] obstacles -> Lista sincronizzata dei box (mutata in-place).
                list[Gate] gates -> Lista sincronizzata dei gate (mutata in-place).
                list[PowerUp] powerups -> Lista sincronizzata dei power-up (mutata in-place).
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        # Continua a generare finche` la frontiera e` abbastanza vicina da
        # rientrare nell'orizzonte di spawn.
        while self._frontier - distance <= config.MAX_DEPTH:
            self._emit_segment(distance, gems, obstacles, gates, powerups)

    def _emit_segment(
        self,
        distance: float,
        gems: list[Gem],
        obstacles: list[BoxObstacle],
        gates: list[Gate],
        powerups: list[PowerUp],
    ) -> None:
        '''
            Funzione: _emit_segment
            Sceglie ed emette un singolo segmento, avanzando la frontiera.
            Parametri formali:
                float distance -> Distanza assoluta corrente del giocatore.
                list[Gem] gems -> Lista delle gemme.
                list[BoxObstacle] obstacles -> Lista dei box.
                list[Gate] gates -> Lista dei gate.
                list[PowerUp] powerups -> Lista dei power-up.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self._segment_count += 1
        roll = self.rng.random()
        # La probabilita` di incontrare un gate cresce leggermente con la
        # distanza, aumentando la componente strategica.
        gate_chance = 0.30 + min(0.25, distance / 4000.0)

        if roll < gate_chance:
            self._emit_gate_challenge(distance, gems, gates)
        elif roll < gate_chance + 0.42:
            self._emit_obstacle_wave(distance, obstacles)
        else:
            self._emit_gem_cluster(distance, gems)

        # Power-up sporadico su una corsia libera.
        if self._segment_count % _POWERUP_EVERY == 0:
            lane = self.rng.randrange(config.LANE_COUNT)
            powerups.append(PowerUp(lane, self._frontier - distance))

        # Spazio di respiro tra un segmento e il successivo.
        self._frontier += config.SPAWN_Z_GAP

    # ------------------------------------------------------------------ #
    # Segmenti concreti
    # ------------------------------------------------------------------ #
    def _emit_gem_cluster(self, distance: float, gems: list[Gem]) -> None:
        '''
            Funzione: _emit_gem_cluster
            Emette 1-2 gemme primarie su corsie casuali.
            Parametri formali:
                float distance -> Distanza assoluta corrente.
                list[Gem] gems -> Lista delle gemme da popolare.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        count = self.rng.randint(1, 2)
        for _ in range(count):
            lane = self.rng.randrange(config.LANE_COUNT)
            color = self.rng.choice(colors.PRIMARIES)
            gems.append(Gem(lane, self._frontier - distance, color))
            self._frontier += _GEM_STEP

    def _emit_obstacle_wave(self, distance: float, obstacles: list[BoxObstacle]) -> None:
        '''
            Funzione: _emit_obstacle_wave
            Emette un'ondata di box lasciando sempre una corsia libera. La corsia lasciata libera garantisce
            la **risolvibilita` spaziale**: anche senza saltare o scivolare, il giocatore puo` sempre
            evitare l'ondata cambiando corsia.
            Parametri formali:
                float distance -> Distanza assoluta corrente.
                list[BoxObstacle] obstacles -> Lista dei box da popolare.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        # Con la difficolta` cresce la probabilita` di bloccare due corsie.
        blocked = 2 if self.rng.random() < min(0.5, 0.15 + distance / 5000.0) else 1
        lanes = list(range(config.LANE_COUNT))
        self.rng.shuffle(lanes)
        for lane in lanes[:blocked]:
            kind = self.rng.choice(("low", "high"))
            obstacles.append(BoxObstacle(lane, self._frontier - distance, kind))
        # (le corsie restanti — almeno una — restano libere)

    def _emit_gate_challenge(self, distance: float, gems: list[Gem], gates: list[Gate]) -> None:
        '''
            Funzione: _emit_gate_challenge
            Emette un gate cromatico preceduto dalle gemme che lo risolvono. Garantisce la **risolvibilita`
            logica**: prima della barriera vengono collocate le gemme necessarie a comporre il colore
            richiesto. * gate primario ``C``: viene pre-generata una gemma di colore ``C`` (il giocatore la
            raccoglie e usa Swap); * gate secondario ``C = p1 + p2``: vengono pre-generate le gemme ``p1`` e
            ``p2`` su corsie raggiungibili in sequenza (raccoglie ``p1``, Swap, raccoglie ``p2``, Fuse).
            Parametri formali:
                float distance -> Distanza assoluta corrente.
                list[Gem] gems -> Lista delle gemme (per le gemme ricetta).
                list[Gate] gates -> Lista dei gate da popolare.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        color = self._pick_gate_color(distance)

        if colors.is_primary(color):
            needed: tuple[str, ...] = (color,)
        else:
            recipe = colors.recipe(color)
            needed = recipe if recipe is not None else (colors.PRIMARIES[0],)

        # Pre-genera le gemme ricetta su corsie diverse e a profondita`
        # crescenti, cosi` da renderle raccoglibili una dopo l'altra.
        lanes = list(range(config.LANE_COUNT))
        self.rng.shuffle(lanes)
        for i, primary in enumerate(needed):
            lane = lanes[i % config.LANE_COUNT]
            gems.append(Gem(lane, self._frontier - distance, primary))
            self._frontier += _GEM_STEP

        # Colloca la barriera cromatica dopo le gemme, con un margine di
        # reazione per eseguire Swap/Fuse.
        self._frontier += _GATE_LEAD
        gates.append(Gate(self._frontier - distance, color))

    def _pick_gate_color(self, distance: float) -> str:
        '''
            Funzione: _pick_gate_color
            Sceglie il colore del prossimo gate in base alla difficolta`. All'inizio compaiono solo gate
            primari; superata la soglia :data:`~chroma_runner.config.SECONDARY_GATE_DISTANCE` iniziano ad
            apparire, con probabilita` crescente, i gate di colore composto.
            Parametri formali:
                float distance -> Distanza assoluta corrente.
            Valore di ritorno:
                str -> Il nome del colore scelto per il gate.
        '''
        if distance < config.SECONDARY_GATE_DISTANCE:
            return self.rng.choice(colors.PRIMARIES)
        secondary_chance = min(0.6, (distance - config.SECONDARY_GATE_DISTANCE) / 2500.0 + 0.2)
        if self.rng.random() < secondary_chance:
            return self.rng.choice(colors.SECONDARIES)
        return self.rng.choice(colors.PRIMARIES)
