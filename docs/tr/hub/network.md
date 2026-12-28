---
description: "Neutrino Hub üç ağ modunu destekler: sunucu, yan ağ geçidi ve yönlendirici. Ev ağınıza uygun olanı seçin. Sunucu modu hiçbir ağ ayarını değiştirmez."
---

# Ağ modları: sunucu, yönlendirici, yan ağ geçidi

Ağ modu, hub'ın çalıştığı bilgisayarın ağdaki rolüdür. Üç mod vardır: sunucu, yan ağ geçidi ve yönlendirici.

Modu sihirbazın **Bu makine ne için kullanılacak?** ekranında seçtiniz. Çoğu durumda sunucu modunu koruyun. Modu yalnızca şu durumlarda değiştirin:

- Yerel ağdaki cihazların [proxy](/tr/hub/proxy) üzerinden geçmesini istiyorsunuz.
- Bu bilgisayar zaten yönlendirici olarak kullanılıyor.

## Modlar

| Mod               | Uygun olduğu durum                                                                       | Yaptığı değişiklik                                                              | Başka bir moda geçildiğinde etkisi                                 | Sistemler             | Sürümler                       |
| ----------------- | ---------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- | ------------------------------------------------------------------ | --------------------- | ------------------------------ |
| **Sunucu**        | Sıradan dizüstü ve masaüstü bilgisayarlar                                                | Adresler değişmez, yalnızca hub portları için güvenlik duvarı kuralları yazılır | Etkisi yok                                                         | Linux, Windows, macOS | Uluslararası sürüm, Çin sürümü |
| **Yan ağ geçidi** | Yerel ağda ayrı bir yönlendirici var ve bu bilgisayar bazı cihazların trafiğini iletiyor | Adresler değişmez, iletme kuralları ve DNS eklenir                              | Onu ağ geçidi olarak kullanan cihazlar internete erişemez          | Yalnızca Linux        | Yalnızca uluslararası sürüm    |
| **Yönlendirici**  | Bu bilgisayarın kendisi yönlendirici                                                     | Hub ağı devralır                                                                | Hizmet verdiği cihazlar adreslerini, DNS'i ve ağ geçidini kaybeder | Yalnızca Linux        | Uluslararası sürüm, Çin sürümü |

Sunucu modu sistemin ağ yönetim programını durdurmaz. Yan ağ geçidi modu ayrıca sistemin iletme anahtarını açar. Yönlendirici modu sistemin ağ yönetim programını durdurur, adresleri devralır ve cihazlara adres ve DNS atar.

macOS ve Windows'ta yalnızca sunucu modu vardır. Bu yüzden bu sistemlerde **Ağ** sayfasında yalnızca **Mod**, **Erişim kapsamı** ve **Portlar** bölümleri bulunur.

Sihirbazda ayrıca **Tek kollu yönlendirici** seçeneği vardır. Bunu seçtiğinizde yönlendirici modu kaydedilir ve yalnızca tek bir ağ kablosu kullanılır. Bu kablonun bağlı olduğu anahtarın (switch) VLAN etiketlerini geçirebilmesi gerekir.

## Geçerli modu görme

Panelin kenar çubuğunda **Ağ** sayfasını açın. **Mod** bölümünde üç kart bulunur. **kullanımda** etiketi olan kart geçerli moddur.

![Ağ sayfası, kenar çubuğundaki Ağ kırmızıyla işaretli](/guide/en/hub_network_01_page.webp "Ağ sayfasını açın")
![Mod bölümü, Sunucu kartı kırmızıyla işaretli](/guide/en/hub_network_02_modes.webp "kullanımda etiketi olan kart geçerli moddur")

## Modu değiştirme

Modu değiştirmek ağ bağlantısını kesebilir. Bu yüzden bu bilgisayarın başında çalışın.

1. Bu bilgisayarda `nhub open` komutunu çalıştırarak paneli açın. Bu şekilde açılan panel ağ portlarından geçmez, bu yüzden portlardaki değişiklikler onu etkilemez.

1. **Mod** bölümünde istediğiniz karta tıklayın. Altta bir uygulama çubuğu görünür ve çubuğun solunda uygulama sırasında yapılacak işlemler yazar. Yönlendiriciyi seçtiğinizde ayrıca sarı bir uyarı görünür: Portlar hub'ın yönetimine geçer, adresler yeniden atanır ve ağ kesilebilir.

   Uyarıyı okuduktan sonra devam edin. Değişiklik henüz geçerli değildir ve **Sıfırla** düğmesiyle geri alabilirsiniz.

   ![Yan ağ geçidi seçildikten sonra uygulama çubuğu, Modu uygula düğmesi kırmızıyla işaretli](/guide/en/hub_network_03_side_gateway.webp "Yan ağ geçidini seçin")
   ![Yönlendirici seçildikten sonra sarı uyarı, Modu uygula düğmesi kırmızıyla işaretli](/guide/en/hub_network_04_router.webp "Yönlendiriciyi seçin, sarı uyarı etkisini açıklar")

1. **Modu uygula** düğmesine tıklayın. Bu düğmenin onay iletişim kutusu yoktur, tıkladığınız anda geçerli olur.

Yan ağ geçidi moduna geçtikten sonra şu adımları da tamamlayın:

1. **Üst ağ geçidi** alanına yerel ağdaki asıl yönlendiricinin adresini girin ve **Üst ağ geçidini uygula** düğmesine tıklayın.

   ![Üst ağ geçidi bölümü, adres girilmiş, Üst ağ geçidini uygula düğmesi kırmızıyla işaretli](/guide/en/hub_network_10_upstream.webp)

1. Trafiği bu bilgisayardan geçecek her cihazda ağ geçidini ve DNS'i hub'ın adresi olarak değiştirin. Değiştirmediğiniz cihazlar etkilenmez.

Yönlendirici moduna geçtikten sonra her ağ portu için bir rol seçin:

1. Sunucu modundan geçtiyseniz tüm portlar **Devre dışı** durumundadır. Önce **Erişim kapsamı** bölümünde kullanacağınız adres aralıklarını açın ve **Erişim kapsamını uygula** düğmesine tıklayın.

1. Her port için **WAN**, **LAN**, **Böl** ve **Devre dışı** arasından bir **Rol** seçin.

   - **WAN**: internete giden üst bağlantı.
   - **LAN**: bu portun hizmet verdiği ağ.
   - **Böl**: birden çok VLAN'a bölünen ana hat.
   - **Devre dışı**: Yönetimi sisteme bırakılır.

   ![Port kartının Rol alanı, dört rol kırmızıyla işaretli](/guide/en/hub_network_11_roles.webp)

1. Seçtikten sonra port adını taşıyan **Uygula:** düğmesine tıklayın.

Yönlendirici modunda **Bu ağda adres ata**, **Sabit adresler**, **Bilinen ağlar**, **Erişim noktası** ve **Yönlendirme davranışı** seçenekleri de görünür. Yönlendirici moduna geçtikten sonra bu bilgisayarın adresi değişebilir. Bu durumda yeni adresi görmek için bu bilgisayarda `sudo nhub open --print` komutunu çalıştırın.

## Erişim kapsamı

Erişim kapsamı, hangi adres aralıklarının hub'ın kendi portlarına bağlanabileceğini belirler: panelin HTTP ve HTTPS portları, bağlantı portu ve DNS. SSH ve dosya paylaşımı gibi hizmetleri sistemin güvenlik duvarı denetler. Bunlar burada ayarlanmaz, yönlendirici modunda da aynıdır.

Her portun IPv4 ve IPv6 için birer düğmesi, her sanal ağın da bir düğmesi vardır. Her tıklama düğmeyi açık ve kapalı arasında değiştirir; yanan düğme açık demektir. Değişiklikten sonra sarı bir uyarı, artık bağlanamayacak cihazları ve bu adres aralığı üzerinden bağlı cihaz sayısını gösterir. Uyarıyı okuduktan sonra **Erişim kapsamını uygula** düğmesine tıklayın.

![Bir adres aralığı kapatıldıktan sonra uyarı, Erişim kapsamını uygula düğmesi kırmızıyla işaretli](/guide/en/hub_network_05_exposure.webp)

Linux'ta sonradan takılan ağ kartları varsayılan olarak kapalıdır ve **Yeni, açılıp uygulanana kadar kullanılmaz** gösterir. macOS ve Windows'ta yeni ağ kartları varsayılan olarak açıktır.

[Doğrudan](/tr/access/direct) erişim buradaki düğmeleri kullanmaz. Yalnızca bağlantı portunu herkese açar.

## Portlar

Bu bölümde **HTTP portu**, **HTTPS portu** ve **Bağlantı portu** alanları bulunur. Bağlantı portu, cihazların hub'a bağlanmak için kullandığı porttur; varsayılanı 8443'tür. Değiştirdikten sonra önce sarı uyarıyı okuyun, ardından **Portları uygula** düğmesine tıklayın.

![Bağlantı portu değiştirildikten sonra uyarı, Portları uygula düğmesi kırmızıyla işaretli](/guide/en/hub_network_06_ports.webp)

Panelin portunu değiştirdikten sonra yeni adreste yeniden oturum açın. Bağlantı portunu değiştirdiğinizde o sırada çevrimdışı olan cihazlar artık bağlanamaz; onları yeni bağlantılarla yeniden katın. Doğrudan erişimi veya üçüncü taraf bir tüneli kullanıyorsanız yönlendiricideki port yönlendirmesini ya da tünel hizmetinin ayarlarını da değiştirin.

## Ağı geri verme

Hub ağı devraldıysa ve ağı sisteme geri vermek istiyorsanız şu komutu çalıştırın:

```bash
sudo nhub reset network
```

Bu komut hub'ın başlattığı programları durdurur, hiçbir adresi kaldırmaz ve yapılandırmayı değiştirmez. Komut önce `[y/N]` sorusunu gösterir. `--yes` eklerseniz soru gösterilmez.
