---
description: "Neutrino Hub, Pano sayfasında trafiği, her makinenin durumunu ve AI kullanımını tek seferde gösterir."
---

# Pano

**Pano**, panelde oturum açtıktan sonra görünen ilk sayfadır. Trafiği, makineleri ve AI kullanımını gösterir.

Bu sayfaya istediğiniz zaman dönmek için kenar çubuğunda **Pano** sayfasını açın. Bu sayfa yalnızca veri gösterir, ayar içermez. Sağ üstteki nokta **alınıyor** gösterirken sayılar otomatik olarak yenilenir. Nokta **bağlanıyor** veya **Canlı istatistikler kesildi** gösterirken sayılar güncellenmez.

![Pano sayfası, kenar çubuğundaki Pano kırmızıyla işaretli](/guide/en/hub_dashboard_01_page.webp)

## İstatistik kartları

Sayfanın en üstünde bir sıra istatistik kartı bulunur. Her kart bir ölçüm gösterir. Bir kart verisini okuyamazsa yalnızca o kart hata gösterir, diğer kartlar normal görünür.

![Pano sayfası, üstte bir sıra istatistik kartı](/guide/en/hub_dashboard_02_tiles.webp)

| Kart                     | Gösterdiği                                                                                              |
| ------------------------ | ------------------------------------------------------------------------------------------------------- |
| **İndirme**, **Yükleme** | Bu bilgisayarın anlık hızı, altında bugünkü toplam                                                      |
| **Proxy çıkışları**      | Son zamanlarda trafik taşıyan çıkışların sayısı, altında test edilmiş çıkışların sayısı                 |
| **AI token**             | AI ağ geçidinin bugün kullandığı token sayısı                                                           |
| **Ajanlar**              | Durum bildiren makinelerin sayısı. Bu karta tıklayarak **Ajanlar** sayfasını açın ve her makineyi görün |
| **CPU**, **Bellek**      | Kullanım oranı. %70'te sarıya, %90'da kırmızıya döner                                                   |
| **Çalışma süresi**       | Altında üst bağlantı portunun adresi. Adres yoksa **WAN adresi yok** gösterir                           |
| **DNS sorguları**        | Yalnızca Linux'ta yönlendirici ve yan ağ geçidi modlarında görünür                                      |

Üst bağlantı portu, bu bilgisayarın internete erişmek için kullandığı porttur. Yönlendirici modunda ilk WAN portudur. Diğer modlarda varsayılan rotanın kullandığı porttur.

## Canlı trafik

**Canlı trafik** grafiği üst bağlantı portunun **son 2 dk** içindeki **indirme** ve **yükleme** trafiğini gösterir. Trafiğin yalnızca bir kısmını görmek için sağ üstte **Tümü**, **Proxy** ve **Doğrudan** arasında geçiş yapabilirsiniz.

![Pano sayfasındaki Canlı trafik grafiği, Tümü düğmesi kırmızıyla işaretli](/guide/en/hub_dashboard_03_live.webp)

Yanındaki **Etkin çıkışlar** listesi son iki dakikada kullanılan çıkışları ve trafiklerini gösterir. Hiçbir çıkış kullanılmadıysa burada **Henüz etkin çıkış yok** yazar.

## Trafik geçmişi

**Trafik geçmişi** grafiği üst bağlantı portunun **alınan** ve **gönderilen** trafiğini gösterir. Sağ üstte **Gün**, **Hafta**, **Ay** ve **Yıl** arasında geçiş yapabilirsiniz. Kurulumdan hemen sonra burada **Henüz geçmiş yok** yazar.

![Pano sayfasındaki Trafik geçmişi grafiği ve sağ üstteki geçiş düğmeleri](/guide/en/hub_dashboard_04_history.webp)

Yönlendirici ve yan ağ geçidi modlarında ayrıca bir **DNS sorguları** kartı bulunur. Bu bilgisayarın hizmet verdiği ağların hangi alan adlarını çözümlediğini **en yeni önce** sırasıyla listeler.

## AI kullanımı

**AI kullanımı** bölümü AI ağ geçidinin istek sayısını, token sayısını ve son hızını gösterir. Sol üstte **Gün**, **Hafta**, **Ay** ve **Yıl** arasında geçiş yapabilirsiniz. Yanındaki listeden **Tüm anahtarlar** seçeneğini ya da yalnızca görmek istediğiniz anahtarı seçin.

![Pano sayfasının AI kullanımı bölümü, 1 istek var](/guide/en/hub_dashboard_05_ai.webp)

Altında **Token etkinliği** ve **İstek sağlığı** adlı iki ızgara grafiği bulunur. AI ağ geçidi henüz kullanılmadıysa ikisinde de **Henüz istek yok** yazar. Ağ geçidini ayarlamak için [AI ağ geçidi](/tr/hub/ai_gateway) sayfasına bakın.

## Sayfanın üstündeki uyarı

Trafiğin bir çıkıştan geçmesi gerekiyorsa ve hiçbir çıkışa bağlanılamıyorsa başlığın altında bir uyarı görünür. Kırmızı uyarı, hem trafiğin hem de yerel ağ ad çözümlemesinin başarısız olduğunu gösterir. Sarı uyarı, trafiğin bu bilgisayarın kendi bağlantısından geçtiğini gösterir. Ayarlamak için [Proxy](/tr/hub/proxy) sayfasına bakın.
