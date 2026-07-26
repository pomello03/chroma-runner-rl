"""Avatar del giocatore: macchina a stati fisici e inventario cromatico.

La classe :class:`Player` modella l'astronauta inquadrato di spalle.  Riunisce
tre responsabilita`:

1. **Macchina a stati fisici** (:class:`PlayerState`): CORSA, SALTO, SCIVOLATA.
   Lo stato determina l'offset verticale e la geometria della hitbox usata
   nelle collisioni con gli ostacoli alti/bassi.
2. **Gestione del colore** (Swap / Fuse) su un inventario a capacita` fissa.
3. **Disegno** dell'avatar in pixel-art, tinto con il colore corrente.
"""

from __future__ import annotations

import math
from enum import Enum, auto

import pygame

from .. import colors, config
from ..perspective import Projection


class PlayerState(Enum):
    """Stati fisici dell'avatar (animazioni di movimento)."""

    RUN = auto()     #: corsa normale
    JUMP = auto()    #: salto (supera i box bassi)
    SLIDE = auto()   #: scivolata (passa sotto i box alti)


class Player:
    """Avatar controllato dal giocatore.

    Attributes:
        lane: Corsia logica corrente (usata per le collisioni).
        state: Stato fisico corrente (:class:`PlayerState`).
        current_color: Colore attivo, con cui si superano i gate.
        inventory: Buffer a capacita` fissa dei colori raccolti.
        lives: Vite residue.
    """

    def __init__(self) -> None:
        '''
            Funzione: __init__
            Inizializza l'avatar al centro con il colore di partenza.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        # --- posizione / movimento laterale ---
        self.lane: int = config.PLAYER_START_LANE
        self._visual_lane: float = float(config.PLAYER_START_LANE)

        # --- macchina a stati fisici ---
        self.state: PlayerState = PlayerState.RUN
        self._state_timer: float = 0.0
        self._run_phase: float = 0.0     # fase del ciclo di corsa (animazione)

        # --- inventario cromatico (lista a capacita` fissa) ---
        self.current_color: str = config.PLAYER_START_COLOR
        self.inventory: list[str] = []

        # --- vite e stato difensivo ---
        self.lives: int = config.START_LIVES
        self._invuln_timer: float = 0.0

        # --- power-up (scudo) ---
        self.powerup_charge: float = 0.0
        self._shield_timer: float = 0.0

    # ------------------------------------------------------------------ #
    # Comandi di movimento
    # ------------------------------------------------------------------ #
    def move_left(self) -> None:
        '''
            Funzione: move_left
            Sposta l'avatar di una corsia verso sinistra (se possibile).
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        if self.lane > 0:
            self.lane -= 1

    def move_right(self) -> None:
        '''
            Funzione: move_right
            Sposta l'avatar di una corsia verso destra (se possibile).
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        if self.lane < config.LANE_COUNT - 1:
            self.lane += 1

    def jump(self) -> None:
        '''
            Funzione: jump
            Avvia un salto, ma solo se l'avatar sta correndo. Il salto non e` interrompibile ne`
            concatenabile: parte unicamente dallo stato :attr:`PlayerState.RUN`.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        if self.state is PlayerState.RUN:
            self.state = PlayerState.JUMP
            self._state_timer = 0.0

    def slide(self) -> None:
        '''
            Funzione: slide
            Avvia una scivolata, solo se l'avatar sta correndo.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        if self.state is PlayerState.RUN:
            self.state = PlayerState.SLIDE
            self._state_timer = 0.0

    # ------------------------------------------------------------------ #
    # Meccanica cromatica: raccolta, Swap, Fuse
    # ------------------------------------------------------------------ #
    def collect_color(self, color: str) -> None:
        '''
            Funzione: collect_color
            Inserisce un colore raccolto nell'inventario a capacita` fissa. Se l'unico slot e` gia`
            occupato, il nuovo colore sostituisce il precedente (l'ultima gemma raccolta ha la precedenza).
            Parametri formali:
                str color -> Nome del colore primario raccolto.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        if len(self.inventory) >= config.INVENTORY_CAPACITY:
            self.inventory.pop(0)
        self.inventory.append(color)

    def swap(self) -> bool:
        '''
            Funzione: swap
            Scambia il colore corrente con quello in inventario. Il colore corrente diventa quello
            conservato in inventario e lo slot viene svuotato (il colore precedente viene scartato).
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                bool -> ``True`` se lo scambio e` avvenuto (inventario non vuoto).
        '''
        if not self.inventory:
            return False
        self.current_color = self.inventory.pop()
        return True

    def fuse(self) -> bool:
        '''
            Funzione: fuse
            Fonde il colore corrente con quello in inventario. Se la combinazione e` valida (vedi
            :data:`chroma_runner.colors.FUSION`) il colore risultante diventa quello corrente e l'inventario
            viene svuotato; utile per ottenere i colori composti richiesti dai gate avanzati.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                bool -> ``True`` se la fusione ha prodotto un colore valido.
        '''
        if not self.inventory:
            return False
        result = colors.fuse(self.current_color, self.inventory[-1])
        if result is None:
            return False
        self.current_color = result
        self.inventory.pop()
        return True

    # ------------------------------------------------------------------ #
    # Vite, danno e power-up
    # ------------------------------------------------------------------ #
    @property
    def is_invulnerable(self) -> bool:
        '''
            Funzione: is_invulnerable
            ``True`` se l'avatar non puo` subire danni al momento.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                bool -> ``True`` se e` attiva l'invulnerabilita` temporanea o lo scudo.
        '''
        return self._invuln_timer > 0.0 or self._shield_timer > 0.0

    def hit(self) -> bool:
        '''
            Funzione: hit
            Applica un colpo all'avatar, se vulnerabile.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                bool -> ``True`` se il colpo e` andato a segno (vita persa), ``False`` se l'avatar era
                        invulnerabile (scudo o invulnerabilita` temporanea).
        '''
        if self.is_invulnerable:
            return False
        self.lives -= 1
        self._invuln_timer = config.INVULNERABILITY_TIME
        return True

    def add_powerup_charge(self, amount: float) -> None:
        '''
            Funzione: add_powerup_charge
            Aumenta la carica del power-up e attiva lo scudo se completa.
            Parametri formali:
                float amount -> Carica da aggiungere (in punti su
                                :data:`chroma_runner.config.POWERUP_CHARGE_MAX`).
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self.powerup_charge += amount
        if self.powerup_charge >= config.POWERUP_CHARGE_MAX:
            self.powerup_charge = 0.0
            self._shield_timer = config.SHIELD_DURATION

    @property
    def shield_active(self) -> bool:
        '''
            Funzione: shield_active
            ``True`` mentre lo scudo da power-up e` attivo.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                bool -> ``True`` finche` il timer dello scudo e` maggiore di zero.
        '''
        return self._shield_timer > 0.0

    @property
    def state_progress(self) -> float:
        """Restituisce il progresso normalizzato del salto o della scivolata."""
        if self.state is PlayerState.RUN:
            return 0.0
        duration = config.JUMP_DURATION if self.state is PlayerState.JUMP else config.SLIDE_DURATION
        return min(1.0, max(0.0, self._state_timer / duration))

    @property
    def invulnerability_remaining(self) -> float:
        """Restituisce il tempo residuo dell'invulnerabilita` dopo un colpo."""
        return max(0.0, self._invuln_timer)

    @property
    def shield_remaining(self) -> float:
        """Restituisce il tempo residuo dello scudo attivo."""
        return max(0.0, self._shield_timer)

    # ------------------------------------------------------------------ #
    # Aggiornamento
    # ------------------------------------------------------------------ #
    def update(self, dt: float) -> None:
        '''
            Funzione: update
            Aggiorna timer, macchina a stati e animazioni.
            Parametri formali:
                float dt -> Delta-time in secondi trascorso dall'ultimo frame.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        # Interpolazione morbida della corsia verso quella logica.
        self._visual_lane += (self.lane - self._visual_lane) * min(1.0, dt / config.LANE_CHANGE_TIME)

        # Avanzamento della macchina a stati fisici.
        if self.state is not PlayerState.RUN:
            self._state_timer += dt
            duration = config.JUMP_DURATION if self.state is PlayerState.JUMP else config.SLIDE_DURATION
            if self._state_timer >= duration:
                self.state = PlayerState.RUN
                self._state_timer = 0.0

        # Timer difensivi e ciclo di corsa.
        self._invuln_timer = max(0.0, self._invuln_timer - dt)
        self._shield_timer = max(0.0, self._shield_timer - dt)
        self._run_phase = (self._run_phase + dt * 12.0) % (2 * math.pi)

    # ------------------------------------------------------------------ #
    # Geometria per collisioni e disegno
    # ------------------------------------------------------------------ #
    def jump_offset(self) -> float:
        '''
            Funzione: jump_offset
            Offset verticale (px, verso l'alto) dovuto al salto. Usa una parabola ``h(t) = 4H * p * (1 -
            p)`` con ``p`` frazione di salto completata, cosi` da partire e tornare a 0 con il massimo a
            meta`.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                float -> L'altezza corrente del salto in pixel (0 se non in salto).
        '''
        if self.state is not PlayerState.JUMP:
            return 0.0
        p = self._state_timer / config.JUMP_DURATION
        return 4.0 * config.JUMP_HEIGHT * p * (1.0 - p)

    def height_factor(self) -> float:
        '''
            Funzione: height_factor
            Fattore di altezza dell'avatar (1 in corsa, ridotto in scivolata).
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                float -> Un valore in (0, 1] che schiaccia verticalmente l'avatar durante la scivolata,
                         coerentemente con l'abbassamento della hitbox.
        '''
        return 0.5 if self.state is PlayerState.SLIDE else 1.0

    def draw(self, surface: pygame.Surface, projection: Projection) -> None:
        '''
            Funzione: draw
            Disegna l'avatar pixel-art tinto con il colore corrente.
            Parametri formali:
                pygame.Surface surface -> Superficie di destinazione.
                Projection projection -> Motore prospettico (l'avatar e` sul piano ``z = 0``).
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        s = projection.scale_at(config.COLLISION_Z)
        # Ascissa interpolata tra le corsie per un movimento fluido.
        lane_offset = (self._visual_lane - (config.LANE_COUNT - 1) / 2.0) * config.NEAR_LANE_SPACING
        cx = projection.vanish_x + lane_offset * s
        feet_y = config.GROUND_Y - self.jump_offset()

        w = config.PLAYER_BASE_W * s
        h = config.PLAYER_BASE_H * s * self.height_factor()

        # Lampeggio durante l'invulnerabilita`: salta alcuni frame di disegno.
        if self._invuln_timer > 0.0 and int(self._invuln_timer * 20) % 2 == 0:
            return

        self._draw_avatar(surface, cx, feet_y, w, h)

        # Alone dello scudo attivo.
        if self.shield_active:
            radius = int(max(w, h) * 0.75)
            shield = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(shield, (120, 210, 255, 70), (radius, radius), radius)
            pygame.draw.circle(shield, (170, 230, 255, 180), (radius, radius), radius, width=3)
            surface.blit(shield, (cx - radius, feet_y - h / 2 - radius))

    def _draw_avatar(self, surface: pygame.Surface, cx: float, feet_y: float, w: float, h: float) -> None:
        '''
            Funzione: _draw_avatar
            Disegna il corpo dell'astronauta (visto di spalle) con animazioni avanzate.
            Parametri formali:
                pygame.Surface surface -> Superficie di destinazione.
                float cx -> Ascissa del centro dell'avatar.
                float feet_y -> Ordinata dei piedi.
                float w -> Larghezza dell'avatar in pixel.
                float h -> Altezza dell'avatar in pixel.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        suit = colors.rgb(self.current_color)
        suit_dark = tuple(max(0, c - 60) for c in suit)
        suit_light = tuple(min(255, c + 50) for c in suit)
        metal = (208, 214, 226)

        # 1. Modulazione dell'altezza (bobbing) e inclinazione (tilt)
        bob_y = abs(math.sin(self._run_phase * 2.0)) * (h * 0.05) if self.state is PlayerState.RUN else 0.0
        top_y = feet_y - h + bob_y

        tilt_x = 0.0
        if self.state is PlayerState.SLIDE:
            tilt_x = w * 0.22  # Inclinazione laterale per la scivolata

        # Ombra a terra (non risente del salto/bobbing verticalmente, ma segue la corsia)
        shadow_w = w * (0.7 if self.state is PlayerState.JUMP else 1.0)
        shadow = pygame.Surface((int(shadow_w), int(h * 0.16) + 2), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 90), shadow.get_rect())
        surface.blit(shadow, (cx - shadow_w / 2, config.GROUND_Y - h * 0.08))

        # 2. Calcolo animazione gambe
        leg_w = max(2, int(w * 0.22))
        leg_h = h * 0.34
        leg_l_swing = 0.0
        leg_r_swing = 0.0
        leg_l_lift = 0.0
        leg_r_lift = 0.0

        if self.state is PlayerState.RUN:
            # Le gambe oscillano lateralmente in sincronia (spostamento del bacino)
            swing = math.sin(self._run_phase) * (w * 0.10)
            leg_l_swing = swing
            leg_r_swing = swing
            # Il sollevamento delle gambe (lift) è alternato e le alza fisicamente da terra
            leg_l_lift = max(0.0, math.sin(self._run_phase)) * (h * 0.08)
            leg_r_lift = max(0.0, -math.sin(self._run_phase)) * (h * 0.08)
        elif self.state is PlayerState.JUMP:
            # Gambe piegate all'indietro/raccolte nel salto
            leg_l_swing = -w * 0.05
            leg_r_swing = w * 0.05
            leg_l_lift = h * 0.08
            leg_r_lift = h * 0.08
        elif self.state is PlayerState.SLIDE:
            # Gambe distese e divaricate durante lo scivolamento
            leg_l_swing = -w * 0.15
            leg_r_swing = w * 0.25
            leg_l_lift = h * 0.04
            leg_r_lift = h * 0.02

        # Gamba sinistra
        pygame.draw.rect(surface, suit_dark, (
            int(cx - w * 0.24 - leg_w / 2 + leg_l_swing + tilt_x * 0.2),
            int(feet_y - leg_h - leg_l_lift),
            leg_w,
            int(leg_h)
        ), border_radius=max(1, int(w * 0.04)))

        # Gamba destra
        pygame.draw.rect(surface, suit_dark, (
            int(cx + w * 0.24 - leg_w / 2 + leg_r_swing + tilt_x * 0.2),
            int(feet_y - leg_h - leg_r_lift),
            leg_w,
            int(leg_h)
        ), border_radius=max(1, int(w * 0.04)))

        # Jetpack (Fiamme ed effetti nel salto)
        if self.state is PlayerState.JUMP:
            flame_colors = [colors.rgb(self.current_color), suit_light, (255, 255, 255)]
            for i, f_col in enumerate(flame_colors):
                f_w = int(w * (0.24 - i * 0.06))
                f_h = int(h * (0.35 - i * 0.08) * (0.8 + 0.4 * math.sin(self._run_phase * 3.0)))
                pygame.draw.ellipse(surface, f_col, (
                    int(cx - f_w / 2 + tilt_x * 0.5),
                    int(top_y + h * 0.65),
                    f_w,
                    f_h
                ))

        # 3. Calcolo animazione braccia
        arm_w = max(2, int(w * 0.16))
        arm_h = h * 0.34
        arm_l_swing = 0.0
        arm_r_swing = 0.0

        if self.state is PlayerState.RUN:
            # Le braccia oscillano in opposizione alle gambe
            arm_l_swing = -math.sin(self._run_phase) * (h * 0.06)
            arm_r_swing = math.sin(self._run_phase) * (h * 0.06)
        elif self.state is PlayerState.JUMP:
            # Braccia alzate nel salto
            arm_l_swing = -h * 0.12
            arm_r_swing = -h * 0.12
        elif self.state is PlayerState.SLIDE:
            # Braccia aderenti al corpo durante lo scivolamento
            arm_l_swing = h * 0.04
            arm_r_swing = h * 0.04

        # Torso e Zaino (inclinati nel salto/scivolata)
        body_w = w * 0.7
        body_h = h * 0.5
        body_x = int(cx - body_w / 2 + tilt_x * 0.5)
        body_y = int(top_y + h * 0.28)
        body = pygame.Rect(body_x, body_y, int(body_w), int(body_h))

        # Braccio sinistro
        pygame.draw.rect(surface, suit_dark, (
            int(body_x - arm_w * 0.5),
            int(body_y + h * 0.02 + arm_l_swing),
            arm_w,
            int(arm_h)
        ), border_radius=max(1, int(w * 0.04)))

        # Braccio destro
        pygame.draw.rect(surface, suit_dark, (
            int(body_x + body_w - arm_w * 0.5),
            int(body_y + h * 0.02 + arm_r_swing),
            arm_w,
            int(arm_h)
        ), border_radius=max(1, int(w * 0.04)))

        # Torso principale
        pygame.draw.rect(surface, suit, body, border_radius=max(1, int(w * 0.12)))
        # Bordo scuro di contorno
        pygame.draw.rect(surface, (14, 16, 26), body, width=max(1, int(w * 0.05)), border_radius=max(1, int(w * 0.12)))

        # Spalline o luci decorative del vestito (effetto neon sci-fi)
        line_w = max(1, int(body_w * 0.08))
        line_h = int(body_h * 0.6)
        pygame.draw.rect(surface, suit_light, (int(body_x + body_w * 0.15), int(body_y + body_h * 0.2), line_w, line_h), border_radius=max(1, line_w//2))
        pygame.draw.rect(surface, suit_light, (int(body_x + body_w * 0.85 - line_w), int(body_y + body_h * 0.2), line_w, line_h), border_radius=max(1, line_w//2))

        # Zaino bombola
        pygame.draw.rect(surface, metal, (
            int(cx - w * 0.09 + tilt_x * 0.5),
            int(top_y + h * 0.32),
            int(w * 0.18),
            int(h * 0.34)
        ), border_radius=max(1, int(w * 0.08)))

        # Casco (con inclinazione)
        head_r = int(w * 0.26)
        head_c = (int(cx + tilt_x), int(top_y + h * 0.2))
        pygame.draw.circle(surface, metal, head_c, head_r)
        # Contorno casco
        pygame.draw.circle(surface, (150, 158, 172), head_c, head_r, width=max(1, head_r // 5))

        # Visiera o barra luminosa sci-fi posteriore
        bar_w = int(head_r * 1.1)
        bar_h = max(2, int(head_r * 0.22))
        pygame.draw.rect(surface, suit_light, (
            int(head_c[0] - bar_w / 2),
            int(head_c[1] - bar_h / 2),
            bar_w,
            bar_h
        ), border_radius=max(1, bar_h // 2))
