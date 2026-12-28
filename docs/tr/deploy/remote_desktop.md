---
title: "Tek tıkla uzak masaüstü dağıtımı"
description: "Neutrino Hub, uzak masaüstünü tek tıkla Windows, macOS ya da Linux'ta kurar. Evdeki bilgisayarınızın ekranını telefonunuzdan ya da dizüstü bilgisayarınızdan görür ve kullanırsınız."
---

# Uzak masaüstü

Uzak masaüstü, bir makinenin ekranını telefonunuzda ya da başka bir bilgisayarda gösterir. Bu ekranı doğrudan kullanırsınız.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.5.0" />

RustDesk 1.5.5'i kullanır. Neutrino Hub, RustDesk'i hub'a katılan her makineye kurar. Bu yüzden indirilecek bir şey ve açılacak bir hesap yoktur. Önce panelde paylaşımı açın, sonra istemciden bağlanın.

## Desteklenen sistemler

| Sistem  | Mimari            | İlk Neutrino Hub sürümü | Notlar                                          |
| ------- | ----------------- | ----------------------- | ----------------------------------------------- |
| Linux   | amd64, arm64      | 0.5.0                   | Grafik masaüstü gerekir                         |
| Windows | amd64             | 0.5.0                   |                                                 |
| macOS   | Apple çipi, Intel | 0.5.0                   | RustDesk ilk seferde sistem izinleri gerektirir |

## Kurulum

Uzak masaüstü zaten kuruludur. Yalnızca paylaşımı açmanız gerekir:

1. Paneli tarayıcıda açın ve oturum açın.
1. Kenar çubuğunun alt yarısı hub'a katılan her makineyi listeler. Paylaşılacak makineyi seçin. Makinenin sayfası sağda açılır.
1. Makine sayfasındaki modül sekmelerinde **Uzak masaüstü** sekmesini açın. Bu sekme her zaman vardır, eklemeniz gerekmez.

   ![Modül listesi, Uzak masaüstü satırı kırmızı çerçeveli](/guide/en/deploy_remote_desktop_01_tab.webp)

1. **Bu makinenin masaüstünü paylaş** anahtarını açın.

   ![Uzak masaüstü sekmesi, masaüstü paylaşım anahtarı kırmızı çerçeveli](/guide/en/deploy_remote_desktop_02_switch.webp)

1. **Uzak masaüstünü uygula** düğmesine tıklayın. Değişiklik ancak bu adımda geçerli olur.

   ![Anahtar açık, Uzak masaüstünü uygula düğmesi kırmızı çerçeveli](/guide/en/deploy_remote_desktop_03_apply.webp)

Sekmede **çalışıyor** görününce paylaşım açıktır.

![Uzak masaüstü sekmesi çalışıyor](/guide/en/deploy_remote_desktop_04_running.webp)

Bir Mac bir adım daha gerektirir. Mac'in ekranında bir iletişim kutusu belirir ve Sistem Ayarları açılır. **Gizlilik ve Güvenlik** altında RustDesk için **Ekran Kaydı** ve **Erişilebilirlik** izinlerini açın. Bağlandıktan sonra görüntü siyahsa ya da fare yanıt vermiyorsa bu iki izin hâlâ kapalıdır.

Linux'ta RustDesk ekranı doğrudan grafik sürücüsü üzerinden okur. Wayland masaüstü de aynı şekilde çalışır, bu yüzden ekranın başındaki kimsenin bir şeye izin vermesi gerekmez.

## Kullanım

Başlamadan önce telefonunuzu ya da bilgisayarınızı hub'a ekleyin. Ayrıntılar için [Hub'a katılma](/tr/access/join) sayfasına bakın. **Uzak masaüstleri** izni varsayılan olarak açıktır.

1. İstemciyi açın ve **Uzak masaüstleri** sayfasını açın. Telefonda bu öğe alt çubukta **Masaüstleri** olarak görünür.
1. Paylaştığınız makineyi bulun ve satırındaki **Bağlan** düğmesine tıklayın.

   ![İstemcinin Uzak masaüstleri sayfası, Bağlan düğmesi kırmızı çerçeveli](/guide/en/deploy_remote_desktop_10_client_connect.webp)

İstemci parolayı hub'dan alır ve otomatik olarak doldurur.

Bilgisayarda masaüstü ayrı bir pencerede açılır ve istemcinin satırında **Görüntüleyici açık** görünür. Bu pencerede iki yönde dosya da aktarabilirsiniz. İşiniz bitince pencereyi kapatın, bağlantı sona erer.

![Satırda Görüntüleyici açık görünüyor](/guide/en/deploy_remote_desktop_11_client_open.webp)

Telefonda masaüstü tüm ekranı kaplar. Sağ üst köşedeki üç yuvarlak düğme sırasıyla **Klavye**, **Özel tuşlar** ve **Bağlantıyı kes** düğmeleridir. **Özel tuşlar**, telefon klavyesinde olmayan tuşları içerir, örneğin Esc, Ctrl ve ok tuşları. Kopyalama ve yapıştırma, telefon ile makine arasında iki yönde çalışır.

![Telefonda bir bilgisayar masaüstü](/guide/en/access_android_32_viewer.webp)

## Paylaşım

Uzak masaüstü için [Uygulama paylaşımı](/tr/share/web_share) bağlantı oluşturamaz. Uygulama paylaşımı yalnızca web sayfası olan uygulamalarda çalışır.

Başka birinin bu masaüstüne bağlanması için o kişi istemciyi kurup hub'a katılmalıdır. Ardından **İstemciler** sayfasında onun cihazı için **Uzak masaüstleri** iznini açın. Ayrıntılar için [İstemciler](/tr/hub/clients) sayfasına bakın. Diğer kişi masaüstünün tamamını kullanabilir. Bu izni yalnızca güvendiğiniz kişiler için açın.

## Riskler ve sınırlar

Bağlanan kişi, o anda ekranın başında oturum açmış hesabın masaüstünü görür. Bu hesabın yapabildiği her şeyi yapabilir.

Windows ve macOS'ta ekranın başında oturum açmış kimse yoksa istemcinin satırında **O makinenin ekranında oturum açmış kimse yok.** görünür ve bağlantı başarısız olur. Önce o bilgisayarda oturum açın, ardından **Bağlan** düğmesine tıklayın.

Linux'ta ekranın başında oturum açmış kimse yoksa oturum açma ekranına bağlanırsınız ve orada oturum açabilirsiniz. Wayland kullanan bir oturum açma ekranı, bağlı ve açık bir monitör ya da bilgisayara takılı bir HDMI sahte fişi (HDMI dummy plug) gerektirir. İkisi de yoksa RustDesk `Login screen using Wayland is not supported` iletisini gösterir. Bir monitör bağlayın ya da sahte fişi takın, ardından yeniden bağlanın.

Bu makinede kendi RustDesk'iniz çalışıyorsa paylaşımı açtığınızda durur, paylaşımı kapattığınızda yeniden başlar.

## Ayarlar

Paylaşım anahtarı dışında şu ayarlar varsayılan değerlerinde kalabilir:

| Ayar                                 | Yeri                                                                     | Amacı                                                                                                       |
| ------------------------------------ | ------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------- |
| **Bu makinenin masaüstünü paylaş**   | **Uzak masaüstü** sekmesi                                                | Paylaşımın ana anahtarı. Yeni katılan bir makinede varsayılan olarak kapalıdır                              |
| **Uzak masaüstü parolasını sıfırla** | **Uzak masaüstü** sekmesi                                                | Parolayı değiştirir ve bağlı herkesin bağlantısını keser. Bağlı olanlar yeniden **Bağlan** düğmesine tıklar |
| **Uzak masaüstü parolası**           | **Kimlik bilgileri** sayfasının **Hub tarafından oluşturulanlar** bölümü | İstemci onu otomatik olarak alır. Yalnızca RustDesk ile elle oturum açmak için gerekir                      |
| **Codec**, **Kalite**                | Telefonda satırdaki **Yapılandır**                                       | Görüntüyü sonraki bağlantıdan itibaren ayarlar                                                              |

![Kimlik bilgileri sayfası, Uzak masaüstü parolası satırı kırmızı çerçeveli](/guide/en/deploy_remote_desktop_06_credentials.webp)

Bu makinede AnyDesk ya da TeamViewer kuruluysa **Uzak masaüstü** sekmesi onun ID'sini ve bir **Gözetimsiz erişim parolasını ayarla** düğmesini de gösterir.

## Kaldırma

Uzak masaüstünün kaldırma düğmesi yoktur, çünkü RustDesk Neutrino Hub ile birlikte kurulur. Korunacak verisi de yoktur.

Artık kullanmıyorsanız **Bu makinenin masaüstünü paylaş** anahtarını kapatın ve **Uzak masaüstünü uygula** düğmesine tıklayın. Neutrino Hub ile gelen RustDesk durur ve özgün RustDesk'iniz geri gelir.

![Anahtar kapalı, Uzak masaüstünü uygula düğmesi kırmızı çerçeveli](/guide/en/deploy_remote_desktop_20_switch_off.webp)

Bağlanamıyorsanız [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.
