---
description: "Neutrino Hub uygulamaları bağlantıyla paylaşır: diğer kişi bilgisayarınızdaki VS Code, SiYuan, Ayakaleaf ve diğer uygulamaları hiçbir şey kurmadan tarayıcıda açar."
---

# Uygulama paylaşımı

Uygulama paylaşımı, bir web uygulamasını bir bağlantıyla başkalarıyla paylaşma özelliğidir. Diğer kişi bağlantıyı tarayıcıda açar ve hiçbir yazılım kurmadan bilgisayarınızdaki uygulamayı kullanır.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

Uygulama paylaşımı yalnızca web sayfası olan uygulamalarda çalışır, örneğin VSCodium, SiYuan, Gitea ya da bir konteynerde çalıştırdığınız bir web sitesi. Terminaller, dosya paylaşımı, uzak masaüstü, SSH, port girişleri, AI ağ geçidi ve panel paylaşılamaz.

Bağlantı oluşturmadan önce hub'ı dışarıdan erişilebilir yapın. [Kendi frp sunucusu](/tr/access/frps), [SakuraFrp](/tr/access/sakurafrp), [OpenFrp](/tr/access/openfrp), [ChmlFrp](/tr/access/chmlfrp), [SSH rölesi](/tr/access/vps), [Doğrudan](/tr/access/direct) ya da [DDNS](/tr/access/ddns) yollarından birini açın. Hiçbiri açık değilse hub bağlantıyı oluşturmayı reddeder ve panelde **Önce internetten bir dış erişim yolunu açın: Doğrudan, DDNS, frps, SakuraFrp, OpenFrp, ChmlFrp ya da SSH rölesi.** görünür. Yalnızca NetBird, EasyTier, Tailscale ya da Cloudflare Tunnel yetmez; hangisini seçeceğinizi [Dış erişim yolu seçme](/tr/access/ways_in) sayfası anlatır.

## Bağlantı oluşturma

Adımlarda VSCodium kullanılır; diğer uygulamalar da aynı adımları izler. Başlamadan önce uygulamanın kurulu ve çalışır olması gerekir; adımlar [Bir makineye uygulama kurma](/tr/deploy/on_a_machine) sayfasındadır.

1. Panelin sol kenar çubuğunda **Hizmetler** sayfasını açın. **Uygulamalar** alanında her uygulamanın bir satırı vardır ve paylaşılabilen her uygulamanın sağında **Paylaş** bulunur. Paylaşmak istediğiniz uygulamanın satırında **Paylaş** düğmesine tıklayın.

   ![Hizmetler sayfası, VSCodium satırındaki Paylaş kırmızıyla işaretli](/guide/en/share_web_share_01_services_share.webp)

1. İletişim kutusunda **Ad** alanına bağlantıyı tanımanıza yardımcı olacak bir ad girin; diğer kişi bu adı görmez. **Uygulama** zaten seçilidir. Sarı bir uyarı, diğer kişinin bu uygulamayı lab hesabı olarak kullanacağını söyler.

   Uyarı **Bağlantı oluştur** düğmesini devre dışı bırakmaz ve bağlantıyı gönderip göndermeyeceğinize siz karar verirsiniz. **Geçerlilik** alanında bağlantının ne kadar geçerli kalacağını seçin: **1 gün**, **7 gün**, **30 gün** ya da **İptal edilene kadar**. Varsayılan değer 7 gündür.

   ![Paylaşım iletişim kutusu, Ad alanı kırmızıyla işaretli, altında sarı bir uyarı](/guide/en/share_web_share_02_dialog_name.webp "Bir ad girin")
   ![Geçerlilik alanı kırmızıyla işaretli, 7 gün seçili](/guide/en/share_web_share_03_dialog_expires.webp "Geçerlilik süresini seçin")

1. **Site** alanını varsayılan `https://share.neutrinohub.net` değerinde bırakın. Kendi barındırdığınız bir sayfayı kullanmak için **Başka bir site** seçeneğini seçin; ayrıntılar [share.neutrinohub.net ne işe yarar](#share-neutrinohub-net-ne-ise-yarar) bölümündedir. Ardından **Bağlantı oluştur** düğmesine tıklayın.

   **Kopyala** düğmesine tıklayın ve bağlantıyı diğer kişiye gönderin. Diğer kişi telefon kullanıyorsa bağlantının altındaki QR kodunu da tarayabilir.

   ![Doldurulmuş iletişim kutusu, Bağlantı oluştur kırmızıyla işaretli](/guide/en/share_web_share_06_dialog_generate.webp "Bağlantı oluştur düğmesine tıklayın")
   ![Bağlantı ve QR kodu gösteren iletişim kutusu, Kopyala kırmızıyla işaretli](/guide/en/share_web_share_07_dialog_link.webp "Kopyala düğmesine tıklayın")

1. Bağlantıyı gönderdikten sonra iletişim kutusunu kapatmak için **Bitti** düğmesine tıklayın.

İletişim kutusu bağlantıyı yalnızca bu bir kez gösterir ve hub onu sonradan okuyamaz. İletişim kutusunu kapattıktan sonra bağlantıyı başka birine göndermek için bu bağlantıyı iptal edin ve yeni bir bağlantı oluşturun. Tek bir bağlantı istenen sayıda kişi ve istenen sayıda açılış için çalışır.

**İstemciler** sayfasının sağ üstündeki **Yeni uygulama paylaşımı bağlantısı** aynı iletişim kutusunu açar. Kutuyu oradan açtığınızda uygulamayı **Uygulama** alanında seçin. Liste, paylaşılabilen her uygulamayı ve çalıştığı makineyi gösterir.

![İstemciler sayfası, Yeni uygulama paylaşımı bağlantısı kırmızıyla işaretli](/guide/en/share_web_share_08_clients_new.webp "Yeni uygulama paylaşımı bağlantısı düğmesine tıklayın")
![Uygulama listesi açık, VSCodium satırı kırmızıyla işaretli](/guide/en/share_web_share_09_clients_pick_app.webp "Uygulamayı seçin")

## Ziyaretçinin kimliği

Her uygulama ziyaretçilere farklı bir kimlik verir. Bağlantı oluşturmadan önce bu kimliği denetleyin.

| Uygulama                                                                                | Ziyaretçinin kimliği                    | Ayrıntılar                                                                                                               |
| --------------------------------------------------------------------------------------- | --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| VS Code, VSCodium, SiYuan, Codeg, CloudCLI, DeepSeek Harness, Kimi Code, CodeBuddy Code | Uygulamayı çalıştıran hesap             | Oturum açma sayfası görünmez ve ziyaretçi, bu hesabın uygulamada yapabildiği her şeyi yapabilir                          |
| Hermes WebUI                                                                            | hermeswebui hesabı                      | Oturum açma sayfası görünmez ve ziyaretçi konuşmalarınızı, belleğinizi ve çalışma alanınızı sizinle ortak kullanır       |
| AstrBot                                                                                 | astrbot konsol hesabı                   | Oturum açma sayfası görünmez ve ziyaretçi botlarınızı, eklentilerinizi ve konuşmalarınızı değiştirebilir                 |
| Ayakaleaf                                                                               | Yalnızca bu bağlantıya ait konuk hesabı | Ziyaretçi yalnızca bu hesabı davet ettiğiniz projeleri görür; ayrıntılar [Ayakaleaf](/tr/deploy/ayakaleaf) sayfasındadır |
| ComfyUI                                                                                 | neutrino_comfyui hesabı                 | Oturum açma sayfası yoktur; ziyaretçi çalışma alanınızı sizinle ortak kullanır ve özel düğümler kurabilir                |
| Gitea                                                                                   | Oturum açılmamış                        | Ziyaretçi Gitea'nın oturum açma sayfasını görür ve hesaplar Gitea'da oluşturulur                                         |
| Konteynerler, bildirilen uygulamalar                                                    | Oturum açılmamış                        | Uygulama olduğu gibi açılır; uygulamanın bir oturum açma sayfası varsa ziyaretçi o sayfayı görür                         |

VSCodium bu hesabın bir terminalini içerir, bu yüzden ziyaretçi bu hesabın erişebildiği her dosyaya erişebilir. Böyle bağlantıları yalnızca güvendiğiniz kişilere gönderin.

## Ziyaretçinin gördüğü sayfa

Ziyaretçi bağlantıyı açınca uygulama tüm pencereyi kaplar ve ziyaretçi hub'ın ya da makinenin adını görmez. Chrome, Firefox ve Safari bağlantıyı telefonlarda da açar.

![Ziyaretçinin tarayıcısında açık VSCodium](/guide/en/share_web_share_12_visitor_app.webp)

Bir tarayıcıda aynı anda yalnızca bir sekme bir paylaşımı kullanabilir. Bir paylaşım bağlantısını ikinci bir sekmede açarsanız sayfada **Başka bir sekmede zaten bir uygulama açık. Aynı anda yalnızca bir tane açık olabilir.** ve bir **Burada kullan** düğmesi görünür. **Burada kullan** düğmesine tıklayınca uygulama bu sekmeye geçer ve ilk sekmede **Bu uygulama artık başka bir sekmede açık.** görünür. Kullanılan sekme kapanınca ya da sayfadan ayrılınca bekleyen sekme uygulamayı otomatik olarak açar.

Uygulama açılmadan önce sayfada tek satırlık bir ileti görünür. Tablodaki ekranlardan yalnızca son ikisinde bir düğme vardır.

| Ekran                                                                                               | İleti                                                                                     | Neden                                                                                                            | Çözüm                                                                     |
| --------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------- |
| ![Açılıyor: VSCodium (lab) gösteren yükleme ekranı](/guide/en/share_web_share_state_loading.webp)   | **Açılıyor: uygulama adı…**                                                               | Sayfa bağlanıyor                                                                                                 | Bekleyin                                                                  |
| ![Yavaş bağlantı ekranı](/guide/en/share_web_share_state_slow.webp)                                 | **Hat yavaş, hâlâ bağlanıyor…**                                                           | Yol yavaş ve sayfa 10 saniye sonra hâlâ bağlanamadı                                                              | Bekleyin; sayfa bağlanmayı sürdürür                                       |
| ![Hub çevrimdışı ekranı](/guide/en/share_web_share_state_offline.webp)                              | **Hub çevrimdışı.**                                                                       | Sayfa 30 saniye sonra hâlâ bağlanamadı. Hub'ın bilgisayarı kapalı ya da erişilemiyor ya da bu paylaşım sona erdi | Sayfa her 10 saniyede bir yeniden dener ve bağlanınca uygulamayı gösterir |
| ![Uygulama açılamıyor ekranı](/guide/en/share_web_share_state_unavailable.webp)                     | **Uygulama şu anda açılamıyor.**                                                          | Hub çalışıyor, ancak uygulamanın makinesi çevrimdışı ya da uygulama durdu                                        | Makine ya da uygulama düzelince sayfa uygulamayı otomatik olarak açar     |
| ![Bağlantı artık geçerli değil ekranı](/guide/en/share_web_share_state_ended.webp)                  | **Bu bağlantı artık geçerli değil.**                                                      | Sayfa açıkken paylaşım sona erdi                                                                                 | Diğer kişi sizden yeni bir bağlantı ister                                 |
| ![Eksik bağlantı ekranı](/guide/en/share_web_share_state_incomplete.webp)                           | **Bu bağlantı eksik.**                                                                    | Bağlantının bir kısmı kopyalanırken kayboldu                                                                     | Diğer kişi bağlantının tamamını yeniden kopyalar                          |
| ![Neutrino uygulama paylaşımı tanıtım ekranı](/guide/en/share_web_share_state_intro.webp)           | **Neutrino uygulama paylaşımı**                                                           | Diğer kişi bağlantının geri kalanı olmadan yalnızca site adresini açtı                                           | Diğer kişi bağlantının tamamını kullanır                                  |
| ![Burada kullan düğmesi olan ikinci sekme ekranı](/guide/en/share_web_share_state_second_tab.webp)  | **Başka bir sekmede zaten bir uygulama açık. Aynı anda yalnızca bir tane açık olabilir.** | Aynı tarayıcıdaki başka bir sekme bir paylaşımı kullanıyor                                                       | Diğer kişi **Burada kullan** düğmesine tıklar ya da bu sekmeyi kapatır    |
| ![Uygulama başka bir sekmeye geçtikten sonra ilk sekme](/guide/en/share_web_share_state_moved.webp) | **Bu uygulama artık başka bir sekmede açık.**                                             | Diğer kişi başka bir sekmede **Burada kullan** düğmesine tıkladı                                                 | Bu sekmeye dönmek için diğer kişi **Burada kullan** düğmesine tıklar      |

## share.neutrinohub.net ne işe yarar

Bu web sitesi sizinle ziyaretçi arasındaki içeriği göremez. Site yalnızca 40 KB'tan küçük statik bir istemci sunar; bu istemci, ziyaretçinin tarayıcısının yüklediği sayfadır. Site hiçbir program çalıştırmaz ve hiçbir veri saklamaz.

Sayfa yüklendikten sonra ziyaretçinin tarayıcısı doğrudan hub'ınıza bağlanır, Neutrino Hub'ın başka hiçbir sunucusuna bağlanmaz. Her bağlantı şifrelidir ve şifrelemenin iki ucu ziyaretçinin tarayıcısı ile hub'ınızdır. Bağlantı frp düğümleri ya da SSH rölesi üzerinden gittiğinde de durum aynıdır: ne bu yollar ne de bu web sitesi içeriği görebilir.

Hub'ın adresi ve paylaşımın bilgileri bağlantının `#` işaretinden sonraki kısmındadır. Tarayıcılar bu kısmı web sitesine göndermez, bu yüzden site bir ziyaretçinin kimin uygulamasını açtığını öğrenemez.

Bu web sitesine bağlı kalmak istemiyorsanız sayfayı kendiniz barındırabilirsiniz:

1. Neutrino Hub kod deposunda paketleme betiğini çalıştırın. Betik sayfayı tek bir klasörde toplar ve çevrimdışı çalışır.

   ```bash
   python3 packaging/build/build_share_page.py --output-dir dist/share_page/
   ```

1. Bu klasörü herhangi bir statik HTTPS web sitesine dağıtın. Sitenin kökü paylaşım sayfasıdır ve bağlantılar `https://<your-site>/#…` biçimindedir. Cloudflare Pages ve EdgeOne Pages olduğu gibi çalışır, çünkü klasör onların ayar dosyalarını zaten içerir. Başka bir web sitesinde şu kuralları kendiniz ayarlayın:

   - `/__neutrino/sw.js` dosyası `Service-Worker-Allowed: /` yanıt başlığını taşımalıdır.
   - Eşleşen dosyası olmayan her adres `index.html` döndürür.

1. Daha sonra bağlantı oluştururken **Site** alanında **Başka bir site** seçeneğini seçin ve altındaki alana web sitenizin adresini girin. Adres `https://` ile başlamalıdır.

   ![Site listesi, Başka bir site satırı kırmızıyla işaretli](/guide/en/share_web_share_04_dialog_site.webp "Başka bir site seçeneğini seçin")
   ![Site alanında Başka bir site seçili, adres alanı kırmızıyla işaretli](/guide/en/share_web_share_05_dialog_other_site.webp "Web sitesinin adresini girin")

## Bağlantıdaki adres

Her bağlantı, bağlantı oluşturulurken sabitlenen tek bir adres taşır. Hub açık olan ilk dış erişim yolunu şu sırayla seçer: Doğrudan yolunun genel adresi, DDNS, Kendi frp sunucusu, SakuraFrp, OpenFrp, ChmlFrp, SSH rölesi. Hiçbiri açık değilse ya da yalnızca NetBird, EasyTier, Tailscale veya Cloudflare Tunnel açıksa hub bağlantıyı oluşturmayı reddeder.

Eski bir bağlantı yalnızca oluşturulduğu andaki adresi taşır. Bağlantı sonradan açtığınız bir dış erişim yolunu kullanamaz ve genel adres değişince çalışmaz. İki durumda da yeni bir bağlantı oluşturun.

## Görüntüleme ve iptal etme

**İstemciler** sayfasının altındaki **Uygulama paylaşımları** alanı her paylaşımı listeler. Her paylaşımın adı, uygulaması ve makinesi, bitiş zamanı, durumu, çevrimiçi sayısı ve **İptal et** düğmesi bir satırda bulunur. **1 çevrimiçi**, paylaşımın şu an bir sayfada açık olduğunu gösterir. Panel yalnızca çevrimiçi sayısını gösterir ve ziyaretçi listesi tutmaz.

![Uygulama paylaşımları alanı, bir paylaşım etkin ve 1 çevrimiçi gösteriyor](/guide/en/share_web_share_13_list_online.webp)

Durumların anlamları şunlardır:

| Durum                    | Anlamı                                                                                           |
| ------------------------ | ------------------------------------------------------------------------------------------------ |
| **etkin**                | Ziyaretçiler bağlantıyı açabilir                                                                 |
| **hazırlanıyor**         | Makine konuk hesabını oluşturuyor; bu durumu yalnızca Ayakaleaf kullanır                         |
| **şu an kullanılamıyor** | Makine çevrimdışı ya da uygulama durdu; makine ya da uygulama düzelince bağlantı yeniden çalışır |
| **başarısız**            | Konuk hesabı oluşturulamadı ve neden satırın altında görünür                                     |

![Uygulama durduktan sonra bu satırda şu an kullanılamıyor görünüyor](/guide/en/share_web_share_15_list_unavailable.webp)

Bir paylaşımı süresi dolmadan sona erdirmek için:

1. Satırındaki **İptal et** düğmesine tıklayın.

   ![Uygulama paylaşımları satırı, İptal et kırmızıyla işaretli](/guide/en/share_web_share_16_revoke.webp)

1. İletişim kutusu açık her sayfanın kapanacağını söyler. Onaylamak için **İptal et** düğmesine tıklayın.

   ![İptal iletişim kutusu, İptal et kırmızıyla işaretli](/guide/en/share_web_share_17_revoke_dialog.webp)

Ziyaretçinin sayfası hemen **Bu bağlantı artık geçerli değil.** iletisine geçer ve satır panelden kaybolur. Bir paylaşımın süresi dolunca bağlantısı bir dakika içinde kesilir ve satırı da kaybolur.

Şu işlemler de bir paylaşımı sona erdirir: uygulamayı kaldırma, makineyi unutma ve bildirilen bir uygulamayı silme. Bir yedeği geri yükleme her paylaşımı sona erdirir ve iletişim kutusu bunu söyler. Uygulamanın yalnızca durması bir paylaşımı sona erdirmez.

Bir bağlantı açılmıyorsa [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.
