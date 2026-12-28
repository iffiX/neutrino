---
description: "Neutrino Hub, yazıcı ve yönlendirici gibi yazılım kurulamayan cihazlara da dışarıdan erişir. Bu cihazların yönetim sayfalarını telefonunuzdan ve dizüstü bilgisayarınızdan doğrudan açarsınız."
---

# Ajanı olmayan cihazlara erişim

Yazıcı ve yönlendirici gibi yazılım kurulamayan cihazlara dış ağdan erişebilirsiniz.

Yalnızca web sayfalarını açmanız gerekiyorsa önce [Mevcut hizmetleri ekleme](/tr/deploy/services) yöntemini deneyin. Bu yöntem rota ayarı gerektirmez. Bu sayfadaki yöntem cihazınızı doğrudan hub'ın bulunduğu adres aralığına bağlar. Dış erişim yollarından yalnızca [NetBird](/tr/access/netbird) ve [EasyTier](/tr/access/easytier) bunu destekler.

Rotaları NetBird veya EasyTier konsolunda elle ayarlarsınız. Hub bu rotaları yönetmez. Uygulamalar, terminal, dosyalar ve uzak masaüstü için rota gerekmez, çünkü bu bağlantıların tümü hub üzerinden gider.

## Başlamadan önce

Şu koşulların sağlandığından emin olun:

- Hub bu sanal ağa katılmış ve cihazınız da bu sanal ağa bağlı.
- NetBird ya da EasyTier hesabınızın konsolunda yönetici yetkiniz var.
- Erişmek istediğiniz adres aralığını biliyorsunuz, örneğin `192.168.1.0/24`.

Adres aralığını öğrenmek için paneldeki **Dış erişim** sayfasında **NetBird** kartını açın ve **Yerel ağ rotaları** alanına bakın. Burada hub'ın çalıştığı bilgisayarın her adres aralığı listelenir. Bir adres aralığına tıklamak onu kopyalar.

![NetBird kartının Yerel ağ rotaları alanı](/guide/en/access_netbird_05_routes.webp)

## NetBird

Şu adımların tümünü NetBird konsolunda yapın:

1. NetBird konsolunu açın ve **Networks** bölümüne gidin. **Add Network** düğmesine tıklayın ve bir ad girin.

   ![NetBird konsolunda bir ağ, içinde home LAN adlı bir kaynak](/guide/zh/deploy_without_agent_01_netbird_network.webp)

1. **Add Resource** düğmesine tıklayın ve az önce kopyaladığınız adres aralığını **Address** alanına yapıştırın.

1. **Add Policy** düğmesine tıklayın. Source olarak istemcinin grubunu, Destination olarak eklediğiniz kaynağı (resource), protokol olarak **All** seçeneğini seçin. İstemcinin grubu, konsoldaki **Setup Keys** listesinin **Groups** sütununda görünür.

1. Son olarak **Add Routing Peer** düğmesine tıklayın, hub'ı seçin ve **Submit** düğmesine tıklayın.

Her adımın NetBird konsolunda nasıl göründüğünü NetBird'ün resmi [Networks](https://docs.netbird.io/manage/networks) belgesinde bulabilirsiniz.

## EasyTier

Konsolu kullanıyorsanız adımlar şöyledir:

1. EasyTier konsolunu açın. **Networks** altında hub'ın bulunduğu ağı seçin ve **Subnet Routes** bölümünü açın.

   ![EasyTier konsolunda Subnet Routes, hub üzerinden giden bir rota listeli](/guide/zh/deploy_without_agent_05_easytier_subnet.webp)

1. **Add Route** düğmesine tıklayın ve **Target subnet** alanını doldurun. Rotanın üzerinden gideceği cihaz olarak hub'ı seçin ve **Create Route** düğmesine tıklayın.

1. Paneldeki **EasyTier** kartına dönün. **Konsoldan gelen ağlar** altındaki **Alt ağ rotaları** alanında bu adres aralığı listelenir.

   ![Konsoldan gelen ağlar, Alt ağ rotaları alanındaki 192.168.1.0/24 kırmızıyla işaretli](/guide/en/deploy_without_agent_07_easytier_routes.webp)

**Elle önyükleme eşleri** seçeneğini seçtiyseniz konsol yoktur. Bu durumda karttaki **Dışa aktarılan ağlar** listesinde adres aralığını işaretleyin ve **EasyTier ayarlarını uygula** düğmesine tıklayın.

## Bağlantıyı doğrulama

1. Cihazınızı hub'ın bulunduğu yerel ağdan çıkarın. Örneğin telefonunuzu mobil veriye geçirin.
1. İstemcideki **Sanal ağ** satırının **Bağlı** gösterdiğini doğrulayın.
1. O cihazın yerel ağ adresini tarayıcıda açın. Sayfa açılıyorsa ayar başarılıdır.

Android'de sanal ağa ilk kez bağlandığınızda sistem bir izin iletişim kutusu gösterir. İzin verin. iPhone uygulamasında sanal ağ satırı yoktur. Bu yüzden NetBird'ün veya EasyTier'ın kendi uygulamasıyla katılın.

## Bağlantı sorunlarını giderme

NetBird kullanıyorsanız konsolda bu gruba izin veren bir ilke olup olmadığını denetleyin.

EasyTier kullanıyorsanız ve istemci sürekli **Bağlanıyor…** gösteriyorsa istemci henüz bir ağa bağlanmamıştır. Konsolda istemciyi ağa bağlayın.

Paneldeki **Dış erişim** sayfasının üstünde kırmızı yazı varsa bir rota hub'ın adres aralığıyla çakışıyordur. [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.

Hub varsayılan rotayı (`0.0.0.0/0`) siler. Bu yüzden yalnızca belirli adres aralıkları ekleyin.

## Riskler

Bu bağlantı yöntemi hub'ın izin denetiminden geçmez. Bu sanal ağın her üyesi, bu adres aralığındaki her cihazın her portuna erişebilir. Cihazları yalnızca kendi oturum açma ekranları korur.
