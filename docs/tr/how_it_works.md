---
description: "Neutrino Hub'da telefonunuz ve dizüstü bilgisayarınız hub'ın yalnızca bir portuna bağlanır. Hub izinleri denetledikten sonra cihazı uygulamaya bağlar ve bağlantı uçtan uca şifrelidir."
---

# Nasıl çalışır

Cihazlarınız hub'ın yalnızca bir portuna bağlanır. Hub izinleri denetledikten sonra cihazı uygulamaya bağlar.

![İstemciler, telefon uygulamaları ve ajanlar hub'ın aynı portuna Noise ile bağlanır, tarayıcıdaki ziyaretçiler bu porta WebRTC ile bağlanır](/guide/zh/security_topology.svg)

Protokol, tarama koruması ve DoS koruması ayrıntıları için [Güvenlik modeli](/tr/share/security) sayfasına bakın.

## Bileşenler

| Bileşen | Çalıştığı yer                                              | İşlevi                                                                                                                   |
| ------- | ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| Hub     | Seçtiğiniz bir Windows, macOS veya Linux bilgisayar        | Web panelini sunar, kimlik bilgilerini saklar, bağlantı portunu dinler, izinleri denetler ve bağlantıları iletir         |
| Ajan    | Hub'a katılan her makine, hub'ın çalıştığı makine de dâhil | Uygulamaları kurar ve çalıştırır, durumlarını bildirir. Hub'a bağlantıyı kendisi başlatır ve hub için hiçbir port açmaz  |
| İstemci | Bilgisayarlarınız ve telefonlarınız                        | Hub'a bağlanır, kullanma izniniz olan uygulamaları listeler, cihazda yerel bir adres açar ve bu adresi uygulamaya iletir |

Hub hem panelin hem kendi yapılandırmasını saklar. Hub paneldeki her değişikliği önce yapılandırmaya yazar, ardından her programın ayarlarını buradan üretir ve en son uygular. Bu yüzden yapılandırma klasörünün yedeği tüm hub'ı geri yükler.

## Bağlantı süreci

Bu örnekte bir telefon, bir bilgisayardaki CloudCLI'ı açar.

1. Telefon hub'ın tüm adreslerine aynı anda bağlanır: yerel ağ adresine ve açtığınız her dış erişim yoluna. Telefon el sıkışmayı ilk tamamlayan hattı tutar. Bu yüzden ağ değiştiğinde hattı otomatik olarak değiştirir.
1. Hub önce bağlantının başındaki sihirli baytları denetler. Baytlar eşleşmezse hub bu bağlantıya hiçbir şey göndermez. Bu yüzden bir tarama aracı hizmeti tanıyamaz.
1. Denetim başarılı olduktan sonra telefon ve hub bir Noise el sıkışması tamamlar. Telefon hub'ı katılma bağlantısındaki açık anahtarla doğrular, hub da telefonu kayıtlı bilgilerle doğrular. Üçüncü taraf hatlar yalnızca şifreli metni görür.
1. El sıkışmadan sonra yamux bu tek TCP bağlantısı üzerinde birden çok akış taşır. Web sayfası, port, terminal, dosya ve uzak masaüstü için her kullanım yeni bir akıştır.
1. **Uygulamalar** sayfasında **Kullan** düğmesine dokunursunuz. Telefon kendi üzerinde, yalnızca telefonun erişebildiği bir yerel adres açar. Her girişin yerel portu sabittir, bu yüzden yer imleri her zaman çalışır.
1. **Aç** düğmesine dokunursunuz ve tarayıcı bu adresi açar. Telefon hub'a bir akış açar. Hub bu telefonun uygulamayı kullanma izni olup olmadığını denetler.
1. Hub, uygulamanın çalıştığı makineye bağlanır. Ajanın ileticisi token'ı doğrular ve uygulamaya sizin yerinize oturum açar. Bu yüzden parola girmeniz gerekmez.

Cihaz yerel ağda da olsa dış ağda da olsa hub her akışı iletir. Bu yüzden bağlantının tek bir yolu ve tek bir izin denetimi vardır.

## Bağlantı yolları

Tüm bağlantı yolları aynı bağlantı portuna ulaşır. Aralarındaki fark yalnızca porta giden yoldur.

| Bağlantı yolu                | Porta giden yol                                                                                               | Gerekenler                                               |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------- |
| Yerel ağ                     | Cihaz doğrudan hub'ın yerel ağ adresine bağlanır                                                              | Cihaz ve hub aynı ağda                                   |
| NetBird, EasyTier, Tailscale | Hub ve cihaz aynı sanal ağa katılır, cihaz hub'ın sanal ağdaki adresine bağlanır                              | Bir hesap veya kendi girdiğiniz önyükleme eşleri         |
| Kendi frp sunucusu           | Hub, frps sunucunuza bağlanan frpc'yi çalıştırır, frps bağlantıları iletir                                    | frps çalıştıran bir sunucu                               |
| SakuraFrp, OpenFrp, ChmlFrp  | Hub, sağlayıcının düğümüne bağlanan frpc'yi çalıştırır, düğüm bağlantıları iletir                             | Bir hesap                                                |
| SSH rölesi                   | Hub, VPS'inize SSH ile bağlanır, VPS bir portu hub'a iletir                                                   | Size ait bir VPS                                         |
| Doğrudan                     | Yönlendirici, genel adresteki bir portu hub'a iletir                                                          | İnternet bağlantınızın genel bir adresi olması           |
| DDNS                         | Bir alan adı hub'ın genel adresini izler, yönlendirici bir portu hub'a iletir                                 | Genel bir adres ve bir alan adı                          |
| Cloudflare Tunnel            | Hub, Cloudflare'e bağlanan cloudflared'i çalıştırır, Cloudflare alan adınıza gelen bağlantıları hub'a aktarır | Bir Cloudflare hesabı ve orada barındırılan bir alan adı |

Hangi bağlantı yolunu kullanırsanız kullanın şifrelemenin iki ucu cihaz ve hub'dır. Bu yüzden aradaki sunucular içeriği okuyamaz.

## Uygulama paylaşımının bağlantı süreci

Ziyaretçinin tarayıcısında istemci yoktur. Bu yüzden başka bir yol kullanır, ama yine aynı porta bağlanır.

1. Ziyaretçi bağlantıyı açar ve tarayıcı paylaşım sitesinden statik bir sayfa yükler. Tarayıcılar bağlantının `#` işaretinden sonraki kısmını web sitesine göndermez.
1. Sayfa, `#` işaretinden sonraki kısımdan hub'ın adresini ve sertifika parmak izini okur. Ardından tarayıcının WebRTC özelliğiyle hub'a bağlanır.
1. Hub bağlantının ilk baytlarını okur, STUN olduğunu tanır ve ziyaretçi yolunu seçer. Tarayıcı hub'ı parmak iziyle doğrular. İki taraf DTLS şifrelemesi kurar ve bir veri kanalı açar.
1. Sayfa, uygulamanın tüm web isteklerini bu veri kanalına yazar ve hub bunları uygulamaya iletir. Ziyaretçi yalnızca bu tek uygulamayı açabilir.

Paylaşım sitesi yalnızca sayfa dosyalarını sunar ve hiçbir içeriği işlemez. Onun yerine kendi dağıttığınız bir siteyi de kullanabilirsiniz.

## Kullanılan teknolojiler

| Amaç                                   | Teknoloji                                                                    |
| -------------------------------------- | ---------------------------------------------------------------------------- |
| Cihazlarla hub arasındaki şifreleme    | Noise protokolü                                                              |
| Tek bağlantı üzerinde birden çok akış  | go-yamux                                                                     |
| Tarayıcıdaki ziyaretçilerin bağlantısı | WebRTC (STUN, DTLS, SCTP), pion ile yazılmıştır                              |
| Bağlantı katmanı                       | Go; hub, ajan ve üç istemci aynı kodu kullanır                               |
| Hub ve ajan                            | Python; panel FastAPI ve React kullanır                                      |
| Telefon uygulamaları                   | Android'de Kotlin, iOS'ta Swift                                              |
| Uzak masaüstü                          | RustDesk                                                                     |
| Dosya paylaşımı                        | Linux'ta Samba, Windows ve macOS'ta sistemin kendi paylaşım hizmeti          |
| Konteynerler                           | Podman; Windows'ta WSL 2 üzerinden, macOS'ta Podman sanal makinesi üzerinden |
| Dış erişim                             | NetBird, EasyTier, OpenSSH, frpc                                             |
| AI ağ geçidi                           | CLIProxyAPI                                                                  |

## Bir bileşen durduğunda

| Duran bileşen                       | Etkisi                                                                                                                                            |
| ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| Hub'ın çalıştığı bilgisayar kapanır | İstemciler ve paylaşım bağlantıları bağlanamaz. Diğer makinelerdeki uygulamalar çalışmaya devam eder ve hub açıldıktan sonra yeniden erişilebilir |
| Bir makine çevrimdışı olur          | Bu makinedeki uygulamalar geçici olarak açılmaz, diğer makineler etkilenmez. Makine geri geldiğinde uygulamaları yeniden açılır                   |
| Bir dış erişim yolu kesilir         | Ağ değiştiğinde ya da istemci yeniden bağlandığında istemci, açtığınız başka bir dış erişim yolunu otomatik olarak kullanır                       |
| Paylaşım sitesi açılmaz             | Yeni açılan paylaşım bağlantıları ancak site geri geldiğinde yüklenir. Onun yerine kendi dağıttığınız bir siteye de geçebilirsiniz                |
