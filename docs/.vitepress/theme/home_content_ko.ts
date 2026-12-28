/**
 * The Korean home page's words, apps, install box captions and comparison table.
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
  { ...SITES_ZH[0], label: "중국판", chip: "프록시 없음" },
  { ...SITES_ZH[1], label: "국제판" },
];

export const PARTS = [
  { id: "hub", label: "허브 설치" },
  { id: "client", label: "클라이언트 설치" },
];

const CAPTIONS: Record<
  string,
  { caption?: string; phoneCaption?: string; guide?: string }
> = {
  Android: {
    caption: "WeChat이나 휴대폰 카메라로 스캔해 다운로드하고 설치합니다",
    phoneCaption: "아래 arm64를 눌러 다운로드하고 설치합니다",
  },
  iPhone: {
    caption: "다운로드한 뒤 직접 서명해 설치합니다",
    guide: "/ko/access/ios",
  },
};

/** The install box's tabs, with Korean captions and package names. */
export const SYSTEMS = SYSTEMS_ZH.map((entry) => ({
  ...entry,
  ...CAPTIONS[entry.name],
  packages: (part: string, suffix: string) =>
    entry.packages(part, suffix).map((pack) => ({
      ...pack,
      label: pack.label === "Apple 芯片" ? "Apple 실리콘" : pack.label,
    })),
}));

export const WAYS_IN = [
  "NetBird*",
  "EasyTier*",
  "Tailscale*",
  "자체 frp 서버",
  "SakuraFrp",
  "OpenFrp",
  "ChmlFrp",
  "SSH 릴레이",
  "직접 연결",
  "DDNS",
  "Cloudflare Tunnel",
];

export const APP_GROUPS = [
  {
    label: "AI 에이전트",
    apps: [
      {
        name: "Claude Code",
        icon: "claude_code",
        link: "/ko/deploy/claude_code",
      },
      { name: "Codex", icon: "codex", link: "/ko/deploy/codex" },
      { name: "OpenCode", icon: "opencode", link: "/ko/deploy/opencode" },
      { name: "DeepSeek Harness", icon: "dsh", link: "/ko/deploy/dsh" },
      {
        name: "CodeBuddy Code",
        icon: "codebuddy_code",
        link: "/ko/deploy/codebuddy_code",
      },
      { name: "Kimi Code", icon: "kimi_code", link: "/ko/deploy/kimi_code" },
      { name: "Grok Build", icon: "grok_build", link: "/ko/deploy/grok_build" },
      {
        name: "MiniMax Code",
        icon: "minimax_code",
        link: "/ko/deploy/minimax_code",
      },
      { name: "Qoder CLI", icon: "qoder_cli", link: "/ko/deploy/qoder_cli" },
      {
        name: "Copilot CLI",
        icon: "copilot_cli",
        link: "/ko/deploy/copilot_cli",
      },
      { name: "Gemini CLI", icon: "gemini_cli", link: "/ko/deploy/gemini_cli" },
      { name: "pi", icon: "pi", link: "/ko/deploy/pi" },
      { name: "Antigravity CLI", icon: "agy", link: "/ko/deploy/agy" },
    ],
  },
  {
    label: "AI 하네스",
    apps: [
      { name: "CloudCLI", icon: "cloudcli", link: "/ko/deploy/cloudcli" },
      { name: "Codeg", icon: "codeg", link: "/ko/deploy/codeg" },
    ],
  },
  {
    label: "AI 어시스턴트",
    apps: [
      {
        name: "Hermes WebUI",
        icon: "generic",
        link: "/ko/deploy/hermes_webui",
      },
    ],
  },
  {
    label: "AI 챗봇",
    apps: [{ name: "AstrBot", icon: "astrbot", link: "/ko/deploy/astrbot" }],
  },
  {
    label: "AI 로컬 모델",
    apps: [{ name: "Ollama", icon: "ollama", link: "/ko/deploy/ollama" }],
  },
  {
    label: "AI 이미지와 동영상",
    apps: [{ name: "ComfyUI", icon: "comfyui", link: "/ko/deploy/comfyui" }],
  },
  {
    label: "AI 편집기",
    apps: [
      { name: "VS Code", icon: "vscode", link: "/ko/deploy/vscode" },
      { name: "VSCodium", icon: "vs_codium", link: "/ko/deploy/vs_codium" },
      {
        name: "Grok Build 데스크톱",
        icon: "grok_build_desktop",
        link: "/ko/deploy/grok_build_desktop",
      },
      { name: "ZCode", icon: "zcode", link: "/ko/deploy/zcode" },
      { name: "OpenIDEA", icon: "openidea", link: "/ko/deploy/openidea" },
    ],
  },
  {
    label: "AI 논문 작성",
    apps: [
      { name: "Ayakaleaf", icon: "ayakaleaf", link: "/ko/deploy/ayakaleaf" },
    ],
  },
  {
    label: "AI 노트",
    apps: [{ name: "SiYuan", icon: "siyuan", link: "/ko/deploy/siyuan" }],
  },
  {
    label: "코드 호스팅",
    apps: [{ name: "Gitea", icon: "gitea", link: "/ko/deploy/gitea" }],
  },
  {
    label: "머신 접속",
    apps: [
      {
        name: "원격 데스크톱",
        icon: "remote_desktop",
        link: "/ko/deploy/remote_desktop",
      },
      { name: "파일 공유", icon: "samba", link: "/ko/deploy/file_share" },
      { name: "터미널", icon: "terminal", link: "/ko/deploy/terminal" },
      { name: "SSH", icon: "generic", link: "/ko/deploy/ssh" },
    ],
  },
  {
    label: "컨테이너",
    apps: [{ name: "컨테이너", icon: "podman", link: "/ko/deploy/containers" }],
  },
];

export const COMPARE_PRODUCTS = ["Neutrino 허브", "1Panel", "Cosmos", "Olares"];

/** One row: its name, then each product's cell in COMPARE_PRODUCTS' order; a cell starting with "x:" is a miss. */
export const COMPARE_GROUPS = [
  {
    title: "만능",
    rows: [
      [
        "운영 체제 지원",
        "세 운영 체제",
        "x:Linux만",
        "x:Linux만",
        "x:자체 운영 체제만",
      ],
      [
        "클라이언트 지원",
        "모든 플랫폼",
        "x:웹, 휴대폰은 Pro 요금제",
        "x:웹, 휴대폰은 유료 요금제",
        "모든 플랫폼",
      ],
      ["원클릭 앱 설치", "있음", "있음", "있음", "있음"],
      [
        "컨테이너",
        "세 운영 체제",
        "x:Linux만",
        "x:Linux만",
        "x:자체 운영 체제만",
      ],
      [
        "외부에서 앱 열기",
        "설정 완료",
        "x:포트 직접 개방",
        "x:포트 직접 개방",
        "있음",
      ],
      ["원격 데스크톱", "설정 완료", "x:없음", "x:직접 설치", "x:직접 설치"],
      ["터미널", "설정 완료", "있음", "x:컨테이너만", "있음"],
      ["드라이브 마운트", "설정 완료", "x:웹만", "x:유료 요금제", "x:LAN만"],
      ["SSH/SFTP", "설정 완료", "x:포트 직접 개방", "x:포트 직접 개방", "있음"],
      ["앱 공유", "링크 하나", "x:없음", "x:도메인 필요", "x:파일만"],
    ],
  },
  {
    title: "보안",
    rows: [
      ["전송 암호화", "있음", "x:직접 설정", "x:도메인 필요", "있음"],
      ["스캔 시 지문 노출", "없음", "x:있음", "x:있음", "x:있음"],
    ],
  },
  {
    title: "자율",
    rows: [
      [
        "설치 위치",
        "이미 있는 컴퓨터",
        "x:Linux 서버",
        "x:Linux 서버",
        "x:베어메탈",
      ],
      [
        "내 컴퓨터로 연결하는 방법",
        "11가지",
        "x:포트 직접 개방",
        "x:포트 직접 개방",
        "x:3가지",
      ],
      ["공급업체 서버 의존", "없음", "없음", "없음", "x:원격 접속에 필요"],
      ["공유 범위", "앱 하나", "x:공유 불가", "앱 하나", "파일"],
    ],
  },
  {
    title: "무료",
    rows: [
      ["유료 요금제", "없음", "x:있음", "x:있음", "x:있음"],
      ["여러 대의 컴퓨터", "무료", "x:¥1500/세트", "x:$99/년", "x:한 대"],
      [
        "전 세계 연결",
        "무료",
        "x:포트 직접 개방",
        "x:포트 직접 개방",
        "x:$19.8/월",
      ],
      ["대역폭", "무제한", "무제한", "무제한", "x:5 Mbps"],
      ["오픈 소스", "오픈 소스", "오픈 소스", "x:제한 있음", "오픈 소스"],
    ],
  },
];

/** The advanced features after the share section; a command shows as code before its text. */
export const ADVANCED = [
  {
    title: "AI 게이트웨이",
    command: "",
    text: "AI 제공자를 허브에 한 번 설정하면 모든 컴퓨터의 Claude Code와 Codex에서 쓸 수 있습니다.",
    link: "/ko/hub/ai_gateway",
  },
  {
    title: "원격 깨우기",
    command: "",
    text: "LAN에서 꺼져 있는 컴퓨터를 패널에서 원클릭으로 깨웁니다.",
    link: "/ko/hub/agents#깨우기",
  },
  {
    title: "여러 머신 관리",
    command: "",
    text: "집과 연구실의 여러 컴퓨터를 추가하고 CPU, 메모리, GPU, 온도를 한눈에 봅니다.",
    link: "/ko/hub/agents",
  },
  {
    title: "클라이언트 권한",
    command: "",
    text: "클라이언트마다 앱, 터미널, 파일, 원격 데스크톱을 따로 켜고 끄며, 앱 하나 단위까지 정할 수 있습니다.",
    link: "/ko/hub/clients#권한-종류",
  },
  {
    title: "자격 증명 보관함",
    command: "",
    text: "파일 공유와 원격 데스크톱의 비밀번호, SSH 키를 허브가 만들고 보관합니다.",
    link: "/ko/hub/what_it_holds#저장하는-데이터",
  },
  {
    title: "원격 실행",
    command: "nclient terminal exec",
    text: "다른 컴퓨터에서 명령을 실행합니다. 스크립트와 AI 에이전트 모두 쓸 수 있습니다.",
    link: "/ko/access/terminal#명령-하나-실행",
  },
];

/** Every sentence and label of the Korean page. */
export const WORDS = {
  name: "Neutrino 허브",
  title: ["원클릭으로 앱을 배포하고,", "어디서나 사용"],
  lead: "휴대폰과 노트북으로 어디서나 내 컴퓨터에 접속합니다. 11가지 연결 방식 중 가장 빠른 방식은 클라이언트가 자동으로 고릅니다. 앱, 터미널, 원격 데스크톱, 파일이 한 패널에 있고, 링크 하나로 친구에게 공유합니다.",
  small:
    "편집기, Git 저장소, 노트, 컨테이너, AI 코딩 도구, 로컬 대형 모델을 원클릭으로 설치합니다. Windows, macOS, Linux에 설치할 수 있습니다. 오픈 소스이며 무료이고, MIT 라이선스입니다.",
  quickStart: "빠른 시작",
  quickStartLink: "/ko/quick-start",
  demo: "온라인 데모",
  chooseSystem: "운영 체제 선택",
  switchSite: "중국판과 국제판 전환",
  copy: "복사",
  copied: "복사됨",
  download: "다운로드",
  guide: "설치 안내",
  qrAlt: "Android 클라이언트 다운로드 QR 코드",
  heroPanelAlt: "패널의 대시보드 페이지",
  heroPhoneAlt: "휴대폰의 앱 목록",
  deployTitle: "원클릭 배포 패널",
  deployText:
    "AI 도구는 업데이트가 잦고 설정할 것이 많으며, 기본 소스에서는 설치가 느린 도구도 있습니다. Neutrino 허브는 여러 AI 제공자, 로컬 모델, 챗봇부터 이미지와 동영상 생성, 노트, 논문, 컨테이너까지 원클릭으로 설치합니다. 모델과 키는 모두 AI 게이트웨이에서 가져오고, 많은 사람이 찾는 새 도구도 빠르게 지원합니다. Windows, macOS, Linux에서 같은 방법으로 배포하며, 여러 다운로드 소스 중 가장 빠른 곳을 자동으로 고릅니다.",
  deployNote:
    "목록에 없는 앱도 쓸 수 있습니다. 서비스를 직접 선언하거나 컨테이너로 실행하면 포트가 자동으로 앱이 됩니다.",
  storeAlt: "패널에서 설치할 앱 선택",
  wolfSitAlt: "블록 위에 앉아 컴퓨터를 쓰는 작은 늑대",
  waysTitle: "통합 라우팅",
  waysText:
    "휴대폰으로 코드를 한 번 스캔하면 지하철, 고속열차, 기내 Wi-Fi, 해외에서도 컴퓨터의 소프트웨어를 쓸 수 있습니다. 11가지 연결 방식은 모두 실측을 거쳤으며, 스마트 라우팅이 가장 빠른 방식을 자동으로 사용합니다*. 비행기에서 Starlink로 태평양을 건너 후베이에 연결했을 때 다운로드 속도는 6.7 Mbps였습니다.",
  waysAlt: "네온 지구본에 기댄 작은 늑대와 그 주위의 11가지 연결 방식",
  waysSeparator: ", ",
  waysNote:
    "* NetBird, EasyTier, Tailscale은 직접 선택하며 나머지는 자동입니다. iOS 앱에는 이 세 가지가 없으므로 미국 App Store 계정으로 각 서비스의 앱을 설치해야 합니다.",
  shareTitle: "통합 접속 허브",
  shareText:
    "앱, SSH, 터미널, 파일, 원격 데스크톱이 클라이언트에 모두 설정되어 있고, 기기마다 쓸 수 있는 기능을 따로 켜고 끕니다. 여러 대의 컴퓨터를 한 패널에서 관리합니다. 어떤 웹 앱이든 '공유'를 누르면 링크가 생기고, 친구는 아무것도 설치하지 않고 브라우저로 열어 바로 씁니다.",
  shareDialogAlt: "패널의 공유 대화 상자",
  shareYou: "공유를 누릅니다",
  wolfTwoAlt:
    "나란히 앉은 작은 늑대 두 마리, 한 마리는 휴대폰을 들고 다른 한 마리는 화면을 가리킴",
  shareBrowserAlt: "친구의 브라우저에서 연 Ayakaleaf",
  shareFriend: "친구가 엽니다",
  advancedTitle: "고급 기능",
  points: [
    {
      title: "만능",
      lines: [
        "앱, 데스크톱, 터미널, 파일, SSH.",
        "원클릭으로 설치하며, 클라이언트에 모두 설정되어 있습니다.",
      ],
    },
    {
      title: "보안",
      lines: [
        '기기와 허브 사이는 처음부터 끝까지 암호화되어 제3자 회선은 내용을 볼 수 없습니다. 모든 앱은 Neutrino <span class="home-nowrap">서비스 포트</span>가 엄격하게 보호합니다.',
        "허락한 사람만 접속할 수 있습니다.",
      ],
    },
    {
      title: "자율",
      lines: [
        "서버, 도메인, 전용 장비를 살 필요가 없습니다.",
        "Neutrino는 공개 서버를 제공하지 않으며,",
        "공유도 내 허브에만 연결됩니다.",
      ],
    },
    {
      title: "무료",
      lines: [
        "여러 대의 컴퓨터 관리, LAN 깨우기,",
        "전 세계 연결, 사용자 수 무제한,",
        "트래픽 무제한. 모두 무료입니다.",
      ],
    },
  ],
  tableNote:
    "가격과 제한은 2026-10-30 기준 각 업체 페이지의 내용입니다. 제3자 서비스는 각 서비스의 대역폭과 계정 규정을 따릅니다.",
};
