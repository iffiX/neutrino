---
description: "Neutrino Hub, kendisine bağlanan telefonları ve dizüstü bilgisayarları yönetir. Katılma bağlantısı oluşturursunuz, her cihazın uygulama, dosya ve AI ağ geçidi izinlerini açıp kapatırsınız ve cihazları kaldırırsınız."
---

# İstemciler

İstemci, hub'a bağlanmak için kullandığınız programdır. Masaüstü istemcisi ve telefon uygulamaları bu kapsamdadır. Paneldeki **İstemciler** sayfasında katılma bağlantıları oluşturur, her cihazın izinlerini ayarlar, cihazları yeniden adlandırır, devre dışı bırakır veya silersiniz.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.2.0" />

Bir cihaza istemciyi kurma adımları için [İstemci kurulumu](/tr/access/install_client), cihazı hub'a katma adımları için [Hub'a katılma](/tr/access/join) sayfasına bakın.

## Sayfanın içeriği

Panelin kenar çubuğunda **İstemciler** sayfasını açın. Sayfada şu bölümler bulunur:

- **İstemciler**: Hub'a katılan her cihaz bir satırdır.
- **Uygulama paylaşımları**: Her paylaşım bir satırdır. Ayrıntılar için [Uygulama paylaşımı](/tr/share/web_share) sayfasına bakın.

![İstemciler sayfası, üstte İstemciler bölümü, altta Uygulama paylaşımları bölümü](/guide/en/hub_clients_01_page.webp)

Cihaz katıldıktan sonra satırında şu sütunlar görünür:

![İstemciler bölümünde çevrimiçi bir satır](/guide/en/access_join_05_joined.webp)

| Sütun                  | İçerik                                                                                                |
| ---------------------- | ----------------------------------------------------------------------------------------------------- |
| **Ad**                 | Bu cihaza verdiğiniz ad                                                                               |
| **Ana bilgisayar adı** | Bu cihazın ana bilgisayar adı                                                                         |
| **Platform**           | Bu cihazın işletim sistemi                                                                            |
| **Sürüm**              | İstemcinin sürümü                                                                                     |
| **Durum**              | Bu cihazın bağlantı durumu, örneğin **çevrimiçi**, **devre dışı** veya **hiç bağlanmadı**             |
| **Son görülme**        | Bu cihazın hub'a en son bağlandığı zaman. Bağlıyken **çevrimiçi**, hiç bağlanmadıysa **hiç** gösterir |

Bağlantıyı oluşturduktan sonra cihaz henüz katılmadıysa satırda **Katılması bekleniyor (N dk kaldı)** yazar. Bu satırda yalnızca **İzinler** ve silme işlemleri bulunur. Bağlantının süresi dolduğunda satır otomatik olarak kaybolur.

![İstemciler bölümünde katılmayı bekleyen bir satır](/guide/en/access_join_04_waiting.webp)

## İzin türleri

Cihaz başka birine aitse bağlantıyı göndermeden önce izinleri değiştirin ve yalnızca o kişinin ihtiyaç duyduğu özellikleri açın.

Her iznin yalnızca iki durumu vardır: açık ve kapalı. Bir izin açıkken bu cihaz ilgili özelliği doğrudan kullanır, parola girmesi gerekmez. Yeni cihazlar varsayılan olarak **Varsayılan izinler** ayarını izler. Bunların içinde yalnızca **Parolasız hub paneli** kapalıdır.

| İzin                     | Açıkken bu cihaz ne yapabilir                                                                                                                                 |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Sanal ağ**             | Hub'ın yayımladığı NetBird veya EasyTier ağına katılır                                                                                                        |
| **Parolasız hub paneli** | Hub satırında doğrudan oturum açan bir **Panel** düğmesi belirir. Bu cihaz paneldeki her şeyi değiştirebilir, bu yüzden yalnızca kendi cihazlarınız için açın |
| **Web sayfaları**        | Uygulamaların web sayfalarını açar                                                                                                                            |
| **Portlar**              | Uygulamaların portlarını bu cihazın yerel adresine iletir, böylece cihazdaki programlar bağlanabilir                                                          |
| **AI ağ geçidi**         | Hub'ın AI ağ geçidini kullanır. Telefonlarda bu özellik yoktur                                                                                                |
| **Dosyalar**             | Makinelerdeki paylaşımları açar                                                                                                                               |
| **Terminaller**          | Makinelerde etkinleştirilmiş hesaplarla terminal açar ve komut çalıştırır                                                                                     |
| **SSH**                  | Bilgisayardaki ssh, scp ve git makinelere bağlanır ve bu makineler üzerinden atlama sunucularına ulaşır. Telefonlarda bu özellik yoktur                       |
| **Uzak masaüstleri**     | Makinelerin paylaştığı masaüstlerine bağlanır                                                                                                                 |

İzin değişiklikleri hemen geçerli olur. Bir izni geri aldığınızda hub bu iznin kapsadığı bağlantıları hemen kapatır.

## Bir cihazın izinlerini değiştirme

1. **İstemciler** bölümünde cihazı bulun ve satırındaki **İzinler** düğmesine tıklayın. Satırın altında bir tablo açılır. **Varsayılanı izle** açıkken diğer anahtarlar gridir. Bu yüzden önce onu kapatın.

   ![Satırın İzinler düğmesi kırmızıyla işaretli](/guide/en/access_join_06_permission_button.webp "İzinler düğmesine tıklayın")
   ![İzin tablosu, Varsayılanı izle anahtarı kırmızıyla işaretli](/guide/en/access_join_07_follow.webp "Varsayılanı izle anahtarını kapatın")

1. Değiştirmek istediğiniz izinleri açın veya kapatın, örneğin **Parolasız hub paneli**. Ardından **İzinleri uygula** düğmesine tıklayın. Cihazda görünenler yeni izinlere göre hemen güncellenir ve satırda **kendi izinleri** yazar.

   ![Varsayılanı izle kapalıyken izin tablosu, Parolasız hub paneli anahtarı kırmızıyla işaretli](/guide/en/access_join_08_custom.webp "İzinleri değiştirin")
   ![İzinleri uygula düğmesi kırmızıyla işaretli](/guide/en/access_join_11_apply.webp "İzinleri uygula düğmesine tıklayın")

Varsayılana dönmek için bu tabloyu açın, **Varsayılanı izle** anahtarını yeniden açın ve **İzinleri uygula** düğmesine tıklayın.

## Bazı makinelerle veya uygulamalarla sınırlama

Bir izin varsayılan olarak tüm makineleri kapsar. Kapsamı makineye ya da uygulamaya göre daraltabilirsiniz.

### Makineye göre sınırlama

İznin sağındaki **Tüm ajanlar** düğmesine tıklayın ve izin verilecek makineleri işaretleyin. Hiçbiri işaretlenmezse tüm makinelere izin verilir.

![İzin tablosu, Web sayfaları izninin sağındaki seçim düğmesi kırmızıyla işaretli](/guide/en/access_join_16_filter_button.webp "Tüm ajanlar düğmesine tıklayın")
![Web sayfaları izni için açılan makine listesi](/guide/en/access_join_09_filter.webp "Makineleri işaretleyin")

### Uygulamaya göre sınırlama

En alttaki **Uygulama başına seç** anahtarını açın. Her iznin altında her uygulama, paylaşım, masaüstü ve makine listelenir, her birinin kendi anahtarı vardır. Bu anahtarlar, ait oldukları iznin anahtarından önceliklidir. İki izne ait bir uygulama iki iznin altında da görünür. Bu iki anahtar aynı anahtardır.

![Uygulama başına seç açıldıktan sonra her uygulamanın kendi anahtarı](/guide/en/access_join_10_fine.webp)

Yalnızca tek bir uygulamaya izin vermek için **Varsayılanı izle** anahtarını ve tüm izinleri kapatın. Ardından **Uygulama başına seç** anahtarını ve yalnızca o uygulamanın anahtarını açın. Bir uygulamanın kendi ayarını kaldırmak için yanındaki **Türünü izle** düğmesine tıklayın. Her değişiklikten sonra **İzinleri uygula** düğmesine tıklayın.

## Varsayılan izinleri değiştirme

**İstemciler** bölümünün sağ üstündeki **Varsayılan izinler** düğmesine tıklayın. İletişim kutusundaki anahtarlar bir cihazın izin tablosundakilerle aynıdır. **İzinleri uygula** düğmesine tıkladığınızda varsayılanı izleyen tüm cihazlar yeni izinleri kullanır.

![İstemciler bölümü, Varsayılan izinler düğmesi kırmızıyla işaretli](/guide/en/access_join_17_default_button.webp "Varsayılan izinler düğmesine tıklayın")
![Varsayılan izinler iletişim kutusu](/guide/en/access_join_12_default.webp "Değiştirin ve İzinleri uygula düğmesine tıklayın")

## Satırdaki düğmeler

Her satırın sağında **Yeniden adlandır**, **İzinler**, **Devre dışı bırak** ve **Sil** düğmeleri bulunur. **İzinler** düğmesinin kullanımı için [Bir cihazın izinlerini değiştirme](#bir-cihazın-izinlerini-degistirme) bölümüne bakın.

### Yeniden adlandırma

**Yeniden adlandır** düğmesine tıkladığınızda ad bir giriş kutusuna dönüşür. Değiştirdikten sonra **Kaydet** düğmesine tıklayın. Bu yalnızca panelde görünen adı değiştirir.

![Ad giriş kutusuna dönüşmüş](/guide/en/access_join_15_rename.webp)

### Devre dışı bırakma

**Devre dışı bırak** düğmesine tıklayın. Bu cihazın istemcisinde hub satırı **Hub tarafından devre dışı bırakıldı** gösterir ve **Hub bu istemciyi devre dışı bıraktı.** uyarısı görünür. Siz yeniden etkinleştirene kadar cihaz hiçbir özelliği kullanamaz ve açık bağlantıları hemen kapanır.

**Etkinleştir** düğmesine tıkladığınızda cihaz eski hâline döner. Bir cihaz kaybolursa önce onu devre dışı bırakın, geri bulunamayacağından emin olduktan sonra silin.

![Satırın Devre dışı bırak düğmesi kırmızıyla işaretli](/guide/en/access_join_13_disable.webp)

### Silme

Satırdaki **Sil** düğmesine tıklayın ve açılan iletişim kutusunda yeniden **Sil** düğmesine tıklayın. Cihaz hub'dan ayrılır ve hub cihazın ağ geçidi anahtarını iptal eder. Cihazın yeniden katılması için yeni bir bağlantı gerekir. Katılmayı bekleyen bir cihazı silmek bağlantısını hemen geçersiz kılar.

![Silme onay iletişim kutusu](/guide/en/access_join_14_delete.webp)
