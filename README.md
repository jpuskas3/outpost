# Outpost

> **OJW Trifecta — Node 1 of 3**
> Mac mini · Home base · Interactive workstation display · Project hub

---

## What Is Outpost?

Outpost is the **command centre** of the OJW (Outpost / Javelin / Workstation) distributed system.
It runs on the **Mac mini** at home and does three things:

1. **Hosts the interactive workstation** — the visual, browser-based project environment (`webstation.html`) where all active work is cultivated and displayed.
2. **Manages local data** — scraping, file storage, Labs containers, media, maps, and library assets.
3. **Connects to the Nexus async layer** — event-driven, governance-gated integration with Airtable, AI (Claude), GitHub, and REST portals via the `nexus/` module.

Outpost is always on, always local-first, and always sovereign.  Nothing leaves the machine without explicit owner permission.

---

## OJW Trifecta

```
┌────────────────────────────────────────────────────────────────────┐
│                        OJW DISTRIBUTED SYSTEM                      │
│                                                                    │
│  ┌─────────────────┐      ┌──────────────────┐      ┌──────────┐  │
│  │   OUTPOST       │◄────►│    JAVELIN       │◄────►│COMPILER  │  │
│  │   Mac mini      │      │  Samsung Arch    │      │  Win PC  │  │
│  │                 │      │                  │      │          │  │
│  │ • Webstation    │      │ • Gateway / VPN  │      │ • Builds │  │
│  │ • Project hub   │      │ • USB-C key auth │      │ • Compile│  │
│  │ • Data & scrape │      │ • oContainers    │      │ • Assets │  │
│  │ • Nexus core    │      │ • Remote access  │      │ • CI/CD  │  │
│  └────────┬────────┘      └────────┬─────────┘      └────┬─────┘  │
│           │                        │                      │         │
│           └────────────────────────┴──────────────────────┘         │
│                      Local network + Javelin gateway                │
└────────────────────────────────────────────────────────────────────┘
```

| Repo | Machine | Role |
|------|---------|------|
| **[outpost](https://github.com/jpuskas3/outpost)** | Mac mini | Home base |
| **[javelin](https://github.com/jpuskas3/javelin)** | Samsung Archlinux | Gateway |
| **[compiler](https://github.com/jpuskas3/compiler)** | Windows gaming laptop | Build engine |

---

## Directory Structure

```
outpost/
│
├── webstation.html          # Main interactive workstation SPA
├── webstation.css           # Workstation design system
├── project.html             # 6-face project dashboard (Library, Labs, Network, Media, Maps)
├── index.html               # Entry point / splash
│
├── app.py                   # Flask data API (scraper results, JSON file serving)
├── app_gui.py               # PyQt5 desktop GUI wrapper
├── scraper.py               # Web scraper core
├── scraper_gui.py           # Scraper GUI interface
├── requirements.txt         # Python dependencies
│
├── nexus/                   # Async serverless core (event-driven, governance-gated)
│   ├── core/
│   │   ├── bus.js           # EventBus — all inter-module communication
│   │   ├── store.js         # LocalStore — IndexedDB reactive state
│   │   ├── gateway.js       # APIGateway — single exit point, governance-enforced
│   │   ├── governance.js    # GovernanceEngine — owner sovereignty, audit log
│   │   └── worker.js        # Service Worker — offline cache, background sync
│   ├── integrations/
│   │   ├── airtable.js      # Bidirectional Airtable sync
│   │   ├── ai.js            # Claude API integration (ask, summarize, stream)
│   │   ├── github.js        # GitHub issues ↔ tasks, CI monitoring
│   │   └── portals.js       # Generic REST portal connector
│   ├── backend/api/main.py  # FastAPI backend (:8765) — labs, scraper, webhook
│   ├── nexus.html           # Nexus management SPA (10 panels)
│   ├── nexus.css            # Pastel design system (cyan/yellow/silgreen/shale)
│   └── docs/
│       ├── ARCHITECTURE.md
│       ├── GOVERNANCE.md
│       └── INTEGRATION_GUIDE.md
│
├── data/                    # Scraped data files (JSON)
├── tools/                   # Utility scripts and helpers
├── desk/                    # Desktop launcher configs
│
├── labs.html                # Labs container manager UI
├── lab_build.html           # Lab build interface
├── lab_containers.html      # Container list
├── lab_outputs.html         # Container output viewer
│
├── library.html             # Library asset manager
├── lib_actions.html
├── lib_volumes.html
│
├── maps.html                # Spatial data / map overlays
├── map_overlays.html
├── map_key.html
│
├── media.html               # Media sources
├── media_sources.html
├── media_options.html
│
├── networks.html            # Network topology viewer
│
├── dash_office.html         # Dashboard panels
├── dash_profile.html
├── dash_settings.html
│
├── butler.sh                # Process manager / helper script
├── mom.sh                   # Project manager utility
├── intro.sh                 # Initialization / onboarding script
├── deskinstall.sh           # Desktop environment setup
│
└── asem / asem.o / asem.s   # Assembly utility (low-level tooling)
```

---

## Getting Started (Mac mini)

### Prerequisites

```bash
brew install python@3.12 node
pip3 install -r requirements.txt
```

### Run the workstation

```bash
# Start the Flask data API
python3 app.py

# Open the workstation in your browser
open webstation.html

# Or launch the PyQt GUI
python3 app_gui.py
```

### Run the Nexus async backend

```bash
cd nexus/backend
pip install -r ../backend/requirements.txt
uvicorn api.main:app --host 127.0.0.1 --port 8765 --reload
```

Then open `nexus/nexus.html` in your browser.

---

## Nexus Integration Layer

The `nexus/` module adds a **local-first, serverless-async** architecture to Outpost:

- **EventBus** (`core/bus.js`) — all modules communicate through named events; no direct imports
- **LocalStore** (`core/store.js`) — IndexedDB as the single source of truth; reactive via bus events
- **APIGateway** (`core/gateway.js`) — all data operations pass through one exit point
- **GovernanceEngine** (`core/governance.js`) — deny-by-default policy for all outbound calls; full audit log
- **Service Worker** (`core/worker.js`) — offline-first cache, background sync queue

All integrations (Airtable, AI, GitHub, REST portals) are **disabled by default** and must be explicitly enabled by the owner in the Governance panel.

See [`nexus/docs/ARCHITECTURE.md`](nexus/docs/ARCHITECTURE.md) for the full system diagram.

---

## Connection to Javelin

Outpost communicates with the **Javelin gateway** (Samsung Archlinux) over the local network.
Javelin exposes a secured API that Outpost can call for:

- Container lifecycle management (start/stop oContainers remotely)
- User session validation (Javelin holds auth state)
- USB-C key handshake verification (see Javelin repo)

The connection is local-network-only.  Javelin is the only node that faces the internet.

---

## Connection to Compiler

The **Compiler** (Windows gaming laptop) receives build jobs pushed from Outpost or Javelin.
Outpost treats the Compiler as a remote lab runner — it submits build requests and polls for results.

---

## License

MIT — personal use, collaborative development with invited contributors.
