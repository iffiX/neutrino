---
title: "Tek tıkla konteyner dağıtımı"
description: "Neutrino Hub, Podman konteynerlerini Windows, macOS ya da Linux'a tek tıkla kurar. Her uygulamayı imaj adıyla çalıştırır, siz de onu telefonunuzdan açarsınız."
---

# Konteynerler

Konteyner, Podman ile çalışan paketlenmiş bir yazılımdır. Modül listesinde olmayan bir uygulamayı da imaj adını girerek çalıştırabilir ve açabilirsiniz.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.2.0" />

İmaj, bir yazılım paketidir, örneğin `docker.io/library/redis:7`. Panelde imaj adını ve portları girdiğinizde konteyner çalışır ve istemcinin **Uygulamalar** sayfasında otomatik olarak görünür.

## Desteklenen sistemler

| Sistem                            | Mimari            | İlk Neutrino Hub sürümü | Nasıl çalışır                                                                                       |
| --------------------------------- | ----------------- | ----------------------- | --------------------------------------------------------------------------------------------------- |
| Linux (Debian ve RHEL aileleri)   | amd64, arm64      | 0.2.0                   | Sistemin Podman 3.4 veya üstü sürümüyle, doğrudan sistem üzerinde                                   |
| Linux (Arch ailesi)               | amd64             | 0.2.0                   | Sistemin Podman 3.4 veya üstü sürümüyle, doğrudan sistem üzerinde                                   |
| Windows (derleme 19041 veya üstü) | amd64             | 0.6.0                   | WSL 2 içinde bir Podman sanal makinesiyle. Kurulumla birlikte kurulur, sanallaştırma açık olmalıdır |
| macOS 13 veya üstü                | Apple çipi, Intel | 0.6.0                   | Bir Podman sanal makinesiyle. Kurulumla birlikte kurulur                                            |

## Kurulum

1. Paneli tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt kısmında, Konteynerler'i kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda aşağı kaydırın ve **Konteynerler** kartını seçin. Kart vurgulanınca **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_containers_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, Konteynerler kartı kırmızıyla işaretli](/guide/en/deploy_containers_02_catalog.webp "Konteynerler kartını seçin")
   ![Konteynerler kartı vurgulu, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_containers_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **Konteynerler** satırını seçin. Sağda Konteynerler sekmesi açılır. **Yükle** düğmesine tıklayın.

   ![Modül listesi, Konteynerler satırı kırmızıyla işaretli](/guide/en/deploy_containers_04_tab.webp "Konteynerler satırına tıklayın")
   ![Konteynerler sekmesi kurulu değil durumunda, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_containers_05_install.webp "Yükle düğmesine tıklayın")

1. Linux'ta sekme adımları hemen listelemeye başlar. Windows ve macOS'ta önce **Çalıştırma ayarları** penceresi açılır. **CPU sayısı**, **Bellek (GiB)** ve **Disk sınırı (GiB)** değerlerini denetleyin, ardından **Yükle** düğmesine tıklayın. Ayrıntılar için [Konteyner gerektiren uygulamalar](/tr/deploy/on_a_machine#konteyner-gerektiren-uygulamalar) bölümüne bakın.

   ![Sekme yükleniyor durumunda, altında her adım listeli](/guide/en/deploy_containers_06_installing.webp "Linux: adımlar listelenir")
   ![Çalıştırma ayarları iletişim kutusu, Yükle düğmesi kırmızıyla işaretli](/guide/en/containers_run_settings.webp "Windows ve macOS: önce çalıştırma ayarlarını kontrol edin")

1. Windows'ta sekme yeniden başlatma gerektiğini gösterirse **Şimdi yeniden başlat** düğmesine tıklayın. Bu makinede açık olan bütün programlar kapanır. Yeniden başlatmadan sonra kurulum devam eder.

   ![Konteynerler sekmesi Windows'un yeniden başlatılması gerektiğini gösteriyor, Şimdi yeniden başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_containers_18_reboot.webp)

1. Sekme **kurulu** durumuna geçince **Başlat** düğmesine tıklayın. Sekme **çalışıyor** durumuna geçince **Yapılandır** düğmesine tıklayın.

   ![Sekme kurulu durumunda, Başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_containers_07_installed.webp "Başlat düğmesine tıklayın")
   ![Sekme çalışıyor durumunda, Yapılandır düğmesi kırmızıyla işaretli](/guide/en/deploy_containers_17_started.webp "Yapılandır düğmesine tıklayın")

Altta **Şu an çalışanlar**, **Hub konteynerleri**, **Kayıt defteri yansıları** ve **Bildirilen konteynerler** alanları açılır. Kurulum tamamlanmıştır.

![Konteynerler sekmesi, altında ayarlar açık](/guide/en/deploy_containers_08_config.webp)

## Kullanım

Sonraki adımlarda, küçük web programı whoami ile bir konteyner çalıştırırsınız:

1. **Bildirilen konteynerler** alanında **Konteyner ekle** düğmesine tıklayın.

   ![Bildirilen konteynerler alanı, Konteyner ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_containers_09_add_container.webp)

1. **Ad** alanına bir ad girin. Yalnızca küçük harf, rakam, kısa çizgi ve alt çizgi kullanılabilir. **İmaj etiketi** alanına imaj adını ve etiketini girin, bu örnekte `docker.io/traefik/whoami:latest`. Docker Hub'daki imajlar için **Etiket seçin** düğmesiyle bir etiket seçebilirsiniz. **Portlar** kutusuna `8088:80` girin. İlk sayı makinedeki port, ikinci sayı konteynerin içindeki porttur. Yanındaki **Ekle** düğmesine tıklayın. Kutuya yazıp **Ekle** düğmesine tıklamadığınız içerik, **Konteynerleri uygula** düğmesine tıkladığınızda otomatik olarak eklenir.

   ![Ad ve imaj etiketi dolduruldu, İmaj etiketi alanı kırmızıyla işaretli](/guide/en/deploy_containers_10_editor_name.webp "Adı ve imajı girin")
   ![Portlar alanında 8088:80 görünüyor, kırmızıyla işaretli](/guide/en/deploy_containers_11_editor_port.webp "Portu girin")

1. Alttaki **Hizmetler** listesi bu portu gösterir. **Otomatik** seçeneğini seçili bırakın. Konteyner çalıştıktan sonra bu girişin web sayfası mı port mu olduğu otomatik olarak algılanır. Doğrudan **Web** ya da **Port** da seçebilirsiniz. Ardından **Konteynerleri uygula** düğmesine tıklayın. İlk seferde imaj indirilir ve bu biraz zaman alır. Yanındaki sarı yazı, düzenlenen konteynerlerin yeniden oluşturulacağını ve birimlerin dışındaki dosyaların kaybolacağını belirtir.

   ![Hizmetler alanı, 8088 için Otomatik seçili, kırmızıyla işaretli](/guide/en/deploy_containers_12_editor_services.webp "Otomatik seçeneğini seçili bırakın")
   ![Konteynerleri uygula düğmesi kırmızıyla işaretli, yanında sarı yazı var](/guide/en/deploy_containers_13_apply.webp "Konteynerleri uygula düğmesine tıklayın")

1. Altta **Uygulandı.** yazısı görününce konteyner çalışıyordur. **Şu an çalışanlar** alanına konteynerin adını, imajını ve çalışma süresini gösteren bir satır eklenir. Yanındaki **Günlük**, **Kabuk**, **Yeniden başlat** ve **Durdur** düğmeleri günlüğü gösterir, kabuk açar, konteyneri yeniden başlatır ve durdurur.

   Bir konteyner başlayamazsa yalnızca o konteyner hatayı ve nedenini gösterir. Diğer konteynerler çalışmaya devam eder.

   ![Altta Uygulandı. yazısı görünüyor](/guide/en/deploy_containers_14_applying.webp "Uygulandı")
   ![Şu an çalışanlar alanı, whoami satırı kırmızıyla işaretli](/guide/en/deploy_containers_15_live_row.webp "Yeni bir satır eklendi")

Konteynerin yayımladığı her port, istemcinin **Uygulamalar** sayfasında otomatik olarak bir giriş olur. Bu girişler aynı satırdadır. Satırın başlığı konteynerin adıdır.

**Uygulamalar** sayfasını açın, bu satırı bulun ve **Kullan** düğmesine tıklayın. Satıra bir yerel adres eklenir. Web girişlerinde **Aç** düğmesine tıklayın, giriş tarayıcıda açılır. Port girişlerinde **Aç** düğmesi yoktur. Bu yerel adresi kendi programınıza girin.

![İstemcinin Uygulamalar sayfası, Kullan düğmesi kırmızıyla işaretli](/guide/en/deploy_containers_40_client_use.webp "Kullan düğmesine tıklayın")
![Satırda yerel adres görünüyor, Aç düğmesi kırmızıyla işaretli](/guide/en/deploy_containers_41_client_open.webp "Aç düğmesine tıklayın")

Bu satırdaki **Yapılandır** düğmesiyle yerel portu değiştirebilirsiniz. İstemcinin bu satırı görmesi için **Web sayfaları** ya da **Portlar** izni olmalıdır. Ayrıntılar için [İstemciler](/tr/hub/clients) sayfasına bakın. Komutla kendiniz başlattığınız konteynerler de burada görünür. Kaynakları **elle** olarak gösterilir.

## Paylaşım

**Konteynerler** sekmesinin kendi web sayfası yoktur ve paylaşılamaz. Çalıştırdığınız konteynerlerin web girişleri için [Uygulama paylaşımı](/tr/share/web_share) ile bağlantı oluşturabilirsiniz.

1. Panelin sol kenar çubuğunda **Hizmetler** sayfasını açın. **whoami** satırını bulun ve **Paylaş** düğmesine tıklayın.

   ![Hizmetler sayfası, whoami satırındaki Paylaş düğmesi kırmızıyla işaretli](/guide/en/deploy_containers_20_services_share.webp)

1. Açılan iletişim kutusunda **Ad** alanına bağlantıyı tanımanızı kolaylaştıracak bir ad girin; bu adı yalnızca siz görürsünüz. **Geçerlilik** alanı varsayılan olarak 7 gündür, başka bir seçenek seçebilirsiniz. Ardından **Bağlantı oluştur** düğmesine tıklayın. Hemen **Kopyala** düğmesine tıklayıp bağlantıyı ziyaretçiye gönderin. Sonra **Bitti** düğmesine tıklayarak iletişim kutusunu kapatın. İletişim kutusu kapandıktan sonra panel bu bağlantıyı bir daha göstermez.

   ![Paylaşım iletişim kutusu, Ad alanı kırmızıyla işaretli](/guide/en/deploy_containers_21_share_dialog.webp "Bir ad girin")
   ![Paylaşım iletişim kutusu dolduruldu, Bağlantı oluştur düğmesi kırmızıyla işaretli](/guide/en/deploy_containers_22_share_generate.webp "Bağlantı oluştur düğmesine tıklayın")
   ![Paylaşım iletişim kutusu bağlantıyı ve QR kodunu gösteriyor, bağlantı satırı kırmızıyla işaretli](/guide/en/deploy_containers_23_share_link.webp "Kopyala düğmesine tıklayın")

Ziyaretçi konteynerin içindeki web sayfasını görür. Web sayfasında bir oturum açma sayfası varsa ziyaretçi kendisi oturum açar. Port girişleri paylaşılamaz.

![Ziyaretçinin tarayıcısında whoami web sayfası açık](/guide/en/deploy_containers_24_visitor.webp)

## Riskler ve sınırlar

**Konteynerleri uygula** düğmesine tıkladığınızda panel şu uyarıyı gösterir: **Düzenlenen konteynerler yeniden oluşturulur ve birimlerin dışındaki dosyalar kaybolur.** Saklamak istediğiniz dosyaları **Birimler** içine koyun.

Konteynerin içindeki bütün programlar, birimlerin eşlendiği klasörleri okuyup yazabilir. Konteynerler root olarak çalışır.

Linux'ta yayımlanan portlar makinenin her adresine bağlanır. Diğer bilgisayarların doğrudan bağlanıp bağlanamayacağını sistem güvenlik duvarı belirler. Windows ve macOS'ta diğer bilgisayarlar istemci üzerinden bağlanır. Windows'ta UDP portu yayımlanamaz.

Windows'ta CPU, bellek ya da disk ayarını değiştirdiğinizde varsayılan hesabın bütün WSL sistemleri yeniden başlar.

**Durdur** düğmesi sanal makineyi de durdurur. Bilgisayar yeniden başlatıldığında da sanal makine otomatik olarak başlamaz. Durdurulmuşken değiştirilen ayarlar, bir sonraki **Başlat** işleminde geçerli olur.

Konteynerler modülünü kurmadan önce Podman'ı kendiniz kurduysanız modül doğrudan sizin Podman'ınızı kullanır ve başka bir kopya kurmaz. Sekmedeki sürüm, Podman'ınızın kendi sürümünü gösterir ve seçilemez. Konteynerler modülünü kaldırdığınızda Podman'ınız korunur.

Windows ve macOS'ta böyle bir makine hub'a katıldıktan sonra **Konteynerler** **durduruldu** durumunu gösterir. **Başlat** düğmesine ilk kez tıkladığınızda ajan sanal makine görüntüsünü indirir ve sanal makineyi oluşturur. Bu biraz zaman alır.

## Ayarlar

Her konteynerin ayarları **Bildirilen konteynerler** içindedir. Değişiklikten sonra **Konteynerleri uygula** düğmesine tıklayın.

| Ayar                          | İşlevi                                                                                                                                                                                     |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Ad**                        | Yalnızca küçük harf, rakam, kısa çizgi ve alt çizgi kullanılabilir                                                                                                                         |
| **İmaj etiketi**              | `<image>:<tag>` biçiminde yazılır. Docker Hub'daki imajlar için **Etiket seçin** ile seçebilirsiniz                                                                                        |
| **Portlar**                   | Her satıra bir `<host-port>:<container-port>` yazılır. UDP için sonuna `/udp` ekleyin                                                                                                      |
| **Hizmetler**                 | Her port için **Otomatik**, **Web** ya da **Port** seçin. Otomatik seçiliyse tür, konteyner çalıştıktan sonra otomatik olarak algılanır                                                    |
| **Birimler**                  | Her satıra bir `<source>:<container-path>` yazılır. Windows'ta yalnızca bilgisayarın sabit diskleri, macOS'ta yalnızca /Users, /private ve /var/folders altındaki klasörler kullanılabilir |
| **Ortam değişkenleri**        | Her satıra bir `<name>=<value>` yazılır                                                                                                                                                    |
| **Komut (isteğe bağlı)**      | Boş bırakılırsa imajın kendi komutu çalışır. Temel bir imaj için uzun süre çalışan bir komut girilmelidir                                                                                  |
| **Makineyle birlikte başlat** | Bu konteynerin makineyle birlikte başlayıp başlamayacağı                                                                                                                                   |

**Çalıştırma ayarları** yalnızca Windows ve macOS'ta vardır. Konteynerler varsayılan hesabın Podman sanal makinesinde çalışır. Bu sanal makine, açılışta bu hesap oturum açmadan başlar.

| Ayar                  | İşlevi                                                                                                                                            |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| **CPU sayısı**        | Varsayılan değer CPU sayısının yarısıdır. Buraya 0 girmek varsayılan değer demektir                                                               |
| **Bellek (GiB)**      | Varsayılan değer bilgisayarın belleğinin yarısıdır, en fazla 4 GiB. Bir konteyner uygulamasının belleği yetmediğinde altta önerilen değer görünür |
| **Disk sınırı (GiB)** | Varsayılan değer 100'dür. Yalnızca büyütülebilir                                                                                                  |

Sekmede ayrıca şu iki alan vardır:

| Ayar                        | İşlevi                                                                                                                                                                                    |
| --------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Şu an çalışanlar**        | Her konteyneri ve kaynağını listeler: **hub**, **bildirilen**, **elle**. Kaynağı **hub** olan konteynerleri ilgili uygulamanın sekmesinde değiştirin                                      |
| **Kayıt defteri yansıları** | Yansıyı **Yansı ekle** düğmesiyle ekleyin. İndirmeler yansıları sırayla dener. Hiçbirine bağlanılamazsa docker.io kullanılır. Değişiklikten sonra **Yansıları uygula** düğmesine tıklayın |

![Kayıt defteri yansıları alanı, Yansı ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_containers_16_mirrors.webp)

## Kaldırma

**Konteynerler** sekmesinde **Kaldır** düğmesine tıklayın. Açılan iletişim kutusu, bildirilen konteynerlerin birimlerinin korunacağını belirtir. Windows ve macOS'taki Podman sanal makinesi de korunur. Onaylamak için **Kaldır** düğmesine tıklayın.

![Konteynerler sekmesi, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_containers_50_uninstall.webp "Kaldır düğmesine tıklayın")
![Kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_containers_51_uninstall_dialog.webp "Onaylayın")

Yeniden kurduğunuzda konteynerler ve birimler geri gelir.

Ayakaleaf, Hermes WebUI ya da AstrBot hâlâ kuruluysa Konteynerler modülünü kaldırmadan önce onları kaldırmanız gerekir. Bu durumda **Kaldır** düğmesine tıklarsanız sekme önce hangi uygulamaların kaldırılması gerektiğini gösterir.

![Konteynerler sekmesi, önce Hermes WebUI, Ayakaleaf ve AstrBot'un kaldırılması gerektiğini gösteriyor](/guide/en/deploy_containers_47_uninstall_refused.webp)

Bir konteyner çalışmıyorsa [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.
