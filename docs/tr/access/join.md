---
description: "Neutrino Hub, telefonları ve dizüstü bilgisayarları tek bir katılma bağlantısıyla ekler. Bağlantıyı taratın ve her cihazın hangi uygulamaları ve özellikleri kullanacağına karar verin."
---

# Hub'a katılma

Bir cihazda uygulamaları kullanmadan önce cihazı hub'a katmanız gerekir. Her cihazın hangi özellikleri kullanabileceğine siz karar verirsiniz.

Bir cihazı katmak için panelde bir bağlantı oluşturun, ardından bağlantıyı cihazda taratın veya yapıştırın. Başlamadan önce bu cihaza [istemciyi kurun](/tr/access/install_client).

## Katılma bağlantısı oluşturma

1. Paneli açın, sol kenar çubuğunda **İstemciler** sayfasını seçin, ardından sağ üst köşedeki **Yeni istemci bağlantısı** düğmesine tıklayın.

   ![İstemciler sayfası, Yeni istemci bağlantısı düğmesi kırmızıyla işaretli](/guide/en/access_join_01_clients.webp)

1. **Ad** alanına bu cihaz için bir ad girin, örneğin "Telefonum". Bu ad yalnızca panelde görünür. Cihaz sizinse izinleri değiştirmeden **Bağlantı oluştur** düğmesine tıklayın. Cihaz başka birine aitse önce izinleri değiştirin ([İstemciler](/tr/hub/clients) sayfasına bakın).

   İletişim kutusu bir bağlantı ve bir QR kodu gösterir. Cihazı katarken kullanmak için iletişim kutusunu açık tutun: QR kodunu telefonla taratın ya da bağlantıyı bilgisayarda kopyalayın.

   ![Adı girilmiş iletişim kutusu, Bağlantı oluştur düğmesi kırmızıyla işaretli](/guide/en/access_join_02_name.webp "Ad girin ve Bağlantı oluştur düğmesine tıklayın")
   ![İletişim kutusundaki bağlantı ve QR kodu](/guide/en/access_join_03_link.webp "Bağlantı ve QR kodu görünür")

Bu bağlantının şu sınırları vardır:

- Bağlantıyı yalnızca katılacak cihaza gönderin. Bağlantıya sahip olan herkes onunla hub'ınıza katılabilir.
- Bağlantı 30 dakika geçerlidir ve yalnızca bir kez kullanılabilir.
- Bir bağlantıyla yalnızca bir cihaz katılabilir. Yeni bir bağlantı oluşturduğunuzda önceki kullanılmamış bağlantı geçersiz olur. İki cihazı sırayla katın: Birincisi katıldıktan sonra ikinci bağlantıyı oluşturun.
- **Sanal ağ** izni açıksa bağlantı sanal ağa katılmak için gereken kimlik bilgilerini içerir: NetBird'ün setup key'i, EasyTier'ın ağ parolası veya konsol adresi ya da Tailscale'in auth key'i.

Cihaz katıldıktan sonra **Bitti** düğmesine tıklayın. İletişim kutusunu önce kapatırsanız panel bağlantıyı bir daha göstermez. Kopyaladığınız bağlantı süresi dolana kadar çalışır. Süresi dolduysa yeni bir bağlantı oluşturun.

İletişim kutusu kapandıktan sonra **İstemciler** bölümüne **Katılması bekleniyor (N dk kaldı)** yazan bir satır eklenir. Bağlantının süresi kullanılmadan dolarsa bu satır otomatik olarak kaybolur.

![İstemciler bölümünde katılması beklenen satır](/guide/en/access_join_04_waiting.webp)

## Telefonda katılma

1. Telefonda **Neutrino** istemci uygulamasını açın ve **Hub'lar** sayfasında **Hub'a katıl** düğmesine dokunun. İlk seferde kamera izni vermeniz gerekir. **Kameraya izin ver** düğmesine dokunun, ardından sistem iletişim kutusunda izin verin.

   ![Telefonun Hub'lar sayfası, Hub'a katıl düğmesi](/guide/en/access_android_01_home_empty.webp "Hub'a katıl düğmesine dokunun")
   ![Katılma sayfası, Kameraya izin ver düğmesi](/guide/en/access_android_03_allow_camera.webp "Kameraya izin ver düğmesine dokunun")
   ![Sistemin kamera izni iletişim kutusu](/guide/en/access_android_04_camera_prompt.webp "İzin verin")

1. Kamerayı paneldeki QR koduna tutun. Tarama başarılı olunca telefon otomatik olarak **Hub'lar** sayfasına döner. Kamera kullanılamıyorsa bağlantıyı kamera görüntüsünün altındaki giriş kutusuna yapıştırın ve **Katıl** düğmesine dokunun.

   ![Panel iletişim kutusundaki QR kodu](/guide/en/access_join_03_link.webp "Panel QR kodunu gösterir")
   ![Telefonun katılma sayfası, kamera çerçevesi](/guide/en/access_android_05_camera_on.webp "Telefonu QR koduna tutun")

1. Yeni satırda önce **Bağlanıyor…** görünür. Satırda **Bağlı · Yerel ağ** ya da başka bir bağlantı yolu görününce telefon katılmış olur.

   ![Telefonun Hub'lar sayfası, bağlı](/guide/en/access_android_07_joined.webp)

## Bilgisayarda katılma

1. Panel iletişim kutusunda **Kopyala** düğmesine tıklayarak bağlantıyı kopyalayın. İstemci iletişim kutusunu açın. **Hub'lar** sayfasında bağlantıyı **Hub'a katıl** satırına yapıştırın ve **Katıl** düğmesine tıklayın.

   ![İstemci penceresi, bağlantı yapıştırılmış, Katıl düğmesi kırmızıyla işaretli](/guide/en/access_install_client_03_join.webp)

1. Yeni satırda önce **Bağlanıyor…** görünür. Satırda **Bağlı · Yerel ağ** ve ardından gidiş-dönüş süresi görününce bilgisayar katılmış olur.

   ![Yeni satırda Bağlanıyor görünüyor](/guide/en/access_install_client_04_connecting.webp "Bağlanıyor")
   ![Satırda Bağlı ve Yerel ağ yazısı görünüyor](/guide/en/access_install_client_05_connected.webp "Bağlı")

Komut satırında bunun yerine `nclient hub join '<link>'` komutunu çalıştırabilirsiniz. `<link>` yerine kopyaladığınız bağlantıyı yazın. Terminal `joined` ve hub'ın adresini gösterir.

Katılma bağlantıları `neutrino://enroll/` ile başlar. Bilgisayarda ve Android telefonda bu bağlantıyı tarayıcıda, sohbet uygulamasında veya QR okuyucuda açabilirsiniz. İstemci açılır ve bağlantıyı katılma kutusuna yerleştirir. Ardından **Katıl** düğmesine siz tıklarsınız.

İstemci kendi kendine katılmaz. iPhone bu bağlantıları açmaz. iPhone'da bağlantıyı yapıştırın.

Panele dönün ve penceredeki **Bitti** düğmesine tıklayın. Bu cihazın satırında ana makine adı, işletim sistemi ve sürüm görünür. Durum **çevrimiçi** olur.

![İstemciler bölümünde çevrimiçi satır](/guide/en/access_join_05_joined.webp)

Hub'ın bulunduğu yerel ağda değilseniz de hub'da bir [dış erişim](/tr/access/ways_in) yolu açıksa katılabilirsiniz. Cihazda hemen yeni bir satır belirir. Bağlantı, hub'a ilk bağlanıldığında kullanılmış sayılır.

30 dakika içinde bağlantı kurulamazsa bu satırda **Katılma reddedildi** yazar. Bu durumda **Ayrıl** düğmesine tıklayın, ardından yeni bir bağlantıyla yeniden katılın.

## İzinleri ayarlama

Yeni cihazlar **Varsayılan izinler** ayarını izler. Panelin **İstemciler** sayfasında bir cihazın izinlerini değiştirir ya da izinleri bazı makinelerle veya uygulamalarla sınırlarsınız. Cihazları yeniden adlandırma, devre dışı bırakma ve silme de bu sayfadadır ([İstemciler](/tr/hub/clients) sayfasına bakın).

## İkinci bir hub'a katılma

Bir cihaz aynı anda birden fazla hub'a katılabilir:

1. Önce ikinci hub'ın panelini açın ve **Ayarlar** sayfasında **Hub adı** değerini değiştirin. Aksi hâlde iki hub'ın adı aynı olur ve ayırt edilemez.
1. İkinci hub'ın **İstemciler** sayfasında yeni bir bağlantı oluşturun ve önceki adımlarla katılın.

Katıldıktan sonra **Hub'lar** sayfasına bir satır eklenir. **Uygulamalar**, **Dosyalar**, **Terminaller** ve **Uzak masaüstleri** sayfaları iki hub'ın içeriğini de listeler. Cihazın neleri kullanabileceğini her hub kendi **İstemciler** sayfasında belirler.

Bir cihaz aynı anda yalnızca bir hub'ın sanal ağına katılabilir. Değiştirmek için önce sanal ağını kullandığınız hub'ın **Yapılandır** iletişim kutusunda **Kullan** anahtarını kapatıp **Kaydet** düğmesine tıklayın. Ardından diğer hub'ın **Yapılandır** iletişim kutusunda **Kullan** anahtarını açın.

Bilgisayardaki **AI** sayfası da aynı anda yalnızca bir hub'ın ağ geçidini açabilir. **Ayrıl** ile bir hub'dan ayrıldığınızda diğer hub etkilenmez.
