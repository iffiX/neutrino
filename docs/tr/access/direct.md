---
description: "Neutrino Hub, hattınızın genel bir adresi olduğunda telefonları ve dizüstü bilgisayarları hub'ınıza doğrudan bağlar. Üçüncü taraf sunucu ve hesap gerekmez."
---

# Doğrudan

Doğrudan, cihazların hub'a genel bir adres üzerinden bağlandığı dış erişim yoludur. Bağlantılar üçüncü taraf bir sunucu ve hesap olmadan doğrudan hub'a gider. İnternet bağlantınızın genel bir adresi varsa Doğrudan yolunu kullanabilirsiniz.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.5.2" />

## Genel adresi kontrol etme

Yönlendiricinin yönetim sayfasını açın ve gösterdiği WAN adresine bakın. Ardından adresinizi gösteren bir web sitesinde adresinizi sorgulayın. İki adres aynıysa genel bir adresiniz vardır.

İki adres farklıysa veya WAN adresi `100.64` ile `100.127` arasında bir değerle başlıyorsa genel bir adresiniz yoktur. Bu durumda başka bir yol seçin ([Dış erişim yolu seçme](/tr/access/ways_in) sayfasına bakın).

Doğrudan şu durumlarda da çalışır:

- Bu bilgisayarın genel bir IPv6 adresi vardır. Port yönlendirme kurmanız gerekmez. Doğrudan'ı açtıktan sonra hub bu adresi istemcilerin adres listesine ekler.
- Cihazlar bu bilgisayara doğrudan bağlanabilir, örneğin aynı kampüs ağının başka bir alt ağından.

## Doğrudan'ı açma

1. Yönlendiricinin yönetim sayfasında bir dış portu bu bilgisayarın bağlantı portuna yönlendirin. Bağlantı portu, panelin **Ağ** sayfasındaki **Portlar** bölümünde görünür. Varsayılan değeri 8443'tür.

   Menüler yönlendiriciye göre değişir. Bu özellik genellikle "Port yönlendirme" veya "Sanal sunucu" adını taşır. Bilgisayarın kendisinin genel bir adresi varsa bu adımı atlayın.

   ![Dış ağlardaki istemciler ve ziyaretçiler yönlendiricinin genel adresine ve 8443 portuna bağlanır, yönlendirici bunu hub'ın çalıştığı bilgisayarın 8443 numaralı bağlantı portuna yönlendirir](/guide/zh/access_direct_port_forward.svg)

1. Panelin sol kenar çubuğunda **Dış erişim** sayfasını açın. Sayfada **Doğrudan** kartı yoksa **Dış erişim ekle** düğmesine tıklayın, **Doğrudan** kutusunu işaretleyin ve **Kapat** düğmesine tıklayın ([Dış erişim yolu seçme](/tr/access/ways_in#dıs-erisimi-acma) sayfasına bakın).

1. **Doğrudan** kartındaki anahtarı açın, ardından **Dış erişimi uygula** düğmesine tıklayın. Kartta **kullanımda** görünür ve altında ayarlar belirir.

   ![Doğrudan kartının anahtarı kırmızıyla işaretli](/guide/en/access_direct_01_switch.webp "Anahtarı açın")
   ![Anahtar açık, Dış erişimi uygula düğmesi kırmızıyla işaretli](/guide/en/access_direct_02_apply.webp "Dış erişimi uygula düğmesine tıklayın")

1. **Dış adres** alanına istemcilerin bu hub'a dış ağdan bağlanmak için kullandığı adresi girin, örneğin yönlendiricinin genel IP adresini veya bir [DDNS](/tr/access/ddns) alan adını. Paylaşım bağlantılarını dış ağdaki ziyaretçilere göndermek istiyorsanız bu alanı doldurmanız gerekir. Boş bırakılırsa istemciler yalnızca hub'ın kendi ağ portlarındaki adresleri kullanır.

   **Dış port** alanına yönlendiricinin bu hub'a yönlendirdiği portu girin. Varsayılan değer 8443'tür. Ardından **Doğrudan'ı uygula** düğmesine tıklayın.

   ![Doğrudan ayarları, Dış adres kutusu kırmızıyla işaretli](/guide/en/access_direct_03_settings.webp "Dış adres alanını doldurun")
   ![Dış adres girilmiş, Doğrudan'ı uygula düğmesi kırmızıyla işaretli](/guide/en/access_direct_04_filled.webp "Doğrudan'ı uygula düğmesine tıklayın")

**İstemciler için adresler** alanını doldurmanız gerekmez, bu alan yalnızca cihazların kullandığı adresleri listeler. Listede **Etkin hiçbir ağ portunun adresi yok.** yazıyorsa bu bilgisayarın hiçbir ağ portunun adresi yoktur.

Liste her ağ portunun zaten erişime açık olduğunu söylüyorsa bu adreslere zaten bağlanılabilir. **Dış adres** alanını yine de doldurabilirsiniz.

## Bağlantıyı doğrulama

Katılmış cihazlar yeni adresi otomatik olarak alır, onları yeniden katmanız gerekmez. Telefonun Wi-Fi bağlantısını kapatın ve mobil veriyle istemciyi açın. Hub satırında **Bağlı · Doğrudan** yazıyorsa yapılandırma başarılıdır.

![Hub satırında Bağlı ve Doğrudan yazıyor](/guide/en/access_direct_09_client_connected.webp)

## Riskler ve sınırlar

Doğrudan yalnızca bağlantı portunu açar. Panel dış ağlara açılmaz. Sizin verdiğiniz bir bağlantı veya QR kodu olmadan başkaları hiçbir veri alamaz. Dış ağdan paneli açmak için istemcide hub satırındaki **Panel** düğmesini kullanın.

Bir paylaşım bağlantısı, oluşturulduğu andaki tek bir adresi içerir. Adres değişince eski bağlantılar açılmaz ve yeniden paylaşmanız gerekir.

**Ağ** sayfasında bağlantı portunu değiştirirseniz yönlendiricideki port yönlendirmeyi ve **Dış port** değerini de değiştirin.

Doğrudan'a ihtiyacınız kalmadıysa karttaki **Etkinleştir** anahtarını kapatın ve **Dış erişimi uygula** düğmesine tıklayın.
