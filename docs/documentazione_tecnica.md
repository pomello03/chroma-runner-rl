# 1. Oggetto

**Chroma Runner** è un videogioco arcade *endless runner* in terza persona con
prospettiva **pseudo-3D a tre corsie**, sviluppato in **Python 3** con la
libreria **Pygame**. Il giocatore controlla un avatar inquadrato di spalle che
avanza lungo una carreggiata spaziale: deve raccogliere **gemme cromatiche
primarie**, combinarle tramite i comandi **Swap** e **Fuse** per ottenere il
colore necessario a superare le barriere (**gate**), e al tempo stesso evitare
gli **ostacoli fisici** di corsia eseguendo manovre di **salto** o **scivolata**
con tempismo preciso.

La velocità del flusso di gioco aumenta progressivamente attraverso tre livelli
di difficoltà; il punteggio, basato sulla distanza utile percorsa, viene
memorizzato in una classifica locale. L'accesso è protetto da
un'autenticazione utente con password memorizzate esclusivamente come hash
salati.

Il progetto è interamente strutturato secondo il paradigma **orientato agli
oggetti** e non richiede, per l'esecuzione su GNU/Linux, alcuna dipendenza
esterna oltre a Pygame.

![Scena di gioco (livello 1): gate primario, gemme, ostacoli e HUD.](immagini/gameplay_lvl1.png)

# 2. Scopo

L'applicazione unisce le meccaniche tradizionali dei giochi di riflesso
geometrico con elementi di **micro-gestione strategica delle risorse**,
creando un'esperienza ad alto impatto cinetico.

**Problematica risolta.** I classici runner tridimensionali si limitano a
richiedere uno spostamento laterale ripetitivo per evitare ostacoli statici.
Chroma Runner elimina la monotonia introducendo un **doppio livello di
interazione asincrona**: mentre le barriere cromatiche a schermo intero
richiedono una risoluzione logica di combinazione dei colori nell'inventario,
gli ostacoli fisici disposti sulle singole corsie spezzano la traiettoria di
corsa, obbligando il giocatore a saltare o a chinarsi e aggiungendo una
dimensione verticale ai riflessi.

**Obiettivo didattico.** Il progetto dimostra le competenze di programmazione a
oggetti e l'uso consapevole delle strutture dati: dizionari indicizzati da
`frozenset`, liste dinamiche sincronizzate, liste a capacità fissa e `tuple`
immutabili, oltre alla persistenza dei dati su file JSON e su database SQLite.

# 3. Analisi tecnica

## 3.1 Tecnologie e librerie

- **Linguaggio:** Python 3.10+ (uso di type hint moderni come `list[str]`,
  `dict[frozenset[str], str]`, `X | None`).
- **Libreria grafica:** Pygame (ciclo di rendering, delta-time, polling degli
  input da tastiera).
- **Libreria standard:** `json` (classifica), `sqlite3` (utenti), `hashlib`,
  `hmac`, `secrets` (autenticazione), `enum`, `dataclasses`, `random`, `math`.
- **Grafica:** interamente **procedurale** (nessun asset esterno): sfondo
  stellato, gemme, prismi, ostacoli e avatar sono disegnati a runtime con le
  primitive di Pygame. Questo garantisce un progetto autocontenuto.
- **Compatibilità:** i percorsi persistenti sono oggetti `Path` assoluti,
  calcolati a runtime a partire da `Path(__file__).resolve()`. Non esistono
  percorsi legati a Windows, a un nome utente o alla directory corrente.

## 3.2 Architettura a oggetti

Il software è organizzato in classi con responsabilità ben separate, secondo
l'architettura prevista dallo studio di fattibilità:

- **`Game`** — inizializza i sottosistemi, governa il *game loop*, monitora il
  punteggio e gestisce la transizione tra gli stati applicativi.
- **`Player`** — modella l'avatar; implementa la macchina a stati interna per
  le animazioni fisiche (Corsa, Salto, Scivolata) e i metodi di gestione del
  buffer cromatico (Swap e Fuse).
- **`Obstacle`** — classe base per le insidie stradali, specializzata nelle
  sottoclassi **`Gate`** (barriera cromatica totale) e **`BoxObstacle`**
  (ostacolo fisico di corsia, alto o basso).
- **`Gem`** — modella le gemme collezionabili sparse sulle tre corsie.
- **`Spawner`** — algoritmo procedurale che distribuisce ostacoli e gemme
  verificandone preventivamente la risolvibilità.
- **`Classifica`** — gestisce l'I/O dei record storici su file JSON locale.
- **`Projection`** — motore prospettico che converte le coordinate del mondo in
  coordinate schermo.
- **`Track`** — contiene le liste sincronizzate delle entità, ne governa lo
  scorrimento e il rendering, e risolve collisioni e raccolte.
- **`UserDatabase`** — gestione degli utenti su database SQLite.

Lo stato dell'applicazione è modellato come **macchina a stati finiti**:

[[FLOWCHART:states]]

### Separazione tra backend e frontend

Non trattandosi di un sito web, i termini *backend* e *frontend* indicano due
insiemi di responsabilità interne alla stessa applicazione desktop:

| Area | Moduli principali | Responsabilità |
|------|-------------------|----------------|
| Backend applicativo | `auth.py`, `database.py`, `classifica.py`, `colors.py`, `difficulty.py`, `perspective.py`, `entities/`, `world/` | regole, dati, persistenza, simulazione e algoritmi |
| Frontend Pygame | `ui/screens.py`, `ui/hud.py`, `assets.py` | schermate, HUD, font, grafica e feedback visivo |
| Coordinamento | `game.py`, `states.py`, `main.py` | input, macchina a stati, aggiornamento e selezione della vista |

La separazione è intenzionalmente pragmatica: le entità possiedono anche il
proprio metodo `draw()`, quindi non è un MVC rigido. La logica verificata dai
test, però, resta utilizzabile senza aprire una finestra; solo il rendering e
l'orchestrazione dipendono direttamente da Pygame.

## 3.3 Motore prospettico (pseudo-3D)

L'unica matematica tridimensionale del gioco è la proiezione prospettica, che
usa la formula prevista dalla traccia:

[[FORMULA]]

dove `z` è la profondità virtuale dell'entità (0 = piano del giocatore, valori
crescenti verso l'orizzonte) e `d` è la distanza focale della camera. Il
fattore di scala `S` vale 1 sul piano vicino e tende a 0 verso l'orizzonte. Da
`S` derivano l'ordinata verticale (interpolata tra orizzonte e piano vicino),
l'ascissa delle corsie (che convergono verso il punto di fuga) e la dimensione
di ogni sprite.

```python
def scale_at(self, z: float) -> float:
    '''
        Funzione: scale_at
        Calcola il fattore di scala S alla profondità z.
        Parametri formali:
            float z -> Profondità virtuale del punto.
        Valore di ritorno:
            float -> Fattore S = d / (d + z).
    '''
    denom = self.focal_d + z
    if denom < 0.5:            # evita divisioni per zero quando z -> -d
        denom = 0.5
    return self.focal_d / denom
```

Le entità nascono lontane (`z ≈ 60`) e avanzano verso `z = 0`; la classe
`Projection` isola completamente questa geometria dal resto del gioco.

## 3.4 Strutture dati

Coerentemente con gli obiettivi didattici, il progetto impiega in modo mirato
diverse strutture dati:

- **Dizionario indicizzato da `frozenset`** — la tabella di fusione dei colori.
  L'uso del `frozenset` come chiave rende la combinazione **indipendente
  dall'ordine** di acquisizione e garantisce ricerche in tempo costante:

```python
FUSION: dict[frozenset[str], str] = {
    frozenset({"red", "yellow"}): "orange",
    frozenset({"blue", "yellow"}): "green",
    frozenset({"red", "blue"}): "purple",
}
```

- **Liste dinamiche sincronizzate** — gemme, gate e ostacoli sono conservati in
  liste separate (`Track.gems`, `Track.gates`, `Track.obstacles`), aggiornate
  ciclicamente in base alla coordinata di avanzamento `z`.
- **Lista a capacità fissa** — il buffer di inventario del giocatore è una
  lista di capacità 1: conserva al più un colore in serbo.
- **`tuple` immutabili** — le palette RGB e i vettori di riferimento costanti
  (es. gli offset delle corsie in `config.LANE_OFFSETS`) sono definiti come
  tuple, per esprimerne l'immutabilità logica.

## 3.5 Meccanica cromatica: Swap e Fuse

Il giocatore possiede un **colore corrente** (inizialmente blu) e un inventario
da uno slot. Raccogliendo una gemma, il suo colore va nell'inventario. Due
comandi manipolano questi colori:

- **Swap** porta in corrente il colore in serbo, svuotando lo slot.
- **Fuse** combina il colore corrente con quello in inventario, ottenendo il
  colore composto (necessario per i gate avanzati).

```python
def swap(self) -> bool:
    '''
        Funzione: swap
        Porta in corrente il colore conservato nell'inventario.
        Parametri formali:
            Nessuno.
        Valore di ritorno:
            bool -> True se lo scambio è stato eseguito.
    '''
    if not self.inventory:
        return False
    self.current_color = self.inventory.pop()
    return True

def fuse(self) -> bool:
    '''
        Funzione: fuse
        Fonde il colore corrente con quello nell'inventario.
        Parametri formali:
            Nessuno.
        Valore di ritorno:
            bool -> True se la combinazione è valida.
    '''
    if not self.inventory:
        return False
    result = colors.fuse(self.current_color, self.inventory[-1])
    if result is None:
        return False
    self.current_color = result
    self.inventory.pop()
    return True
```

Un **gate** viene superato solo se `player.current_color` coincide con il
colore del gate; in caso contrario il giocatore subisce un colpo.

## 3.6 Generazione procedurale risolvibile (Spawner)

Lo `Spawner` distribuisce le entità lungo una "frontiera" di profondità,
emettendo **segmenti atomici** (cluster di gemme, ondate di ostacoli, sfide
gate). La caratteristica distintiva è la **verifica preventiva di
risolvibilità**, su due piani:

- **Risolvibilità spaziale** — ogni ondata di ostacoli lascia libera almeno una
  corsia, così che il giocatore possa sempre evitarla cambiando corsia.
- **Risolvibilità logica** — prima di ogni gate vengono collocate le gemme che
  ne compongono il colore. Per un gate primario si genera una gemma di quel
  colore; per un gate composto `C = p1 + p2` si generano, su corsie
  raggiungibili in sequenza, le gemme `p1` e `p2`, così che il giocatore possa
  raccoglierle, usare Swap e infine Fuse.

```python
if colors.is_primary(color):
    needed = (color,)                 # gate primario: una gemma
else:
    needed = colors.recipe(color)     # gate composto: i due primari

for i, primary in enumerate(needed):  # gemme "ricetta" prima del gate
    gems.append(Gem(lanes[i % LANE_COUNT], self._frontier - distance, primary))
    self._frontier += _GEM_STEP
self._frontier += _GATE_LEAD
gates.append(Gate(self._frontier - distance, color))
```

Entrambe le invarianti sono verificate dai test automatici in
`tests/test_spawner.py`.

## 3.7 Difficoltà a livelli

La scena è unica e infinita, ma attraversa **tre livelli** con transizione
automatica in base alla distanza:

- **Livello 1 — CRUISE:** velocità base, solo gate di colore primario.
- **Livello 2 — OVERDRIVE:** velocità maggiorata, ancora gate primari.
- **Livello 3 — CHROMA STORM:** velocità massima e comparsa dei **gate di
  colore composto**, che obbligano all'uso della fusione.

Il modulo `difficulty.py` calcola livello e velocità obiettivo dalla distanza;
`Track` adegua la velocità corrente con un *easing* graduale.

![Scena di livello 3: gate composto (viola), scivolata sotto un box alto e scudo attivo.](immagini/gameplay_lvl3.png)

## 3.8 Ciclo di gioco e delta-time

Il *game loop* calcola a ogni iterazione il **delta-time** (tempo trascorso dal
frame precedente) e lo usa per aggiornare fisica e scorrimento in modo
indipendente dal frame-rate. La collisione non è a pixel ma **logica**: scatta
quando un'entità attraversa il piano del giocatore (`z = 0`), confrontando
corsia e stato dell'avatar.

[[FLOWCHART:loop]]

## 3.9 Autenticazione e persistenza

- **Utenti (SQLite).** Gli utenti sono memorizzati in un database SQLite
  (modulo standard `sqlite3`). Si conservano lo `username` in chiaro, la
  **chiave (salt)** e l'**hash** della password, derivato con
  **PBKDF2-HMAC-SHA256**. Al login la password digitata viene ri-derivata con
  la stessa chiave e confrontata (a tempo costante) con l'hash memorizzato. Due
  utenti predefiniti vengono inseriti automaticamente al primo avvio; non è
  possibile crearne di nuovi dall'interfaccia.
- **Classifica (JSON).** I record (nome, punteggio, distanza) sono salvati su
  `data/record.json` tramite il modulo `json`, ordinati per punteggio
  decrescente e limitati a 10 voci. Il database utenti è
  `data/chroma_runner.db`; la cartella viene creata automaticamente.

## 3.10 Portabilità GNU/Linux e distribuzione

Il progetto non usa il Registro di Windows, collegamenti `.lnk`, file batch,
lettere di unità o separatori `\\` scritti a mano. Tutti i percorsi sono
costruiti con `pathlib`, quindi Python usa automaticamente il separatore
corretto del sistema. I due entry point supportati sono:

```bash
python3 run.py
python3 -m chroma_runner
```

Il launcher opzionale `avvia_gioco.sh` risolve la propria directory fisica in
un percorso assoluto prima di invocare Python; funziona quindi anche se viene
richiamato da un'altra directory. I file modificabili sono isolati in `data/`
e non vengono distribuiti nello ZIP iniziale: sono creati al primo avvio.

La verifica finale è stata eseguita in **Ubuntu 26.04 LTS / WSL2**, con Python
3.14, driver SDL video/audio `dummy`, installazione delle sole dipendenze di
`requirements.txt`, suite automatica e avvio headless del gioco.

## 3.11 Qualità del codice e formato delle docstring

Le funzioni e i metodi applicativi dichiarano i tipi di tutti i parametri e
del valore restituito. Le 143 docstring presenti nel codice applicativo e
negli strumenti documentali adottano uniformemente il formato richiesto:

```python
def funzione(parametro: int) -> bool:
    '''
        Funzione: funzione
        Descrizione sintetica della procedura.
        Parametri formali:
            int parametro -> Descrizione del parametro.
        Valore di ritorno:
            bool -> Descrizione del valore restituito.
    '''
```

I commenti in linea sono riservati alle scelte non ovvie: garanzie di
risolvibilità, ordine di rendering, collisione per attraversamento, sicurezza
crittografica e protezioni numeriche. Evitare di commentare banalmente ogni
assegnazione mantiene il codice leggibile senza trasformarlo in un romanzo
annotato male.

# 4. Commenti su procedure particolari

- **Collisione per attraversamento.** Invece di test di sovrapposizione a
  pixel, ogni entità memorizza la profondità del frame precedente; il metodo
  `crossed_player()` rileva l'esatto istante in cui `z` passa il piano del
  giocatore. Ciò rende il rilevamento robusto anche a velocità elevate (nessun
  "tunneling") e computazionalmente economico.
- **Fusione indipendente dall'ordine.** L'uso del `frozenset` come chiave del
  dizionario di fusione elimina la necessità di gestire tutte le permutazioni
  delle coppie di colori: `{"red","yellow"}` e `{"yellow","red"}` sono la
  stessa chiave.
- **Sicurezza delle password.** Le password non sono mai salvate in chiaro:
  PBKDF2 con salt univoco per utente e 200.000 iterazioni rende costoso un
  attacco a forza bruta; il confronto usa `hmac.compare_digest` per non esporre
  informazioni di *timing*.
- **Generazione garantita risolvibile.** L'emissione atomica dei segmenti
  assicura che ogni gate abbia sempre, nello stesso "respiro" di gioco, le
  gemme necessarie a comporne il colore: il giocatore non si trova mai in una
  situazione impossibile.

# 5. Guida utente (input e output)

**Installazione e avvio.** Dalla cartella estratta:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 run.py
```

In alternativa si può usare `python3 -m chroma_runner` oppure
`bash avvia_gioco.sh`. Non servono database o asset già predisposti.

**Login.** Inserire le credenziali di uno dei due utenti predefiniti
(`TAB` per cambiare campo, `INVIO` per confermare):

| Utente | Password     |
|--------|--------------|
| `papa` | `massimo` |
| `fra`  | `bonino`  |

![Schermata di accesso.](immagini/login.png)

**Comandi di gioco.**

| Tasto        | Azione                                   |
|--------------|------------------------------------------|
| `A` / `←`    | Cambia corsia a sinistra                 |
| `D` / `→`    | Cambia corsia a destra                   |
| `W` / `↑`    | Salta (supera i box bassi)               |
| `S` / `↓`    | Scivola (passa sotto i box alti)         |
| `J`          | Swap: attiva il colore in inventario     |
| `K`          | Fuse: fonde i due colori                 |
| `P` / `ESC`  | Pausa                                    |
| `H` (menu)   | Mostra la classifica                     |

**Cosa dare in input.** Le pressioni dei tasti sopra elencati: il colore
corrente va reso uguale a quello del prossimo gate (indicato in alto dalla
scritta *NEXT GATE*), raccogliendo le gemme giuste e usando Swap/Fuse; gli
ostacoli vanno superati con salto, scivolata o cambio di corsia.

**Cosa aspettarsi in output.** A schermo: punteggio corrente e record, vite
residue, livello di difficoltà, barra del power-up, colore corrente e inventario,
indicatore del prossimo gate. Al termine della partita il punteggio viene
inserito nella classifica (`data/record.json`) e mostrato nella schermata di
Game Over. Al primo avvio viene anche creato `data/chroma_runner.db` con i due
utenti predefiniti; le password nel database non sono leggibili in chiaro.

![Menu principale.](immagini/menu.png)

![Classifica dei record (high score).](immagini/scores.png)

# 6. Conclusioni

Chroma Runner realizza pienamente gli obiettivi dello studio di fattibilità:
un runner pseudo-3D fluido e originale, in cui la meccanica cromatica Swap/Fuse
aggiunge un livello strategico assente nei runner tradizionali. Il codice è
interamente orientato agli oggetti, documentato con docstring e type hint, e
corredato da una suite di **44 test automatici** che verificano — tra l'altro —
la correttezza della fusione dei colori, della formula prospettica e delle
garanzie di risolvibilità del generatore procedurale.

Il progetto è autocontenuto (grafica procedurale, nessun asset esterno) e
funziona nativamente su GNU/Linux con la sola dipendenza da Pygame. Possibili
sviluppi futuri includono l'aggiunta di effetti sonori, di nuove tipologie di
gate e di una modalità con ostacoli mobili.

![Schermata di fine partita con la classifica.](immagini/gameover.png)
