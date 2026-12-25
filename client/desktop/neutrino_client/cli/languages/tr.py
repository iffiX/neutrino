"""The words of ``nclient`` in Turkish."""

# What each typed refusal or failure code says.
CODE_WORDS = {
    "client_not_running": "İstemci çalışmıyor; nclient gui ile başlatın.",
    "resident_not_running": "İstemci çalışmıyor; nclient gui ile başlatın.",
    "busy": "istemci hâlâ son isteği işliyor",
    "crashed": "son istek bu bilgisayarda başarısız oldu",
    "root_refused": "nclient root olarak değil, kendi kullanıcınızla çalışır",
    "bundle_missing": "bu kurulumda {binary} yok; istemciyi yeniden kurun",
    "unknown_terminal": "hub şu makinede terminal sunmuyor: {device_id}",
    "permission_denied": "hub bu istemciye şu izni vermiyor: {kind}",
    "agent_offline": "çevrimdışı: {device}",
    "connect_failed": "hub o hizmete ulaşamadı ({reason})",
    "connect_limit": "bu istemcinin hub üzerinden açık çok fazla bağlantısı var ({limit})",
    "port_not_published": "o makine şu anda {port} portunu yayımlamıyor",
    "admission_paused": "hub yeni katılımları duraklattı; bu istemci {retry_after_s} sn sonra yeniden dener",
    "control_unavailable": "Hub meşgul ve yanıt vermedi; yeniden deneyin.",
    "shell_unknown": "hub'da o terminal artık açık değil",
    "terminal_input_failed": "istemci bu terminali sonlandırdı: tuşları okunamadı ({detail})",
    "terminal_account_missing": "Bu makinenin terminali için etkin bir hesap yok; makine sayfasında bir hesabı etkinleştirin.",
    "account_not_enabled": "{account} hesabı bu makinenin terminali için etkin değil.",
    "key_missing": "{account} hesabının SSH sunucusunda hub'dan gelen anahtar yok; modülü yeniden uygulayın.",
    "op_unknown": "Bu ajan dosyalar üzerinde şu işlemi yapamaz: {op}.",
    "session_not_owned": "bu oturum başka birine ait ve paylaşılmıyor",
    "session_unknown": "makine bu oturumu artık tutmuyor",
    "account_unknown": "o makinede {account} adlı hesap yok",
    "shell_program_unusable": "o makine şu programı çalıştıramıyor: {path}",
    "kind_unknown": "hub bunu açmak için çok eski; hub'ı güncelleyin",
    "overlay_daemon_down": "sanal ağ hizmeti bu makinede çalışmıyor; istemciyi yeniden kurun",
    "overlay_not_authorized": "bu makinede sanal ağa katılmaya yetki verilmedi",
    "overlay_other_network": "bu makine başka bir sanal ağda; {network} ağına katılmak için önce ondan ayrılın",
    "overlay_join_failed": "sanal ağa katılma başarısız oldu: {detail}",
    "overlay_leave_failed": "sanal ağdan ayrılma başarısız oldu: {detail}",
    "overlay_routes_failed": "alt ağ rotaları uygulanamadı: {detail}",
    "overlay_key_failed": "hub, {provider} ağına katılmak için anahtar vermedi; hub'a başka bir yoldan bağlanıp yeniden deneyin",
    "overlay_key_refused": "Tailscale anahtarı reddetti: {detail}",
    "overlay_unknown": "bu hub anahtar üreten bir {provider} çalıştırmıyor",
    "tailscale_oauth_refused": "Tailscale, hub'ın OAuth istemcisini reddetti: {detail}",
    "tailscale_tag_refused": "hub'ın OAuth istemcisi kendi etiketini atayamıyor: {detail}",
    "tailscale_unreachable": "hub Tailscale'e ulaşamadı: {detail}",
    "tailscale_not_configured": "hub'da kayıtlı bir Tailscale OAuth istemcisi yok",
    "overlay_network_invalid": "geçersiz sanal ağ adı: hub'ın verdiği ad bu istemci tarafından kullanılamaz",
    "overlay_peer_invalid": "geçersiz önyükleme eşi: hub'ın verdiği adrese bu istemci bağlanamıyor",
    "overlay_secret_missing": "sanal ağın gizli anahtarı ulaşmadı; yeniden deneyin",  # scan: allow
    "overlay_restart_failed": "sanal ağ hizmeti yeniden başlatılamadı",
    "overlay_console_invalid": "geçersiz konsol adresi: hub'ın verdiği EasyTier konsolu bu istemci tarafından kullanılamaz",
    "overlay_request_invalid": "geçersiz istek: sanal ağ hizmeti isteği anlamadı; istemciyi güncelleyin",
    "overlay_missing": "bu hub hiçbir sanal ağ yayımlamıyor",
    "overlay_no_address": "sanal ağ bu makineye zamanında adres vermedi",
    "overlay_hub_unreachable": "hub sanal ağ üzerinden zamanında yanıt vermedi",
    "overlay_engine_stopped": "sanal ağ durdu",
    "overlay_withdrawn": "hub artık {network} ağını sunmuyor",
    "overlay_auto_connect_other": "{hub} zaten başlangıçta kendi sanal ağını kullanıyor",
    "overlay_running_here": "bu makinede zaten {engine} çalışıyor",
    "bench_busy": "hub zaten bir test çalıştırıyor; test bitince yeniden deneyin",
    "path_last": "en az bir yol açık kalmalı",
    "test_missing": "bu hub'ın henüz tamamlanmış bir testi yok",
    "export_failed": "rapor kaydedilemedi: {detail}",
    "config_unwritable": "istemcinin ayarları yazılamadı: {detail}",
    "clipboard_unreadable": "pano okunamadı: {detail}",
    "clipboard_unwritable": "panoya yazılamadı: {detail}",
    "web_token_missing": "hub bu sayfa için token göndermedi; yeniden deneyin",
    "port_taken": "yerel port {port} kullanımda; nclient app set ile bu girişe başka bir port verin",
    "local_port_invalid": "1024 ile 65535 arasında bir port verin; {port} olmaz",
    "app_in_use": "önce uygulamayı durdurun: nclient app stop",
    "app_not_in_use": "önce uygulamayı kullanın: nclient app use",
    "app_no_page": "bu uygulamanın açılacak bir web sayfası yok",
    "unknown_app": "bu istemcide böyle bir uygulama yok",
    "setting_value_unknown": "{name} ayarı {value} değerini almaz; nclient settings show ile bakın",
    "ticket_spent": "hub bu bağlantıyı reddetti; bağlantı zaten kullanılmış ya da süresi dolmuş, bu hub'dan ayrılıp yeni bir bağlantıyla katılın",
    "mount_not_authorized": "bu bilgisayarda bağlama işlemine yetki verilmedi",
    "mount_timed_out": "sistem bağlama işlemini on dakika içinde bitirmedi; yeniden bağlayın",
    "mount_tooling_missing": "bu bilgisayarda bağlama araçları eksik",
    "mount_request_invalid": "geçersiz bağlama isteği: {field} kullanılamaz",
    "control_peer_refused": "çalışan istemci başka bir hesaba ait",
    "control_quit_only": "çalışan istemci başka bir hesaba ait; başka bir hesabın yöneticisi yalnızca ondan çıkmasını isteyebilir",
    "control_socket_unavailable": "istemci bu oturumda başlatılamıyor",
    "control_channel_closed": "istemci yanıt vermeyi bıraktı; yeniden açın",
    "client_internal": "istemcide beklenmeyen bir hata oluştu; istemcinin günlüğüne bakın",
    "client_disabled": "hub bu istemciyi devre dışı bıraktı",
    "link_missing": "hub'ın İstemciler sayfasındaki bağlantıyı yapıştırın",
    "link_unreadable": "bu bir katılma bağlantısı değil; satırın tamamını hub'dan kopyalayın",
    "link_incomplete": "bu bağlantıda hub adresi ve token yok",
    "link_not_for_client": "bu bağlantı bir istemci için değil, bir ajan için",
    "enroll_refused": "hub bu bağlantıyı reddetti; süresi dolmuş olabilir, yeni bir tane oluşturun",
    "enroll_no_token": "hub token göndermedi",
    "hub_refused": "hub bu istemcinin token'ını reddetti",
    "hub_untrusted": "Hub'ın anahtarı eşleşmiyor; hub sıfırlandıysa yeniden katılın.",
    "hub_key_missing": "Bu eşleştirme 0.5 sürümünden kalma ve hub artık onu taşımıyor; hub'a yeni bir bağlantıyla yeniden katılın.",
    "binding_unknown": "bu hub artık bu istemciyi tanımıyor; yeni bir bağlantıyla yeniden katılın",
    "role_mismatch": "hub bunun bir istemci bağlantısı olmadığını söylüyor",
    "hello_invalid": "geçersiz el sıkışma: hub bu istemciyi okuyamadı; istemciyi güncelleyin",
    "unknown_hub": "bu istemci o hub'a katılmadı",
    "ambiguous_hub": "bu istemci birden fazla hub'a katıldı; --hub ile birini belirtin: {hubs}",
    "no_exit_hub": "AI araçları yalnızca bağlı bir hub'ı gösterebilir",
    "hub_unreachable": "hub'a ulaşılamıyor",
    "hub_reply_unreadable": "hub, bu istemcinin okuyamadığı bir yanıt gönderdi",
    "protocol_too_old": "bu istemci {peer} protokolünü kullanıyor; hub {min} ve üzerini kabul ediyor, istemciyi güncelleyin",
    "protocol_too_new": "bu istemci {peer} protokolünü, hub ise {hub} protokolünü kullanıyor; önce hub'ı güncelleyin",
    "no_endpoint": "hub bu istemciye henüz bir anahtar vermedi",
    "ai_tools_managed": "Bu, yönetilen bir makine: AI araçlarını hub'ın panelinde, makine sayfasında ayarlayın.",
    "mountpoint_not_empty": "o klasör boş değil",
    "share_login_rejected": "paylaşım kullanıcı adını veya parolayı reddetti; yeniden bağlayıp bilgileri yeniden girin",
    "share_hub_login_rejected": "paylaşım, hub'ın verdiği oturum açma bilgilerini reddetti; panelde bu makinenin dosya paylaşımını denetleyin",
    "share_access_denied": "paylaşım bu oturum açmayı reddetti: parola yanlış ya da bu hesap paylaşımı kullanamaz",
    "share_not_found": "ana bilgisayarda bu adda bir paylaşım yok",
    "share_unreachable": "ana bilgisayara ulaşılamıyor; bağlama birazdan yeniden denenecek",
    "share_session_conflict": "Windows bu sunucuya başka bir oturum açma bilgisiyle zaten bağlı; önce o bağlantıyı kesin",
    "mountpoint_in_use": "başka bir paylaşım zaten şu konuma bağlanacak şekilde ayarlı: {path}",
    "credentials_missing": "kayıtlı oturum açma bilgileri kayboldu; paylaşımı yeniden bağlayıp bilgileri girin",
    "fs_refused": "bu hesap o klasörü kullanamaz",
    "client_held": "bu bilgisayarda {account} hesabının istemcisi çalışıyor; bir bilgisayarda aynı anda yalnızca bir kişinin istemcisi çalışır",
    "client_binary_invalid": "geçersiz program: bu, kurulu istemci değil; istemcinin sistem hizmeti ona hizmet vermez",
    "client_not_holder": "istemcinin sistem hizmeti bu istemciyi kabul etmedi; istemciden çıkıp yeniden açın",
    "files_adapter_unavailable": "dosya bağdaştırıcısı başlatılamadı: {detail}; NeutrinoClientDaemon hizmetini denetleyin",
    "folder_open_failed": "dosya yöneticisi şu yolu açamadı: {path}",
    "share_not_mounted": "önce paylaşımı bağlayın: nclient file mount",
    "mountpoint_invalid": "geçersiz bağlama yolu: ev klasörünüzün altında bir klasör verin, örneğin ~/remote/share",
    "mountpoint_not_drive_letter": "kullanılmayan bir sürücü harfi verin, örneğin N:",
    "service_unknown": "hub artık o hizmeti yayımlamıyor",
    "rdp_not_shared": "o masaüstü artık paylaşılmıyor",
    "vault_locked": "hub'ın kasası kilitli, bu yüzden bu istemcinin anahtarını açamıyor",
    "rdp_no_desktop": "bu oturumda görüntüleyicinin açılacağı bir ekran yok",
    "rdp_launch_failed": "RustDesk görüntüleyicisi başlatılamadı: {detail}",
    "rdp_no_address": "o makine bağlanılacak bir adres yayımlamadı",
    "rdp_viewer_open": "bu masaüstünde zaten bir görüntüleyici açık; önce onu kapatın",
    "unsupported_platform": "bu bilgisayar bunu yapamaz",
    "update_not_packaged": "bu istemci bir sürüm paketi olarak derlenmedi, bu yüzden kendini güncellemez",
    "update_no_package": "en yeni sürümde {os} {arch} için istemci paketi yok",
    "update_declined": "yönetici onayı verilmedi; hiçbir şey kurulmadı",
    "update_install_failed": "sistemin yükleyicisi hatayla sonlandı ({exit_code})",
    "update_pkexec_missing": "bu bilgisayarda güncellemenin kullandığı pkexec yok; pkexec kurun ya da yeni istemciyi elle kurun",
    "download_failed": "hiçbir sürüm sitesi şu dosyayı sunmadı: {file}; daha sonra yeniden deneyin",
    "gui_webkitgtk_missing": "pencere için WebKitGTK gerekli; kurun: sudo apt install {packages}",
    "gui_webview2_missing": "pencere için {runtime} gerekli; kurup yeniden deneyin",
    "gui_wkwebview_missing": "pencere için pyobjc gerekli; kurun: pip install {packages}",
    "ssh_entry_unknown": "{machine} makinesi {account} hesabı için SSH sunmuyor",
    "ssh_jump_invalid": "geçersiz atlama sunucusu: {field} alanı geçerli değil",
    "ssh_jump_name_taken": "{name} adında başka bir atlama sunucusu var",
    "ssh_jump_unknown": "{name} adında bir atlama sunucusu yok",
    "ssh_jump_via_unknown": "bağlı hiçbir hub o makineyi SSH ile listelemiyor",
    "ssh_key_unwritable": "{machine} makinesinin SSH anahtarı yazılamadı: {detail}",
    "transport_missing": "bu kurulumda neutrino_transport yok; istemciyi yeniden kurun",
    "transport_unavailable": "istemcinin aktarım katmanı çalışmıyor; istemciden çıkıp yeniden başlatın",
    "rdp_nobody_seated": "o makinenin ekranı başında kimse yok",
    "rdp_screen_not_allowed": "o makine henüz ekranının paylaşılmasına izin vermiyor",
    "unknown_request": "istemci bu isteği tanımıyor",
}

# The state tokens a row reports.
STATE_WORDS = {
    "installed": "hazır",
    "absent": "kurulu değil",
    "failed": "başarısız",
    "unknown": "istemci bekleniyor",
    "replaced": "bu bağlantıyı başka bir istemci aldı",
    "on": "katıldı",
    "joining": "katılıyor",
    "leaving": "ayrılıyor",
}

# Where a mount record stands.
MOUNT_STATE_WORDS = {
    "queued": "istemci bekleniyor",
    "mounting": "bağlanıyor",
    "pending": "bağlanmayı bekliyor",
    "mounted": "bağlı",
    "unmounting": "ayrılıyor",
    "detached": "bağlı değil",
    "failed": "başarısız",
}

# Every other line a command prints.
LINES = {
    "not_joined": "bu istemci henüz hiçbir hub'a katılmadı",
    "quit_asked": "istemciden çıkması istendi",
    "nothing_changed": "hiçbir şey değişmedi",
    "no_terminal": "hata: yanıt verilecek bir terminal yok; sormadan devam etmek için --yes ile yeniden çalıştırın",
    "exec_command_missing": "komutu -- işaretinden sonra yazın, örneğin: nclient terminal exec <makine> -- uptime",
    "session_ambiguous": "{machine} üzerinde birden fazla oturum {prefix} ile başlıyor; kimliğin daha fazlasını verin:",
    "joined": "katılındı: {url}; bağlanıyor",
    "link_prompt": "katılma bağlantısını yapıştırın: ",
    "leave_question": "{hub} hub'ından ayrılınsın mı? Yönlendirmeleri, bağlamaları ve görüntüleyicileri sona erer [y/N] ",
    "left": "ayrılındı: {hub}",
    "panel_opening": "panel açılıyor: {hub}",
    "unknown_name": "{name} adlı {what} yok; mevcut olanlar: {names}",
    "unknown_name_none": "{name} adlı {what} yok; hiç yok",
    "ambiguous_name": "{name} birden fazla {what} ile eşleşiyor; hangisi olduğunu belirtin: {names}",
    "what_machine": "makine",
    "what_hub": "hub",
    "what_app": "uygulama",
    "what_share": "paylaşım",
    "what_entry": "giriş",
    "what_account": "hesap",
    "what_setting": "ayar",
    "opening": "açılıyor: {address}",
    "forwarding": "yönlendiriliyor: {address}",
    "stopped": "durduruldu: {app}",
    "port_value_invalid": "--port değerini <giriş>=<port> biçiminde verin; {value} olmaz",
    "port_missing": "en az bir --port <giriş>=<port> belirtin",
    "in_use": "kullanımda",
    "not_in_use": "kullanımda değil",
    "yes": "evet",
    "no": "hayır",
    "none": "-",
    "source_module": "modül",
    "source_declared": "bildirilen",
    "source_manual": "elle",
    "kind_web": "web",
    "kind_port": "port",
    "kind_ssh": "ssh",
    "kind_file": "dosya",
    "unhealthy": "şu anda erişilemiyor",
    "ask_user": "Kullanıcı adı ({share}): ",
    "ask_password": "Parola ({share}): ",  # scan: allow
    "user_missing": "bildirilen bir paylaşım için kullanıcı adı gerekir",
    "ai_hub": "hub'ınki",
    "ai_own": "kendisininki",
    "ai_switching": "araçlar değiştiriliyor",
    "ai_none": "hiçbir hub bu istemciye AI ağ geçidi yayımlamıyor",
    "ai_set": "araçlar şu adresi gösteriyor: {address}",
    "rdp_open": "görüntüleyici açık",
    "rdp_opening": "görüntüleyici açılıyor: {machine}",
    "rdp_nobody": "ekran başında kimse yok",
    "on": "on",
    "off": "off",
    "ssh_config_absent": "{path} henüz yazılmadı",
    "ssh_jump_via_gone": "üzerinden geçtiği makine artık yok",
    "ssh_jump_saved": "kaydedildi: {name}",
    "ssh_jump_removed": "kaldırıldı: {name}",
    "ssh_jump_unchanged": "--name, --host, --port, --via, --account, --key seçeneklerinden en az birini belirtin",
    "ssh_installed": "~/.ssh/config dosyasına Include ~/.ssh/neutrino_config eklendi",
    "ssh_uninstalled": "~/.ssh/config dosyasından Include ~/.ssh/neutrino_config çıkarıldı",
    "session_flags_missing": "--persist on|off, --share on|off ya da ikisini birden belirtin",
    "terminal_none": "{machine} üzerinde oturum yok",
    "terminal_session": "OTURUM",
    "terminal_account": "HESAP",
    "terminal_open_for": "AÇIK SÜRE",
    "terminal_persistent": "KALICI",
    "terminal_shared": "PAYLAŞILAN",
    "terminal_attached": "BAĞLI",
    "see_help": "bakın: {command} -h",
    "update_newer": "bu istemcinin sürümü {current}; {version} yayımlandı",
    "update_on_newest": "bu istemcinin sürümü {current}, en yeni sürüm",
    "update_question": "bu istemci {current} sürümünden {version} sürümüne güncellensin mi? Yükleyici onu kapatıp yenisini başlatır [y/N] ",
    "update_downloading": "indiriliyor: {version}",
    "update_handed_over": "sistemin yükleyicisi {version} sürümünü aldı; kurulum bitince istemci yeniden başlar",
    "hub_flags_missing": "--path <yol>=on|off, --auto-connect on|off ya da ikisini birden belirtin",
    "path_value_invalid": "--path değerini <yol>=on|off biçiminde verin; {value} olmaz",
    "what_path": "yol",
    "hub_saved": "anahtarlar kaydedildi: {hub}",
    "test_exported": "rapor şuraya yazıldı: {path}",
}

# What -h prints at every level, by the words of the command.
HELP = {
    "": """Kullanım: nclient <komut> [argümanlar]

Neutrino İstemcisi'nin komut satırı. Penceredeki her düğme burada bir komuttur.

Programın kendisi
  gui          istemciyi ve penceresini çalıştır
  quit         çalışan istemciyi durdur

Varsayılan
  ssh          bir makineye ssh ile oturum aç; diğer programlar için yapılandırma ve proxy

Sayfalar
  hub          hub'lar: katıl, ayrıl, paneli aç
  app          uygulamalar: yönlendir ve aç
  ai           AI: bu bilgisayardaki araçların gösterdiği ağ geçidi (telefonda yok)
  file         dosyalar: bir makinenin paylaşımlarını bağla
  terminal     terminaller: bir makinedeki oturumlar
  rdp          masaüstleri: uzak masaüstü
  settings     ayarlar: istemcinin kendi ayarları
  update       güncelleme: daha yeni bir istemci var mı bak ve kur

Seçenekler
  -h, --help     bu yardımı yazdır
  --version      istemcinin sürümü
  --hub <hub>    birden fazla hub'a katılındığında komutun hangisi üzerinde çalışacağı;
                 tek hub varken gerekmez, birden fazlayken gereken komut adlarını listeler

Argümanlarını görmek için herhangi bir komuttan sonra -h ekleyin, örneğin nclient app open -h.""",
    "gui": """Kullanım: nclient gui

İstemciyi ve penceresini çalıştırır. Zaten çalışıyorsa penceresini öne getirir.""",
    "quit": """Kullanım: nclient quit

Çalışan istemciyi durdurur: pencereyi kapatır, her yönlendirmeyi ve bağlamayı sonlandırır.""",
    "ssh": """Kullanım: nclient ssh <komut> [argümanlar]

Bir makineye ssh ile oturum açın. Ajan kendi SSH sunucusunu taşır; bu sunucu
yalnızca hub'ın sizin için oluşturduğu anahtarı kabul eder, parola almaz.

  list         ssh sunan makineler, her birinde etkin hesaplar ve yerel adresleri
  open         bir makineye oturum aç
  config       diğer programlar için ssh yapılandırması
  proxy        ProxyCommand için; elle yazılmaz
  jump         hub'ların dışındaki, bir makine üzerinden ulaşılan sunucular

Örnek: nclient ssh open lab-gpu""",
    "ssh list": """Kullanım: nclient ssh list

ssh sunan makineleri listeler: her makine için bir satır, ardından etkin hesapları;
ilki varsayılan hesaptır. Her hesabın ardından, FileZilla gibi yalnızca sunucu ve
port alan programlar için yerel adresi gelir. İstemci çalıştığı sürece bu adresi
yönlendirir.

Örnek: nclient ssh list
  lab-gpu     iffi 127.0.0.1:26017  lab 127.0.0.1:29443
  iffi-mac    iffi 127.0.0.1:24802""",
    "ssh open": """Kullanım: nclient ssh open [<hesap>@]<makine> [-- <komut>]

Bir makineye oturum açar. Hesap verilmezse ilk etkin hesap kullanılır; -- ile
yalnızca o komut çalışır ve oturum komutla birlikte sona erer.

  makine       makinenin adı, penceredeki gibi
  hesap        kullanılacak hesap; etkin bir hesap olmalı
  -- komut     yalnızca bu komutu çalıştır; girdisi, çıktısı ve çıkış kodu korunur

Örnek: nclient ssh open lab-gpu
       nclient ssh open lab@lab-gpu -- nvidia-smi""",
    "ssh config": """Kullanım: nclient ssh config <komut>

İstemci her makine için tek bir ssh yapılandırması yazar (~/.ssh/neutrino_config)
ve makineler değiştiğinde yeniden yazar. Bu komutlar onu gösterir ve
~/.ssh/config dosyasının onu içerip içermeyeceğini belirler.

  show         bu yapılandırmayı yazdır
  install      ~/.ssh/config dosyasına bir Include satırı ekle; ssh, scp ve VS Code <makine>.nt adını tanır
  uninstall    o Include satırını çıkar

Örnek: nclient ssh config install""",
    "ssh config show": """Kullanım: nclient ssh config show

~/.ssh/neutrino_config dosyasının yolunu ve metnini yazdırır.""",
    "ssh config install": """Kullanım: nclient ssh config install

~/.ssh/config dosyasının en üstüne bir kez Include ~/.ssh/neutrino_config satırını ekler.
Ardından ssh lab-gpu.nt, scp, sftp, rsync ve VS Code Remote-SSH doğrudan çalışır.""",
    "ssh config uninstall": """Kullanım: nclient ssh config uninstall

Include satırını ~/.ssh/config dosyasından çıkarır. Neutrino'nun kendi dosyası kalır.""",
    "ssh proxy": """Kullanım: nclient ssh proxy [<hesap>@]<makine>[.nt]

ssh'nin ProxyCommand'ı için: standart girdi ve çıktıyı o makinedeki hesabın SSH
sunucusuna bağlar. Yapılandırma ProxyCommand nclient ssh proxy %r@%h yazar,
bu yüzden "hesap@makine.nt" alır: .nt kaldırılır; hesap verilmezse ilk etkin
hesap kullanılır. İstemcinin çalışıyor olması gerekir. Nadiren elle yazılır.

  makine       makinenin adı, .nt ile ya da .nt olmadan
  hesap        etkin bir hesap""",
    "ssh jump": """Kullanım: nclient ssh jump <komut>

Atlama sunucuları: hub'ların dışındaki, örneğin bir üniversitenin sunucuları gibi,
ssh'nin makinelerinizden biri üzerinden ulaştığı sunucular. Her biri
~/.ssh/neutrino_config içinde ProxyJump değeri <makine>.nt olan bir Host bloğudur;
~/.ssh/config bu dosyayı içerdiğinde ssh <ad> çalışır.

  list         her atlama sunucusu, ulaştığı yer ve üzerinden geçtiği makine
  add          atlama sunucusu ekle
  edit         atlama sunucusunu değiştir
  remove       atlama sunucusunu kaldır

Örnek: nclient ssh jump add gpu1 gpu1.example.edu --via lab-server --account alice""",
    "ssh jump list": """Kullanım: nclient ssh jump list

Her atlama sunucusu için bir satır: adı, [hesap@]sunucu:port, üzerinden geçtiği
makine (<makine>.nt olarak) ve anahtar dosyası.""",
    "ssh jump add": """Kullanım: nclient ssh jump add <ad> <sunucu> --via <makine> [--port <port>] [--account <hesap>] [--key <dosya>]

Bir atlama sunucusu ekler. Üzerinden geçtiği makineye varsayılan hesabıyla ulaşılır.

  ad           ssh'nin ona ulaştığı ad; harf, rakam, . - _ içerir, .nt ile bitmez
  sunucu       adı ya da adresi
  --via        üzerinden geçtiği, ssh sunan makine; .nt ile ya da .nt olmadan
  --port       ssh portu; verilmezse 22
  --account    oturum açtığı hesap; verilmezse ssh yazdığınız hesabı ya da kendi kullanıcınızı kullanır
  --key        anahtar dosyası; verilmezse ssh her zamanki anahtarlarınızı kullanır

Örnek: nclient ssh jump add gpu1 gpu1.example.edu --via lab-server --account alice""",
    "ssh jump edit": """Kullanım: nclient ssh jump edit <ad> [--name <ad>] [--host <sunucu>] [--port <port>] [--via <makine>] [--account <hesap>] [--key <dosya>]

Bir atlama sunucusunu değiştirir; belirtilmeyenler aynı kalır. Boş bir --account ya da --key onu kaldırır.

Örnek: nclient ssh jump edit gpu1 --port 2222""",
    "ssh jump remove": """Kullanım: nclient ssh jump remove <ad>

Bir atlama sunucusunu ve bloğunu kaldırır.

Örnek: nclient ssh jump remove gpu1""",
    "hub": """Kullanım: nclient hub <komut> [argümanlar]

Katıldığınız hub'lar.

  list         her hub'ın bağlantısı ve ona nasıl ulaşıldığı
  join         bir bağlantıyla hub'a katıl
  leave        bir hub'dan ayrıl
  open         hub'ın panelini bir yönlendirme üzerinden tarayıcıda aç
  show         hub'ın ayrıntıları: oturumu, bugünkü kullanımı, yolları, son testi
  set          hub'ın yollarını ve Başlangıçta kullan ayarını aç/kapat
  test         hub'ın her yolunu ölç

Örnek: nclient hub join "neutrino://…\"""",
    "hub list": """Kullanım: nclient hub list

Her hub için bir satır: adı, bağlantısı, ona nasıl ulaşıldığı (Yerel ağ, NetBird,
EasyTier, SSH aktarıcısı, Kendi frp sunucusu, Doğrudan, SakuraFrp, OpenFrp, ChmlFrp,
Cloudflare) ve gidiş-dönüş süresi.""",
    "hub join": """Kullanım: nclient hub join <bağlantı>

Panelin oluşturduğu bir bağlantıyla hub'a katılır. Bir bağlantı 30 dakika içinde bir kez çalışır.

  bağlantı     panelin Yeni istemci bağlantısı düğmesinin verdiği satır""",
    "hub leave": """Kullanım: nclient hub leave <hub> [--yes]

Bir hub'dan ayrılır: yönlendirmelerini ve bağlamalarını sonlandırır, sanal ağından
ayrılır ve eşleştirmeyi siler.

  hub          hub'ın adı ya da nclient hub list içindeki numarası
  --yes        sorma""",
    "hub open": """Kullanım: nclient hub open <hub>

Bu hub'ın panelini istemcinin yönlendirmesi üzerinden tarayıcıda açar. Bu istemcinin
panel iznine sahip olması gerekir.

  hub          hub'ın adı ya da numarası""",
    "hub show": """Kullanım: nclient hub show <hub>

Hub'ın ayrıntılarını yazdırır: bağlantısı, canlı oturumun yolu, gidiş-dönüş süresi,
süresi ve bayt miktarı, bugünkü kullanımın özelliğe göre dağılımı, son turda her
yolun adresi ve sonucu ve son testin özeti.

  hub          hub'ın adı ya da numarası""",
    "hub set": """Kullanım: nclient hub set <hub> [--path <yol>=on|off] [--auto-connect on|off]

Hub'ın Yapılandır bölümündeki anahtarları değiştirir: bir turun denediği yollar ve
istemci başladığında hub'ın sanal ağını kullanan Başlangıçta kullan.
En az bir yol açık kalır ve aynı anda yalnızca bir hub'da Başlangıçta kullan açıktır.

  hub             hub'ın adı ya da numarası
  --path          bir yol ve on ya da off; daha fazla yol için tekrarlayın
  --auto-connect  on ya da off

Örnek: nclient hub set home --path ssh_relay=off""",
    "hub test": """Kullanım: nclient hub test <hub> [--traffic 1|10|100] [--export <dosya>]

Hub'ın her yolunu sırayla ölçer ve test bitince özet tabloyu yazdırır. Bağlı
olmayan bir hub için yalnızca her yolun bağlanıp bağlanmadığı test edilir.

  hub          hub'ın adı ya da numarası
  --traffic    her yolun yaklaşık kaç MB taşıyacağı: 1, 10 (varsayılan) ya da 100
  --export     hiçbir adres içermeyen raporu bu dosyaya yaz

Örnek: nclient hub test home --export report.json""",
    "app": """Kullanım: nclient app <komut> [argümanlar]

Makinelerde yayımlanan uygulamalar. Bir uygulamanın bir ya da daha fazla girişi vardır (web, port).

  list         her makinenin uygulamaları, girişleri ve yerel adresleri
  use          bir uygulamayı kullan: her girişini yönlendir
  open         kullanımdayken web sayfasını tarayıcıda aç
  stop         yönlendirmelerini sonlandır
  set          bir girişin yerel portunu sabitle

Örnek: nclient app use gitea""",
    "app list": """Kullanım: nclient app list

Uygulamaları makineye göre listeler: ad, kaynak, her girişin türü ve yerel adresi
ve kullanımda olup olmadığı.""",
    "app use": """Kullanım: nclient app use <uygulama>

Bir uygulamayı kullanır: her girişini yönlendirir ve yerel adreslerini yazdırır. Bir
web girişinin yerel adresi <uygulama>.<makine>.localhost:<port>, bir port girişininki
127.0.0.1:<port> olur ve port ilk verildikten sonra değişmez.

  uygulama     uygulamanın adı; iki makinede aynı ad varsa <makine>/<uygulama>""",
    "app open": """Kullanım: nclient app open <uygulama>

Tarayıcıyı uygulamanın ilk http ya da https girişinde açar. Uygulamanın kullanımda
olması gerekir: önce nclient app use.

  uygulama     uygulamanın adı; iki makinede aynı ad varsa <makine>/<uygulama>""",
    "app stop": """Kullanım: nclient app stop <uygulama>

Bu uygulamanın yönlendirmelerini sonlandırır.

  uygulama     uygulamanın adı; iki makinede aynı ad varsa <makine>/<uygulama>""",
    "app set": """Kullanım: nclient app set <uygulama> --port <giriş>=<port>

Bir girişin yerel portunu sabitler. Giriş adları nclient app list içindedir.

  uygulama            uygulamanın adı
  --port giriş=port   her seferinde bir tane, tekrarlanabilir; boş port hub'ınkine döner""",
    "ai": """Kullanım: nclient ai <komut>

Bu bilgisayardaki AI araçlarının (claude, codex, gemini, opencode) hangi ağ geçidini
gösterdiği. Telefonda bu sayfa yoktur.

  show         şu anda nereyi gösterdikleri
  set          hub'ın ağ geçidini bu araçların yapılandırmasına yaz""",
    "ai show": """Kullanım: nclient ai show

Her araç için bir satır: gösterdiği ağ geçidi adresi ve bunun hub'ınki olup olmadığı.""",
    "ai set": """Kullanım: nclient ai set

Hub'ın AI ağ geçidini bu bilgisayardaki araçlara yazar. Yeniden çalıştırmak onları yeniler.""",
    "file": """Kullanım: nclient file <komut> [argümanlar]

Makinelerin dosya paylaşımları. Parola gerekmez: istemci onu hub'dan alır.

  list         her makinenin paylaşımları ve burada bağlı olup olmadıkları
  mount        bir paylaşımı bağla
  unmount      paylaşımı ayır
  open         bağlıyken dosya yöneticisinde aç

Örnek: nclient file mount lab-gpu""",
    "file list": """Kullanım: nclient file list

Paylaşımları makineye göre listeler: paylaşımın adı (klasör paylaşımında hesabıyla
birlikte), burada nereye bağlandığı ve bağlı olup olmadığı.""",
    "file mount": """Kullanım: nclient file mount <makine>[/<paylaşım>] [--account <hesap>] [--path <yol> | --drive <harf>]

Bir paylaşımı bağlar. Başka bir şey verilmezse varsayılan yere gider:
Linux ve macOS'ta ~/remote/<makine>-<paylaşım> (klasör paylaşımında ardından
-<hesap> gelir), Windows'ta ilk boş sürücü harfi.

  makine/paylaşım  makinenin adı; makinede tek paylaşım varsa paylaşım yazılmayabilir
  --account        klasör paylaşımının hangi hesapla bağlanacağı; tek hesap kullanabiliyorsa yazılmayabilir
  --path           bu klasöre bağla (Linux, macOS)
  --drive          bu sürücü harfi olarak bağla (Windows), örneğin Z:""",
    "file unmount": """Kullanım: nclient file unmount <makine>[/<paylaşım>] [--account <hesap>]

Paylaşımı ayırır. Bir klasör paylaşımı birden fazla hesapla bağlıysa hesabı
--account ile belirtin.""",
    "file open": """Kullanım: nclient file open <makine>[/<paylaşım>] [--account <hesap>]

Bağlı bir paylaşımı dosya yöneticisinde açar. Paylaşımın bağlı olması gerekir:
önce nclient file mount.

  makine/paylaşım  makinenin adı; makinede tek paylaşım varsa paylaşım yazılmayabilir
  --account        klasör paylaşımının hangi hesapla bağlandığı; tek hesap kullanabiliyorsa yazılmayabilir""",
    "terminal": """Kullanım: nclient terminal <komut> <makine> [argümanlar]

Bir makinedeki terminal oturumları; etkin bir hesapla, parolasız çalışır.

  list         makinenin oturumları
  open         yeni bir kabuk aç
  attach       bir oturuma bağlan
  exec         tek bir komut çalıştır
  set          bir oturumun kalıcı ve paylaşılan olup olmadığını değiştir
  stop         bir oturumu sonlandır

Örnek: nclient terminal open lab-gpu""",
    "terminal list": """Kullanım: nclient terminal list <makine>

Makinenin oturumları: kimliğin ilk karakterleri, hesap, ne kadar süredir açık olduğu,
kalıcı olup olmadığı, paylaşılan olup olmadığı ve kaç bağlantı olduğu.""",
    "terminal open": """Kullanım: nclient terminal open <makine> [--account <hesap>]

Bu terminalde yeni bir kabuk açar. Kabuktan çıkılınca terminal sona erer.

  --account    hangi etkin hesap; varsayılan olarak ilki""",
    "terminal attach": """Kullanım: nclient terminal attach <makine> <oturum>

Hâlâ tutulan bir oturuma bağlanır. Ctrl+] oturumu çalışır durumda bırakıp çıkar.

  oturum       oturumun kimliği ya da nclient terminal list çıktısındaki ilk karakterleri""",
    "terminal exec": """Kullanım: nclient terminal exec <makine> [--account <hesap>] [--tty] -- <komut>

Tek bir komut çalıştırır; girdisi, çıktısı ve çıkış kodu olduğu gibi geri gelir.
Betikler ve ajanlar için.

  --account    hangi etkin hesap; varsayılan olarak ilki
  --tty        komuta etkileşimli programlar (htop, vim, ilerleme çubukları) için bir
               terminal ver; verilmezse komut betikler için borular üzerinde çalışır

Örnek: nclient terminal exec lab-gpu -- nvidia-smi
       nclient terminal exec lab-gpu --tty -- htop""",
    "terminal set": """Kullanım: nclient terminal set <makine> <oturum> [--persist on|off] [--share on|off]

Bir oturumu değiştirir: --persist, son penceresi ayrıldıktan sonra oturumun kalıp
kalmayacağı; --share, başka istemcilerin bağlanıp bağlanamayacağıdır.""",
    "terminal stop": """Kullanım: nclient terminal stop <makine> <oturum>

Bir oturumu ve içindeki her programı sonlandırır.""",
    "rdp": """Kullanım: nclient rdp <komut> [argümanlar]

Uzak masaüstü.

  list         masaüstünü paylaşan makineler
  connect      görüntüleyiciyi aç

Örnek: nclient rdp connect iffi-mac""",
    "rdp list": """Kullanım: nclient rdp list

Masaüstünü paylaşan her makine için bir satır: ekran başında kim olduğu ve burada
bir görüntüleyicinin açık olup olmadığı.""",
    "rdp connect": """Kullanım: nclient rdp connect <makine>

Bu makinenin masaüstünde görüntüleyiciyi açar. İstemci erişim parolasını kendisi
alır; hiçbir şey yazılmaz.""",
    "settings": """Kullanım: nclient settings <komut> [argümanlar]

İstemcinin kendi ayarları; Ayarlar sayfasıyla aynı.

  show         her ayar ve değeri
  set          birini değiştir

Örnek: nclient settings set language zh-CN""",
    "settings show": """Kullanım: nclient settings show

Her ayar için bir satır: adı, değeri ve alabileceği değerler.""",
    "settings set": """Kullanım: nclient settings set <ad> <değer>

Bir ayarı değiştirir. Adlar ve alabilecekleri değerler nclient settings show içindedir.""",
    "update": """Kullanım: nclient update <komut> [argümanlar]

Daha yeni bir istemci; Ayarlar sayfasındaki Güncelleme kartıyla aynı.

  check        sürüm sitesinde daha yeni bir istemci ara
  install      daha yeni istemciyi indir ve kur

Örnek: nclient update install""",
    "update check": """Kullanım: nclient update check

Sürüm sitesinde daha yeni bir istemci arar. Bu istemcinin sürümünü ve varsa daha
yeni olanı yazdırır.""",
    "update install": """Kullanım: nclient update install [--yes]

Daha yeni istemciyi indirir, sürümün SHA256SUMS dosyasıyla doğrular ve yönetici
onayı isteyen sistem yükleyicisine verir. Yükleyici bu istemciyi kapatır ve yenisini
başlatır.

  --yes        önce sormadan kur

Örnek: nclient update install --yes""",
}
