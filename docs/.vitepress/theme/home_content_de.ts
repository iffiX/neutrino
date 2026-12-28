/**
 * The German home page's words, apps, install box captions and comparison table.
 * The commands, files and pictures are the Chinese page's, from home_content.ts.
 */
import {
  PICTURES as PICTURES_ZH,
  SITES as SITES_ZH,
  SYSTEMS as SYSTEMS_ZH,
} from "./home_content";

/** The pictures, the panel and phone ones taken from the English demo. */
export const PICTURES = {
  ...PICTURES_ZH,
  heroPanel: "/home/en/panel_dashboard.webp",
  heroPhone: "/home/en/phone_apps.webp",
  store: "/home/en/panel_store.webp",
  shareDialog: "/home/en/share_dialog.webp",
};

export const SITES = [
  { ...SITES_ZH[0], label: "China", chip: "Ohne Proxy" },
  { ...SITES_ZH[1], label: "International" },
];

export const PARTS = [
  { id: "hub", label: "Hub installieren" },
  { id: "client", label: "Client installieren" },
];

const CAPTIONS: Record<
  string,
  { caption?: string; phoneCaption?: string; guide?: string }
> = {
  Android: {
    caption:
      "Mit der Smartphone-Kamera scannen, herunterladen und installieren",
    phoneCaption: "Unten auf arm64 tippen, herunterladen und installieren",
  },
  iPhone: {
    caption: "Herunterladen, dann selbst signieren und installieren",
    guide: "/de/access/ios",
  },
};

/** The install box's tabs, with German captions and package names. */
export const SYSTEMS = SYSTEMS_ZH.map((entry) => ({
  ...entry,
  ...CAPTIONS[entry.name],
  packages: (part: string, suffix: string) =>
    entry.packages(part, suffix).map((pack) => ({
      ...pack,
      label: pack.label === "Apple 芯片" ? "Apple Silicon" : pack.label,
    })),
}));

export const WAYS_IN = [
  "NetBird*",
  "EasyTier*",
  "Tailscale*",
  "Eigener frp-Server",
  "SakuraFrp",
  "OpenFrp",
  "ChmlFrp",
  "SSH-Relay",
  "Direkt",
  "DDNS",
  "Cloudflare Tunnel",
];

export const APP_GROUPS = [
  {
    label: "AI-Agenten",
    apps: [
      {
        name: "Claude Code",
        icon: "claude_code",
        link: "/de/deploy/claude_code",
      },
      { name: "Codex", icon: "codex", link: "/de/deploy/codex" },
      { name: "OpenCode", icon: "opencode", link: "/de/deploy/opencode" },
      { name: "DeepSeek Harness", icon: "dsh", link: "/de/deploy/dsh" },
      {
        name: "CodeBuddy Code",
        icon: "codebuddy_code",
        link: "/de/deploy/codebuddy_code",
      },
      { name: "Kimi Code", icon: "kimi_code", link: "/de/deploy/kimi_code" },
      { name: "Grok Build", icon: "grok_build", link: "/de/deploy/grok_build" },
      {
        name: "MiniMax Code",
        icon: "minimax_code",
        link: "/de/deploy/minimax_code",
      },
      { name: "Qoder CLI", icon: "qoder_cli", link: "/de/deploy/qoder_cli" },
      {
        name: "Copilot CLI",
        icon: "copilot_cli",
        link: "/de/deploy/copilot_cli",
      },
      { name: "Gemini CLI", icon: "gemini_cli", link: "/de/deploy/gemini_cli" },
      { name: "pi", icon: "pi", link: "/de/deploy/pi" },
      { name: "Antigravity CLI", icon: "agy", link: "/de/deploy/agy" },
    ],
  },
  {
    label: "AI-Harnesses",
    apps: [
      { name: "CloudCLI", icon: "cloudcli", link: "/de/deploy/cloudcli" },
      { name: "Codeg", icon: "codeg", link: "/de/deploy/codeg" },
    ],
  },
  {
    label: "AI-Assistenten",
    apps: [
      {
        name: "Hermes WebUI",
        icon: "generic",
        link: "/de/deploy/hermes_webui",
      },
    ],
  },
  {
    label: "AI-Chatbots",
    apps: [{ name: "AstrBot", icon: "astrbot", link: "/de/deploy/astrbot" }],
  },
  {
    label: "Lokale AI-Modelle",
    apps: [{ name: "Ollama", icon: "ollama", link: "/de/deploy/ollama" }],
  },
  {
    label: "AI-Bilder und -Videos",
    apps: [{ name: "ComfyUI", icon: "comfyui", link: "/de/deploy/comfyui" }],
  },
  {
    label: "AI-Editoren",
    apps: [
      { name: "VS Code", icon: "vscode", link: "/de/deploy/vscode" },
      { name: "VSCodium", icon: "vs_codium", link: "/de/deploy/vs_codium" },
      {
        name: "Grok Build Desktop",
        icon: "grok_build_desktop",
        link: "/de/deploy/grok_build_desktop",
      },
      { name: "ZCode", icon: "zcode", link: "/de/deploy/zcode" },
      { name: "OpenIDEA", icon: "openidea", link: "/de/deploy/openidea" },
    ],
  },
  {
    label: "AI-Schreiben wissenschaftlicher Arbeiten",
    apps: [
      { name: "Ayakaleaf", icon: "ayakaleaf", link: "/de/deploy/ayakaleaf" },
    ],
  },
  {
    label: "AI-Notizen",
    apps: [{ name: "SiYuan", icon: "siyuan", link: "/de/deploy/siyuan" }],
  },
  {
    label: "Code hosten",
    apps: [{ name: "Gitea", icon: "gitea", link: "/de/deploy/gitea" }],
  },
  {
    label: "Systemzugriff",
    apps: [
      {
        name: "Remotedesktop",
        icon: "remote_desktop",
        link: "/de/deploy/remote_desktop",
      },
      { name: "Dateifreigabe", icon: "samba", link: "/de/deploy/file_share" },
      { name: "Terminal", icon: "terminal", link: "/de/deploy/terminal" },
      { name: "SSH", icon: "generic", link: "/de/deploy/ssh" },
    ],
  },
  {
    label: "Container",
    apps: [
      { name: "Container", icon: "podman", link: "/de/deploy/containers" },
    ],
  },
];

export const COMPARE_PRODUCTS = ["Neutrino Hub", "1Panel", "Cosmos", "Olares"];

/** One row: its name, then each product's cell in COMPARE_PRODUCTS' order; a cell starting with "x:" is a miss. */
export const COMPARE_GROUPS = [
  {
    title: "Vollständig",
    rows: [
      [
        "Betriebssysteme",
        "Alle drei",
        "x:Nur Linux",
        "x:Nur Linux",
        "x:Nur das eigene",
      ],
      [
        "Clients",
        "Alle Plattformen",
        "x:Web; Smartphone in der Pro-Version",
        "x:Web; Smartphone in der Bezahlversion",
        "Alle Plattformen",
      ],
      ["Apps mit einem Klick", "Ja", "Ja", "Ja", "Ja"],
      [
        "Container",
        "Alle drei",
        "x:Nur Linux",
        "x:Nur Linux",
        "x:Nur das eigene",
      ],
      [
        "Apps von außen öffnen",
        "Fertig eingerichtet",
        "x:Port selbst öffnen",
        "x:Port selbst öffnen",
        "Ja",
      ],
      [
        "Remotedesktop",
        "Fertig eingerichtet",
        "x:Nein",
        "x:Selbst einrichten",
        "x:Selbst einrichten",
      ],
      ["Terminal", "Fertig eingerichtet", "Ja", "x:Nur Container", "Ja"],
      [
        "Eingebundenes Laufwerk",
        "Fertig eingerichtet",
        "x:Nur Web",
        "x:Bezahlversion",
        "x:Nur LAN",
      ],
      [
        "SSH/SFTP",
        "Fertig eingerichtet",
        "x:Port selbst öffnen",
        "x:Port selbst öffnen",
        "Ja",
      ],
      [
        "App-Freigabe",
        "Ein Link",
        "x:Nein",
        "x:Braucht eine Domain",
        "x:Nur Dateien",
      ],
    ],
  },
  {
    title: "Sicher",
    rows: [
      [
        "Verschlüsselte Übertragung",
        "Ja",
        "x:Selbst einrichten",
        "x:Braucht eine Domain",
        "Ja",
      ],
      ["Fingerabdruck bei einem Scan", "Keiner", "x:Ja", "x:Ja", "x:Ja"],
    ],
  },
  {
    title: "Unabhängig",
    rows: [
      [
        "Installationsort",
        "Ein eigener Computer",
        "x:Linux-Server",
        "x:Linux-Server",
        "x:Bare Metal",
      ],
      [
        "Wege zurück zum Computer",
        "11",
        "x:Port selbst öffnen",
        "x:Port selbst öffnen",
        "x:3",
      ],
      [
        "Abhängig von Herstellerservern",
        "Nein",
        "Nein",
        "Nein",
        "x:Für Fernzugriff",
      ],
      [
        "Was sich freigeben lässt",
        "Eine App",
        "x:Nichts",
        "Eine App",
        "Dateien",
      ],
    ],
  },
  {
    title: "Kostenlos",
    rows: [
      ["Bezahlstufe", "Keine", "x:Ja", "x:Ja", "x:Ja"],
      [
        "Mehrere Computer",
        "Kostenlos",
        "x:¥1500 pro Lizenz",
        "x:$99/Jahr",
        "x:Einer",
      ],
      [
        "Weltweiter Zugriff",
        "Kostenlos",
        "x:Port selbst öffnen",
        "x:Port selbst öffnen",
        "x:$19.8/Monat",
      ],
      ["Bandbreite", "Unbegrenzt", "Unbegrenzt", "Unbegrenzt", "x:5 Mbit/s"],
      ["Open Source", "Ja", "Ja", "x:Eingeschränkt", "Ja"],
    ],
  },
];

/** The advanced features after the share section; a command shows as code before its text. */
export const ADVANCED = [
  {
    title: "AI-Gateway",
    command: "",
    text: "Einen AI-Anbieter einmal im Hub einrichten und mit Claude Code und Codex auf jedem Computer nutzen.",
    link: "/de/hub/ai_gateway",
  },
  {
    title: "Wake-on-LAN",
    command: "",
    text: "Einen ausgeschalteten Computer im LAN mit einem Klick im Panel aufwecken.",
    link: "/de/hub/agents#aufwecken",
  },
  {
    title: "Mehrere Rechner verwalten",
    command: "",
    text: "Ihre Computer zu Hause und im Labor hinzufügen und CPU, Arbeitsspeicher, GPU und Temperatur auf einen Blick sehen.",
    link: "/de/hub/agents",
  },
  {
    title: "Berechtigungen der Clients",
    command: "",
    text: "Apps, Terminals, Dateien und Remotedesktop für jeden Client ein- oder ausschalten, bis hinunter zu einzelnen Apps.",
    link: "/de/hub/clients#arten-von-berechtigungen",
  },
  {
    title: "Tresor für Zugangsdaten",
    command: "",
    text: "Der Hub erzeugt und verwahrt die Passwörter für Dateifreigabe und Remotedesktop sowie die SSH-Schlüssel.",
    link: "/de/hub/what_it_holds#gespeicherte-daten",
  },
  {
    title: "Befehle aus der Ferne",
    command: "nclient terminal exec",
    text: "führt Befehle auf einem anderen Computer aus, für Skripte ebenso wie für AI-Agenten.",
    link: "/de/access/terminal#einen-befehl-ausfuhren",
  },
];

/** Every sentence and label of the German page. */
export const WORDS = {
  name: "Neutrino Hub",
  title: ["Apps mit einem Klick bereitstellen,", "überall nutzen"],
  lead: "Ihr Smartphone und Ihr Laptop erreichen Ihren eigenen Computer von überall, und Neutrino Hub nimmt den schnellsten von elf Verbindungswegen. Apps, Terminals, Remotedesktops und Dateien liegen in einem Panel, und ein Link teilt eine App mit einem Kommilitonen.",
  small:
    "Editoren, Git-Repositorys, Notizen, Container, AI-Programmiertools und lokale Modelle installieren sich mit einem Klick. Läuft auf Windows, macOS und Linux. Open Source, kostenlos, MIT-Lizenz.",
  quickStart: "Schnellstart",
  quickStartLink: "/de/quick-start",
  demo: "Live-Demo",
  chooseSystem: "System wählen",
  switchSite: "Zwischen China-Ausgabe und internationaler Ausgabe wechseln",
  copy: "Kopieren",
  copied: "Kopiert",
  download: "Herunterladen",
  guide: "Installationsanleitung",
  qrAlt: "QR-Code zum Herunterladen des Android-Clients",
  heroPanelAlt: "Die Übersicht des Panels",
  heroPhoneAlt: "Die App-Liste auf einem Smartphone",
  deployTitle: "Panel für Bereitstellung mit einem Klick",
  deployText:
    "AI-Tools ändern sich schnell, brauchen viel Einrichtung, und manche installieren sich aus ihren Standardquellen langsam. Neutrino Hub installiert sie mit einem Klick, mit Modellen und Schlüsseln aus dem AI-Gateway. Dazu gehören Tools vieler AI-Anbieter, lokale Modelle und Chatbots, Bilder und Videos, Notizen, wissenschaftliche Arbeiten und Container. Neue Tools, die Nutzer brauchen, kommen schnell hinzu. Neutrino Hub stellt auf Windows, macOS und Linux gleich bereit und lädt aus der schnellsten von mehreren Downloadquellen.",
  deployNote:
    "Auch Apps, die nicht in der Liste stehen, funktionieren: Deklarieren Sie einen Dienst selbst oder führen Sie ihn in einem Container aus, und seine Ports werden automatisch zu Apps.",
  storeAlt: "Eine App zur Installation im Panel auswählen",
  wolfSitAlt: "Das Maskottchen sitzt auf einem Block und nutzt einen Laptop",
  waysTitle: "Routing aus einer Hand",
  waysText:
    "Scannen Sie einmal mit dem Smartphone einen Code, dann öffnen Sie die Apps Ihres Computers in der U-Bahn, im Zug, im WLAN an Bord oder im Ausland. Elf Wege verbinden beide, jeder in der Praxis getestet, und intelligentes Routing nimmt den schnellsten*. Gemessen im Flugzeug mit Starlink auf dem Flug über den Pazifik nach Hubei: 6,7 Mbit/s im Download.",
  waysAlt:
    "Das Maskottchen lehnt an einem Neon-Globus, umgeben von den elf Verbindungswegen",
  waysSeparator: ", ",
  waysNote:
    "* NetBird, EasyTier und Tailscale wählen Sie von Hand, die übrigen laufen automatisch. iOS enthält diese drei nicht. Für ihre eigenen Apps brauchen Sie ein Konto im US-App-Store.",
  shareTitle: "Zugriffs-Hub aus einer Hand",
  shareText:
    "Apps, SSH, Terminals, Dateien und Remotedesktops sind im Client fertig eingerichtet. Sie legen für jedes Gerät fest, was es nutzen darf, und viele Computer liegen in einem Panel. Klicken Sie bei einer beliebigen Web-App auf Freigeben, um einen Link zu erhalten. Eine andere Person öffnet ihn im Browser und installiert nichts.",
  shareDialogAlt: "Der Freigabedialog im Panel",
  shareYou: "Sie klicken auf Freigeben",
  wolfTwoAlt:
    "Zwei Maskottchen nebeneinander, eines hält ein Smartphone, das andere zeigt darauf",
  shareBrowserAlt: "Ayakaleaf im Browser einer anderen Person",
  shareFriend: "Die andere Person öffnet ihn",
  advancedTitle: "Erweiterte Funktionen",
  points: [
    {
      title: "Vollständig",
      lines: [
        "Apps, Desktop, Terminals, Dateien und SSH.",
        "Mit einem Klick installiert, im Client fertig eingerichtet.",
      ],
    },
    {
      title: "Sicher",
      lines: [
        'Zwischen Gerät und Hub durchgehend verschlüsselt, und Leitungen von Drittanbietern können nichts mitlesen. Der <span class="home-nowrap">Dienstport</span> von Neutrino schützt jede App streng.',
        "Nur Personen, die Sie zulassen, erhalten Zugriff.",
      ],
    },
    {
      title: "Unabhängig",
      lines: [
        "Kein Server, keine Domain, keine spezielle Hardware zu kaufen.",
        "Neutrino betreibt keinen öffentlichen Server,",
        "und eine Freigabe verbindet nur mit Ihrem Hub.",
      ],
    },
    {
      title: "Kostenlos",
      lines: [
        "Mehrere Computer verwalten, über das LAN aufwecken,",
        "weltweit verbinden, ohne Grenze für Nutzer",
        "oder Datenverkehr. Alles kostenlos.",
      ],
    },
  ],
  tableNote:
    "Preise und Grenzen stammen von den Seiten der Anbieter am 2026-10-30. Dienste von Drittanbietern legen ihre eigenen Regeln für Bandbreite und Konten fest.",
};
