/**
 * The Turkish home page's words, apps, install box captions and comparison table.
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
  { ...SITES_ZH[0], label: "Çin", chip: "Proxy yok" },
  { ...SITES_ZH[1], label: "Uluslararası" },
];

export const PARTS = [
  { id: "hub", label: "Hub kurulumu" },
  { id: "client", label: "İstemci kurulumu" },
];

const CAPTIONS: Record<
  string,
  { caption?: string; phoneCaption?: string; guide?: string }
> = {
  Android: {
    caption: "Telefonunuzun kamerasıyla kodu tarayın, indirip kurun",
    phoneCaption: "arm64 bağlantısına dokunun, indirip kurun",
  },
  iPhone: {
    caption: "İndirin, sonra kendiniz imzalayıp kurun",
    guide: "/tr/access/ios",
  },
};

/** The install box's tabs, with Turkish captions and package names. */
export const SYSTEMS = SYSTEMS_ZH.map((entry) => ({
  ...entry,
  ...CAPTIONS[entry.name],
  packages: (part: string, suffix: string) =>
    entry.packages(part, suffix).map((pack) => ({
      ...pack,
      label: pack.label === "Apple 芯片" ? "Apple çipi" : pack.label,
    })),
}));

export const WAYS_IN = [
  "NetBird*",
  "EasyTier*",
  "Tailscale*",
  "Kendi frp sunucusu",
  "SakuraFrp",
  "OpenFrp",
  "ChmlFrp",
  "SSH rölesi",
  "Doğrudan",
  "DDNS",
  "Cloudflare Tunnel",
];

export const APP_GROUPS = [
  {
    label: "AI ajanları",
    apps: [
      {
        name: "Claude Code",
        icon: "claude_code",
        link: "/tr/deploy/claude_code",
      },
      { name: "Codex", icon: "codex", link: "/tr/deploy/codex" },
      { name: "OpenCode", icon: "opencode", link: "/tr/deploy/opencode" },
      { name: "DeepSeek Harness", icon: "dsh", link: "/tr/deploy/dsh" },
      {
        name: "CodeBuddy Code",
        icon: "codebuddy_code",
        link: "/tr/deploy/codebuddy_code",
      },
      { name: "Kimi Code", icon: "kimi_code", link: "/tr/deploy/kimi_code" },
      { name: "Grok Build", icon: "grok_build", link: "/tr/deploy/grok_build" },
      {
        name: "MiniMax Code",
        icon: "minimax_code",
        link: "/tr/deploy/minimax_code",
      },
      { name: "Qoder CLI", icon: "qoder_cli", link: "/tr/deploy/qoder_cli" },
      {
        name: "Copilot CLI",
        icon: "copilot_cli",
        link: "/tr/deploy/copilot_cli",
      },
      { name: "Gemini CLI", icon: "gemini_cli", link: "/tr/deploy/gemini_cli" },
      { name: "pi", icon: "pi", link: "/tr/deploy/pi" },
      { name: "Antigravity CLI", icon: "agy", link: "/tr/deploy/agy" },
    ],
  },
  {
    label: "AI harness",
    apps: [
      { name: "CloudCLI", icon: "cloudcli", link: "/tr/deploy/cloudcli" },
      { name: "Codeg", icon: "codeg", link: "/tr/deploy/codeg" },
    ],
  },
  {
    label: "AI asistanları",
    apps: [
      {
        name: "Hermes WebUI",
        icon: "generic",
        link: "/tr/deploy/hermes_webui",
      },
    ],
  },
  {
    label: "AI sohbet botları",
    apps: [{ name: "AstrBot", icon: "astrbot", link: "/tr/deploy/astrbot" }],
  },
  {
    label: "Yerel AI modelleri",
    apps: [{ name: "Ollama", icon: "ollama", link: "/tr/deploy/ollama" }],
  },
  {
    label: "AI ile görsel ve video",
    apps: [{ name: "ComfyUI", icon: "comfyui", link: "/tr/deploy/comfyui" }],
  },
  {
    label: "AI düzenleyicileri",
    apps: [
      { name: "VS Code", icon: "vscode", link: "/tr/deploy/vscode" },
      { name: "VSCodium", icon: "vs_codium", link: "/tr/deploy/vs_codium" },
      {
        name: "Grok Build Masaüstü",
        icon: "grok_build_desktop",
        link: "/tr/deploy/grok_build_desktop",
      },
      { name: "ZCode", icon: "zcode", link: "/tr/deploy/zcode" },
      { name: "OpenIDEA", icon: "openidea", link: "/tr/deploy/openidea" },
    ],
  },
  {
    label: "AI ile makale yazma",
    apps: [
      { name: "Ayakaleaf", icon: "ayakaleaf", link: "/tr/deploy/ayakaleaf" },
    ],
  },
  {
    label: "AI ile not alma",
    apps: [{ name: "SiYuan", icon: "siyuan", link: "/tr/deploy/siyuan" }],
  },
  {
    label: "Kod barındırma",
    apps: [{ name: "Gitea", icon: "gitea", link: "/tr/deploy/gitea" }],
  },
  {
    label: "Sistem erişimi",
    apps: [
      {
        name: "Uzak masaüstü",
        icon: "remote_desktop",
        link: "/tr/deploy/remote_desktop",
      },
      {
        name: "Dosya paylaşımı",
        icon: "samba",
        link: "/tr/deploy/file_share",
      },
      { name: "Terminal", icon: "terminal", link: "/tr/deploy/terminal" },
      { name: "SSH", icon: "generic", link: "/tr/deploy/ssh" },
    ],
  },
  {
    label: "Konteynerler",
    apps: [
      { name: "Konteynerler", icon: "podman", link: "/tr/deploy/containers" },
    ],
  },
];

export const COMPARE_PRODUCTS = ["Neutrino Hub", "1Panel", "Cosmos", "Olares"];

/** One row: its name, then each product's cell in COMPARE_PRODUCTS' order; a cell starting with "x:" is a miss. */
export const COMPARE_GROUPS = [
  {
    title: "Kapsamlı",
    rows: [
      [
        "İşletim sistemi desteği",
        "Üç sistem",
        "x:Yalnızca Linux",
        "x:Yalnızca Linux",
        "x:Yalnızca kendi sistemi",
      ],
      [
        "İstemci desteği",
        "Tüm platformlar",
        "x:Web; telefon Pro planında",
        "x:Web; telefon ücretli planda",
        "Tüm platformlar",
      ],
      ["Tek tıkla uygulama kurma", "Var", "Var", "Var", "Var"],
      [
        "Konteynerler",
        "Üç sistem",
        "x:Yalnızca Linux",
        "x:Yalnızca Linux",
        "x:Yalnızca kendi sistemi",
      ],
      [
        "Uygulamaları dışarıdan açma",
        "Hazır",
        "x:Port açmanız gerekir",
        "x:Port açmanız gerekir",
        "Var",
      ],
      [
        "Uzak masaüstü",
        "Hazır",
        "x:Yok",
        "x:Kendiniz kurarsınız",
        "x:Kendiniz kurarsınız",
      ],
      ["Terminal", "Hazır", "Var", "x:Yalnızca konteynerler", "Var"],
      [
        "Dosya sürücüsü bağlama",
        "Hazır",
        "x:Yalnızca web",
        "x:Ücretli plan",
        "x:Yalnızca yerel ağ",
      ],
      [
        "SSH/SFTP",
        "Hazır",
        "x:Port açmanız gerekir",
        "x:Port açmanız gerekir",
        "Var",
      ],
      [
        "Uygulama paylaşımı",
        "Tek bağlantı",
        "x:Yok",
        "x:Alan adı gerekir",
        "x:Yalnızca dosyalar",
      ],
    ],
  },
  {
    title: "Güvenli",
    rows: [
      [
        "Şifreli aktarım",
        "Var",
        "x:Kendiniz yapılandırırsınız",
        "x:Alan adı gerekir",
        "Var",
      ],
      ["Taramada parmak izi", "Yok", "x:Var", "x:Var", "x:Var"],
    ],
  },
  {
    title: "Bağımsız",
    rows: [
      [
        "Kurulduğu yer",
        "Kendi bilgisayarınız",
        "x:Linux sunucusu",
        "x:Linux sunucusu",
        "x:Çıplak donanım",
      ],
      [
        "Bilgisayara geri bağlanma yolları",
        "11 yol",
        "x:Port açmanız gerekir",
        "x:Port açmanız gerekir",
        "x:3 yol",
      ],
      [
        "Üreticinin sunucularına bağımlılık",
        "Yok",
        "Yok",
        "Yok",
        "x:Uzaktan erişimde var",
      ],
      [
        "Paylaşım kapsamı",
        "Tek uygulama",
        "x:Paylaşım yok",
        "Tek uygulama",
        "Dosyalar",
      ],
    ],
  },
  {
    title: "Ücretsiz",
    rows: [
      ["Ücretli paket", "Yok", "x:Var", "x:Var", "x:Var"],
      [
        "Birden çok bilgisayar",
        "Ücretsiz",
        "x:Set başına ¥1500",
        "x:Yılda $99",
        "x:Yalnızca bir tane",
      ],
      [
        "Dünya çapında bağlantı",
        "Ücretsiz",
        "x:Port açmanız gerekir",
        "x:Port açmanız gerekir",
        "x:Ayda $19,8",
      ],
      ["Bant genişliği", "Sınırsız", "Sınırsız", "Sınırsız", "x:5 Mbps"],
      ["Açık kaynak", "Açık kaynak", "Açık kaynak", "x:Kısıtlı", "Açık kaynak"],
    ],
  },
];

/** The advanced features after the share section; a command shows as code before its text. */
export const ADVANCED = [
  {
    title: "AI ağ geçidi",
    command: "",
    text: "AI sağlayıcısını hub'da bir kez ayarlayın. Her bilgisayardaki Claude Code ve Codex onu kullanır.",
    link: "/tr/hub/ai_gateway",
  },
  {
    title: "Yerel ağda uyandırma",
    command: "",
    text: "Yerel ağdaki kapalı bir bilgisayarı panelden tek tıkla uyandırın.",
    link: "/tr/hub/agents#uyandırma",
  },
  {
    title: "Çoklu makine yönetimi",
    command: "",
    text: "Evdeki ve laboratuvardaki bilgisayarlarınızı ekleyin. CPU, bellek, GPU ve sıcaklık tek bakışta görünür.",
    link: "/tr/hub/agents",
  },
  {
    title: "İstemci izinleri",
    command: "",
    text: "Her istemci için uygulama, terminal, dosya ve uzak masaüstü izinlerini tek tek uygulamalara kadar açıp kapatın.",
    link: "/tr/hub/clients#izin-turleri",
  },
  {
    title: "Kimlik bilgisi kasası",
    command: "",
    text: "Hub, dosya paylaşımı ve uzak masaüstü parolalarını ve SSH anahtarlarını üretir ve saklar.",
    link: "/tr/hub/what_it_holds#saklanan-veriler",
  },
  {
    title: "Uzaktan komut çalıştırma",
    command: "nclient terminal exec",
    text: "başka bir bilgisayarda komut çalıştırır; betikler de AI ajanları da kullanabilir.",
    link: "/tr/access/terminal#tek-bir-komut-calıstırma",
  },
];

/** Every sentence and label of the Turkish page. */
export const WORDS = {
  name: "Neutrino Hub",
  title: ["Uygulamaları tek tıkla dağıtın,", "her yerden kullanın"],
  lead: "Telefonunuz ve dizüstü bilgisayarınız kendi bilgisayarınıza her yerden bağlanır. İstemci 11 bağlantı yolundan en hızlısını otomatik olarak seçer. Uygulamalar, terminaller, uzak masaüstleri ve dosyalar tek bir panelde bulunur. Tek bir bağlantıyla bir uygulamayı başka biriyle paylaşırsınız.",
  small:
    "Düzenleyiciler, Git depoları, notlar, konteynerler, AI kodlama araçları ve yerel modeller tek tıkla kurulur. Hub Windows, macOS ve Linux'ta çalışır. Açık kaynak, ücretsiz, MIT lisansı.",
  quickStart: "Hızlı başlangıç",
  quickStartLink: "/tr/quick-start",
  demo: "Canlı demo",
  chooseSystem: "Sistem seçin",
  switchSite: "Çin sürümü ile uluslararası sürüm arasında geçin",
  copy: "Kopyala",
  copied: "Kopyalandı",
  download: "İndir",
  guide: "Kurulum kılavuzu",
  qrAlt: "Android uygulamasının indirme QR kodu",
  heroPanelAlt: "Panelin Pano sayfası",
  heroPhoneAlt: "Telefondaki uygulama listesi",
  deployTitle: "Tek tıkla dağıtım paneli",
  deployText:
    "AI araçları hızlı güncellenir, çok ayar gerektirir ve bazıları varsayılan kaynaklarından yavaş kurulur. Neutrino Hub onları tek tıkla kurar: çeşitli AI sağlayıcılarından, yerel modellerden ve sohbet botlarından görsel ve video üretimine, notlara, makalelere ve konteynerlere kadar. Modeller ve anahtarlar AI ağ geçidinden gelir ve insanların ihtiyaç duyduğu yeni araçlar kısa sürede eklenir. Neutrino Hub Windows, macOS ve Linux'a aynı yolla dağıtır ve birkaç indirme kaynağından en hızlısını otomatik olarak seçer.",
  deployNote:
    "Listede olmayan yazılımlar da çalışır: bir hizmeti kendiniz bildirin ya da bir konteynerde çalıştırın. Hizmetin portları otomatik olarak uygulamaya dönüşür.",
  storeAlt: "Panelde kurulacak uygulamayı seçme",
  wolfSitAlt: "Bir küpün üstünde oturup dizüstü bilgisayar kullanan küçük kurt",
  waysTitle: "Bütünleşik yönlendirme",
  waysText:
    "Telefonunuzla kodu bir kez tarayın. Metroda, trende, uçaktaki Wi-Fi'da ya da yurt dışında bilgisayarınızdaki yazılımları kullanın. 11 bağlantı yolunun hepsi gerçek ortamda test edilmiştir ve yönlendirme en hızlısını otomatik olarak seçer*. Uçakta Starlink üzerinden Pasifik'i aşarak Hubei'ye bağlanıldığında indirme hızı 6,7 Mbps ölçülmüştür.",
  waysAlt: "Neon bir dünyaya yaslanan küçük kurt, çevresinde 11 bağlantı yolu",
  waysSeparator: ", ",
  waysNote:
    "* NetBird, EasyTier ve Tailscale'i elle seçersiniz, diğerleri otomatik olarak seçilir. iOS uygulaması bu üçünü içermez. Onların kendi uygulamalarını ABD App Store hesabıyla kurmanız gerekir.",
  shareTitle: "Bütünleşik erişim hub'ı",
  shareText:
    'Uygulamalar, SSH, terminaller, dosyalar ve uzak masaüstleri istemcide hazırdır. Her cihazın neleri kullanabileceğini ayrı ayrı açıp kapatırsınız ve birden çok bilgisayarı tek bir panelden yönetirsiniz. Herhangi bir web uygulamasında "Paylaş" düğmesine tıklayıp bir bağlantı alın. Diğer kişi bağlantıyı tarayıcıda açar ve hiçbir şey kurmadan kullanır.',
  shareDialogAlt: "Paneldeki paylaşım penceresi",
  shareYou: "Siz paylaşırsınız",
  wolfTwoAlt:
    "Yan yana oturan iki küçük kurt; biri telefon tutuyor, öteki ekranı gösteriyor",
  shareBrowserAlt: "Diğer kişinin tarayıcısında açılan Ayakaleaf",
  shareFriend: "Diğer kişi açar",
  advancedTitle: "Gelişmiş özellikler",
  points: [
    {
      title: "Kapsamlı",
      lines: [
        "Uygulamalar, masaüstü, terminaller, dosyalar, SSH.",
        "Tek tıkla kurulur, istemcide hepsi hazırdır.",
      ],
    },
    {
      title: "Güvenli",
      lines: [
        'Cihazlar ile hub arasındaki trafik uçtan uca şifrelenir ve üçüncü taraf hatlar içeriği göremez. Tüm uygulamaları Neutrino\'nun <span class="home-nowrap">hizmet portu</span> sıkı biçimde korur.',
        "Yalnızca izin verdiğiniz kişiler erişebilir.",
      ],
    },
    {
      title: "Bağımsız",
      lines: [
        "Sunucu, alan adı ya da özel cihaz satın almanız gerekmez.",
        "Neutrino herkese açık sunucu işletmez,",
        "paylaşımlar da yalnızca sizin hub'ınıza bağlanır.",
      ],
    },
    {
      title: "Ücretsiz",
      lines: [
        "Birden çok bilgisayar yönetimi, yerel ağda uyandırma,",
        "dünya çapında bağlantı, sınırsız kullanıcı,",
        "sınırsız trafik. Hepsi ücretsiz.",
      ],
    },
  ],
  tableNote:
    "Fiyatlar ve sınırlar her satıcının 2026-10-30 tarihli sayfasından alınmıştır. Üçüncü taraf hizmetlerin bant genişliğini ve hesap kurallarını o hizmetler belirler.",
};
