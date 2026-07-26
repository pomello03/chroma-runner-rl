"""Carreggiata pseudo-3D: rendering, scorrimento e gestione delle entita`.

La classe :class:`Track` rappresenta il "mondo" di gioco.  Riunisce:

* le **liste sincronizzate** delle entita` (gemme, box, gate, power-up),
  aggiornate ciclicamente in base alla profondita` ``z``;
* lo scorrimento della scena (distanza percorsa e velocita`, quest'ultima
  regolata dal livello di difficolta`);
* il disegno dello sfondo, della strada in prospettiva e delle entita`;
* il rilevamento di collisioni e raccolte quando un'entita` attraversa il
  piano del giocatore.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

import pygame

from .. import assets, config, difficulty
from ..entities import BoxObstacle, Gate, Gem, PowerUp
from ..entities.player import Player
from ..perspective import Projection
from .spawner import Spawner


@dataclass(frozen=True)
class TrackStepEvents:
    """Eventi logici prodotti da un singolo aggiornamento della carreggiata."""

    distance_delta: float = 0.0
    actual_life_hits: int = 0
    box_collisions: int = 0
    boxes_cleared: int = 0
    gems_collected: int = 0
    gates_cleared: int = 0
    gate_failures: int = 0
    powerups_collected: int = 0


class Track:
    """Gestisce lo stato del mondo di gioco e il suo rendering."""

    def __init__(self, rng: random.Random | None = None, *, render: bool = True) -> None:
        '''
            Funzione: __init__
            Inizializza la carreggiata e i suoi sottosistemi.
            Parametri formali:
                random.Random | None rng -> Generatore pseudo-casuale opzionale (per riproducibilita`).
                bool render -> Se ``False``, evita la creazione dello sfondo Pygame.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self.projection = Projection()
        self.spawner = Spawner(rng)
        self._background = assets.make_background() if render else None

        self.gems: list[Gem] = []
        self.obstacles: list[BoxObstacle] = []
        self.gates: list[Gate] = []
        self.powerups: list[PowerUp] = []

        self.distance: float = 0.0
        self.speed: float = config.BASE_SPEED
        self.bonus_score: int = 0
        self.last_events: TrackStepEvents = TrackStepEvents()

    def reset(self) -> None:
        '''
            Funzione: reset
            Ripristina lo stato del mondo per una nuova partita.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self.spawner.reset()
        self.gems.clear()
        self.obstacles.clear()
        self.gates.clear()
        self.powerups.clear()
        self.distance = 0.0
        self.speed = config.BASE_SPEED
        self.bonus_score = 0
        self.last_events = TrackStepEvents()

    @property
    def score(self) -> int:
        '''
            Funzione: score
            Punteggio totale: distanza percorsa piu` i bonus raccolti.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                int -> Somma intera del punteggio da distanza e dei bonus raccolti.
        '''
        return int(self.distance * config.DISTANCE_SCORE) + self.bonus_score

    # ------------------------------------------------------------------ #
    # Aggiornamento
    # ------------------------------------------------------------------ #
    def update(self, dt: float, player: Player) -> int:
        '''
            Funzione: update
            Avanza il mondo di un frame e rileva collisioni/raccolte.
            Parametri formali:
                float dt -> Delta-time in secondi.
                Player player -> Avatar del giocatore (per le collisioni).
            Valore di ritorno:
                int -> Il numero di colpi subiti dal giocatore in questo frame.
        '''
        # Adegua la velocita` alla velocita` obiettivo del livello corrente.
        target = difficulty.target_speed(self.distance)
        self.speed += (target - self.speed) * min(1.0, dt * config.SPEED_EASE)

        dz = self.speed * dt
        self.distance += dz

        # Genera nuove entita` entro l'orizzonte di spawn.
        self.spawner.update(self.distance, self.gems, self.obstacles, self.gates, self.powerups)

        # Avanza tutte le liste sincronizzate.
        for entity in (*self.gems, *self.obstacles, *self.gates, *self.powerups):
            entity.advance(dz)

        events = self._resolve_collisions(player)
        self.last_events = TrackStepEvents(
            distance_delta=dz,
            actual_life_hits=events.actual_life_hits,
            box_collisions=events.box_collisions,
            boxes_cleared=events.boxes_cleared,
            gems_collected=events.gems_collected,
            gates_cleared=events.gates_cleared,
            gate_failures=events.gate_failures,
            powerups_collected=events.powerups_collected,
        )

        # Rimuove le entita` non piu` vive (superate o raccolte).
        self.gems = [g for g in self.gems if g.alive]
        self.obstacles = [o for o in self.obstacles if o.alive]
        self.gates = [g for g in self.gates if g.alive]
        self.powerups = [p for p in self.powerups if p.alive]
        return events.actual_life_hits

    def _resolve_collisions(self, player: Player) -> TrackStepEvents:
        '''
            Funzione: _resolve_collisions
            Valuta collisioni e raccolte per le entita` che superano il piano.
            Parametri formali:
                Player player -> Avatar del giocatore.
            Valore di ritorno:
                TrackStepEvents -> Gli eventi logici prodotti nel frame.
        '''
        hits = 0
        box_collisions = 0
        boxes_cleared = 0
        gems_collected = 0
        gates_cleared = 0
        gate_failures = 0
        powerups_collected = 0

        # Box fisici: danno se il giocatore non esegue la manovra corretta.
        for box in self.obstacles:
            if box.consumed or not box.crossed_player():
                continue
            box.consumed = True
            if box.is_cleared_by(player):
                boxes_cleared += 1
            else:
                box_collisions += 1
                if player.hit():
                    hits += 1

        # Gate cromatici: superati solo col colore corrispondente.
        for gate in self.gates:
            if gate.consumed or not gate.crossed_player():
                continue
            gate.consumed = True
            if gate.is_cleared_by(player):
                gates_cleared += 1
                self.bonus_score += config.GATE_SCORE
            else:
                gate_failures += 1
                if player.hit():
                    hits += 1

        # Gemme: raccolte solo se il giocatore e` sulla stessa corsia.
        for gem in self.gems:
            if gem.consumed or not gem.crossed_player():
                continue
            gem.consumed = True
            if gem.lane == player.lane:
                player.collect_color(gem.color)
                gems_collected += 1
                self.bonus_score += config.GEM_SCORE
                gem.alive = False

        # Power-up: caricano lo scudo se raccolti sulla stessa corsia.
        for pw in self.powerups:
            if pw.consumed or not pw.crossed_player():
                continue
            pw.consumed = True
            if pw.lane == player.lane:
                player.add_powerup_charge(config.POWERUP_CHARGE_PER_PRISM)
                powerups_collected += 1
                pw.alive = False

        return TrackStepEvents(
            actual_life_hits=hits,
            box_collisions=box_collisions,
            boxes_cleared=boxes_cleared,
            gems_collected=gems_collected,
            gates_cleared=gates_cleared,
            gate_failures=gate_failures,
            powerups_collected=powerups_collected,
        )

    # ------------------------------------------------------------------ #
    # Rendering
    # ------------------------------------------------------------------ #
    def draw(self, surface: pygame.Surface, player: Player) -> None:
        '''
            Funzione: draw
            Disegna sfondo, strada, entita` e avatar nell'ordine corretto.
            Parametri formali:
                pygame.Surface surface -> Superficie di destinazione.
                Player player -> Avatar da disegnare sul piano vicino.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        if self._background is not None:
            surface.blit(self._background, (0, 0))
        else:
            surface.fill((10, 12, 28))
        self._draw_road(surface)

        # Le entita` vanno disegnate dalla piu` lontana alla piu` vicina
        # (algoritmo del pittore) per un corretto ordinamento in profondita`.
        world = [*self.gems, *self.powerups, *self.obstacles, *self.gates]
        world.sort(key=lambda e: e.z, reverse=True)
        for entity in world:
            entity.draw(surface, self.projection)

        # Il giocatore e` sul piano vicino: disegnato per ultimo, in primo piano.
        player.draw(surface, self.projection)

    def _draw_road(self, surface: pygame.Surface) -> None:
        '''
            Funzione: _draw_road
            Disegna la carreggiata in prospettiva con corsie e traversine mobili.
            Parametri formali:
                pygame.Surface surface -> Superficie di destinazione.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        proj = self.projection
        half = config.NEAR_LANE_SPACING / 2.0
        left_off = config.LANE_OFFSETS[0] - half
        right_off = config.LANE_OFFSETS[-1] + half

        # Bordi della strada (piano vicino -> orizzonte).
        near = proj.project(0.0, 0.0)
        far = proj.project(0.0, config.MAX_DEPTH)
        nl = proj.vanish_x + left_off * near.scale
        nr = proj.vanish_x + right_off * near.scale
        fl = proj.vanish_x + left_off * far.scale
        fr = proj.vanish_x + right_off * far.scale
        pygame.draw.polygon(surface, (26, 28, 44),
                            [(nl, near.y), (nr, near.y), (fr, far.y), (fl, far.y)])

        # Traversine orizzontali che scorrono verso il giocatore.
        step = 4.0
        phase = self.distance % step
        z = step - phase
        while z < config.MAX_DEPTH:
            p = proj.project(0.0, z)
            fade = int(70 * p.scale)
            lx = proj.vanish_x + left_off * p.scale
            rx = proj.vanish_x + right_off * p.scale
            pygame.draw.line(surface, (60 + fade, 64 + fade, 96 + fade), (lx, p.y), (rx, p.y), 1)
            z += step

        # Separatori di corsia (linee neon convergenti verso il punto di fuga).
        for i in range(config.LANE_COUNT + 1):
            off = left_off + i * config.NEAR_LANE_SPACING
            x_near = proj.vanish_x + off * near.scale
            x_far = proj.vanish_x + off * far.scale
            edge = i == 0 or i == config.LANE_COUNT
            color = (90, 220, 255) if edge else (70, 80, 120)
            pygame.draw.line(surface, color, (x_near, near.y), (x_far, far.y), 2 if edge else 1)
