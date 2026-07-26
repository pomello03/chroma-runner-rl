"""Orchestratore principale: game loop, stati e input.

La classe :class:`Game` inizializza i sottosistemi (finestra, database utenti,
classifica, mondo, HUD, schermate), governa il game loop con calcolo del
delta-time e implementa la macchina a stati applicativa: LOGIN -> MENU ->
PLAYING -> GAME_OVER, con le diramazioni verso SCORES e PAUSED.
"""

from __future__ import annotations

import pygame

from . import config
from .classifica import Classifica
from .database import UserDatabase
from .entities.player import Player
from .states import GameState
from .ui.hud import HUD
from .ui.screens import LoginForm, Screens
from .world.track import Track

# Massimo passo di integrazione: evita salti fisici se un frame dura troppo.
_MAX_DT = 0.05


class Game:
    """Applicazione di gioco completa (finestra, stati e ciclo principale)."""

    def __init__(self) -> None:
        '''
            Funzione: __init__
            Inizializza Pygame, la finestra e tutti i sottosistemi.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        pygame.init()
        pygame.display.set_caption(f"{config.TITLE} PC - v{config.VERSION}")
        self.surface = pygame.display.set_mode(config.WINDOW_SIZE)
        self.clock = pygame.time.Clock()
        self.running = True

        # Sottosistemi persistenti.
        self.users = UserDatabase()
        self.classifica = Classifica()
        self.screens = Screens()
        self.hud = HUD()
        self.login_form = LoginForm()

        # Stato di gioco (ricreato ad ogni partita).
        self.track = Track()
        self.player = Player()

        self.state = GameState.LOGIN
        self.username: str = ""
        self._last_rank: int = 0
        self._flash: float = 0.0   # intensita` del lampo rosso dopo un colpo

    # ------------------------------------------------------------------ #
    # Ciclo principale
    # ------------------------------------------------------------------ #
    def run(self) -> None:
        '''
            Funzione: run
            Esegue il game loop finche` la finestra resta aperta.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        while self.running:
            dt = min(self.clock.tick(config.FPS) / 1000.0, _MAX_DT)
            self._handle_events()
            self._update(dt)
            self._draw()
            pygame.display.flip()
        pygame.quit()
        self.users.close()

    # ------------------------------------------------------------------ #
    # Gestione eventi (dipendente dallo stato)
    # ------------------------------------------------------------------ #
    def _handle_events(self) -> None:
        '''
            Funzione: _handle_events
            Smista gli eventi Pygame allo stato corrente.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                self._handle_keydown(event)

    def _handle_keydown(self, event: pygame.event.Event) -> None:
        '''
            Funzione: _handle_keydown
            Gestisce un evento ``KEYDOWN`` in base allo stato applicativo.
            Parametri formali:
                pygame.event.Event event -> Evento tastiera di Pygame.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        if self.state is GameState.LOGIN:
            self._handle_login_key(event)
        elif self.state is GameState.MENU:
            self._handle_menu_key(event)
        elif self.state is GameState.SCORES:
            if event.key in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_KP_ENTER):
                self.state = GameState.MENU
        elif self.state is GameState.PLAYING:
            self._handle_playing_key(event)
        elif self.state is GameState.PAUSED:
            if event.key in (pygame.K_p, pygame.K_ESCAPE):
                self.state = GameState.PLAYING
            elif event.key == pygame.K_m:
                self.state = GameState.MENU
        elif self.state is GameState.GAME_OVER:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self._start_new_game()
            elif event.key == pygame.K_m:
                self.state = GameState.MENU

    def _handle_login_key(self, event: pygame.event.Event) -> None:
        '''
            Funzione: _handle_login_key
            Gestisce l'input della schermata di login.
            Parametri formali:
                pygame.event.Event event -> Evento tastiera di Pygame.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        if event.key == pygame.K_ESCAPE:
            self.running = False
            return
        if self.login_form.handle_key(event) == "submit":
            user = self.login_form.username.strip()
            if self.users.authenticate(user, self.login_form.password):
                self.username = user
                self.login_form.reset()
                self.state = GameState.MENU
            else:
                self.login_form.error = "Credenziali non valide"
                self.login_form.password = ""

    def _handle_menu_key(self, event: pygame.event.Event) -> None:
        '''
            Funzione: _handle_menu_key
            Gestisce l'input del menu principale.
            Parametri formali:
                pygame.event.Event event -> Evento tastiera di Pygame.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self._start_new_game()
        elif event.key == pygame.K_h:
            self.state = GameState.SCORES
        elif event.key == pygame.K_ESCAPE:
            self.running = False

    def _handle_playing_key(self, event: pygame.event.Event) -> None:
        '''
            Funzione: _handle_playing_key
            Gestisce i comandi durante la partita.
            Parametri formali:
                pygame.event.Event event -> Evento tastiera di Pygame.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        if event.key in (pygame.K_a, pygame.K_LEFT):
            self.player.move_left()
        elif event.key in (pygame.K_d, pygame.K_RIGHT):
            self.player.move_right()
        elif event.key in (pygame.K_w, pygame.K_UP):
            self.player.jump()
        elif event.key in (pygame.K_s, pygame.K_DOWN):
            self.player.slide()
        elif event.key == pygame.K_j:
            self.player.swap()
        elif event.key == pygame.K_k:
            self.player.fuse()
        elif event.key in (pygame.K_p, pygame.K_ESCAPE):
            self.state = GameState.PAUSED

    # ------------------------------------------------------------------ #
    # Aggiornamento
    # ------------------------------------------------------------------ #
    def _start_new_game(self) -> None:
        '''
            Funzione: _start_new_game
            Prepara e avvia una nuova partita.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self.track.reset()
        self.player = Player()
        self._flash = 0.0
        self.state = GameState.PLAYING

    def _update(self, dt: float) -> None:
        '''
            Funzione: _update
            Aggiorna la simulazione quando lo stato lo richiede.
            Parametri formali:
                float dt -> Delta-time in secondi.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self._flash = max(0.0, self._flash - dt)
        if self.state is not GameState.PLAYING:
            return

        self.player.update(dt)
        if self.track.update(dt, self.player):
            self._flash = 1.0

        if self.player.lives <= 0:
            self._end_game()

    def _end_game(self) -> None:
        '''
            Funzione: _end_game
            Conclude la partita registrando il punteggio in classifica.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        self._last_rank = self.classifica.add_score(
            self.track.score, int(self.track.distance), name=self.username or "PAPA"
        )
        self.state = GameState.GAME_OVER

    # ------------------------------------------------------------------ #
    # Disegno
    # ------------------------------------------------------------------ #
    def _draw(self) -> None:
        '''
            Funzione: _draw
            Disegna la schermata corrispondente allo stato applicativo.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        if self.state is GameState.LOGIN:
            self.screens.draw_login(self.surface, self.login_form, self.users.usernames)
        elif self.state is GameState.MENU:
            self.screens.draw_menu(self.surface, self.username, self.classifica.best())
        elif self.state is GameState.SCORES:
            self.screens.draw_scores(self.surface, self.classifica)
        elif self.state in (GameState.PLAYING, GameState.PAUSED):
            self.track.draw(self.surface, self.player)
            self.hud.draw(self.surface, self.player, self.track, self.classifica.best())
            self._draw_flash()
            if self.state is GameState.PAUSED:
                self.screens.draw_pause(self.surface)
        elif self.state is GameState.GAME_OVER:
            self.screens.draw_game_over(
                self.surface, self.track.score, self.classifica.best(),
                self._last_rank, self.classifica,
            )

    def _draw_flash(self) -> None:
        '''
            Funzione: _draw_flash
            Disegna un lampo rosso a schermo intero dopo un colpo subito.
            Parametri formali:
                Nessuno.
            Valore di ritorno:
                None -> La funzione non restituisce alcun valore.
        '''
        if self._flash <= 0.0:
            return
        veil = pygame.Surface(config.WINDOW_SIZE, pygame.SRCALPHA)
        veil.fill((233, 69, 96, int(90 * self._flash)))
        self.surface.blit(veil, (0, 0))
