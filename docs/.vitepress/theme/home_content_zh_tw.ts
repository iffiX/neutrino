/**
 * The 繁體中文 home page's words, apps, install box captions and comparison table.
 * The commands, files and pictures are the Chinese page's, from home_content.ts.
 */
import {
  PICTURES as PICTURES_ZH,
  SITES as SITES_ZH,
  SYSTEMS as SYSTEMS_ZH,
} from "./home_content";

/** The pictures of the Chinese page. */
export const PICTURES = PICTURES_ZH;

export const SITES = [
  { ...SITES_ZH[0], label: "國內版", chip: "無部分網路功能" },
  { ...SITES_ZH[1], label: "國際版" },
];

export const PARTS = [
  { id: "hub", label: "安裝中樞" },
  { id: "client", label: "安裝用戶端" },
];

const CAPTIONS: Record<
  string,
  { caption?: string; phoneCaption?: string; guide?: string }
> = {
  Android: {
    caption: "用微信或手機相機掃描 QR 碼，下載並安裝",
    phoneCaption: "點下面的 arm64，下載並安裝",
  },
  iPhone: {
    caption: "下載後自己簽名安裝",
    guide: "/zh-tw/access/ios",
  },
};

/** The install box's tabs, with 繁體中文 captions and package names. */
export const SYSTEMS = SYSTEMS_ZH.map((entry) => ({
  ...entry,
  ...CAPTIONS[entry.name],
  packages: (part: string, suffix: string) =>
    entry.packages(part, suffix).map((pack) => ({
      ...pack,
      label: pack.label === "Apple 芯片" ? "Apple 晶片" : pack.label,
    })),
}));

export const WAYS_IN = [
  "NetBird*",
  "EasyTier*",
  "Tailscale*",
  "自己的 frp 伺服器",
  "SakuraFrp",
  "OpenFrp",
  "ChmlFrp",
  "SSH 中繼",
  "直連",
  "DDNS",
  "Cloudflare Tunnel",
];

export const APP_GROUPS = [
  {
    label: "AI agent",
    apps: [
      {
        name: "Claude Code",
        icon: "claude_code",
        link: "/zh-tw/deploy/claude_code",
      },
      { name: "Codex", icon: "codex", link: "/zh-tw/deploy/codex" },
      { name: "OpenCode", icon: "opencode", link: "/zh-tw/deploy/opencode" },
      { name: "DeepSeek Harness", icon: "dsh", link: "/zh-tw/deploy/dsh" },
      {
        name: "CodeBuddy Code",
        icon: "codebuddy_code",
        link: "/zh-tw/deploy/codebuddy_code",
      },
      { name: "Kimi Code", icon: "kimi_code", link: "/zh-tw/deploy/kimi_code" },
      {
        name: "Grok Build",
        icon: "grok_build",
        link: "/zh-tw/deploy/grok_build",
      },
      {
        name: "MiniMax Code",
        icon: "minimax_code",
        link: "/zh-tw/deploy/minimax_code",
      },
      { name: "Qoder CLI", icon: "qoder_cli", link: "/zh-tw/deploy/qoder_cli" },
      {
        name: "Copilot CLI",
        icon: "copilot_cli",
        link: "/zh-tw/deploy/copilot_cli",
      },
      {
        name: "Gemini CLI",
        icon: "gemini_cli",
        link: "/zh-tw/deploy/gemini_cli",
      },
      { name: "pi", icon: "pi", link: "/zh-tw/deploy/pi" },
      { name: "Antigravity CLI", icon: "agy", link: "/zh-tw/deploy/agy" },
    ],
  },
  {
    label: "AI harness",
    apps: [
      { name: "CloudCLI", icon: "cloudcli", link: "/zh-tw/deploy/cloudcli" },
      { name: "Codeg", icon: "codeg", link: "/zh-tw/deploy/codeg" },
    ],
  },
  {
    label: "AI 助理",
    apps: [
      {
        name: "Hermes WebUI",
        icon: "generic",
        link: "/zh-tw/deploy/hermes_webui",
      },
    ],
  },
  {
    label: "AI 聊天機器人",
    apps: [{ name: "AstrBot", icon: "astrbot", link: "/zh-tw/deploy/astrbot" }],
  },
  {
    label: "AI 本機模型",
    apps: [{ name: "Ollama", icon: "ollama", link: "/zh-tw/deploy/ollama" }],
  },
  {
    label: "AI 生成圖片和影片",
    apps: [{ name: "ComfyUI", icon: "comfyui", link: "/zh-tw/deploy/comfyui" }],
  },
  {
    label: "AI 編輯器",
    apps: [
      { name: "VS Code", icon: "vscode", link: "/zh-tw/deploy/vscode" },
      { name: "VSCodium", icon: "vs_codium", link: "/zh-tw/deploy/vs_codium" },
      {
        name: "Grok Build 桌面端",
        icon: "grok_build_desktop",
        link: "/zh-tw/deploy/grok_build_desktop",
      },
      { name: "ZCode", icon: "zcode", link: "/zh-tw/deploy/zcode" },
      { name: "OpenIDEA", icon: "openidea", link: "/zh-tw/deploy/openidea" },
    ],
  },
  {
    label: "AI 寫論文",
    apps: [
      { name: "Ayakaleaf", icon: "ayakaleaf", link: "/zh-tw/deploy/ayakaleaf" },
    ],
  },
  {
    label: "AI 筆記",
    apps: [{ name: "思源筆記", icon: "siyuan", link: "/zh-tw/deploy/siyuan" }],
  },
  {
    label: "存放程式碼",
    apps: [{ name: "Gitea", icon: "gitea", link: "/zh-tw/deploy/gitea" }],
  },
  {
    label: "系統存取",
    apps: [
      {
        name: "遠端桌面",
        icon: "remote_desktop",
        link: "/zh-tw/deploy/remote_desktop",
      },
      { name: "傳檔案", icon: "samba", link: "/zh-tw/deploy/file_share" },
      { name: "終端機", icon: "terminal", link: "/zh-tw/deploy/terminal" },
      { name: "SSH", icon: "generic", link: "/zh-tw/deploy/ssh" },
    ],
  },
  {
    label: "執行容器",
    apps: [{ name: "容器", icon: "podman", link: "/zh-tw/deploy/containers" }],
  },
];

export const COMPARE_PRODUCTS = ["微子·中樞", "1Panel", "Cosmos", "Olares"];

/** One row: its name, then each product's cell in COMPARE_PRODUCTS' order; a cell starting with "x:" is a miss. */
export const COMPARE_GROUPS = [
  {
    title: "全能",
    rows: [
      ["系統支援", "三種系統", "x:僅 Linux", "x:僅 Linux", "x:僅它自己的系統"],
      [
        "用戶端支援",
        "全平台",
        "x:網頁，手機在專業版",
        "x:網頁，手機在付費版",
        "全平台",
      ],
      ["一鍵安裝應用程式", "有", "有", "有", "有"],
      ["容器", "三種系統", "x:僅 Linux", "x:僅 Linux", "x:僅它自己的系統"],
      [
        "在外面開啟應用程式",
        "已設定好",
        "x:自己開連接埠",
        "x:自己開連接埠",
        "有",
      ],
      ["遠端桌面", "已設定好", "x:沒有", "x:自己安裝", "x:自己安裝"],
      ["終端機", "已設定好", "有", "x:只有容器", "有"],
      ["掛載檔案磁碟", "已設定好", "x:只有網頁", "x:付費版", "x:區域網路"],
      ["SSH/SFTP", "已設定好", "x:自己開連接埠", "x:自己開連接埠", "有"],
      ["應用程式分享", "一個連結", "x:沒有", "x:要網域", "x:只有檔案"],
    ],
  },
  {
    title: "安全",
    rows: [
      ["傳輸加密", "有", "x:自己設定", "x:要網域", "有"],
      ["掃描可辨識指紋", "沒有", "x:有", "x:有", "x:有"],
    ],
  },
  {
    title: "自主",
    rows: [
      ["裝在哪裡", "現有電腦", "x:Linux 伺服器", "x:Linux 伺服器", "x:實體機"],
      ["連回電腦的方式", "11 種", "x:自己開連接埠", "x:自己開連接埠", "x:3 種"],
      ["依賴廠商伺服器", "不依賴", "不依賴", "不依賴", "x:遠端存取依賴"],
      ["分享範圍", "一個應用程式", "x:不能分享", "一個應用程式", "檔案"],
    ],
  },
  {
    title: "免費",
    rows: [
      ["付費方案", "沒有", "x:有", "x:有", "x:有"],
      ["多台電腦", "免費", "x:¥1500/套", "x:$99/年", "x:一台"],
      ["全球連線", "免費", "x:自己開連接埠", "x:自己開連接埠", "x:$19.8/月"],
      ["頻寬", "不限", "不限", "不限", "x:5 Mbps"],
      ["開源", "開源", "開源", "x:有限制", "開源"],
    ],
  },
];

/** The advanced features after the share section; a command shows as code before its text. */
export const ADVANCED = [
  {
    title: "AI 閘道",
    command: "",
    text: "AI 提供者在中樞上設定一次，每台電腦上的 Claude Code、Codex 都能使用。",
    link: "/zh-tw/hub/ai_gateway",
  },
  {
    title: "遠端喚醒",
    command: "",
    text: "在面板上一鍵喚醒區域網路裡關機的電腦。",
    link: "/zh-tw/hub/agents#喚醒",
  },
  {
    title: "多台電腦管理",
    command: "",
    text: "家裡、實驗室的多台電腦都能加進來，CPU、記憶體、顯示卡、溫度一目了然。",
    link: "/zh-tw/hub/agents",
  },
  {
    title: "用戶端權限",
    command: "",
    text: "每個用戶端能用哪些應用程式、終端機、檔案、遠端桌面，可以分別開關，細到每個應用程式。",
    link: "/zh-tw/hub/clients#權限種類",
  },
  {
    title: "認證資訊保險庫",
    command: "",
    text: "檔案共用、遠端桌面的密碼和 SSH 金鑰由中樞產生和保管。",
    link: "/zh-tw/hub/what_it_holds#儲存的資料",
  },
  {
    title: "遠端執行",
    command: "nclient terminal exec",
    text: "在別的電腦上執行指令，腳本和 AI agent 都能用。",
    link: "/zh-tw/access/terminal#執行一條指令",
  },
];

/** Every sentence and label of the 繁體中文 page. */
export const WORDS = {
  name: "微子·中樞",
  title: ["一鍵部署應用程式，", "走到哪用到哪"],
  lead: "手機和筆電在哪裡都能連回自己的電腦，11 種連線方式自動選最快的。應用程式、終端機、遠端桌面和檔案都在一個面板裡，一個連結就能分享給同學。",
  small:
    "編輯器、Git 儲存庫、筆記、容器、AI 程式設計工具和本機大模型，點一下就裝好。Windows、macOS、Linux 都能安裝，開源免費，MIT 授權條款。",
  quickStart: "快速上手",
  quickStartLink: "/zh-tw/quick-start",
  demo: "線上展示",
  chooseSystem: "選擇系統",
  switchSite: "切換國內版和國際版",
  copy: "複製",
  copied: "已複製",
  download: "下載",
  guide: "安裝說明",
  qrAlt: "Android 用戶端的下載 QR 碼",
  heroPanelAlt: "面板的總覽頁",
  heroPhoneAlt: "手機上的應用程式清單",
  deployTitle: "一鍵部署面板",
  deployText:
    "AI 工具更新快、設定多，有些從預設來源安裝還很慢。微子中樞點一下就幫你裝好，從多家 AI 提供者、本機模型、聊天機器人，到生成圖片和影片、筆記、論文和容器，模型和金鑰統一來自 AI 閘道；大家需要的新工具，微子中樞很快就會支援。Windows、macOS、Linux 用同樣的方式部署，多個下載來源自動選最快的。",
  deployNote:
    "清單裡沒有的也能用：自己宣告服務或者用容器執行，連接埠會自動變成應用程式。",
  storeAlt: "在面板上選擇要安裝的應用程式",
  wolfSitAlt: "小狼坐在方塊上用電腦",
  waysTitle: "一體化路由",
  waysText:
    "手機掃一次 QR 碼，在捷運、高鐵、飛機 Wi-Fi 上或在國外，都能用電腦上的軟體。11 種連線方式都經過實測，智慧路由自動使用最快的一條*。在飛機上透過星鏈跨太平洋連回湖北，實測下行 6.7 Mbps。",
  waysAlt: "小狼靠著霓虹地球，周圍是 11 種連線方式",
  waysSeparator: "、",
  waysNote:
    "* NetBird、EasyTier 和 Tailscale 要手動選擇，其餘的自動選擇。iOS 不包含這三種，你要用美區帳號安裝它們的 App。",
  shareTitle: "一體化存取中樞",
  shareText:
    "應用程式、SSH、終端機、檔案和遠端桌面，用戶端裡都設定好了，每台裝置能用哪些可以分別開關，多台電腦在一個面板裡管理。任何網頁應用程式，點「分享」就得到一個連結，同學用瀏覽器開啟就能用，什麼都不用安裝。",
  shareDialogAlt: "面板上的分享對話框",
  shareYou: "你點分享",
  wolfTwoAlt: "兩隻小狼坐在一起，一隻拿著手機，另一隻指著螢幕",
  shareBrowserAlt: "同學的瀏覽器裡開啟的 Ayakaleaf",
  shareFriend: "同學開啟",
  advancedTitle: "進階功能",
  points: [
    {
      title: "全能",
      lines: [
        "應用程式、桌面、終端機、檔案、SSH。",
        "點一下就能安裝，用戶端裡都設定好了。",
      ],
    },
    {
      title: "安全",
      lines: [
        '裝置和中樞之間全程加密，第三方線路看不到內容。所有應用程式都受微子<span class="home-nowrap">服務連接埠</span>嚴格保護。',
        "只有你許可的人才能存取。",
      ],
    },
    {
      title: "自主",
      lines: [
        "不用買伺服器、網域和專用裝置。",
        "微子不提供公開伺服器，",
        "分享也只連到你的中樞。",
      ],
    },
    {
      title: "免費",
      lines: [
        "管理多台電腦，區域網路喚醒，",
        "全球連線，不限使用者數，",
        "不限流量。全部免費。",
      ],
    },
  ],
  tableNote:
    "價格和限制取自 2026-10-30 各家的頁面。第三方服務以它們的頻寬和帳號規定為準。",
};
