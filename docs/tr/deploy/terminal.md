---
title: "Tek tıkla terminal dağıtımı"
description: "Neutrino Hub, evdeki bilgisayarınızın terminalini Windows, macOS ya da Linux'ta telefonunuzda veya dizüstü bilgisayarınızda açar. Kalıcı açıkken komutlar çalışmaya devam eder."
---

# Terminal

Terminal, bir bilgisayarı komut yazarak kullandığınız penceredir. Onu telefonda da açabilirsiniz. **Kalıcı** açıkken komutlar, pencereyi kapattıktan sonra da çalışmaya devam eder.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.5.0" />

Terminal, Neutrino Hub ile birlikte hub'a katılan her makineye kurulur. Bu yüzden indirilecek bir şey yoktur.

## Desteklenen sistemler

| Sistem  | Mimari            | İlk Neutrino Hub sürümü | Varsayılan kabuk           |
| ------- | ----------------- | ----------------------- | -------------------------- |
| Linux   | amd64, arm64      | 0.5.0                   | Hesabın oturum açma kabuğu |
| Windows | amd64             | 0.5.0                   | PowerShell                 |
| macOS   | Apple çipi, Intel | 0.5.0                   | Hesabın oturum açma kabuğu |

## Birden çok hesap

Terminal, makinenin varsayılan hesabı olarak çalışır. Başka bir hesap için **Terminal** sekmesindeki **Etkin hesaplar** altında hesabı işaretleyin. Ardından **Terminal ayarlarını uygula** düğmesine tıklayın. Ayrıntılar için [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümüne bakın.

## Kurulum

Terminal zaten kuruludur. Makinenin varsayılan hesabı olduğunda terminal bu hesap olarak çalışır.

1. Paneli tarayıcıda açın ve oturum açın. Kenar çubuğunun alt yarısında terminali kullanacağınız makineyi seçin.
1. **Modül yapılandırması** alanındaki listede **Terminal** satırını seçin. Bu sekme her zaman vardır, eklemeniz gerekmez.

   ![Modül listesi, Terminal satırı kırmızı çerçeveli](/guide/en/deploy_terminal_01_tab.webp)

1. Sekmede **çalışıyor** görünür. **Etkin hesaplar** altında varsayılan hesap lab'ın yanında **hazır** görünür. Terminal kullanıma hazırdır.

   ![Etkin hesaplar alanı, lab seçili ve hazır görünüyor](/guide/en/deploy_terminal_02_default_row.webp)

## Kullanım

Başlamadan önce telefonunuzu ya da bilgisayarınızı hub'a ekleyin. Ayrıntılar için [Hub'a katılma](/tr/access/join) sayfasına bakın. Terminaller, istemcinin **Uygulamalar** sayfasından ayrı olarak **Terminaller** sayfasındadır.

1. İstemciyi açın ve **Terminaller** sayfasını açın. Üstteki listeden makinenizi seçin. Makinede birden çok etkin hesap varsa **Hesap** listesinden hesabı seçin. Ardından **Yeni terminal** düğmesine tıklayın. Parola girmeniz gerekmez.

   ![Terminaller sayfası, my-computer düğmesi kırmızı çerçeveli](/guide/en/deploy_terminal_10_client_pick.webp "my-computer düğmesine tıklayın")
   ![Makine seçili, Yeni terminal düğmesi kırmızı çerçeveli](/guide/en/deploy_terminal_11_client_new.webp "Yeni terminal düğmesine tıklayın")

1. Altında, bu hesapla oturum açmış bir terminal açılır ve hemen komut yazabilirsiniz. Terminalin altındaki iki anahtar **Kalıcı** ve **Paylaşılan** anahtarlarıdır. **Kalıcı** açıkken oturum ve komutları, pencereyi kapattıktan ya da ağ bağlantısı koptuktan sonra da çalışır. Telefonunuzda devam edebilirsiniz. **Paylaşılan** açıkken bu makine için **Terminaller** izni olan her istemci oturuma bağlanabilir.

   ![Açık bir terminal, Kalıcı anahtarı kırmızı çerçeveli](/guide/en/deploy_terminal_12_client_shell.webp "Kalıcı anahtarını açın")
   ![Kalıcı açık, kapatma düğmesi kırmızı çerçeveli](/guide/en/deploy_terminal_13_client_persistent.webp "Bitirmek için × düğmesine tıklayın")

1. İşiniz bitince oturumu bitirmek için sekmedeki **×** düğmesine tıklayın. Kalıcı ya da paylaşılan bir oturum ancak **×** düğmesine iki kez tıkladıktan sonra biter.

Telefonda terminalin altında ek bir tuş satırı bulunur, örneğin Esc, Tab, Ctrl ve ok tuşları. Bu satır, telefon klavyesinde olmayan her tuşu içerir.

![Telefonda bir terminal, altında tuş satırı](/guide/en/access_android_23_terminal_keys.webp)

Terminali komut satırından da kullanabilirsiniz, örneğin tek bir komut çalıştırıp hemen dönmek için. Ayrıntılar için [nclient komutları](/tr/reference/nclient) sayfasına bakın.

### Kullanılan terminalleri panelde görme

Panelin **Hizmetler** sayfasındaki **Terminaller** bölümü, çevrimiçi her makinede çalışan terminal oturumlarını listeler. Her satır oturumun başlığını, hesabını ve makinesini, kimin ve ne zaman açtığını gösterir. Bağlı pencere sayısı ile **kalıcı** ve **paylaşılan** işaretleri de satırda görünür. Bir pencere bağlıyken satırın başındaki nokta yeşildir. Bölüm yalnızca görüntüleme içindir. Bir oturumu istemciden bitirirsiniz.

![Hizmetler sayfasının Terminaller bölümü, kalıcı bir oturumun satırı kırmızıyla işaretli](/guide/en/deploy_terminal_30_services_panel.webp)

### Terminal bağlantısı koptuğunda görünen iletiler

Bir terminalin bağlantısı koptuğunda terminal tek satırlık bir ileti gösterir. Masaüstü istemcisi, Android ve iOS aynı iletileri gösterir:

| Durum                                                        | Sıradan terminal                                                  | **Kalıcı** ya da **Paylaşılan** açık terminal                                                                    |
| ------------------------------------------------------------ | ----------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| Ağ bağlantısı kopar                                          | **Bağlantı koptu ve bu terminal sona erdi.**                      | **Bağlantı koptu; hub bekleniyor**. Yeniden bağlandıktan sonra istemci özgün kabuğa yeniden bağlanır             |
| Bu cihazı panelde devre dışı bıraktınız                      | **Hub bu istemciyi devre dışı bıraktı ve bu terminal sona erdi.** | **Bağlantı koptu; hub bekleniyor**. Cihazı yeniden etkinleştirdikten sonra istemci özgün kabuğa yeniden bağlanır |
| Hub'da bu cihazın kaydı yoktur, örneğin cihaz silindiği için | **Hub'da bu istemcinin kaydı yok ve bu terminal sona erdi.**      | **Hub'da bu istemcinin kaydı yok; bu terminal kendi makinesinde hâlâ çalışıyor.**                                |

## Paylaşım

Terminal için [Uygulama paylaşımı](/tr/share/web_share) bağlantı oluşturamaz ve **Hizmetler** sayfası onu listelemez.

Diğer istemcilerin bu oturumu görmesi için **Paylaşılan** anahtarını açın. Birinin terminali tarayıcıda kullanması için bunun yerine [VSCodium](/tr/deploy/vs_codium) ya da [VS Code](/tr/deploy/vscode) paylaşın. İkisi de bu hesabın terminalini içerir.

## Riskler ve sınırlar

Terminalde bu hesabın yapabildiği her şeyi yapabilirsiniz. Bu yüzden **Terminaller** iznini yalnızca güvendiğiniz cihazlara verin. Ayrıntılar için [İstemciler](/tr/hub/clients) sayfasına bakın.

Terminal etkin hesap olarak çalışır. Root olarak, Windows'ta da SYSTEM olarak çalışmaz.

Ajan yeniden başladığında ya da yükseltildiğinde, kalıcı oturumlar dâhil her oturum sona erer.

## Ayarlar

Şu ayarlar varsayılan değerlerinde kalabilir:

| Ayar               | Yeri                                              | Amacı                                                                  |
| ------------------ | ------------------------------------------------- | ---------------------------------------------------------------------- |
| **Etkin hesaplar** | **Terminal** sekmesi                              | Terminal açabilen hesaplar. İlki varsayılan hesaptır                   |
| **Kabuk**          | **Kullanılabilir hesaplar** altındaki hesap formu | Boşsa hesabın oturum açma kabuğu, Windows'ta ise PowerShell kullanılır |

Değiştirilen bir ayar yalnızca sonradan açılan terminallere uygulanır. Açık terminaller kendi ayarlarını korur.

## Kaldırma

Terminal kaldırılamaz ve korunacak verisi yoktur. Varsayılan hesap her zaman etkin kalır. Başka bir hesabın terminalinin kullanılmasını engellemek için o hesabın seçimini kaldırın, ardından **Terminal ayarlarını uygula** düğmesine tıklayın.

Terminal açamıyorsanız [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.
