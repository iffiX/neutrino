---
description: "Neutrino Hub, seçtiğiniz cihazların ve sitelerin trafiğini kurallara göre çıkış düğümünüze gönderir. Diğer trafik ev bağlantınızdan gider."
---

# Proxy

Proxy, seçilen cihazların ve hedeflerin trafiğini kurallara göre bir çıkış düğümüne gönderen özelliktir. Diğer trafik bu bilgisayarın kendi bağlantısından gider.

<Facts systems="Linux,Windows,macOS" editions="国际版" since="0.1.0" />

Çin sürümünde bu özellik yoktur. Dışarıdan erişim proxy olmadan çalışır. Ayrıntılar için [Dış erişim yolu seçme](/tr/access/ways_in) sayfasına bakın. Hub çıkış düğümü içermez, bu yüzden çıkış düğümünü kendiniz edinirsiniz.

## Çıkış ekleme

1. Panelin kenar çubuğunda **Proxy** sayfasını açın. **Düğüm ekle** düğmesine tıklayın.

   ![Proxy sayfası, kenar çubuğundaki Proxy işaretli](/guide/en/hub_proxy_01_page.webp "Proxy sayfasını açın")
   ![Çıkış ekleyen düğme işaretli](/guide/en/hub_proxy_02_add_button.webp "Çıkış ekleyen düğmeye tıklayın")

1. Sağlayıcınızın verdiği bağlantıyı **Paylaşım bağlantısı** alanına olduğu gibi yapıştırın. Bağlantı `ss://` veya `vless://` ile başlar. Ardından **Ekle** düğmesine tıklayın.

   ![Paylaşım bağlantısı yapıştırılmış, Ekle düğmesi işaretli](/guide/en/hub_proxy_03_add_form.webp)

1. Yeni bir kart görünür. Kart ancak **Düğümleri uygula** düğmesine tıkladığınızda yüklenir ve geçerli olur. Sarı uyarı, bu işlemin proxy'yi yeniden başlattığını ve proxy üzerinden giden tüm bağlantıları kestiğini belirtir.

   Ardından hub her çıkışı otomatik olarak ölçer. Her kartta bir **bağlantı** süresi, bir **istek** süresi, bir puan ve bir yanıt oranı görünür. En yüksek puanlı çıkış **geçerli çıkış** olarak işaretlenir ve trafik bu çıkıştan gider. Hemen test etmek için karttaki **Test et** düğmesine ya da üstteki **Tümünü test et** düğmesine tıklayın.

   ![Yeni kart ve sarı uyarı, uygulama düğmesi işaretli](/guide/en/hub_proxy_04_card.webp "Bu kartı yükleyin")
   ![geçerli çıkış olarak işaretlenmiş bir kart](/guide/en/hub_proxy_09_card_selected.webp "En yüksek puanlı çıkış geçerli çıkış olarak işaretlenir")

**Yoklama URL'si (probe URL)**, **Referans URL'si (reference URL)** ve **Yoklama aralığı (sn)** alanlarını genellikle olduğu gibi bırakabilirsiniz.

## Proxy'yi kullanan trafiği seçme

**Yönlendirme** bölümündeki anahtarlar, hangi trafiğin bir çıkıştan gideceğini belirler. Hub bir proxy portu açmaz. Bu yüzden cihazlara ve programlara girilecek bir proxy adresi yoktur. Aynı nedenle yalnızca tek bir programı çıkışa gönderemezsiniz.

![Proxy sayfasının Yönlendirme bölümü, anahtarlar üstte](/guide/en/hub_proxy_05_route_switches.webp)

| Anahtar                                                    | Kapsadığı trafik                                                                                                                         |
| ---------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| **Yerel ağ trafiğini proxy üzerinden gönder**              | Hub'ın hizmet verdiği ağlardaki cihazlar. Sunucu modunda bu anahtar yoktur                                                               |
| **Neutrino Hub'ın kendi trafiğini proxy üzerinden gönder** | Hub'ın kendi bilgisayarı. Bilgisayarın güncellemeleri ve yazılım kurulumları da çıkıştan gider. Çıkış kullanılamadığında bunlar da durur |

Sanal ağ içindeki trafik çıkıştan gitmez. İstemciler hub'a ve alt ağ rotalarına sanal ağ üzerinden bağlanır. Bir değişiklikten sonra bölümün altındaki **Yönlendirmeyi uygula** düğmesine tıklayın.

## Doğrudan hedefleri ayarlama

**GeoIP ile bölünmüş yönlendirme** açıkken doğrudan listelerinden birine uyan hedeflere doğrudan bağlanılır. Diğer hedeflere çıkış üzerinden gidilir. Eşleştirmenin kullandığı iki veri dosyasını güncellemek için **Geodata'yı güncelle** düğmesine tıklayın.

![Proxy sayfasının GeoIP ile bölünmüş yönlendirme alanı, Geodata'yı güncelle düğmesi işaretli](/guide/en/hub_proxy_06_geoip.webp)

Şu listeleri düzenleyebilirsiniz. Her satıra bir kural yazılır. Giriş kutusuna bir kural yazın ve yanındaki **Ekle** düğmesine tıklayın.

- **Doğrudan alan adları** listesine `geosite:cn`, `domain:example.com` ve `keyword:baidu` gibi kurallar yazılır.
- **Doğrudan IP'ler** listesine `geoip:cn`, `geoip:private` ve `10.0.0.0/8` gibi kurallar yazılır.
- **Uzak çözümleyiciler (proxy'den geçen adlar)** listesinde en az bir satır olmalıdır.
- **Doğrudan çözümleyiciler (proxy'yi atlayan adlar)** boşken **Ağ** sayfasının çözümleyicileri kullanılır.

Listeleri kaydetmek için **Yönlendirmeyi uygula** düğmesine tıklayın.

![Bir kural yazılmış, Ekle düğmesi işaretli](/guide/en/hub_proxy_10_lists.webp "Kuralı yazın ve Ekle düğmesine tıklayın")
![Yönlendirme bölümünün altı, Yönlendirmeyi uygula düğmesi işaretli](/guide/en/hub_proxy_07_route_apply.webp "Bir değişiklikten sonra Yönlendirmeyi uygula düğmesine tıklayın")

## Tüm çıkışlar çalışmadığında

Varsayılan olarak tüm çıkışlara bağlanılamadığında proxy'ye giden trafiğin tamamı başarısız olur. Yerel ağdaki alan adı çözümlemeleri de başarısız olur. Panelin durum çubuğu sarıya döner ve **çıkış çalışmıyor, kesildi** gösterir.

Bu trafiği bunun yerine bu bilgisayarın kendi bağlantısına göndermek için **Yönlendirme** bölümündeki **Hiçbir çıkış düğümü yanıt vermediğinde trafiği doğrudan çıkar** anahtarını açın. Ardından **Yönlendirmeyi uygula** düğmesine tıklayın. Trafik bundan sonra hedeflerine bu bilgisayarın kendi adresinden gider ve durum çubuğu **çıkış çalışmıyor, doğrudan gidiyor** gösterir.

Trafik varken hub çıkışların çalışmadığını Linux ve macOS'ta yaklaşık 5 saniyede, Windows'ta yaklaşık 30 saniyede fark eder. Trafik yokken bu en fazla bir rutin yoklama turu, yani 60 saniye sürer.

![Proxy sayfasının Yönlendirme bölümü, doğrudan çıkış anahtarı işaretli](/guide/en/hub_proxy_11_fallback.webp)

## Proxy'yi doğrulama

Trafiği proxy'den giden bir cihazda şu komutu çalıştırın. Komut çıkışın adresini yazdırırsa proxy çalışıyordur.

```bash
curl ifconfig.me
```
