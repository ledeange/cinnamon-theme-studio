# Cinnamon Theme Studio

Applicazione desktop per **Linux Mint Cinnamon** che permette di configurare tutti gli
aspetti di un tema — **icone, pulsanti/controlli, bordi delle finestre, pannello e menu** —
con **anteprima in tempo reale**, e di salvare/applicare il risultato.

Scritta in Python 3 + GTK 3 (PyGObject), la stessa stack di Cinnamon: su Linux Mint è già
tutto presente, non serve installare dipendenze.

## Funzionalità

- **Componenti del tema**: scelta di tema Cinnamon (pannello, menu, notifiche), tema GTK
  (pulsanti, campi, applicazioni), bordi finestra (metacity) e temi icone/cursore già
  installati; ogni componente può anche essere impostato su *Personalizzato*, cioè generato
  dall'app.
- **Colori**: 18 ruoli colore (sfondo, testo, accento, selezione, pannello, barra del titolo,
  bordi, pulsanti, successo/avviso/errore…) con selettore colore e campo esadecimale.
- **Font**: interfaccia, documenti e monospace (famiglia, stile, peso e dimensione;
  nell'anteprima sono visibili su tutti i controlli e sulle due righe di prova
  "Documento" / "Monospace"). Se scegli un font non installato sul sistema l'app lo
  segnala nella barra di stato: Pango lo sostituirebbe silenziosamente con un altro font.
- **Geometria**: raggio degli angoli, spazio interno, spessore dei bordi, altezza della barra
  del titolo, dimensione icone.
- **Anteprima live**: a destra una mini-scrivania (pannello, menu, finestra con barra del
  titolo e pulsanti di chiusura, pulsanti in vari stati, campi, interruttori, barra di
  avanzamento, icone del tema selezionato, palette) ridisegnata a ogni modifica. Il CSS
  dell'anteprima è registrato sullo schermo con selettori limitati al riquadro `.cts-pv-root`
  e colori rinominati con prefisso `cts_`, quindi non altera il resto dell'app; se è
  impostato un tema di base, il suo `gtk.css` viene caricato a priorità inferiore, così
  l'anteprima mostra base + personalizzazioni.
- **File generati**: vista in sola lettura di `cinnamon.css`, `gtk.css`, `metacity-theme-3.xml`,
  `metacity-theme-1.xml` e `index.theme`.
- **Salva / Applica**: salva il tema in `~/.themes/<nome>/` e lo applica subito via gsettings
  (`org.cinnamon.theme`, `org.cinnamon.desktop.interface`, `org.cinnamon.desktop.wm.preferences`)
  e `~/.config/gtk-3.0/settings.ini`.

## Installazione

```bash
./install.sh                 # installa in ~/.local (bin, menu, icona)
# oppure avvia direttamente dalla cartella del progetto:
./cinnamon-theme-studio
```

L'app comparirà nel menu come **Cinnamon Theme Studio**.

### Risoluzione problemi

- Se durante l'installazione vedi `Could not parse file ".../code.desktop": Key file does not
  start with a group`, si tratta di un file `.desktop` preesistente e corrotto nella tua
  cartella `~/.local/share/applications` (tipicamente quello di VS Code): non è un problema
  di Cinnamon Theme Studio e non impedisce l'installazione. Il nostro file viene validato
  automaticamente dallo script.
- `gtk-update-icon-cache: No theme index file` è solo un avviso: l'icona viene installata in
  `~/.local/share/icons/hicolor/scalable/apps/` e viene trovata comunque da GTK; lo script
  aggiorna la cache solo se esiste un `index.theme` locale.
- Se il menu non mostra subito la voce, disconnettiti e rientra (o esegui
  `update-desktop-database ~/.local/share/applications`).

## Uso

1. Scegli i **Componenti**: per i componenti *Personalizzato* l'app genera i file; per gli
   altri usa i temi già presenti nel sistema.
2. Modifica **Colori**, **Font** e **Geometria**: l'anteprima a destra si aggiorna subito.
3. **Salva tema** scrive il tema in `~/.themes/<nome>/` (può essere scelto poi anche dalle
   Impostazioni dei temi di Cinnamon).
4. **Applica** applica subito tema Cinnamon, GTK, bordi finestra, icone, cursore e font al
   desktop (Cinnamon applica il tema dal vivo, senza disconnettersi). Prima di ogni Applica
   viene salvato un **backup** dei gsettings e di `~/.config/gtk-3.0/settings.ini`: il
   pulsante **Annulla** li ripristina. **Ripristina** ricarica le impostazioni attuali del
   desktop nell'editor.
5. In **Componenti** il selettore **Variante** (Chiaro/Scuro) carica la palette chiara o
   scura: con «Scuro» gli sfondi delle finestre dell'anteprima sono quasi neri.

### Da riga di comando (senza GUI)

```bash
cinnamon-theme-studio --list                                  # elenca temi/icone/cursori trovati
cinnamon-theme-studio --export ~/.themes --preset scuro --name "Il-Mio-Tema"
```

## I 3 bottoni della finestra (riduci / ingrandisci / chiudi)

Sono la decorazione della finestra, gestita dal tema **metacity**:

- in **Componenti → Bordi delle finestre** scegli un tema metacity già installato oppure
  *Personalizzato (generato da questa app)*;
- se personalizzato, i bottoni vengono disegnati in `metacity-1/metacity-theme-3.xml` e
  nell'anteprima sono i tre pulsanti `– ▢ ✕` nella barra del titolo della finestra finta.
  Si personalizzano **separatamente** dagli altri pulsanti con i ruoli dedicati in
  **Colori**: *Sfondo dei 3 bottoni finestra*, *Simboli dei 3 bottoni finestra*,
  *Bottoni finestra in evidenza (salvo ✕)*, più i ruoli dedicati al tasto chiudi:
  *Sfondo del tasto ✕*, *Simbolo ✕*, *Sfondo del tasto ✕ in evidenza*; e
  **Geometria → Dimensione dei 3 bottoni finestra**; a parte l'altezza della barra del
  titolo (*Geometria → Altezza della barra del titolo*) e i colori di *barra del titolo*,
  *testo del titolo* e *bordi*;

Note:
- L'anteprima include anche il `gtk.css` del **tema di base** (caricato dal suo percorso
  reale), con le regole personalizzate sopra: di default vedi **base + modifiche** (le tue
  regole hanno priorità e coprono la maggior parte delle proprietà, quindi il base si vede
  solo dove non sovrascrivi). Dal menu a fianco di "Anteprima in tempo reale" puoi passare a
  **solo tema di base** per ispezionarlo da solo. Nota: il guscio finto (pannello, menu,
  barra del titolo) è sempre disegnato dalle regole dell'app, non dal tema di base.
- Se come bordo finestra scegli un tema metacity esistente, l'anteprima non può mostrarlo
  (è un file XML, non CSS): verrà applicato al desktop reale da Cinnamon.
- Su Cinnamon ≥ 5.4 i bordi finestra sono disegnati dal tema GTK (CSD): in quel caso i bottoni
  seguono le regole `headerbar`/`button` del `gtk.css` generato.

## Struttura del tema generato

```
~/.themes/<nome-tema>/
├── index.theme
├── cinnamon/cinnamon.css            # pannello, menu, applet, notifiche, tooltip
├── gtk-3.0/gtk.css                  # pulsanti, campi, menu, headerbar, selezioni...
├── metacity-1/metacity-theme-3.xml  # bordi finestra (Cinnamon 3.8 – 5.2)
├── metacity-1/metacity-theme-1.xml  # bordi finestra (formato legacy)
└── cts-spec.json                    # specifica dell'app, per riaprire e modificare il tema
```

- Su Cinnamon ≥ 5.4 i bordi finestra sono disegnati dal tema GTK (CSD): la barra del titolo
  (`headerbar`) è comunque stilizzata dal `gtk.css` generato.
- Se è impostato un **tema di base**, i CSS salvati iniziano con un `@import` del base:
  relativo (`../Base/...`) se il base è una cartella hermana in `~/.themes`, altrimenti
  assoluto `file:///percorso/reale/...` (risolto automaticamente nelle cartelle dei temi di
  sistema e utente). Poi sovrascrivono le variabili `@define-color` e le regole principali.
- In modalità anteprima **solo tema di base**, anche il guscio finto (pannello, menu,
  finestra) segue la palette del base tramite le variabili standard `@theme_bg_color` ecc.,
  quindi un base scuro si vede correttamente scuro.

## Sviluppo e test

I moduli non-GUI (scoperta temi, modello, generatore, salvataggio, gsettings) non dipendono da
GTK e sono coperti da test unitari:

```bash
python3 -m unittest discover -s tests -v
```

## Note di sicurezza

- Il tema personalizzato viene scritto solo in `~/.themes/` (mai in `/usr/share/themes`):
  è sufficiente cancellare la cartella `~/.themes/<nome>/` per eliminarlo.
- L'applicazione modifica solo le chiavi gsettings del proprio utente elencate sopra.
