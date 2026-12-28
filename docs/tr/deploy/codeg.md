---
title: "Tek tıkla Codeg dağıtımı"
description: "Neutrino Hub, Codeg'i Windows, macOS ya da Linux'a tek tıkla dağıtır. Claude Code, Codex ve OpenCode'u tek bir web sayfasında kullanırsınız ve telefonunuzdan devam edersiniz."
---

# Codeg

Codeg bir AI kodlama çalışma alanıdır. Claude Code, Codex, OpenCode ve Gemini'yi aynı web sayfasında kullanabilir, konuşmaya başka bir cihazdan devam edebilirsiniz.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.5.1" />

Her hesap için bir örnek çalışır. Yalnızca Claude Code kullanıyorsanız ve daha sade bir sayfa istiyorsanız bunun yerine [CloudCLI](/tr/deploy/cloudcli) kullanabilirsiniz.

## Desteklenen sistemler

| Sistem  | Mimari            | İlk Neutrino Hub sürümü |
| ------- | ----------------- | ----------------------- |
| Linux   | amd64, arm64      | 0.5.1                   |
| Windows | amd64             | 0.5.1                   |
| macOS   | Apple çipi, Intel | 0.5.1                   |

## Birden çok hesap

Codeg makinenin varsayılan hesabıyla çalışır, bu yüzden kurulum sırasında hesap seçmeniz gerekmez. Başka bir hesap için **Yapılandır** düğmesine tıklayın ve **Etkin hesaplar** altında hesabı işaretleyin. Ardından **Codeg'i uygula** düğmesine tıklayın. Ayrıntılar için [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümüne bakın.

## Kurulum

Codeg, hesabınıza kurulu AI araçlarını kullanır. Bu araçlar ayrı programlardır. Başlamadan önce istediğiniz araçları bu makineye kendi hesabınızla kurun ve her birinde oturum açın. Bu araçların bazıları için hazır modüller vardır: [Claude Code](/tr/deploy/claude_code), [Codex](/tr/deploy/codex), [OpenCode](/tr/deploy/opencode) ve [Gemini CLI](/tr/deploy/gemini_cli).

Codeg, OpenCode modülünün kurduğu OpenCode'u çalıştırır ve ikisi aynı oturumları paylaşır. Bu yüzden Codeg içinde OpenCode kurmanız ya da yükseltmeniz gerekmez. Codeg OpenCode'un çok eski olduğunu bildirirse bu, eski bir Codeg sürümünün kendi kurduğu kopyadır. Onu Codeg'in ayarlarında yükseltebilirsiniz; yükseltilen kopya aynı oturumları okur.

1. Paneli bir tarayıcıda açın ve oturum açın. Sol kenar çubuğunun alt bölümünde uygulamayı kuracağınız makineyi seçin.
1. **Modül yapılandırması** alanında **+ Modül ekle** düğmesine tıklayın. Açılan iletişim kutusunda **Codeg** kartını seçin. Kart vurgulanınca **Kapat** düğmesine tıklayın.

   ![Modül listesi, Modül ekle düğmesi kırmızıyla işaretli](/guide/en/deploy_codeg_01_add_module.webp "+ Modül ekle düğmesine tıklayın")
   ![Modül ekle iletişim kutusu, Codeg kartı kırmızıyla işaretli](/guide/en/deploy_codeg_02_catalog.webp "Codeg kartını seçin")
   ![Codeg kartı vurgulanmış, Kapat düğmesi kırmızıyla işaretli](/guide/en/deploy_codeg_03_catalog_ticked.webp "Kapat düğmesine tıklayın")

1. İletişim kutusu kapandıktan sonra soldaki listede **Codeg** satırını seçin; sağda modülün sekmesi açılır. **Yükle** düğmesine tıklayın.

   ![Modül listesi, Codeg satırı kırmızıyla işaretli](/guide/en/deploy_codeg_04_tab.webp "Codeg satırına tıklayın")
   ![Codeg sekmesinde kurulu değil durumu görünüyor, Yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_codeg_05_install.webp "Yükle düğmesine tıklayın")

1. Sekme her adımı listeler. Önce Codeg'in sunucu tarafı, ardından birlikte gelen Node.js kurulur. Sekmede **kurulu** görününce **Başlat** düğmesine tıklayın.

   ![Sekmede yükleniyor durumu görünüyor, altında her adım listeleniyor](/guide/en/deploy_codeg_06_installing.webp "Yükleniyor")
   ![Sekmede kurulu durumu görünüyor, Başlat düğmesi kırmızıyla işaretli](/guide/en/deploy_codeg_07_installed.webp "Başlat düğmesine tıklayın")

1. Sekmede **çalışıyor** göründüğünde kurulum tamamlanmıştır.

   ![Sekmede çalışıyor durumu görünüyor](/guide/en/deploy_codeg_17_running.webp)

## Kullanım

Başlamadan önce telefonunuzu veya bilgisayarınızı hub'a katın. Ayrıntılar için [Hub'a katılma](/tr/access/join) sayfasına bakın.

İstemcide **Uygulamalar** sayfasını açın ve **Codeg (lab)** satırını bulun; parantez içindeki ad hesabın adıdır. **Kullan** düğmesine tıklayın; satırda **Yapılandır**, **Aç** ve **Durdur** düğmeleri görünür. **Aç** düğmesine tıklayın.

![İstemcinin Uygulamalar sayfası, Kullan düğmesi kırmızıyla işaretli](/guide/en/deploy_codeg_40_client_use.webp "Kullan düğmesine tıklayın")
![Satırda yerel bir adres var, Aç düğmesi kırmızıyla işaretli](/guide/en/deploy_codeg_41_client_open.webp "Aç düğmesine tıklayın")

Tarayıcı doğrudan çalışma alanını açar. Parola girmeniz gerekmez. Codeg'in oturum açma sayfasını görürseniz istemciye dönüp **Aç** düğmesine yeniden tıklayın.

Bir aracı ilk kez kullanmadan önce onun bağdaştırıcısını kurmanız gerekir. Codeg araçlarla bağdaştırıcılar üzerinden iletişim kurar. Bağdaştırıcı, hesabınıza kurduğunuz araçtan ayrı bir programdır.

1. Çalışma alanının ortasında, bu aracın bağdaştırıcısının henüz kurulmadığını bildiren kırmızı bir satır vardır. Bu satıra tıklayın. Yeni bir sekmede **Settings** altındaki **Agents** sayfası açılır. Solda her araç listelenir.

   ![Çalışma alanı, bağdaştırıcının kurulmadığını bildiren kırmızı yazı kırmızıyla işaretli](/guide/en/deploy_codeg_20_workspace.webp "Kırmızı yazıya tıklayın")
   ![Settings sayfasındaki araç listesi](/guide/en/deploy_codeg_21_agents_settings.webp "Agents sayfası")

1. **Version Status** altındaki **Install** düğmesine tıklayın. Bağdaştırıcı npm'in resmî kaynağından indirilir; bu genellikle bir dakikadan kısa sürer. Ayarlar sayfası yalnızca HTTP 502 gösterirse sayfayı yenileyin.

   ![Aracın ayrıntıları, Install düğmesi kırmızıyla işaretli](/guide/en/deploy_codeg_22_agent_install.webp)

Çalışma alanına dönün ve giriş kutusunun üstünden bir araç seçin. Yapmasını istediğiniz işi yazın ve gönder düğmesine tıklayın. Projenizi seçmek için soldaki **Open Folder** düğmesine tıklayın.

İşiniz bitince istemciye dönün ve **Durdur** düğmesine tıklayın. Telefonda adımlar aynıdır: **Uygulamalar** sayfasında **Kullan** düğmesine, ardından **Aç** düğmesine dokunun.

![Telefonda Codeg çalışma alanı](/guide/en/deploy_codeg_60_phone.webp)

## Paylaşım

Codeg için [Uygulama paylaşımı](/tr/share/web_share) ile bir bağlantı oluşturabilirsiniz. Ziyaretçi bağlantıyı bir tarayıcıda açar.

1. Panelin sol kenar çubuğunda **Hizmetler** öğesine tıklayın. **Codeg (lab)** satırını bulun ve **Paylaş** düğmesine tıklayın.

   ![Hizmetler sayfası, Codeg (lab) satırının Paylaş düğmesi kırmızıyla işaretli](/guide/en/deploy_codeg_12_services_share.webp)

1. Açılan iletişim kutusunda **Ad** alanına bağlantıyı tanımanıza yardımcı olacak bir ad girin; bu adı yalnızca siz görürsünüz. Alttaki sarı uyarı, ziyaretçinin bu uygulamayı bu hesabın kimliğiyle kullanacağını belirtir. **Geçerlilik** varsayılan olarak 7 gündür ve başka bir seçenek seçebilirsiniz. Ardından **Bağlantı oluştur** düğmesine tıklayın.

   ![Paylaşım iletişim kutusu, Ad alanı kırmızıyla işaretli](/guide/en/deploy_codeg_13_share_dialog.webp "Ad girin")
   ![Doldurulmuş paylaşım iletişim kutusu, Bağlantı oluştur düğmesi kırmızıyla işaretli](/guide/en/deploy_codeg_14_share_generate.webp "Bağlantı oluştur düğmesine tıklayın")

1. Hemen **Kopyala** düğmesine tıklayın ve bağlantıyı ziyaretçiye gönderin. Ardından iletişim kutusunu kapatmak için **Bitti** düğmesine tıklayın. İletişim kutusu kapandıktan sonra panel bu bağlantıyı artık göstermez.

   ![Paylaşım iletişim kutusu bağlantıyı ve QR kodunu gösteriyor, bağlantı satırı kırmızıyla işaretli](/guide/en/deploy_codeg_15_share_link.webp "Kopyala düğmesine tıklayın")

Ziyaretçi bağlantıyı açınca oturum açmadan doğrudan çalışma alanına girer. Sizinle aynı hesabı ve aynı AI kotasını kullanır.

![Ziyaretçinin tarayıcısında Codeg çalışma alanı açık](/guide/en/deploy_codeg_16_visitor.webp)

## Riskler ve sınırlar

Oturumdaki araçlar bu hesabın kimliğiyle çalışır. Hesabın dosyalarını okuyup yazabilir ve komut çalıştırabilirler. Ziyaretçi de aynı şeyleri yapabilir. Bu yüzden bağlantıyı yalnızca güvendiğiniz kişilere gönderin.

Açık her oturum yaklaşık 300 MB bellek kullanır. Codeg bu belleği sayfayı kapattıktan birkaç dakika sonra serbest bırakır.

Araçların çalışması için bir AI hizmetine bağlanmaları gerekir. Bu hesapta kendiniz oturum açabilirsiniz. Ya da bu hesabı düzenleyip **AI araçları hub'ın ağ geçidini kullanır** alanında **Claude Code** ve **Codex** satırlarını açabilirsiniz. Bu durumda Codeg'deki bu iki aracın oturumları AI ağ geçidini kullanır.

Codeg'in kendi **Model Providers** ayarı da aynı dosyalara yazar. Bu iki satır açıkken satırların ayarı geçerlidir.

Çalışma alanının sağ alt köşesinde yeni bir sürüm olduğu bildirilebilir. Sürümü panel yönetir. Sürümü değiştirmek için paneldeki **Güncelle** düğmesine tıklayın. Sürüm Codeg'in içinden değiştirilemez.

## Ayarlar

Etkin hesaplar dışında şu ayarlar varsayılan değerlerinde kalabilir:

| Ayar                                                                               | Yeri                                              | İşlevi                                                                        |
| ---------------------------------------------------------------------------------- | ------------------------------------------------- | ----------------------------------------------------------------------------- |
| **Etkin hesaplar**                                                                 | Sekmedeki **Yapılandır**                          | İşaretli her hesap bir örnek çalıştırır                                       |
| **Güncelle**, **Başka bir sürüm yükle…**                                           | Sekmedeki durumun altında                         | Sürümü değiştirir; adımlar tablonun altındadır                                |
| **AI araçları hub'ın ağ geçidini kullanır** altındaki **Claude Code** ve **Codex** | **Kullanılabilir hesaplar** altındaki hesap formu | Claude Code ve Codex oturumları [AI ağ geçidini](/tr/hub/ai_gateway) kullanır |

Sekmedeki sürüm satırı geçerli sürümü ve yayıncının en yeni sürümünü gösterir. Sürümü değiştirmek için:

1. **Başka bir sürüm yükle…** düğmesine tıklayın. İletişim kutusunda yeni sürümler üstte listelenir: **test edildi** test edilmiş sürümü, **test edilmedi** daha yeni bir sürümü, onay işareti de kurulu sürümü gösterir. İstediğiniz sürüme tıklayın.

   ![Sürüm satırı, Başka bir sürüm yükle düğmesi kırmızıyla işaretli](/guide/en/deploy_codeg_30_version_button.webp "Başka bir sürüm yükle düğmesine tıklayın")
   ![Sürüm listesi, bir sürüm kırmızıyla işaretli](/guide/en/deploy_codeg_31_version_dialog.webp "Bir sürüme tıklayın")

1. İletişim kutusu kapandıktan sonra sekme sürümü değiştirmeye başlar. Sekmede yeniden **çalışıyor** göründüğünde sürüm satırı yeni sürümü gösterir.

   ![Sekmede yükleniyor durumu görünüyor, ilk adım sürüme geçiş](/guide/en/deploy_codeg_32_version_switching.webp "Geçiliyor")
   ![Sürüm satırı yeni sürümü gösteriyor, Güncelle düğmesi kırmızıyla işaretli](/guide/en/deploy_codeg_33_version_older.webp "Geçiş tamamlandı")

Test edilmiş sürüme dönmek için iletişim kutusunun en üstündeki **Test edilen sürümü izle** seçeneğine tıklayın.

## Kaldırma

**Codeg** sekmesinde **Kaldır** düğmesine tıklayın. İletişim kutusu her hesabın verilerinin hangi klasörde kaldığını belirtir. Veritabanı, yüklenen dosyalar ve Codeg'in kurduğu araçlar orada bulunur. Onaylamak için **Kaldır** düğmesine tıklayın.

![Codeg sekmesi, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_codeg_50_uninstall.webp "Kaldır düğmesine tıklayın")
![Kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_codeg_51_uninstall_dialog.webp "Onaylayın")

Codeg'i kullanamıyorsanız [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.
