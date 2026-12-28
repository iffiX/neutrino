---
title: "Tek tıkla dosya paylaşımı dağıtımı"
description: "Neutrino Hub, dosya paylaşımını tek tıkla ayarlar. Evdeki bilgisayarınızın klasörleri, Windows, macOS ya da Linux dizüstü bilgisayarınızda bir sürücü olarak bağlanır."
---

# Dosya paylaşımı

Dosya paylaşımı, makinenizdeki bir klasörü istemcide bir yola ya da sürücü harfine bağlayan özelliktir. Klasörün dosyalarını orada doğrudan okuyup yazarsınız.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.2.0" />

SMB kullanıcısı oluşturmanız ya da parola hatırlamanız gerekmez. İstemci parolayı hub'dan alır ve otomatik olarak doldurur.

Paylaşım türleri şunlardır:

- **Ana klasör paylaşımı:** Ana klasör, hesabın kendi klasörüdür, örneğin Linux'ta `/home/lab`. Ana klasör paylaşımı, ana klasörün tamamını paylaşır.
- **Klasör paylaşımı:** Klasör paylaşımı yalnızca seçtiğiniz tek bir klasörü paylaşır.

## Desteklenen sistemler

| Sistem                          | Mimari            | İlk Neutrino Hub sürümü | Kullanılan hizmet                                             |
| ------------------------------- | ----------------- | ----------------------- | ------------------------------------------------------------- |
| Linux (Debian ve RHEL aileleri) | amd64, arm64      | 0.2.0                   | Samba, kurulum sırasında sistemin paket yöneticisiyle kurulur |
| Linux (Arch ailesi)             | amd64             | 0.2.0                   | Samba, kurulum sırasında sistemin paket yöneticisiyle kurulur |
| Windows                         | amd64             | 0.5.0                   | Sistemin kendi paylaşım hizmeti, indirme gerekmez             |
| macOS                           | Apple çipi, Intel | 0.5.0                   | Sistemin kendi paylaşım hizmeti, indirme gerekmez             |

## Birden çok hesap

Dosya paylaşımı, varsayılan hesabın ana klasör paylaşımını her zaman açık tutar. Başka bir hesabın ana klasörünü de paylaşmak için **Yapılandır** düğmesine tıklayın. **Ana klasör paylaşımları** listesinde hesabı işaretleyin ve **Dosya paylaşımını uygula** düğmesine tıklayın. Ayrıntılar için [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümüne bakın.

## Kurulum

1. Paneli tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt kısmında, dosyalarını paylaşacağınız makineye tıklayın.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda aşağı kaydırın ve **Dosya paylaşımı** kartını seçin. Kart vurgulanınca **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_file_share_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, Dosya paylaşımı kartı kırmızıyla işaretli](/guide/en/deploy_file_share_02_catalog.webp "Dosya paylaşımı kartını seçin")
   ![Dosya paylaşımı kartı vurgulu, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_file_share_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **Dosya paylaşımı** satırını seçin. Sağda Dosya paylaşımı sekmesi açılır. **Yükle** düğmesine tıklayın.

   ![Modül listesi, Dosya paylaşımı satırı kırmızıyla işaretli](/guide/en/deploy_file_share_04_tab.webp "Dosya paylaşımı satırına tıklayın")
   ![Dosya paylaşımı sekmesi kurulu değil durumunda, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_file_share_05_install.webp "Yükle düğmesine tıklayın")

1. Sekme her adımı listeler. Linux'ta ilk adım sistem paketini kurar. Sekme **kurulu** durumuna geçince **Başlat** düğmesine tıklayın.

   ![Sekme yükleniyor durumunda, altında her adım listeli](/guide/en/deploy_file_share_06_installing.webp "Yükleniyor")
   ![Sekme kurulu durumunda, Başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_file_share_07_installed.webp "Başlat düğmesine tıklayın")

1. Sekme **çalışıyor** durumuna geçince kurulum tamamlanmıştır. Varsayılan hesap lab'ın ana klasör paylaşımı açıktır ve her zaman açık kalır.

   ![Sekme çalışıyor durumunda](/guide/en/deploy_file_share_17_running.webp)

Bir klasörü daha paylaşabilirsiniz. Klasör paylaşımını kullanacak hesap önce **Ana klasör paylaşımları** listesinde işaretlenmiş olmalıdır. Varsayılan hesap zaten işaretlidir. Klasör paylaşımı eklemek için:

1. **Yapılandır** düğmesine tıklayın. Altta ayarlar açılır. **Klasör paylaşımları** alanına kadar aşağı kaydırın ve sağdaki **Ekle** düğmesine tıklayın.

   ![Klasör paylaşımları alanı, Ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_file_share_11_folder_add.webp)

1. **Ad** alanına paylaşımın adını girin, örneğin demo. İstemcide bu ad görünür. Ardından **Gözat…** düğmesine tıklayın ve açılan iletişim kutusunda klasörleri iç içe açarak ilerleyin.

   ![Adı girilmiş form, Gözat düğmesi kırmızıyla işaretli](/guide/en/deploy_file_share_12_folder_form.webp "Adı girin, Gözat düğmesine tıklayın")
   ![Klasör seçme iletişim kutusu, lab satırı kırmızıyla işaretli](/guide/en/deploy_file_share_13_folder_browse.webp "Klasörü açın")

1. İstediğiniz klasöre girdikten sonra **Bu klasörü seç** düğmesine tıklayın. **Hesaplar** alanında bu paylaşımı kullanabilecek hesapları işaretleyin ve **Kaydet** düğmesine tıklayın. Paylaşım kaydettiğiniz anda geçerli olur, ayrıca bir uygula düğmesine tıklamanız gerekmez.

   ![demo klasörüne girildi, Bu klasörü seç düğmesi kırmızıyla işaretli](/guide/en/deploy_file_share_14_folder_choose.webp "Bu klasörü seç düğmesine tıklayın")
   ![Form dolduruldu, Kaydet düğmesi kırmızıyla işaretli](/guide/en/deploy_file_share_15_folder_save.webp "Kaydet düğmesine tıklayın")

1. Kaydettikten sonra listeye adı, klasörü ve hesapları gösteren yeni bir satır eklenir.

   ![Klasör paylaşımları listesine demo satırı eklendi](/guide/en/deploy_file_share_16_folder_saved.webp)

Kaydederken ajan önce klasörü denetler. Klasör yoksa, sembolik bir bağlantıysa ya da ona sembolik bir bağlantı üzerinden ulaşılıyorsa formda bir hata görünür ve hiçbir şey kaydedilmez. Bu durumda klasörün kendisini seçin. Bu makine çevrimdışıyken paylaşım ekleyemez ya da değiştiremezsiniz. Hesabın **Dosya paylaşımı yolu** ayarını değiştirmek ve hesap işaretlemek için de aynısı geçerlidir.

![Klasör alanına sembolik bir bağlantı girildi, formun altında kırmızı yazı görünüyor](/guide/en/deploy_file_share_21_folder_link_error.webp)

Klasör paylaşımı üzerinden yazılan dosyaların sahibi, bağlanırken kullanılan hesaptır.

## Kullanım

Başlamadan önce telefonunuzu ya da bilgisayarınızı hub'a katın. Ayrıntılar için [Hub'a katılma](/tr/access/join) sayfasına bakın. **Dosyalar** izni varsayılan olarak açıktır. Paylaşılan dosyalar istemcinin **Dosyalar** sayfasındadır, **Uygulamalar** sayfasında değildir.

Bağlamak, paylaşımı bilgisayarınıza eklemektir. Bağlanan paylaşımı yerel bir sürücü ya da klasör gibi kullanırsınız. Bilgisayarda bir paylaşımı şu adımlarla bağlayın:

1. İstemciyi açın ve **Dosyalar** sayfasını açın. Ana klasör paylaşımının adı hesabın adıdır. Klasör paylaşımı `demo (lab)` olarak görünür. Bir klasör paylaşımının kaç hesabı varsa o kadar satırı olur. İstediğiniz satırdaki **Bağla** düğmesine tıklayın. Parola girmeniz gerekmez. Bağlama bitince satırın altında dosyaların konumu görünür ve düğmelerin yerine **Yapılandır**, **Aç** ve **Ayır** gelir. **Aç** düğmesine tıklayın, sistemin dosya yöneticisi bu klasörü açar.

   ![İstemcinin Dosyalar sayfası, Bağla düğmesi kırmızıyla işaretli](/guide/en/deploy_file_share_40_client_mount.webp "Bağla düğmesine tıklayın")
   ![Satırın altında yerel yol görünüyor, Ayır düğmesi kırmızıyla işaretli](/guide/en/deploy_file_share_42_client_mounted.webp "Bağlandı")

1. Konumu değiştirmek istiyorsanız bağlamadan önce bu satırdaki **Yapılandır** düğmesine tıklayın, formu doldurun ve sonra **Bağla** düğmesine tıklayın. Bağladıktan sonra konumu değiştirip kaydederseniz yeni konum bir sonraki bağlamada kullanılır.

   ![Yapılandırma formu açık, bağlama yolu alanı görünüyor](/guide/en/deploy_file_share_41_client_form.webp)

Bağladıktan sonra dosyaların konumu bilgisayarın işletim sistemine göre değişir. Tabloda `<system-name>` makinenin adı, `<share-name>` paylaşımın adıdır:

| Sistem  | Dosyaların konumu                                                                             |
| ------- | --------------------------------------------------------------------------------------------- |
| Windows | Dosya Gezgini'nde yeni bir sürücü, örneğin `Z:`                                               |
| Linux   | Ana klasördeki `remote/<system-name>-<share-name>`                                            |
| macOS   | Ana klasördeki `remote/<system-name>-<share-name>`. Finder'da **Konumlar** altında da görünür |

Telefonda bağlamanız gerekmez, uygulamanın **Dosyalar** sayfasını açmanız yeterlidir:

- **Android:** **Dosyalar'da aç** düğmesine dokunun. Sistemin Dosyalar uygulamasına yeni bir konum eklenir.
- **iPhone:** Satırdaki aç düğmesine dokunun. Uygulamanın içindeki dosyalar sayfası açılır. Burada dosya yükleyebilir, yeniden adlandırabilir ve silebilirsiniz.

![Telefondaki Dosyalar sayfası](/guide/en/access_android_20_files.webp)

Bağlama başarısız olursa [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.

## Paylaşım

Dosya paylaşımı için [Uygulama paylaşımı](/tr/share/web_share) ile bağlantı oluşturulamaz. Uygulama paylaşımı yalnızca web sayfası olan uygulamaları paylaşabilir.

Başka birinin bir paylaşımı kullanmasını istiyorsanız o kişi istemciyi kurmalı ve hub'a katılmalıdır. Ardından **İstemciler** sayfasında onun cihazı için **Dosyalar** iznini açın. Ayrıntılar için [İstemciler](/tr/hub/clients) sayfasına bakın. Paylaşımlardan yalnızca birini açmak istiyorsanız izinlerde **Uygulama başına seç** seçeneğini açın ve yalnızca o satırı açın.

Diğer kişinin istemcisi yoksa [Konteynerler](/tr/deploy/containers) içinde web sayfası olan bir dosya uygulaması çalıştırıp onu paylaşabilirsiniz.

## Riskler ve sınırlar

Ana klasör paylaşımı varsayılan olarak hesabın bütün ana klasörünü paylaşır. Bu paylaşıma izni olan bir istemci, içindeki bütün dosyaları okuyup yazabilir. Kapsamı daraltmak için hesabın **Dosya paylaşımı yolu** ayarını değiştirebilir ya da [İstemciler](/tr/hub/clients) sayfasındaki izinlerde yalnızca gereken paylaşımları açabilirsiniz.

Linux'taki paylaşımlar yalnızca makinenin kendisinden gelen bağlantıları kabul eder. Diğer bilgisayarlar istemci üzerinden erişir. Windows ve macOS'ta dosya paylaşımı sistemin kendi hizmetini kullanır. Yerel ağdaki cihazların doğrudan bağlanıp bağlanamayacağını sistem güvenlik duvarı belirler.

Windows ve macOS'ta makine hub'a katılırken ajan sistemin SMB hizmetini değiştirmez. SMB hizmeti zaten çalışıyorsa **Dosya paylaşımı** satırı **çalışıyor, hesap yok** durumunu gösterir. SMB hizmeti durdurulmuşsa bu satır **durduruldu** durumunu gösterir.

Panel, sizin kendiniz oluşturduğunuz paylaşımları ve kullanıcıları yönetmez ve değiştirmez. Kendi paylaşımlarınızdan biri Neutrino Hub'ın bir paylaşımıyla aynı adı taşıyorsa yalnızca Neutrino Hub'ın o paylaşımı çevrimdışı kalır, diğer paylaşımlar normal çalışır. Bu durumda Neutrino Hub'ın paylaşımına başka bir ad verin.

Paylaşılan klasör sonradan ortadan kalkarsa (örneğin taşınırsa ya da diski bağlı değilse) paylaşım korunur ama geçici olarak çevrimdışı olur. **Dosya paylaşımı** sekmesinin üstünde, hangi paylaşımın klasörünün bulunmadığını belirten sarı bir uyarı görünür. Klasör geri geldiğinde paylaşım otomatik olarak çevrimiçi olur, sizin bir şey yapmanız gerekmez. Bu paylaşıma artık ihtiyacınız yoksa **Kaldır** düğmesine tıklayın ya da bu hesabın işaretini kaldırın.

![Dosya paylaşımı sekmesinin üstündeki sarı uyarı, photos klasörünün bulunmadığını belirtiyor](/guide/en/deploy_file_share_22_folder_missing.webp)

**Durdur** düğmesine tıkladığınızda panel önce bir onay iletişim kutusu açar. Bu makinedeki bütün paylaşımlar durur.

Windows'ta **Durdur** düğmesine tıkladıktan sonra bu bilgisayar artık paylaşım sunmaz. Ancak 445 numaralı port bir sonraki yeniden başlatmaya kadar kapanmaz. Bu, Windows'un kendi davranışıdır. Durdurma başarısız olursa satır hatayı gösterir. **Durdur** düğmesine yeniden tıklayın.

![Dosya paylaşımını durdurma iletişim kutusu, Durdur düğmesi kırmızıyla işaretli](/guide/en/deploy_file_share_19_stop_dialog.webp)

Rocky ve RHEL gibi sistemlerde SELinux zorlama kipindeyse dosya paylaşımı `samba_export_all_rw` sistem anahtarını açar. Kaldırma sırasında dosya paylaşımı bu anahtarı yalnızca kendisi açtıysa kapatır. Bu madde Ubuntu ve Debian için geçerli değildir.

## Ayarlar

Bu ayarlar varsayılan değerlerinde kalabilir:

| Ayar                        | Yeri                                                                       | İşlevi                                                                                                                     |
| --------------------------- | -------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| **Ana klasör paylaşımları** | Sekmedeki **Yapılandır**                                                   | Varsayılan hesap her zaman açıktır. İşaretlenen diğer hesaplar **Dosya paylaşımını uygula** düğmesinden sonra geçerli olur |
| **Klasör paylaşımları**     | Sekmedeki **Yapılandır**                                                   | **Ekle**, **Düzenle**, **Kaldır**. Kaydedildiği anda geçerli olur, ad değiştirilemez                                       |
| **Dosya paylaşımı yolu**    | **Kullanılabilir hesaplar** içindeki hesap formu                           | Ana klasör paylaşımının konumu. Boş bırakılırsa ana klasör kullanılır                                                      |
| **Şu anki bağlantılar**     | Sekmedeki **Yapılandır**                                                   | Kimin hangi paylaşıma bağlı olduğunu ve disk kullanımını gösterir                                                          |
| **SMB parolası · hesap**    | **Kimlik bilgileri** sayfasındaki **Hub tarafından oluşturulanlar** bölümü | İstemci bunu otomatik olarak alır. Yalnızca bir paylaşımda elle oturum açarken gerekir                                     |

**Şu anki bağlantılar** ayarların en altındadır. Her paylaşımın altında bir disk kullanımı satırı vardır.

![Şu anki bağlantılar alanı, altında iki paylaşımın disk kullanımı](/guide/en/deploy_file_share_17_status.webp)

Elle oturum açmak istiyorsanız **Kimlik bilgileri** sayfasında bu hesabın **SMB parolası** kaydını bulun. Kullanıcı adı, `neutrino_` ve ardından hesabın adıdır.

![Kimlik bilgileri sayfası, SMB parolası · lab satırı kırmızıyla işaretli](/guide/en/deploy_file_share_18_credentials.webp)

## Kaldırma

**Dosya paylaşımı** sekmesinde **Kaldır** düğmesine tıklayın. Açılan iletişim kutusu, paylaşılan klasörlerin ve içindeki dosyaların olduğu gibi korunacağını belirtir. Onaylamak için **Kaldır** düğmesine tıklayın.

![Dosya paylaşımı sekmesi, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_file_share_50_uninstall.webp "Kaldır düğmesine tıklayın")
![Kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_file_share_51_uninstall_dialog.webp "Onaylayın")

Bir klasör paylaşımını kaldırdığınızda da klasör ve içindeki dosyalar korunur.
