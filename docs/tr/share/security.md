---
description: "Neutrino Hub tüm dış bağlantıları tek bir porttan alır ve cihazları katılma bağlantısındaki anahtarlarla kabul eder. Her katılma ya da paylaşım bağlantısını iptal edebilirsiniz."
---

# Güvenlik modeli

Neutrino Hub'a gelen her dış bağlantı, varsayılanı 8443 olan tek bir TCP portundan girer. Katılma bağlantısı olan cihazlar bu porta Noise protokolüyle, paylaşım bağlantısı olan tarayıcılar WebRTC ile bağlanır. Diğer bağlantılar hiçbir veri almaz.

## Kısa yanıtlar

| Soru                                                          | Yanıt                                                                                                                                                                                                                                                                                                                              |
| ------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Bu porta kim bağlanabilir                                     | Herhangi bir frp yolunu, SSH rölesini, **Doğrudan** yolunu, DDNS'i veya Cloudflare Tunnel'ı açtığınızda internetteki her bilgisayar TCP bağlantısı açabilir. Denetimlerden yalnızca bir katılma ya da paylaşım bağlantısı taşıyan bağlantılar geçer.                                                                               |
| Bağlantısı olmayan biri ne görür                              | Hub bu bağlantılara hiçbir veri göndermez. Her birini rastgele bir süre tutar, sonra sıfırlar. Bir tarama aracı yalnızca açık bir port görür ve hizmeti tanıyamaz.                                                                                                                                                                 |
| Başkaları kaydolabilir veya katılabilir mi                    | Hub'da kayıt özelliği yoktur. Bir cihazın panelde oluşturduğunuz bir katılma bağlantısını kullanması gerekir. Bağlantı 30 dakika geçerlidir ve bir kez çalışır.                                                                                                                                                                    |
| Üçüncü taraf sunucular içeriği okuyabilir mi                  | Hayır. Trafik NetBird, EasyTier, Tailscale, frp düğümleri, VPS'iniz veya Cloudflare üzerinden gitse de şifrelemenin iki ucu cihaz ve hub'dır. Bağlantının açık kalıp kalmadığını ve hızını bu sunucular ve hatlar belirler.                                                                                                        |
| Paylaşım bağlantısı sızarsa ne olur                           | Paylaşım bitene kadar bağlantıya sahip herkes bu uygulamayı açabilir. Bağlantının kişi sınırı yoktur ve ziyaretçi kimliği kaydetmez. Sızıntıyı fark ederseniz **İptal et** düğmesine tıklayın. Bağlantılar hemen kapanır.                                                                                                          |
| Paylaşım bağlantısı neyi açabilir                             | Yalnızca paylaşılan uygulamayı. Paneli, bir terminali veya dosyaları açamaz. Ziyaretçinin uygulama içinde yapabileceklerini uygulama belirler. code-server'da terminal vardır. Bu yüzden ziyaretçi, uygulamayı çalıştıran hesabın erişebildiği her dosyaya erişebilir.                                                             |
| Yabancılar bir uygulamadaki açığı kullanabilir mi             | Bağlantı portu üzerinden kullanamaz. Yetkisi olmayan bir istemci bu uygulamayı göremez ve açamaz. Uygulamanın açıkları başkalarına ancak yetki verdiğiniz bir istemci veya bir paylaşım bağlantısı kötüye kullanılırsa açılır. Kapsam için [Uygulamalar doğrudan açığa çıkmaz](#uygulamalar-dogrudan-acıga-cıkmaz) bölümüne bakın. |
| Telefon kaybolursa ne olur                                    | **İstemciler** sayfasında cihazı devre dışı bırakın. Hub cihazın bağlantılarını hemen kapatır. **Parolasız hub paneli** izni varsayılan olarak kapalıdır. Bu izni yalnızca kendi cihazlarınız için açın.                                                                                                                           |
| Bu bilgisayardaki diğer programlar uygulamalara erişebilir mi | İstemcinin iletmeleri `127.0.0.1` adresini dinler. Bu yüzden bu bilgisayardaki her program bağlanabilir. Web girişlerinin kendi token'ı vardır, port girişlerinin yoktur.                                                                                                                                                          |

### Bu yanıtların dayandığı varsayımlar

- Hub'ın çalıştığı bilgisayarı siz yönetirsiniz. Bu bilgisayarın yöneticisi kasanın kilidini açabilir. Ayrıntılar için [Veriler ve dış bağlantılar](/tr/hub/what_it_holds) sayfasına bakın.
- Panel parolasını yalnızca siz bilirsiniz. Katılma bağlantılarını ve paylaşım bağlantılarını yalnızca panelde oturum açmış biri oluşturabilir.
- Bağlantıları yalnızca göndermek istediğiniz kişilere gönderirsiniz.
- Ziyaretçinin tarayıcısının yüklediği sayfa, seçtiğiniz siteden gelir. Varsayılan site `share.neutrinohub.net` adresidir. Bu site yalnızca statik sayfalar sunar. Siteyi [kendiniz de dağıtabilirsiniz](/tr/share/web_share).

### Korunmayan durumlar

- **Yetkili bir istemcinin veya paylaşım bağlantısının kötüye kullanılması:** Hub bir uygulamayı kimin açabileceğini denetler. Uygulama içindeki işlemler bu denetimin dışındadır. Biri yetki verdiğiniz bir istemciyi veya bir paylaşım bağlantısını kötüye kullanırsa uygulamanın kendi açıklarından yararlanabilir. Bir istemciye yalnızca gereken uygulamalar için yetki verin; kullanmadığınız istemcileri devre dışı bırakın ve kullanmadığınız paylaşımları iptal edin.
- **Hub'ın çalıştığı bilgisayarın başkasının denetimine geçmesi:** Bu bilgisayardaki root kasayı okuyabilir ve geçen trafiği görebilir. Bunun nedeni, hub'ın her bağlantının şifresini iletmeden önce çözmesidir.
- **Elle eklediğiniz alt ağ rotaları:** Böyle bir rota, alt ağdaki her cihazın her portuna erişim verir. Bu erişim hub'ın izin denetimlerinin dışındadır.
- **Hattı dolduran sel saldırıları:** Hub'ın sınırları kendi CPU'sunu ve belleğini korur. Hattın bant genişliğini artıramaz.

## Teknik mimari

### Bağlantı yapısı

![İstemciler, telefon uygulamaları ve ajanlar hub'ın tek portuna Noise ile, ziyaretçi tarayıcıları WebRTC ile bağlanır](/guide/zh/security_topology.svg)

Bağlantı katmanı `transport/` Go modülüdür. Her konumda şöyle çalışır:

| Konum                    | Nasıl çalışır                                                                                                                                                                                  |
| ------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Hub                      | Bağlantı portunu tutan ayrı bir süreç: `neutrino_transport`. Linux'ta root yetkisi olmadan, `neutrino_transport` sistem hesabıyla çalışır. macOS ve Windows'ta root veya SYSTEM olarak çalışır |
| Ajan, masaüstü istemcisi | Python programının başlattığı bir alt süreç                                                                                                                                                    |
| Android, iOS             | Aynı Go kodu, uygulamanın içine kitaplık olarak gömülüdür                                                                                                                                      |
| Tarayıcı ziyaretçisi     | Go kodu çalıştırmaz. Paylaşım sayfası düz JavaScript'tir ve sıkıştırılmış hâli 40 KB'tan küçüktür. Bağlantıyı tarayıcının yerleşik WebRTC'si kurar                                             |

Her cihaz hub'la tek bir TCP bağlantısı sürdürür. Ajan hub'a bağlantıyı kendisi başlatır. Bu yüzden ajanın makinesi hub için port açmaz ve NAT arkasında olabilir.

Bir cihaz hub'ın tüm adreslerine aynı anda bağlanır. El sıkışmayı ilk tamamlayan bağlantıyı tutar.

Go süreci yalnızca baytları taşır; izinleri, biletleri ve eşleştirmeleri Python yönetir. İkisi yerel bir kanal üzerinden haberleşir: Linux ve macOS'ta bir Unix soketi, Windows'ta bir adlandırılmış kanal (named pipe). Go süreci Python'a oturum başlarken bir, her akış açılırken bir sorgu gönderir ve baytlar akarken sorgu göndermez. Python zamanında yanıt döndürmezse hub yeni bağlantıları reddeder; açık akışlar bundan etkilenmez.

### 8443 portunun yol seçmesi

Hub her bağlantının ilk baytlarını okur ve yolu bunlara göre seçer. Böylece her bağlantı ilk baytından itibaren tek bir protokolde kalır.

![Port ilk baytlara göre üye yolunu, ziyaretçi yolunu veya reddi seçer ve bir denetim başarılı olana kadar hiçbir bayt yazmaz](/guide/zh/security_door.svg)

| Bağlantının ilk baytları   | Yol                               | Kaynak                                                             |
| -------------------------- | --------------------------------- | ------------------------------------------------------------------ |
| Bu hub'ın sihirli baytları | Üye yolu: ilk mesaj, Noise, yamux | İstemciler ve ajanlar                                              |
| STUN Binding Request       | Ziyaretçi yolu: DTLS, SCTP, yamux | Etkin bir paylaşım varken tarayıcılar                              |
| Diğer her şey              | Reddedilir                        | Tarama araçları, hatalı istemciler, 0.5 sürümünün TLS bağlantıları |

Sihirli baytlar hub'ın statik açık anahtarından türetilir. Bu yüzden her hub'ınki farklıdır. Başlangıçları hem STUN'dan hem TLS'den farklıdır. Bu yüzden hub'ın yolları ayırt etmesine ilk baytlar yeter.

Tarayıcılar ayrı bir yol kullanır, çünkü bir web sayfası ham TCP bağlantısı açamaz. `wss://` kendinden imzalı bir sertifikada durur. Tarayıcı, bir `https` sayfasındaki `ws://` bağlantısını karışık içerik olarak engeller. WebRTC'nin DTLS'i sayfanın verdiği sertifika parmak izine güvenir. Bu yüzden alan adı ve sertifika yetkilisi gerekmez.

Ziyaretçi yolunda sinyal sunucusu yoktur. Paylaşım sayfası hub'ın IP adresini, portunu, sertifika parmak izini, ufrag, pwd ve bileti bağlantının `#` işaretinden sonraki kısmından okur. Sayfa, oturum tanımının hub tarafını bu bilgilerden kendisi yazar. Tarayıcılar `#` işaretinden sonraki kısmı web sitesine göndermez.

Hub ICE-lite olarak çalışır ve tek bir pasif TCP adayı sunar: bağlantı portu. Bu yüzden paylaşımlar UDP'yi engelleyen ağlarda, SSH rölelerinde ve frp tünellerinde de çalışır.

İlk mesaj, Noise ve yamux WebAssembly'ye derlendiğinde sıkıştırılmış boyutları 1,7 MB olur. Paylaşım sayfası yükleme hızına öncelik verir. Bu yüzden ziyaretçi yolu tarayıcının yerleşik DTLS'i ile şifreler. Erişim hakkını paylaşımın biletiyle kanıtlar.

### Üye yolunda ilk mesaj ve el sıkışma

Üye yolu WireGuard ile aynı Noise kalıbını kullanır: `Noise_IKpsk2_25519_ChaChaPoly_BLAKE2s`. mac1, mac2 ve cookie düzeni de aynıdır. Fark, üye yolunun TCP üzerinde çalışmasıdır, çünkü TCP yerel ağda, SSH rölelerinde, frp tünellerinde ve sanal ağlarda çalışır.

Cihaz her bağlantıyı ilk mesajıyla başlatır. Hub önce mesajdaki sihirli baytları, sonra mac1'i denetler ve Diffie-Hellman değerini ancak ikisi de doğrulandıktan sonra hesaplar. mac1'i hesaplamak için hub'ın açık anahtarı gerekir ve bu anahtar yalnızca katılma bağlantısında bulunur, bu yüzden bağlantısı olmayan bir gönderen bu adımda başarısız olur.

El sıkışma şu kimlik bilgilerini kullanır:

| Kimlik bilgisi        | Nedir                                                               | Geçerlilik                                    | Hub'ın sakladığı                                            |
| --------------------- | ------------------------------------------------------------------- | --------------------------------------------- | ----------------------------------------------------------- |
| Hub statik anahtarı   | Bir Curve25519 anahtar çifti. Açık anahtar katılma bağlantısındadır | `nhub reset all` komutunu çalıştırana kadar   | Özel anahtarı yalnızca transport süreci kullanır            |
| Bilet                 | Rastgele, katılma bağlantısındadır                                  | 30 dakika, tek kullanım                       | SHA-256                                                     |
| Cihaz statik anahtarı | Cihazın bağlantıyı okurken ürettiği Curve25519 anahtar çifti        | Cihaz ayrılana veya eşleştirme silinene kadar | Açık anahtar                                                |
| Token                 | Rastgele, başarılı bir katılmadan sonra döndürülür                  | Eşleştirmeyle aynı                            | SHA-256, sonraki her el sıkışmanın PSK'sı olarak kullanılır |

Her el sıkışma, cihazın statik özel anahtarını ve token'ını birlikte kanıtlar. Cihazın özel anahtarı yalnızca eşleştirme dosyasında bulunur, bu yüzden saklanan açık anahtar ve token karması cihazı taklit etmeye yetmez. Cihaz hub'ı bağlantıdaki açık anahtarla doğrular, bu yüzden hub'ı taklit eden bir sunucu el sıkışmayı tamamlayamaz.

İlk mesajın şifreli kısmı bir zaman damgası taşır. Hub her cihaz açık anahtarı için en son zaman damgasını kaydeder. Daha yeni olmayan bir ilk mesajı reddeder. Bu yüzden yakalanıp yeniden gönderilen bir ilk mesaj yanıt almaz.

Her el sıkışma yeni geçici anahtarlar kullanır. Bu yüzden sızan uzun süreli bir özel anahtar eski trafiğin şifresini çözemez. Bir oturum, bitene kadar anahtarlarını korur.

### Taramaya karşı koruma

| Düzen                                                                          | Etkisi                                                                                     |
| ------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------ |
| mac1 veya paylaşımın HMAC denetimi başarılı olana kadar hub hiçbir bayt yazmaz | Bağlantısı olmayan bir gönderen yalnızca TCP'nin kendi paketlerini görür                   |
| Hub her bağlantıdan rastgele sayıda bayt okuduktan sonra bağlantıyı reddeder   | Bağlantının koptuğu yerden sihirli baytlar bayt bayt tahmin edilemez                       |
| Hub her bağlantıyı rastgele bir süre tuttuktan sonra sıfırlar                  | Süreye bakarak yanlış sihirli baytlar, yanlış mac1 ve kapalı ziyaretçi yolu ayırt edilemez |
| Bağlantılar her zaman RST ile kapanır                                          | RST veya FIN, okunmamış veri kalıp kalmadığını göstermez                                   |
| İlk mesaj ve yanıt rastgele uzunlukta dolgu taşır                              | Trafiği sabit bir paket uzunluğu ele vermez                                                |
| Etkin paylaşım yokken ziyaretçi yolu kapalıdır                                 | Paylaşım yokken bir STUN bağlantısı diğer hatalı bağlantılarla aynı tepkiyi alır           |

Deney makinelerinde hub; boş bağlantılara, rastgele baytlara, HTTP'ye, TLS el sıkışmalarına, hatalı ilk mesajlara ve hiçbir paylaşımla eşleşmeyen STUN'a hiçbir veri döndürmez. Paket yakalamalarında içerik taşıyan paket görünmez. nmap hizmeti yalnızca port numarasından tahmin edebilir.

### DoS'a karşı koruma

Şu sınırlar portun tamamına uygulanır. Kaynak adrese göre sayılmazlar, çünkü SSH röleleri ve frp üzerinden gelen her bağlantı geri döngü (loopback) adresinden gelir.

| Kaynak                  | Sınır                                                                                                                            | Sınıra ulaşıldığında                                                                                                                                                          |
| ----------------------- | -------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Bağlantı yerleri        | Henüz kabul edilmemiş bağlantıların toplam bir üst sınırı vardır                                                                 | Hub önce tutulan reddedilmiş bağlantıları, sonra en eski tamamlanmamış el sıkışmaları, sonra en eski bağlantıları kapatır                                                     |
| Bellek                  | Tutulan bir bağlantı yalnızca ilk baytlarının arabelleğini kullanır. Hub okumayı bırakır ve TCP akış denetimi göndereni durdurur | Her bağlantı en fazla bir çekirdek alma arabelleği kullanır                                                                                                                   |
| CPU                     | DH yalnızca mac1 geçtikten sonra çalışır. Eş zamanlı el sıkışmaların üst sınırı vardır                                           | Yeni bağlantılar hiçbir bayt yazılmadan hemen kapanır                                                                                                                         |
| Yük yüksekken CPU       | Süren ilk mesajlar çok fazlaysa geçerli bir mac2 gerekir                                                                         | Hub bir cookie yanıtı gönderir ve bağlantıyı kapatır. Gönderen, hub'ın kendisine yazdığını okuyabildiğini kanıtlamak zorundadır. Cookie'ler belirli aralıklarla geçersiz olur |
| Kabul süresi            | El sıkışmanın ve tüm kabul sürecinin ayrı süre sınırı vardır                                                                     | Bağlantı kapanır                                                                                                                                                              |
| Katılma biletleri       | Kısa sürede çok fazla hatalı kimlik bilgisi                                                                                      | Yeni katılmalar duraklar. Eşleştirilmiş cihazlar her zamanki gibi bağlanır                                                                                                    |
| Kabul edilmiş oturumlar | Oturum sayısının ve oturum başına akış sayısının üst sınırı vardır                                                               | Yeni oturumlar veya yeni akışlar reddedilir                                                                                                                                   |
| Akış belleği            | Her akışın penceresinin ve tüm akışların toplam belleğinin üst sınırı vardır                                                     | Pencere büyümez ve gönderen durur                                                                                                                                             |
| Çerçeve boyutu          | Denetim çerçevelerinin ve kayıtların boyut sınırı vardır                                                                         | Oturum sona erer veya akış sıfırlanır                                                                                                                                         |

Taramalar ve sel saldırıları başarısız katılma sayılmaz. Zaman aşımları, hatalı ilk mesajlar ve bozuk veriler hatalı kimlik bilgisi değildir. Bu yüzden bu trafik yeni cihazlarınızın katılmasını duraklatamaz.

Hatalı bağlantıların her yeri doldurduğu testlerde gerçek bir ajan katılmayı 1 saniyenin altında tamamlar. Bağlantısı olmayan bir gönderen hub'dan hiçbir paket almaz. Bu yüzden bu yolda trafik büyütme (amplification) yoktur.

### Verilerin iletilmesi

Bu örnek bir web uygulamasını izler. Şemadaki numaralar sonraki adımlarla eşleşir:

![Veri istemcinin yamux akışıyla hub'a gider. Hub izni denetler ve akışı ajandaki bir akışa bağlar](/guide/zh/security_relay.svg)

1. Tarayıcı, istemcinin dinlediği yerel porta bağlanır: `127.0.0.1:<local-port>`.
1. İstemcinin aktarım katmanı mevcut oturumda bir yamux akışı açar. İlk kayıt `open {kind: connect, id}` olur. `id` uygulamanın giriş kimliğidir ve kayıtta adres bulunmaz.
1. Hub'ın aktarım katmanı Python'a bir sorgu gönderir. Python türü, makineyi ve girişi bu cihazın izinlerine göre denetler. Hedefi hub'ın kendi kayıtlarından alır.
1. Hub, hedef makinedeki ajanın oturumunda başka bir akış açar.
1. Ajan portun yayımlandığını doğrular, sonra uygulamanın portuna bağlanır: `127.0.0.1:<app-port>`. Ajan yayımlanmamış portları reddeder. Bu yüzden hub'ın denetimindeki bir hata da başka bir portu açamaz.
1. İki taraf da kabul ettikten sonra hub'ın aktarım katmanı iki akış arasında baytları kopyalar. Python'a başka sorgu göndermez.
1. Ziyaretçi istekleri de aynı iletim yolunu izler. Service Worker, uygulama sayfasının isteklerini `shell.js` dosyasına iletir. Bu dosya istekleri HTTP/1.1 olarak veri kanalındaki bir `connect` akışına yazar. Ziyaretçi oturumu yalnızca paylaşılan girişi açabilir. Hub `shell`, `exec` ve `file` akışlarını hemen kapatır.

Cihazdan hub'a ve hub'dan ajana giden kısımlar ayrı ayrı şifrelenir. Hub verinin şifresini iletmeden önce çözer. Böylece evde de dışarıda da bağlantılar tek bir yoldan gider ve tek bir izin denetiminden geçer.

Bir izni geri aldığınızda hub, bu iznin kapsadığı akışları ve oturumları hemen kapatır. Hub sonraki akışı yeni izinlere göre denetler ve cihaz yeniden bağlanmaz.

Tüm akışlar tek bir TCP bağlantısını paylaşır. Bunun bedelleri şunlardır:

- Bir paket kaybolduğunda bu bağlantıdaki her akış, yeniden gönderim gelene kadar durur.
- 100 ms gidiş dönüş süresinde 3 KB'lık bir istek boştaki bir oturumda 102 ms sürer. Bir dosya kopyalanırken 200 ms, en fazla 300 ms sürer.

### Uygulamalar doğrudan açığa çıkmaz

Neutrino Hub'ın tasarım amaçlarından biri, uygulamaları ağda doğrudan açıkta bırakmamaktır. Bir dış erişim yolunu açmak, uygulama açıklarını yabancılara açmaz. Nedenleri şunlardır:

- **Dışarıya yalnızca bağlantı portu bakar:** Bir dış erişim yolu dış ağlara yalnızca bağlantı portunu açar. Panelin ve uygulamaların portları dış ağlara kapalı kalır.
- **Yetkisi olmayan istemciler uygulamayı göremez:** Hub'ın bir istemciye gönderdiği durum yalnızca izinlerin verdiği uygulamaları listeler. Bu yüzden yetkisi olmayan bir istemcinin **Uygulamalar** sayfasında bu uygulama yoktur.
- **Yetkisi olmayan istemciler uygulamayı açamaz:** Bir istemci uygulamanın girişine doğrudan istek gönderirse hub izinleri denetler ve isteği reddeder.
- **Uygulamalar yalnızca yerel makinede dinler:** Neutrino Hub'ın dağıttığı web uygulamaları yalnızca `127.0.0.1` adresini dinler. Onlara ajanın ileticisi erişir.
- **Paylaşım bağlantısı tek bir uygulamayı açar:** Paylaşım bağlantısı olan bir ziyaretçi yalnızca paylaşılan uygulamayı açabilir.

Şunlar bağlantı portunu kullanmaz ve bu korumanın dışındadır:

- **Bildirdiğiniz hizmetler:** Bunlar kendi adreslerini dinler. Aynı ağdaki cihazlar onlara doğrudan bağlanabilir. Bu hizmetler kendi oturum açma düzenlerine dayanır.
- **Linux'ta yerel ağ adresine bağlanan konteyner portları:** Aynı ağdaki cihazlar bunlara doğrudan bağlanabilir.
- **Windows ve macOS'ta dosya paylaşımı:** Sistemin yerleşik SMB hizmetini kullanır. Aynı ağdaki cihazlar doğrudan bağlanabilir. Hesapla oturum açmaya dayanır.
- **Makinede kendiniz çalıştırdığınız diğer hizmetler:** Bunların dışarıya açık olup olmadığını sistem güvenlik duvarı belirler.

### Protokol 4 ve protokol 3

0.6.0 protokol 4'ü, 0.5.2 protokol 3'ü kullanır ve ikisi uyumlu değildir. 0.6 hub'ına bağlanan bir 0.5 cihazı hiçbir veri almaz, bu yüzden yükseltmeden sonra cihazların yeniden katılması gerekir. Ayrıntılar için [0.5 sürümünden yükseltme](/tr/hub/upgrade) sayfasına bakın.

| Öğe                    | Protokol 3 (0.5.2)                                                                           | Protokol 4 (0.6.0)                                           |
| ---------------------- | -------------------------------------------------------------------------------------------- | ------------------------------------------------------------ |
| Hub'daki süreç         | Panelin Python süreci                                                                        | Ayrı bir Go süreci, Linux'ta root yetkisi olmadan            |
| Şifreleme              | TLS 1.2 veya sonrası                                                                         | Noise_IKpsk2_25519_ChaChaPoly_BLAKE2s                        |
| Hub'ın doğrulanması    | Sertifikanın sabitlenmiş SHA-256 parmak izi                                                  | Bağlantıdaki statik açık anahtar                             |
| Cihazın doğrulanması   | Bağlantı açıldıktan sonra `hello` içinde gönderilen token                                    | El sıkışma statik özel anahtarı ve token'ı birlikte kanıtlar |
| Tarama sırasında       | Herkes TLS el sıkışmasını tamamlayabilir ve tarama hizmetleri sertifikayı dizine ekleyebilir | Hub hiçbir bayt yazmaz                                       |
| Çoklu akış             | Tek bir WebSocket, her ikili çerçevenin başında 4 baytlık akış kimliği                       | go-yamux                                                     |
| Akış başına pencere    | Sabit 1 MiB                                                                                  | Gidiş dönüş süresiyle büyür                                  |
| Tarayıcı ziyaretçileri | Desteklenmez                                                                                 | WebRTC                                                       |

Ölçülen sonuçlar şunlardır:

| Öğe                                                          | Protokol 3                 | Protokol 4                       |
| ------------------------------------------------------------ | -------------------------- | -------------------------------- |
| SMB indirme, 100 ms gidiş dönüş                              | 4,7 MB/s                   | 25,8 MB/s                        |
| SMB yükleme, 100 ms gidiş dönüş                              | 4,9 MB/s                   | 26,4 MB/s                        |
| SMB indirme, yerel ağ                                        | 243 MB/s                   | 433 MB/s                         |
| Aktarılan 1 GiB başına hub CPU süresi, 100 ms gidiş dönüş    | 5,5 sn                     | 2,1 ile 2,8 sn                   |
| code-server soğuk başlatmadan ilk ekrana, 100 ms gidiş dönüş | 5,85 sn                    | 2,84 sn                          |
| Hub belleği                                                  | 137 MiB (tüm panel süreci) | 12 ile 15 MiB (transport süreci) |

Testler tek bir bilgisayardaki üç sanal makinede istemciyi, hub'ı ve ajanı çalıştırır. Her makinede 4 çekirdek, 4 GiB bellek ve Ubuntu 22.04 vardır. Test 2 GiB'lık bir SMB kopyalamasıdır; sonuç 3 çalıştırmanın ortancasıdır ve gidiş dönüş gecikmesini netem taklit eder. Protokol 3 sütunu 0.5.2 ile aynı 1 MiB pencereyi kullanır.

Yerel ağ sonuçlarını tek bilgisayar sınırlar. 100 ms sonuçlarını Ubuntu'nun varsayılan TCP arabellekleri sınırlar. 0.6.0 sistemin TCP ayarlarını değiştirmez. Aynı koşullarda düz TCP yaklaşık 30 MB/s'ye ulaşır.
