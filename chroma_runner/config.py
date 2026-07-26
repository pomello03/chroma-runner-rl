"""Costanti di configurazione globale di *Chroma Runner*.

Questo modulo raccoglie tutti i parametri di tuning del gioco (geometria
della proiezione pseudo-3D, tempistiche delle manovre, difficolta` e layout
della UI).  Concentrare le costanti in un unico punto rende il bilanciamento
del gameplay indipendente dalla logica ed evita "numeri magici" sparsi nel
codice.

Nota sulle strutture dati: come richiesto dalle specifiche, i valori
costanti e i vettori di riferimento sono definiti tramite ``tuple``
immutabili (vedi :data:`WINDOW_SIZE`, :data:`LANE_OFFSETS`).
"""

from __future__ import annotations

from typing import Final

# --------------------------------------------------------------------------- #
# Finestra e ciclo di gioco
# --------------------------------------------------------------------------- #
TITLE: Final[str] = "CHROMA RUNNER"
VERSION: Final[str] = "1.0"

WIDTH: Final[int] = 960
HEIGHT: Final[int] = 600
WINDOW_SIZE: Final[tuple[int, int]] = (WIDTH, HEIGHT)
FPS: Final[int] = 60

# --------------------------------------------------------------------------- #
# Motore prospettico (pseudo-3D)
#
# La proiezione usa la formula richiesta dalle specifiche:
#
#       S = d / (d + z)
#
# dove ``z`` e` la profondita` virtuale dell'entita` (0 = piano del giocatore,
# valori crescenti = piu` lontano verso l'orizzonte) e ``d`` (:data:`FOCAL_D`)
# e` la distanza focale della camera.  ``S`` e` il fattore di scala risultante,
# pari a 1 sul piano vicino e tendente a 0 verso l'orizzonte.
# --------------------------------------------------------------------------- #
VANISH_X: Final[int] = WIDTH // 2       # ascissa del punto di fuga
HORIZON_Y: Final[int] = 180             # ordinata della linea d'orizzonte
GROUND_Y: Final[int] = 560              # ordinata del piano vicino (z = 0)
FOCAL_D: Final[float] = 6.0             # 'd' nella formula S = d / (d + z)
MAX_DEPTH: Final[float] = 60.0          # z di spawn (orizzonte logico)
DESPAWN_Z: Final[float] = -4.0          # z oltre il quale l'entita` e` rimossa
COLLISION_Z: Final[float] = 0.0         # piano su cui avviene la collisione

# Corsie: 3 corsie discrete (0 = sinistra, 1 = centro, 2 = destra).
LANE_COUNT: Final[int] = 3
NEAR_LANE_SPACING: Final[float] = 165.0  # semipasso tra corsie a z = 0 (px)
# Offset orizzontale (a z = 0) del centro di ciascuna corsia rispetto al
# punto di fuga; tupla immutabile perche` e` un vettore di riferimento fisso.
LANE_OFFSETS: Final[tuple[float, ...]] = tuple(
    (lane - (LANE_COUNT - 1) / 2.0) * NEAR_LANE_SPACING for lane in range(LANE_COUNT)
)

# --------------------------------------------------------------------------- #
# Giocatore e manovre fisiche
# --------------------------------------------------------------------------- #
PLAYER_START_LANE: Final[int] = 1        # corsia centrale
PLAYER_BASE_W: Final[int] = 78           # larghezza avatar a S = 1 (px)
PLAYER_BASE_H: Final[int] = 104          # altezza avatar a S = 1 (px)

JUMP_DURATION: Final[float] = 0.66       # durata totale del salto (s)
JUMP_HEIGHT: Final[float] = 150.0        # altezza massima del salto (px)
SLIDE_DURATION: Final[float] = 0.58      # durata della scivolata (s)
LANE_CHANGE_TIME: Final[float] = 0.12    # interpolazione cambio corsia (s)

START_LIVES: Final[int] = 3
INVULNERABILITY_TIME: Final[float] = 1.3  # invulnerabilita` dopo un colpo (s)

# --------------------------------------------------------------------------- #
# Inventario cromatico
# --------------------------------------------------------------------------- #
# Il buffer di inventario e` una "lista a capacita` fissa" (requisito della
# traccia) con capacita` 1: il giocatore possiede un colore corrente e puo`
# tenere in serbo un solo colore raccolto, da usare con Swap o Fuse.
INVENTORY_CAPACITY: Final[int] = 1
PLAYER_START_COLOR: Final[str] = "blue"   # colore corrente iniziale

# --------------------------------------------------------------------------- #
# Difficolta` a livelli
#
# La scena e` unica e si ripete all'infinito, ma attraversa tre livelli di
# difficolta` con transizione automatica in base alla distanza percorsa:
#   * Livello 1: velocita` base, solo gate primari;
#   * Livello 2: velocita` maggiorata, solo gate primari;
#   * Livello 3: velocita` massima + comparsa dei gate di colore composto.
# --------------------------------------------------------------------------- #
BASE_SPEED: Final[float] = 15.0          # velocita` iniziale (unita` z / s)
MAX_SPEED: Final[float] = 33.0           # tetto di velocita`

LEVEL_2_DISTANCE: Final[float] = 420.0   # soglia di passaggio al livello 2
LEVEL_3_DISTANCE: Final[float] = 950.0   # soglia di passaggio al livello 3
# Velocita` obiettivo di ciascun livello (indice 0 -> livello 1).
LEVEL_SPEEDS: Final[tuple[float, float, float]] = (15.0, 23.0, 30.0)
SPEED_EASE: Final[float] = 1.5           # rapidita` di adeguamento alla velocita`

# I gate di colore composto compaiono a partire dal livello 3.
SECONDARY_GATE_DISTANCE: Final[float] = LEVEL_3_DISTANCE

DISTANCE_SCORE: Final[float] = 1.0       # punti per unita` z percorsa
GEM_SCORE: Final[int] = 25               # punti per gemma raccolta
GATE_SCORE: Final[int] = 120             # punti per gate superato

# --------------------------------------------------------------------------- #
# Power-up (estensione ispirata al mockup di riferimento)
# --------------------------------------------------------------------------- #
POWERUP_CHARGE_MAX: Final[float] = 100.0   # carica necessaria allo scudo
POWERUP_CHARGE_PER_PRISM: Final[float] = 50.0
SHIELD_DURATION: Final[float] = 5.0        # durata dello scudo (s)

# --------------------------------------------------------------------------- #
# Spawner
# --------------------------------------------------------------------------- #
SPAWN_Z_GAP: Final[float] = 11.0         # distanza z minima tra ondate
GEM_LEAD_DISTANCE: Final[float] = 22.0    # anticipo z con cui pre-spawnare le
#                                           gemme "ricetta" prima di un gate

# --------------------------------------------------------------------------- #
# Ambiente reinforcement learning (opzionale)
# --------------------------------------------------------------------------- #
RL_STEP_DT: Final[float] = 1.0 / FPS
RL_DEFAULT_DISTANCE_LIMIT: Final[float] = 3000.0
RL_DISTANCE_SATURATION: Final[float] = 3000.0
RL_ENTITY_SLOTS_PER_LANE: Final[int] = 4
RL_GATE_SLOTS: Final[int] = 4
RL_TERMINAL_PENALTY: Final[float] = 4.0
RL_HIT_PENALTY: Final[float] = 1.0
RL_SAFETY_MARGIN_STEPS: Final[int] = 120
