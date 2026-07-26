# CHROMA RUNNER

Endless runner pseudo-3D a tre corsie con meccanica cromatica Swap/Fuse,
sviluppato in Python 3 e Pygame.

## Requisiti

- Python 3.10 o successivo;
- sistema Windows o GNU/Linux con ambiente grafico;
- dipendenza runtime indicata in `requirements.txt`.

## Installazione

Da terminale, nella cartella estratta:

```bash
python -m venv .venv
```

Attivazione dell'ambiente:

```text
Windows:  .venv\Scripts\activate
Linux:    source .venv/bin/activate
```

Installazione e avvio, identici sui due sistemi:

```bash
python -m pip install -r requirements.txt
python run.py
```

Su Windows si può anche eseguire `avvia_gioco.bat`; su GNU/Linux,
`bash avvia_gioco.sh`. Su installazioni
Debian/Ubuntu minimali, se `venv` non è disponibile, installare prima il
pacchetto di sistema `python3-venv`.

## Ambiente RL opzionale

L'adapter usa direttamente la dinamica reale del gioco, con un'azione per
frame fisso da 1/60 s. Per usarlo in headless installare le dipendenze
aggiuntive:

```bash
python -m pip install -r requirements-rl.txt
```

Esempio minimo:

```python
from chroma_runner.rl import ChromaRunnerEnv

env = ChromaRunnerEnv(render_mode=None, episode_distance_limit=3000.0)
observation, info = env.reset(seed=7)
observation, reward, terminated, truncated, info = env.step(0)  # no-op
env.close()
```

Lo spazio azioni è discreto: no-op, sinistra, destra, salto, scivolata,
swap e fuse. L'osservazione è un vettore `float32` normalizzato di 166 valori;
`render_mode="rgb_array"` abilita il rendering senza cambiare la dinamica.

## Dati locali e credenziali

Al primo avvio il gioco crea il database locale e semina gli account demo
definiti in `chroma_runner/database.py`. Sono credenziali esclusivamente per
lo sviluppo locale: sostituirle prima di qualunque distribuzione pubblica.

## Comandi

| Tasto | Azione |
|-------|--------|
| `A` / `D` oppure frecce sinistra/destra | cambia corsia |
| `W` / freccia su | salta un box basso |
| `S` / freccia giù | scivola sotto un box alto |
| `J` | Swap del colore in inventario |
| `K` | Fuse dei due colori |
| `P` / `ESC` | pausa |
| `H` nel menu | classifica |

## Dati creati al primo avvio

Il gioco crea automaticamente, accanto al package:

- `data/chroma_runner.db` per gli utenti;
- `data/record.json` per i dieci migliori punteggi.

La cartella `data/` non è inclusa nella consegna iniziale.

## Verifica GNU/Linux

La consegna è stata verificata su Ubuntu 26.04 LTS / WSL2 con Python 3.14.4
e pygame-ce 2.5.7: 55 test automatici superati e avvio/chiusura headless del
game loop completati.

La documentazione tecnica principale è in `docs/documentazione_tecnica.md`.
