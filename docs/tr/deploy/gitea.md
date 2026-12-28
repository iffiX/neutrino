---
title: "Tek tıkla Gitea dağıtımı"
description: "Neutrino Hub, Gitea'yı Windows, macOS ve Linux'a tek tıkla dağıtır. Kendi kod barındırma hizmetiniz, kod kendi bilgisayarınızda kalır ve başkalarıyla bir bağlantıyla paylaşılır."
---

# Gitea

Gitea, GitHub'a benzeyen ve kendiniz barındırabileceğiniz bir kod barındırma hizmetidir. Kodunuz kendi bilgisayarınızda kalır. Depoları başkalarıyla birlikte de yönetebilirsiniz.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.2.0" />

Her makinede tek bir örnek çalışır. Gitea kendi hesabıyla çalışır, bu yüzden hesap seçmeniz gerekmez.

## Desteklenen sistemler

| Sistem  | Mimari            | İlk Neutrino Hub sürümü | git                                                                 |
| ------- | ----------------- | ----------------------- | ------------------------------------------------------------------- |
| Linux   | amd64, arm64      | 0.2.0                   | Kurulumla birlikte kurulur                                          |
| Windows | amd64             | 0.5.0                   | Gitea kendi git'ini getirir                                         |
| macOS   | Apple çipi, Intel | 0.5.0                   | Kurulum, Apple'ın Command Line Tools paketini otomatik olarak kurar |

## Kurulum

1. Paneli tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt kısmında, Gitea'yı kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **Gitea** kartını seçin. Kart vurgulanınca **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_gitea_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, Gitea kartı kırmızıyla işaretli](/guide/en/deploy_gitea_02_catalog.webp "Gitea kartını seçin")
   ![Gitea kartı vurgulu, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_gitea_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **Gitea** satırını seçin. Sağda Gitea sekmesi açılır. **Yükle** düğmesine tıklayın.

   ![Modül listesi, Gitea satırı kırmızıyla işaretli](/guide/en/deploy_gitea_04_tab.webp "Gitea satırına tıklayın")
   ![Gitea sekmesi kurulu değil durumunda, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_gitea_05_install.webp "Yükle düğmesine tıklayın")

1. Sekme her adımı listeler. Linux'ta git sistem paketini de kurar. Sekme **kurulu** durumuna geçince **Başlat** düğmesine tıklayın.

   ![Sekme yükleniyor durumunda, altında her adım listeli](/guide/en/deploy_gitea_06_installing.webp "Yükleniyor")
   ![Sekme kurulu durumunda, Başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_gitea_07_installed.webp "Başlat düğmesine tıklayın")

1. Sekme **çalışıyor** durumuna geçer. **Yapılandır** düğmesine tıklayın, altta ayarlar açılır. **Yönetici** alanında **kullanıcı adı** ve **parola** alanlarını doldurun. Gitea'da daha sonra bunlarla oturum açarsınız. **e-posta (isteğe bağlı)** alanını boş bırakabilirsiniz.

   ![Sekme çalışıyor durumunda, Yapılandır düğmesi kırmızıyla işaretli](/guide/en/deploy_gitea_17_started.webp "Yapılandır düğmesine tıklayın")
   ![Yönetici alanı, kullanıcı adı alanı kırmızıyla işaretli](/guide/en/deploy_gitea_08_config.webp "Kullanıcı adını ve parolayı girin")

1. **Yönetici oluştur** düğmesine tıklayın. **Yönetici** başlığının yanında **mevcut** yazar ve altında bu kullanıcı adı listelenir. Kurulum tamamlanmıştır.

   ![Kullanıcı adı ve parola girildi, Yönetici oluştur düğmesi kırmızıyla işaretli](/guide/en/deploy_gitea_09_admin_create.webp "Yönetici oluştur düğmesine tıklayın")
   ![Yönetici alanında mevcut yazıyor](/guide/en/deploy_gitea_10_admin_created.webp "Mevcut")

## Kullanım

Başlamadan önce telefonunuzu ya da bilgisayarınızı hub'a katın. Ayrıntılar için [Hub'a katılma](/tr/access/join) sayfasına bakın.

1. İstemcide **Uygulamalar** sayfasını açın ve **Gitea** satırını bulun. Bu satırın altında iki adres vardır: biri web adresi, diğeri git'in kullandığı SSH adresi. **Kullan** düğmesine, ardından **Aç** düğmesine tıklayın.

   ![İstemcinin Uygulamalar sayfası, Kullan düğmesi kırmızıyla işaretli](/guide/en/deploy_gitea_40_client_use.webp "Kullan düğmesine tıklayın")
   ![Gitea satırı, Aç düğmesi kırmızıyla işaretli](/guide/en/deploy_gitea_41_client_open.webp "Aç düğmesine tıklayın")

1. Tarayıcıda Gitea'nın ana sayfası açılır. Sağ üst köşedeki **Sign In** düğmesine tıklayın. Az önce belirlediğiniz kullanıcı adını ve parolayı girin, ardından **Sign In** düğmesine tıklayın.

   ![Gitea ana sayfası, Sign In düğmesi kırmızıyla işaretli](/guide/en/deploy_gitea_42_home.webp "Sign In düğmesine tıklayın")
   ![Oturum açma sayfası, Sign In düğmesi kırmızıyla işaretli](/guide/en/deploy_gitea_43_login.webp "Bilgileri girip Sign In düğmesine tıklayın")

1. Oturum açtıktan sonra kontrol paneliniz açılır. Yeni bir depo oluşturmak için sağ üst köşedeki **+** simgesine tıklayın. **Repository Name** alanına bir ad girin. Diğer alanları değiştirmeniz gerekmez. Aşağı kaydırıp **Create Repository** düğmesine tıklayın.

   ![Oturum açtıktan sonraki kontrol paneli](/guide/en/deploy_gitea_44_dashboard.webp "+ simgesine tıklayın")
   ![Depo oluşturma sayfası, Repository Name alanı kırmızıyla işaretli](/guide/en/deploy_gitea_45_new_repo.webp "Depo adını girin")

1. Depo oluşturulur. Sayfada klonlama adresi ve çalıştırılacak komutlar görünür.

   ![Yeni deponun sayfası, klonlama adresi görünüyor](/guide/en/deploy_gitea_46_repo.webp)

İstemcide **Kullan** düğmesine tıkladıktan sonra git, sayfadaki klonlama adresini kullanabilir. SSH adresiyle klonlayacaksanız önce Gitea'nın web sayfasında SSH anahtarınızı ekleyin.

![İki dosyalı bir deponun ana sayfası, altında README görünüyor](/guide/en/deploy_gitea_47_repo_files.webp)

## Paylaşım

Gitea için [Uygulama paylaşımı](/tr/share/web_share) ile bağlantı oluşturabilirsiniz.

1. Panelin sol kenar çubuğunda **Hizmetler** sayfasını açın. **Gitea** satırını bulun ve **Paylaş** düğmesine tıklayın.

   ![Hizmetler sayfası, Gitea satırındaki Paylaş düğmesi kırmızıyla işaretli](/guide/en/deploy_gitea_20_services_share.webp)

1. Açılan iletişim kutusunda **Ad** alanına bağlantıyı tanımanızı kolaylaştıracak bir ad girin; bu adı yalnızca siz görürsünüz. **Geçerlilik** alanı varsayılan olarak 7 gündür, başka bir seçenek seçebilirsiniz. Ardından **Bağlantı oluştur** düğmesine tıklayın. Hemen **Kopyala** düğmesine tıklayıp bağlantıyı ziyaretçiye gönderin. Sonra **Bitti** düğmesine tıklayarak iletişim kutusunu kapatın. İletişim kutusu kapandıktan sonra panel bu bağlantıyı bir daha göstermez.

   ![Paylaşım iletişim kutusu, Ad alanı kırmızıyla işaretli](/guide/en/deploy_gitea_21_share_dialog.webp "Bir ad girin")
   ![Paylaşım iletişim kutusu dolduruldu, Bağlantı oluştur düğmesi kırmızıyla işaretli](/guide/en/deploy_gitea_22_share_generate.webp "Bağlantı oluştur düğmesine tıklayın")
   ![Paylaşım iletişim kutusu bağlantıyı ve QR kodunu gösteriyor, bağlantı satırı kırmızıyla işaretli](/guide/en/deploy_gitea_23_share_link.webp "Kopyala düğmesine tıklayın")

Ziyaretçi bağlantıyı açtığında Gitea'nın kendi ana sayfasını görür ve kendisi oturum açar. Siz Gitea'da onun için bir hesap oluşturduktan sonra oturum açabilir.

![Ziyaretçinin tarayıcısında Gitea ana sayfası açık](/guide/en/deploy_gitea_24_visitor.webp)

## Riskler ve sınırlar

**Açık kayıt** açıksa paylaşım bağlantısına sahip herkes kendi hesabını oluşturabilir.

Hesapları ve depoları Gitea'nın kendi web sayfasında yönetirsiniz. Panel yalnızca ilk yöneticiyi yönetir.

## Ayarlar

Yönetici dışındaki ayarlar varsayılan değerlerinde kalabilir:

| Ayar                                     | Yeri                      | İşlevi                                                                                |
| ---------------------------------------- | ------------------------- | ------------------------------------------------------------------------------------- |
| **Açık kayıt**                           | **Erişim**                | Ziyaretçilerin kendi hesabını oluşturup oluşturamayacağı. Varsayılan olarak kapalıdır |
| **Port**, **Root URL**                   | **Erişim**                | Genellikle değiştirilmez                                                              |
| **Erişimi uygula**                       | **Erişim**                | Önceki satırlardaki ayarları kaydeder, Gitea yeniden başlar                           |
| **Parolayı sıfırla**                     | **Yönetici**              | Yöneticinin parolasını sıfırlar                                                       |
| **Güncelle**, **Başka bir sürüm yükle…** | Sekmedeki durumun altında | Sürümü değiştirir. Adımlar bu tablodan sonra gelir                                    |

Sürümü değiştirmek için önce sekmedeki sürüm satırına bakın, örneğin **Yüklü: 28.3.0**. Yayıncının daha yeni bir sürümü varsa satırda **en yeni** etiketi ve o sürümün numarası da görünür. Ardından şu adımları izleyin:

1. **Başka bir sürüm yükle…** düğmesine tıklayın. İletişim kutusunda yeni sürümler üstte listelenir. **test edildi** işaretli olan, test edilmiş sürümdür. Yeni bir sürüm başlarken verileri taşır. Bu yüzden Gitea yalnızca yükseltilebilir. Kurulu sürümden eski sürümler gri görünür ve seçilemez. İstediğiniz yeni sürümü seçin.

   ![Sürüm satırı, Başka bir sürüm yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_gitea_30_version_button.webp "Başka bir sürüm yükle düğmesine tıklayın")
   ![Sürüm listesi, kurulu sürümden eski sürümler gri](/guide/en/deploy_gitea_31_version_dialog.webp "Eski sürümler seçilemez")

1. Daha yeni bir sürüm varsa yanındaki **Güncelle** düğmesi doğrudan en son sürüme geçer. Sekme **Sürüme geç** adımlarını listeler ve bitince yeniden **çalışıyor** durumuna döner. Zaten en son sürümdeyseniz **Güncelle** düğmesi gri görünür.

## Kaldırma

**Gitea** sekmesinde **Kaldır** düğmesine tıklayın. Açılan iletişim kutusu depoların, Gitea hesaplarının ve veritabanının veri klasöründe kalacağını belirtir. Onaylamak için **Kaldır** düğmesine tıklayın.

![Gitea sekmesi, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_gitea_50_uninstall.webp "Kaldır düğmesine tıklayın")
![Kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_gitea_51_uninstall_dialog.webp "Onaylayın")

Yeniden kurduğunuzda eski depolar ve hesaplar kullanılmaya devam eder.

Kurulum başarısız olursa [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.
