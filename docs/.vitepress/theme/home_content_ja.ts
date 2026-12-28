/**
 * The Japanese home page's words, apps, install box captions and comparison table.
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
  { ...SITES_ZH[0], label: "中国本土版", chip: "プロキシなし" },
  { ...SITES_ZH[1], label: "国際版" },
];

export const PARTS = [
  { id: "hub", label: "ハブをインストール" },
  { id: "client", label: "クライアントをインストール" },
];

const CAPTIONS: Record<
  string,
  { caption?: string; phoneCaption?: string; guide?: string }
> = {
  Android: {
    caption:
      "スマートフォンのカメラかWeChatでQRコードを読み取り、ダウンロードしてインストール",
    phoneCaption: "下のarm64をタップし、ダウンロードしてインストール",
  },
  iPhone: {
    caption: "ダウンロード後、自分で署名してインストール",
    guide: "/ja/access/ios",
  },
};

/** The install box's tabs, with Japanese captions and package names. */
export const SYSTEMS = SYSTEMS_ZH.map((entry) => ({
  ...entry,
  ...CAPTIONS[entry.name],
  packages: (part: string, suffix: string) =>
    entry.packages(part, suffix).map((pack) => ({
      ...pack,
      label: pack.label === "Apple 芯片" ? "Appleシリコン" : pack.label,
    })),
}));

export const WAYS_IN = [
  "NetBird*",
  "EasyTier*",
  "Tailscale*",
  "自分のfrpサーバー",
  "SakuraFrp",
  "OpenFrp",
  "ChmlFrp",
  "SSHリレー",
  "直接接続",
  "DDNS",
  "Cloudflare Tunnel",
];

export const APP_GROUPS = [
  {
    label: "AIエージェント",
    apps: [
      {
        name: "Claude Code",
        icon: "claude_code",
        link: "/ja/deploy/claude_code",
      },
      { name: "Codex", icon: "codex", link: "/ja/deploy/codex" },
      { name: "OpenCode", icon: "opencode", link: "/ja/deploy/opencode" },
      { name: "DeepSeek Harness", icon: "dsh", link: "/ja/deploy/dsh" },
      {
        name: "CodeBuddy Code",
        icon: "codebuddy_code",
        link: "/ja/deploy/codebuddy_code",
      },
      { name: "Kimi Code", icon: "kimi_code", link: "/ja/deploy/kimi_code" },
      { name: "Grok Build", icon: "grok_build", link: "/ja/deploy/grok_build" },
      {
        name: "MiniMax Code",
        icon: "minimax_code",
        link: "/ja/deploy/minimax_code",
      },
      { name: "Qoder CLI", icon: "qoder_cli", link: "/ja/deploy/qoder_cli" },
      {
        name: "Copilot CLI",
        icon: "copilot_cli",
        link: "/ja/deploy/copilot_cli",
      },
      { name: "Gemini CLI", icon: "gemini_cli", link: "/ja/deploy/gemini_cli" },
      { name: "pi", icon: "pi", link: "/ja/deploy/pi" },
      { name: "Antigravity CLI", icon: "agy", link: "/ja/deploy/agy" },
    ],
  },
  {
    label: "AIハーネス",
    apps: [
      { name: "CloudCLI", icon: "cloudcli", link: "/ja/deploy/cloudcli" },
      { name: "Codeg", icon: "codeg", link: "/ja/deploy/codeg" },
    ],
  },
  {
    label: "AIアシスタント",
    apps: [
      {
        name: "Hermes WebUI",
        icon: "generic",
        link: "/ja/deploy/hermes_webui",
      },
    ],
  },
  {
    label: "AIチャットボット",
    apps: [{ name: "AstrBot", icon: "astrbot", link: "/ja/deploy/astrbot" }],
  },
  {
    label: "AIローカルモデル",
    apps: [{ name: "Ollama", icon: "ollama", link: "/ja/deploy/ollama" }],
  },
  {
    label: "AI画像と動画の生成",
    apps: [{ name: "ComfyUI", icon: "comfyui", link: "/ja/deploy/comfyui" }],
  },
  {
    label: "AIエディター",
    apps: [
      { name: "VS Code", icon: "vscode", link: "/ja/deploy/vscode" },
      { name: "VSCodium", icon: "vs_codium", link: "/ja/deploy/vs_codium" },
      {
        name: "Grok Build デスクトップ版",
        icon: "grok_build_desktop",
        link: "/ja/deploy/grok_build_desktop",
      },
      { name: "ZCode", icon: "zcode", link: "/ja/deploy/zcode" },
      { name: "OpenIDEA", icon: "openidea", link: "/ja/deploy/openidea" },
    ],
  },
  {
    label: "AI論文執筆",
    apps: [
      { name: "Ayakaleaf", icon: "ayakaleaf", link: "/ja/deploy/ayakaleaf" },
    ],
  },
  {
    label: "AIノート",
    apps: [{ name: "SiYuan", icon: "siyuan", link: "/ja/deploy/siyuan" }],
  },
  {
    label: "コードの保管",
    apps: [{ name: "Gitea", icon: "gitea", link: "/ja/deploy/gitea" }],
  },
  {
    label: "マシンへのアクセス",
    apps: [
      {
        name: "リモートデスクトップ",
        icon: "remote_desktop",
        link: "/ja/deploy/remote_desktop",
      },
      { name: "ファイル共有", icon: "samba", link: "/ja/deploy/file_share" },
      { name: "ターミナル", icon: "terminal", link: "/ja/deploy/terminal" },
      { name: "SSH", icon: "generic", link: "/ja/deploy/ssh" },
    ],
  },
  {
    label: "コンテナの実行",
    apps: [{ name: "コンテナ", icon: "podman", link: "/ja/deploy/containers" }],
  },
];

export const COMPARE_PRODUCTS = ["Neutrinoハブ", "1Panel", "Cosmos", "Olares"];

/** One row: its name, then each product's cell in COMPARE_PRODUCTS' order; a cell starting with "x:" is a miss. */
export const COMPARE_GROUPS = [
  {
    title: "何でもそろう",
    rows: [
      ["対応OS", "3つのOS", "x:Linuxのみ", "x:Linuxのみ", "x:独自OSのみ"],
      [
        "対応クライアント",
        "全プラットフォーム",
        "x:Web、スマートフォンはプロ版",
        "x:Web、スマートフォンは有料版",
        "全プラットフォーム",
      ],
      ["アプリのワンクリックインストール", "あり", "あり", "あり", "あり"],
      ["コンテナ", "3つのOS", "x:Linuxのみ", "x:Linuxのみ", "x:独自OSのみ"],
      [
        "外からアプリを開く",
        "設定済み",
        "x:自分でポート開放",
        "x:自分でポート開放",
        "あり",
      ],
      [
        "リモートデスクトップ",
        "設定済み",
        "x:なし",
        "x:自分でインストール",
        "x:自分でインストール",
      ],
      ["ターミナル", "設定済み", "あり", "x:コンテナのみ", "あり"],
      ["ドライブのマウント", "設定済み", "x:Webのみ", "x:有料版", "x:LANのみ"],
      [
        "SSH/SFTP",
        "設定済み",
        "x:自分でポート開放",
        "x:自分でポート開放",
        "あり",
      ],
      [
        "アプリの共有",
        "リンク1つ",
        "x:なし",
        "x:ドメインが必要",
        "x:ファイルのみ",
      ],
    ],
  },
  {
    title: "安全",
    rows: [
      ["通信の暗号化", "あり", "x:自分で設定", "x:ドメインが必要", "あり"],
      ["スキャンで指紋が出る", "出ない", "x:出る", "x:出る", "x:出る"],
    ],
  },
  {
    title: "自分のもの",
    rows: [
      [
        "インストール先",
        "手持ちのコンピューター",
        "x:Linuxサーバー",
        "x:Linuxサーバー",
        "x:ベアメタル",
      ],
      [
        "コンピューターへの接続方法",
        "11種類",
        "x:自分でポート開放",
        "x:自分でポート開放",
        "x:3種類",
      ],
      [
        "ベンダーのサーバーへの依存",
        "なし",
        "なし",
        "なし",
        "x:リモート接続で依存",
      ],
      [
        "共有できる範囲",
        "アプリ1つ",
        "x:共有できない",
        "アプリ1つ",
        "ファイル",
      ],
    ],
  },
  {
    title: "無料",
    rows: [
      ["有料プラン", "なし", "x:あり", "x:あり", "x:あり"],
      ["複数のコンピューター", "無料", "x:¥1500/セット", "x:$99/年", "x:1台"],
      [
        "世界中からの接続",
        "無料",
        "x:自分でポート開放",
        "x:自分でポート開放",
        "x:$19.8/月",
      ],
      ["帯域幅", "無制限", "無制限", "無制限", "x:5 Mbps"],
      [
        "オープンソース",
        "オープンソース",
        "オープンソース",
        "x:制限あり",
        "オープンソース",
      ],
    ],
  },
];

/** A heading's anchor on a Japanese page: VitePress decomposes kana such as デ in heading ids. */
const anchor = (heading: string) => heading.normalize("NFKD");

/** The advanced features after the share section; a command shows as code before its text. */
export const ADVANCED = [
  {
    title: "AIゲートウェイ",
    command: "",
    text: "AIプロバイダーをハブで一度設定すれば、どのコンピューターのClaude CodeやCodexでも使えます。",
    link: "/ja/hub/ai_gateway",
  },
  {
    title: "リモート起動",
    command: "",
    text: "LAN内で電源の切れたコンピューターを、パネルからワンクリックで起動します。",
    link: "/ja/hub/agents#起動",
  },
  {
    title: "複数マシンの管理",
    command: "",
    text: "自宅や研究室の複数のコンピューターを追加し、CPU、メモリ、GPU、温度をひと目で確認できます。",
    link: "/ja/hub/agents",
  },
  {
    title: "クライアントの権限",
    command: "",
    text: "クライアントごとに、アプリ、ターミナル、ファイル、リモートデスクトップをオン・オフでき、アプリ単位まで細かく分けられます。",
    link: "/ja/hub/clients#権限の種類",
  },
  {
    title: "認証情報ボールト",
    command: "",
    text: "ファイル共有とリモートデスクトップのパスワード、SSH鍵は、ハブが生成して保管します。",
    link: `/ja/hub/what_it_holds#${anchor("保存するデータ")}`,
  },
  {
    title: "リモート実行",
    command: "nclient terminal exec",
    text: "別のコンピューターでコマンドを実行します。スクリプトからもAIエージェントからも使えます。",
    link: `/ja/access/terminal#${anchor("コマンドを1つ実行する")}`,
  },
];

/** Every sentence and label of the Japanese page. */
export const WORDS = {
  name: "Neutrinoハブ",
  title: ["アプリをワンクリックでデプロイ、", "どこでも使える"],
  lead: "スマートフォンやノート型のコンピューターから、どこにいても自分のコンピューターにつながります。11種類の接続方法から最も速いものを自動で選びます。アプリ、ターミナル、リモートデスクトップ、ファイルは1つのパネルにまとまり、リンク1つでほかの人にアプリを共有できます。",
  small:
    "エディター、Gitリポジトリ、ノート、コンテナ、AIコーディングツール、ローカルの大規模言語モデルをワンクリックでインストールできます。Windows、macOS、Linuxにインストールでき、オープンソースで無料、MITライセンスです。",
  quickStart: "クイックスタート",
  quickStartLink: "/ja/quick-start",
  demo: "オンラインデモ",
  chooseSystem: "OSを選択",
  switchSite: "中国本土版と国際版を切り替える",
  copy: "コピー",
  copied: "コピーしました",
  download: "ダウンロード",
  guide: "インストール手順",
  qrAlt: "Androidクライアントのダウンロード用QRコード",
  heroPanelAlt: "パネルのダッシュボード",
  heroPhoneAlt: "スマートフォンのアプリ一覧",
  deployTitle: "ワンクリックデプロイのパネル",
  deployText:
    "AIツールは更新が速く設定も多いうえ、既定のソースからのインストールが遅いものもありますが、Neutrinoハブならワンクリックでインストールできます。多くのAIプロバイダー、ローカルモデル、チャットボットから、画像と動画の生成、ノート、論文、コンテナまでそろい、モデルとキーはすべてAIゲートウェイから届きます。みんなが必要とする新しいツールにも早めに対応します。Windows、macOS、Linuxで同じ方法でデプロイでき、複数のダウンロード元から一番速いものを自動で選びます。",
  deployNote:
    "一覧にないものも使えます。サービスを自分で宣言するかコンテナで動かせば、ポートが自動でアプリになります。",
  storeAlt: "パネルでインストールするアプリを選ぶ画面",
  wolfSitAlt: "ブロックに座ってコンピューターを使うマスコット",
  waysTitle: "オールインワンのルーティング",
  waysText:
    "スマートフォンで一度QRコードを読み取れば、地下鉄や新幹線、機内Wi-Fi、海外からでもコンピューターのアプリを使えます。11種類の接続方法はすべて実際に試してあり、スマートルーティングが一番速いものを自動で使います*。機内でStarlinkを使い、太平洋を越えて湖北省のコンピューターにつないだ実測値は、下り6.7 Mbpsです。",
  waysAlt: "ネオンの地球にもたれるマスコットの周りに、11種類の接続方法",
  waysSeparator: "、",
  waysNote:
    "* NetBird、EasyTier、Tailscaleは手動で選び、それ以外は自動です。iOSにはこの3つが含まれないため、それぞれのアプリをアメリカのApp Storeアカウントでインストールします。",
  shareTitle: "オールインワンのアクセスハブ",
  shareText:
    "アプリ、SSH、ターミナル、ファイル、リモートデスクトップはクライアントに設定済みです。デバイスごとに使えるものを個別にオン・オフでき、複数のコンピューターを1つのパネルで管理できます。どのWebアプリでも、「共有」を押すとリンクが1つできます。相手はブラウザーで開くだけで使え、何もインストールしません。",
  shareDialogAlt: "パネルの共有ダイアログ",
  shareYou: "あなたが共有を押す",
  wolfTwoAlt:
    "並んで座る2匹のマスコット。1匹がスマートフォンを持ち、もう1匹が画面を指さしている",
  shareBrowserAlt: "相手のブラウザーで開いたAyakaleaf",
  shareFriend: "相手が開く",
  advancedTitle: "高度な機能",
  points: [
    {
      title: "何でもそろう",
      lines: [
        "アプリ、デスクトップ、ターミナル、ファイル、SSH。",
        "ワンクリックでインストールでき、クライアントに設定済みです。",
      ],
    },
    {
      title: "安全",
      lines: [
        'デバイスとハブの間は最初から最後まで暗号化され、第三者の回線からは内容が見えません。すべてのアプリはNeutrinoの<span class="home-nowrap">サービスポート</span>で厳しく守られています。',
        "あなたが許可した人だけがアクセスできます。",
      ],
    },
    {
      title: "自分のもの",
      lines: [
        "サーバー、ドメイン、専用機器を買う必要はありません。",
        "Neutrinoは公開サーバーを提供せず、",
        "共有も自分のハブにだけつながります。",
      ],
    },
    {
      title: "無料",
      lines: [
        "複数のコンピューターの管理、LAN経由の起動、",
        "世界中からの接続、ユーザー数の制限なし、",
        "通信量の制限なし。すべて無料です。",
      ],
    },
  ],
  tableNote:
    "価格と制限は2026-10-30時点の各社のページによります。サードパーティーのサービスは、それぞれの帯域幅とアカウントの規定に従います。",
};
