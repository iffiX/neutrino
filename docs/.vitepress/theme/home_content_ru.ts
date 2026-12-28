/**
 * The Russian home page's words, apps, install box captions and comparison table.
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
  {
    ...SITES_ZH[0],
    label: "Для Китая",
    chip: "Без прокси",
  },
  { ...SITES_ZH[1], label: "Глобальная" },
];

export const PARTS = [
  { id: "hub", label: "Установить хаб" },
  { id: "client", label: "Установить клиент" },
];

const CAPTIONS: Record<
  string,
  { caption?: string; phoneCaption?: string; guide?: string }
> = {
  Android: {
    caption: "Отсканируйте камерой телефона, чтобы скачать и установить",
    phoneCaption: "Нажмите кнопку arm64, чтобы скачать и установить",
  },
  iPhone: {
    caption: "Скачайте, затем подпишите и установите сами",
    guide: "/ru/access/ios",
  },
};

/** The install box's tabs, with Russian captions and package names. */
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
  "Собственный сервер frp",
  "SakuraFrp",
  "OpenFrp",
  "ChmlFrp",
  "SSH-ретранслятор",
  "Напрямую",
  "DDNS",
  "Cloudflare Tunnel",
];

export const APP_GROUPS = [
  {
    label: "AI-агенты",
    apps: [
      {
        name: "Claude Code",
        icon: "claude_code",
        link: "/ru/deploy/claude_code",
      },
      { name: "Codex", icon: "codex", link: "/ru/deploy/codex" },
      { name: "OpenCode", icon: "opencode", link: "/ru/deploy/opencode" },
      { name: "DeepSeek Harness", icon: "dsh", link: "/ru/deploy/dsh" },
      {
        name: "CodeBuddy Code",
        icon: "codebuddy_code",
        link: "/ru/deploy/codebuddy_code",
      },
      { name: "Kimi Code", icon: "kimi_code", link: "/ru/deploy/kimi_code" },
      { name: "Grok Build", icon: "grok_build", link: "/ru/deploy/grok_build" },
      {
        name: "MiniMax Code",
        icon: "minimax_code",
        link: "/ru/deploy/minimax_code",
      },
      { name: "Qoder CLI", icon: "qoder_cli", link: "/ru/deploy/qoder_cli" },
      {
        name: "Copilot CLI",
        icon: "copilot_cli",
        link: "/ru/deploy/copilot_cli",
      },
      { name: "Gemini CLI", icon: "gemini_cli", link: "/ru/deploy/gemini_cli" },
      { name: "pi", icon: "pi", link: "/ru/deploy/pi" },
      { name: "Antigravity CLI", icon: "agy", link: "/ru/deploy/agy" },
    ],
  },
  {
    label: "AI-оболочки",
    apps: [
      { name: "CloudCLI", icon: "cloudcli", link: "/ru/deploy/cloudcli" },
      { name: "Codeg", icon: "codeg", link: "/ru/deploy/codeg" },
    ],
  },
  {
    label: "AI-ассистенты",
    apps: [
      {
        name: "Hermes WebUI",
        icon: "generic",
        link: "/ru/deploy/hermes_webui",
      },
    ],
  },
  {
    label: "AI-чат-боты",
    apps: [{ name: "AstrBot", icon: "astrbot", link: "/ru/deploy/astrbot" }],
  },
  {
    label: "Локальные AI-модели",
    apps: [{ name: "Ollama", icon: "ollama", link: "/ru/deploy/ollama" }],
  },
  {
    label: "AI-изображения и видео",
    apps: [{ name: "ComfyUI", icon: "comfyui", link: "/ru/deploy/comfyui" }],
  },
  {
    label: "AI-редакторы",
    apps: [
      { name: "VS Code", icon: "vscode", link: "/ru/deploy/vscode" },
      { name: "VSCodium", icon: "vs_codium", link: "/ru/deploy/vs_codium" },
      {
        name: "Grok Build для рабочего стола",
        icon: "grok_build_desktop",
        link: "/ru/deploy/grok_build_desktop",
      },
      { name: "ZCode", icon: "zcode", link: "/ru/deploy/zcode" },
      { name: "OpenIDEA", icon: "openidea", link: "/ru/deploy/openidea" },
    ],
  },
  {
    label: "AI для научных работ",
    apps: [
      { name: "Ayakaleaf", icon: "ayakaleaf", link: "/ru/deploy/ayakaleaf" },
    ],
  },
  {
    label: "AI-заметки",
    apps: [{ name: "SiYuan", icon: "siyuan", link: "/ru/deploy/siyuan" }],
  },
  {
    label: "Хранение кода",
    apps: [{ name: "Gitea", icon: "gitea", link: "/ru/deploy/gitea" }],
  },
  {
    label: "Доступ к машине",
    apps: [
      {
        name: "Удалённый рабочий стол",
        icon: "remote_desktop",
        link: "/ru/deploy/remote_desktop",
      },
      {
        name: "Общий доступ к файлам",
        icon: "samba",
        link: "/ru/deploy/file_share",
      },
      { name: "Терминал", icon: "terminal", link: "/ru/deploy/terminal" },
      { name: "SSH", icon: "generic", link: "/ru/deploy/ssh" },
    ],
  },
  {
    label: "Контейнеры",
    apps: [
      { name: "Контейнеры", icon: "podman", link: "/ru/deploy/containers" },
    ],
  },
];

export const COMPARE_PRODUCTS = ["Хаб Neutrino", "1Panel", "Cosmos", "Olares"];

/** One row: its name, then each product's cell in COMPARE_PRODUCTS' order; a cell starting with "x:" is a miss. */
export const COMPARE_GROUPS = [
  {
    title: "Всё в одном",
    rows: [
      [
        "Поддержка систем",
        "Все три",
        "x:Только Linux",
        "x:Только Linux",
        "x:Только своя ОС",
      ],
      [
        "Поддержка клиентов",
        "Все платформы",
        "x:Веб, телефон в Pro-версии",
        "x:Веб, телефон в платной версии",
        "Все платформы",
      ],
      ["Приложения в один клик", "Есть", "Есть", "Есть", "Есть"],
      [
        "Контейнеры",
        "Все три",
        "x:Только Linux",
        "x:Только Linux",
        "x:Только своя ОС",
      ],
      [
        "Приложения извне",
        "Настроено",
        "x:Открывать порт",
        "x:Открывать порт",
        "Есть",
      ],
      [
        "Удалённый рабочий стол",
        "Настроен",
        "x:Нет",
        "x:Ставить самому",
        "x:Ставить самому",
      ],
      ["Терминал", "Настроен", "Есть", "x:Только контейнеры", "Есть"],
      [
        "Подключение диска",
        "Настроено",
        "x:Только веб",
        "x:Платная версия",
        "x:Только локальная сеть",
      ],
      ["SSH/SFTP", "Настроено", "x:Открывать порт", "x:Открывать порт", "Есть"],
      [
        "Общий доступ к приложению",
        "Одна ссылка",
        "x:Нет",
        "x:Нужен домен",
        "x:Только файлы",
      ],
    ],
  },
  {
    title: "Безопасно",
    rows: [
      [
        "Шифрование передачи",
        "Есть",
        "x:Настраивать самому",
        "x:Нужен домен",
        "Есть",
      ],
      ["Отпечаток при сканировании", "Нет", "x:Есть", "x:Есть", "x:Есть"],
    ],
  },
  {
    title: "Ваше",
    rows: [
      [
        "Где устанавливается",
        "Ваш компьютер",
        "x:Linux-сервер",
        "x:Linux-сервер",
        "x:Отдельный компьютер целиком",
      ],
      [
        "Способы подключения к компьютеру",
        "11",
        "x:Открывать порт",
        "x:Открывать порт",
        "x:3",
      ],
      [
        "Зависимость от серверов компании",
        "Нет",
        "Нет",
        "Нет",
        "x:Для удалённого доступа",
      ],
      [
        "Чем можно поделиться",
        "Одним приложением",
        "x:Ничем",
        "Одним приложением",
        "Файлами",
      ],
    ],
  },
  {
    title: "Бесплатно",
    rows: [
      ["Платный тариф", "Нет", "x:Есть", "x:Есть", "x:Есть"],
      [
        "Несколько компьютеров",
        "Бесплатно",
        "x:¥1500 за комплект",
        "x:$99/год",
        "x:Один",
      ],
      [
        "Доступ со всего мира",
        "Бесплатно",
        "x:Открывать порт",
        "x:Открывать порт",
        "x:$19,8/мес.",
      ],
      [
        "Пропускная способность",
        "Без ограничений",
        "Без ограничений",
        "Без ограничений",
        "x:5 Мбит/с",
      ],
      ["Открытый код", "Открыт", "Открыт", "x:С ограничениями", "Открыт"],
    ],
  },
];

/** The advanced features after the share section; a command shows as code before its text. */
export const ADVANCED = [
  {
    title: "AI-шлюз",
    command: "",
    text: "Настройте AI-провайдера на хабе один раз, и им смогут пользоваться Claude Code и Codex на каждом компьютере.",
    link: "/ru/hub/ai_gateway",
  },
  {
    title: "Пробуждение по локальной сети",
    command: "",
    text: "Разбудите выключенный компьютер в локальной сети в один клик в панели.",
    link: "/ru/hub/agents#пробуждение",
  },
  {
    title: "Управление несколькими машинами",
    command: "",
    text: "Добавьте компьютеры дома и в лаборатории и следите за их процессором, памятью, видеокартой и температурой на одном экране.",
    link: "/ru/hub/agents",
  },
  {
    title: "Разрешения клиентов",
    command: "",
    text: "Включайте и выключайте приложения, терминалы, файлы и удалённый рабочий стол для каждого клиента, вплоть до отдельных приложений.",
    link: "/ru/hub/clients#виды-разрешении",
  },
  {
    title: "Хранилище учётных данных",
    command: "",
    text: "Пароли общего доступа к файлам и удалённого рабочего стола и SSH-ключи создаёт и хранит хаб.",
    link: "/ru/hub/what_it_holds#хранимые-данные",
  },
  {
    title: "Удалённое выполнение",
    command: "nclient terminal exec",
    text: "запускает команды на другом компьютере, для скриптов и для AI-агентов.",
    link: "/ru/access/terminal#выполнение-однои-команды",
  },
];

/** Every sentence and label of the Russian page. */
export const WORDS = {
  name: "Хаб Neutrino",
  title: [
    "Разворачивайте приложения в один клик,",
    "пользуйтесь ими откуда угодно",
  ],
  lead: "Телефон и ноутбук подключаются к вашему компьютеру откуда угодно, а из 11 способов подключения автоматически выбирается самый быстрый. Приложения, терминалы, удалённые рабочие столы и файлы собраны в одной панели, а одной ссылкой можно поделиться приложением с одногруппником.",
  small:
    "Редакторы, Git-репозитории, заметки, контейнеры, AI-инструменты для программирования и локальные модели устанавливаются в один клик. Устанавливается в Windows, macOS и Linux. Открытый код, бесплатно, лицензия MIT.",
  quickStart: "Быстрый старт",
  quickStartLink: "/ru/quick-start",
  demo: "Онлайн-демо",
  chooseSystem: "Выберите систему",
  switchSite: "Переключение между версией для Китая и международной версией",
  copy: "Копировать",
  copied: "Скопировано",
  download: "Скачать",
  guide: "Инструкция по установке",
  qrAlt: "QR-код для скачивания клиента для Android",
  heroPanelAlt: "Страница «Обзор» в панели",
  heroPhoneAlt: "Список приложений на телефоне",
  deployTitle: "Панель развёртывания в один клик",
  deployText:
    "AI-инструменты быстро обновляются, требуют много настройки, а некоторые медленно устанавливаются из источников по умолчанию. Хаб Neutrino устанавливает их в один клик: инструменты разных AI-провайдеров, локальные модели и чат-боты, генерацию изображений и видео, заметки, научные работы и контейнеры. Модели и ключи приходят из AI-шлюза, а новые нужные инструменты хаб быстро добавляет. В Windows, macOS и Linux развёртывание работает одинаково, а из нескольких источников загрузки выбирается самый быстрый.",
  deployNote:
    "Работает и то, чего нет в списке: объявите сервис сами или запустите его в контейнере, и его порты автоматически станут приложениями.",
  storeAlt: "Выбор приложения для установки в панели",
  wolfSitAlt: "Маскот сидит на блоке и работает за ноутбуком",
  waysTitle: "Маршрутизация в одном месте",
  waysText:
    "Отсканируйте код телефоном один раз, и приложения вашего компьютера доступны в метро, в поезде, через Wi-Fi в самолёте или за границей. Все 11 способов подключения проверены на деле, а умная маршрутизация сама выбирает самый быстрый*. В самолёте через Starlink, через Тихий океан до компьютера в Хубэе, скорость загрузки составила 6,7 Мбит/с.",
  waysAlt:
    "Маскот опирается на неоновый глобус, вокруг 11 способов подключения",
  waysSeparator: ", ",
  waysNote:
    "* NetBird, EasyTier и Tailscale выбираются вручную, остальные автоматически. В iOS этих трёх нет, их собственные приложения нужно устанавливать с американского аккаунта App Store.",
  shareTitle: "Хаб доступа в одном месте",
  shareText:
    "Приложения, SSH, терминалы, файлы и удалённые рабочие столы уже настроены в клиенте. Что доступно каждому устройству, вы включаете отдельно, а несколько компьютеров управляются из одной панели. У любого веб-приложения нажмите «Открыть доступ» и получите ссылку. Одногруппник открывает её в браузере и пользуется, ничего не устанавливая.",
  shareDialogAlt: "Диалоговое окно общего доступа в панели",
  shareYou: "Вы открываете доступ",
  wolfTwoAlt:
    "Два маскота рядом, один держит телефон, другой показывает на него",
  shareBrowserAlt: "Ayakaleaf в браузере одногруппника",
  shareFriend: "Одногруппник открывает",
  advancedTitle: "Расширенные возможности",
  points: [
    {
      title: "Всё в одном",
      lines: [
        "Приложения, рабочий стол, терминалы, файлы, SSH.",
        "Устанавливаются в один клик и уже настроены в клиенте.",
      ],
    },
    {
      title: "Безопасно",
      lines: [
        'Между устройством и хабом всё зашифровано, сторонние каналы не видят содержимого. Каждое приложение строго защищено <span class="home-nowrap">сервисным портом</span> Neutrino.',
        "Войти могут только те, кому вы разрешили.",
      ],
    },
    {
      title: "Ваше",
      lines: [
        "Не нужно покупать сервер, домен или специальное оборудование.",
        "Neutrino не держит публичных серверов,",
        "а общий доступ подключается только к вашему хабу.",
      ],
    },
    {
      title: "Бесплатно",
      lines: [
        "Управление несколькими компьютерами, включение по локальной сети,",
        "подключение со всего мира, без ограничений на число пользователей",
        "и трафик. Всё бесплатно.",
      ],
    },
  ],
  tableNote:
    "Цены и ограничения взяты со страниц каждой компании на 2026-10-30. Для сторонних сервисов действуют их собственные правила о пропускной способности и аккаунтах.",
};
