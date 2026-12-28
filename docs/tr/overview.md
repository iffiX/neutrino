---
description: "Neutrino Hub, dış erişim yönlendirmesi sunan bir tek tıkla dağıtım panelidir. Uygulamaları kendi Windows, macOS veya Linux bilgisayarınıza dağıtın ve her yerden açın."
---

# Neutrino Hub nedir

Neutrino Hub, açık kaynaklı ve kendi sunucunuzda barındırılan bir uygulama dağıtım paneli ve dış erişim yönlendiricisidir. Onu kendi Windows, macOS veya Linux bilgisayarınıza kurarsınız. Alan adına ya da ek bir sunucuya gerek yoktur.

Web panelinde uygulamaları hub'a katılmış makinelere dağıtırsınız. Sonra bu uygulamaları telefondan, başka bir bilgisayardan ya da tarayıcıdan kullanırsınız.

Hub bir web paneli sunar ve varsayılan olarak 8443 olan bir bağlantı portunu dinler. Hub'a katılan her makinede, uygulamaları kuran ve çalıştıran bir ajan çalışır. Telefonunuza ve bilgisayarınıza istemciyi kurduğunuzda istemcinin tüm bağlantıları bu porttan geçer. Bağlantılar Noise protokolüyle şifrelenir ve hub onları izinlere göre uygulamaya iletir.

![Makine sayfasındaki uygulama listesi](/guide/en/overview_01_machine.webp "Panel: uygulamaları dağıtın ve yönetin")
![Telefondaki Uygulamalar sayfası](/guide/en/access_android_11_use.webp "Telefon: bu uygulamaları açın")

Bir bağlantının adımları için [Nasıl çalışır](/tr/how_it_works) sayfasına bakın. Koruma düzenekleri için [Güvenlik modeli](/tr/share/security) sayfasına bakın.

## Çözdüğü sorun

Geliştirme araçları, makale düzenleyicileri ve not uygulamaları genellikle tek bir bilgisayarda çalışır. Bunları telefondan kullanmaya devam etmek ya da başkalarıyla paylaşmak için genellikle bir çalışma ortamı kurmanız ve port açmanız gerekir. Alan adı ve sunucu satın almanız, güvenliği de kendiniz üstlenmeniz gerekir.

Neutrino Hub bu işleri tek bir panelden yapar: uygulamaları dağıtır, telefonu bir kod taramasıyla bağlar ve bir uygulamayı bağlantıyla paylaşır. Cihazlar sizin oluşturduğunuz tek kullanımlık bağlantılarla katılır, bu yüzden bir hesap sistemi ya da çoklu oturum açma kurmanız gerekmez. Cihazlar ve ziyaretçiler yalnızca sizin hub'ınıza bağlanır; Neutrino Hub herkese açık bir sunucu çalıştırmaz.

## Temel kavramlar

| Kavram             | Nedir                                                                                                                                                                                                                        |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Hub                | Bilgisayarınıza kurulan ana program. Paneli çalıştırır, kimlik bilgilerini saklar, izinleri denetler ve her bağlantıyı iletir. Hub'ın kurulu olduğu bilgisayar aynı zamanda ilk makinedir.                                   |
| Makine             | Hub'a katılmış bir bilgisayar. Makinede bir ajan çalışır. Ajan hub'a bağlantıyı kendisi başlatır, bu yüzden bu bilgisayarın ajan için port açması gerekmez.                                                                  |
| Uygulama           | Bir makineye dağıtılmış yazılım. Panel buna modül der. Katalogdan tek adımda kurulan bir uygulama olabileceği gibi sizin bildirdiğiniz bir hizmet ya da konteyner de olabilir.                                               |
| İstemci            | Hub'a bağlanmak için kullandığınız program: masaüstü istemcisi (Windows, macOS, Linux) ve telefon uygulaması (Android, iOS). Kullanma izniniz olan uygulamaları listeler ve her birine ileten yerel bir adres açar.          |
| Dış erişim yolu    | Aynı yerel ağda olmadığınızda hub'a bağlanma yolu. Toplam 11 yol vardır: üç sanal ağ, dört frp yolu, SSH rölesi, Doğrudan, DDNS ve Cloudflare Tunnel. Birkaçını aynı anda açabilirsiniz. İstemci ilk bağlanan yolu kullanır. |
| Uygulama paylaşımı | Bir web uygulamasını bağlantıyla başka biriyle paylaşma özelliği. Karşı taraf bağlantıyı tarayıcıda açar ve hiçbir yazılım kurmaz.                                                                                           |

## Sorumluluk paylaşımı

| Neutrino Hub'ın işi                                                                | Sizin işiniz                                                                                 |
| ---------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| Uygulamaları indirmek, sağlama toplamlarını doğrulamak, kurmak ve çalıştırmak      | Sürekli açık kalabilen bir bilgisayar hazırlamak                                             |
| Her bağlantıyı şifrelemek ve izinlere göre geçirmek                                | Katılma bağlantılarını ve paylaşım bağlantılarını kime göndereceğinize karar vermek          |
| Panelde her uygulamanın durumunu ve günlüklerini göstermek                         | Kasa parola ifadesini güvende tutmak ve düzenli olarak yedek indirmek                        |
| Hızlı ve kararlı indirme kaynaklarını ve bağlantı yollarını otomatik olarak seçmek | Bir dış erişim yolu seçmek ve gereken hesabı, VPS'i ya da yönlendirici ayarlarını hazırlamak |
| Paylaşımın süresi dolduğunda ya da iptal edildiğinde bağlantıyı kesmek             | Uygulamaların kendi hesaplarını, verilerini ve sürümlerini yönetmek                          |

## İlgili sayfalar

| Yapmak istediğiniz                                                              | Sayfa                                               |
| ------------------------------------------------------------------------------- | --------------------------------------------------- |
| Başlamak                                                                        | [Hızlı başlangıç](/tr/quick-start)                  |
| Bağlantının nasıl kurulduğunu öğrenmek                                          | [Nasıl çalışır](/tr/how_it_works)                   |
| Koruma düzeneklerini öğrenmek                                                   | [Güvenlik modeli](/tr/share/security)               |
| Verilerin nerede saklandığını ve hub'ın hangi dış adreslere bağlandığını görmek | [Veriler ve dış bağlantılar](/tr/hub/what_it_holds) |
| 1Panel, Tailscale gibi araçlarla karşılaştırmak                                 | [Diğer araçlarla karşılaştırma](/tr/compare)        |
| 0.5 sürümünden yükseltmek                                                       | [0.5 sürümünden yükseltme](/tr/hub/upgrade)         |
