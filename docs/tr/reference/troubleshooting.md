---
description: "Neutrino Hub, ekranda gördüğünüz her iletinin ve hata kodunun nedenini ve çözümünü listeler."
---

# Sorun giderme

Ekranınızdaki bir iletinin veya hata kodunun nedenini ve çözümünü sonraki maddelerde bulabilirsiniz.

Maddeler ekrana göre gruplanmıştır. Her madde önce nedeni, sonra çözümü verir. Ekranınızdaki metni veya kodu aramak için Ctrl+F tuşlarına basın. En sık görülen maddeler şunlardır:

- [**Tekrarlanan hatalardan sonra kilitlendi.**](#panel-erisimi-ve-oturum-acma): `sudo nhub unlock` komutunu çalıştırın.
- [Unutulan panel parolası](#panel-erisimi-ve-oturum-acma): `sudo nhub reset password` komutunu çalıştırın.
- [**Hub yanıt vermedi**](#istemci-hub-satırı): Hub'ın çalıştığını denetleyin, sonra bir dış erişim yolu açın. Ayrıntılar için [Dış erişim yolu seçme](/tr/access/ways_in) sayfasına bakın.
- [**Hub anahtarı uyuşmuyor**](#istemci-hub-satırı): Hub sıfırlanmıştır. **Ayrıl** düğmesine tıklayın, sonra yeni bir bağlantıyla katılın.
- [`agent_offline`](#genel-hatalar): O makinede `sudo nagent status` komutunu çalıştırın.
- [`download_failed`](#makine-sayfası-kurma-baslatma-kaldırma): O makinenin ve hub'ın ağını denetleyin.
- [**Bu bağlantı artık geçerli değil.**](#paylasım-baglantıları): Paylaşım sona ermiştir. Yeni bir paylaşım bağlantısı oluşturun.

![İstemcinin hub sayfası, satırda Hub anahtarı uyuşmuyor görünüyor](/guide/en/reference_troubleshooting_01_untrusted.webp)

## Genel hatalar

### `agent_offline`

Kullanmak istediğiniz makine hub'a bağlı değil. Makineyi yeniden bağlamak için:

1. O makinede `sudo nagent status` komutunu çalıştırın ve `service` ile `heartbeat` satırlarına bakın.
1. Hizmet durmuşsa `sudo nagent start` komutunu çalıştırın.
1. Panelde makine çevrimiçi olana kadar bekleyin, sonra işlemi yeniden deneyin.

### `hub_unreachable`

Hub'ın bağlantı portuna ulaşılamıyor. Bu port varsayılan olarak 8443'tür. Bağlantıyı geri getirmek için:

1. Hub'ın bilgisayarının açık olduğunu denetleyin, sonra `nhub status` komutunu çalıştırın. `transport` satırında `running` görünmelidir.
1. Hub'ın yerel ağının dışındaysanız **Dış erişim** sayfasında bir yolun açık olduğunu denetleyin.
1. **Ağ** sayfasında **Erişim kapsamı** bölümünü denetleyin. Kullandığınız ağın orada açık olması gerekir.

### `permission_denied`

Bu istemcinin bu türde izni yok ya da izin o makineyi kapsamıyor.

Panelin **İstemciler** sayfasında bu istemcinin satırındaki **İzinler** düğmesine tıklayın. İlgili izni açın, sonra **İzinleri uygula** düğmesine tıklayın.

### `control_unavailable`

Hub meşgul ve zamanında yanıt döndürmedi. Bu bir gecikme sayılır. Program otomatik olarak yeniden dener ve sizin bir şey yapmanız gerekmez.

### `result_too_large`

Makinenin yanıtı, bir kaydın tutabileceği 65536 bayttan (64 KiB) büyüktü. Bu yüzden ajan yanıtın yerine bu kodu gönderdi. Panel **Makinenin yanıtı, bir kaydın tutabileceği 65536 bayttan büyüktü.** iletisini gösterir.

### `vault_locked`

Hub'da bu makinedeki kasayı açan geçerli bir anahtar yok. Bu yüzden hub kimlik bilgilerini okuyamaz.

**Ayarlar** sayfasında bir yedeği geri yükleyin. Yedek alınırken belirlenen kasa parola ifadesini girin.

## Panel erişimi ve oturum açma

### Tarayıcı panel adresini açamıyor

Hizmet çalışmıyor, port değişmiş ya da cihazınız **Erişim kapsamı** dışında. Nedeni bulmak için:

1. Hub'ın bilgisayarında `nhub status` komutunu çalıştırın. `web` satırında `running` görünmelidir.
1. Panelin geçerli adresini görmek için `sudo nhub open --print` komutunu çalıştırın.
1. Panelde **Ağ** sayfasındaki **Portlar** ve **Erişim kapsamı** bölümlerini denetleyin.

### Panel portu değiştikten veya HTTPS'ye geçildikten sonra oturumun kapanması

Bu değişiklik her oturumu sonlandırır. Bu beklenen davranıştır. Tarayıcının açtığı yeni adreste yeniden oturum açın.

### Bu tarayıcıdaki eski bir oturum bu girişi engelliyor

Tarayıcı, HTTPS portu için eski bir oturum kaydı tutuyor. **Eski oturumu temizle** bağlantısına tıklayın, sonra oturum açın.

### Tekrarlanan hatalardan sonra kilitlendi

Parola arka arkaya çok kez yanlış girildi. Hub'ın bilgisayarında `sudo nhub unlock` komutunu çalıştırın. Komut SSH engelini de kaldırır.

### Unutulan panel parolası

Panel parolası okunamaz, yalnızca değiştirilebilir. Parolayı değiştirmek için:

1. Hub'ın bilgisayarında `sudo nhub reset password` komutunu çalıştırın.
1. `y` yazın, sonra yeni parolayı girin. Herkesin oturumu kapanır ve yeni parolayla yeniden oturum açarsınız.

### Unutulan kasa parola ifadesi

Eski parola ifadesiyle alınan yedekler açılamaz. Çalışan hub çalışmaya devam eder. Yeni bir parola ifadesiyle baştan başlamak için:

1. `sudo nhub vault rekey` komutunu çalıştırın ve yeni parola ifadesini belirleyin.
1. **Ayarlar** sayfasında yeni bir yedek indirin ve bundan sonra bu yedeği kullanın.

### `setup_in_progress`

Bu hub'ın sihirbazı zaten çalışıyor. Sihirbaz bitene kadar bekleyin ya da sihirbaz sayfasına dönüp devam edin.

## Panelin HTTPS sertifikası

Bu maddeler yalnızca panelin HTTPS portunu kapsar. Cihazların hub'a nasıl bağlandığıyla ilgileri yoktur.

### Tarayıcının sertifikayı güvenilmez bulması

Bu cihazda hub'ın sertifikası yok. **Ayarlar** sayfasında **Sertifikayı kur** düğmesine tıklayın, adımları izleyin, sonra tarayıcıyı yeniden başlatın.

### HTTPS'yi aç düğmesinin gri olması

**HTTPS'yi aç** gri görünür ve **Önce sertifikayı yükleyin ve tarayıcıyı yeniden başlatın.** iletisini gösterir. Bunun nedeni, bu tarayıcının hub'ın sertifikasına güvenmemesidir. HTTPS'yi açmak için:

1. **Ayarlar** sayfasında **Sertifikayı kur** düğmesine tıklayın, adımları izleyin, sonra tarayıcıyı yeniden başlatın.
1. Paneli `http://` adresinden açın, sonra **HTTPS'yi aç** düğmesine tıklayın.

### Aynı bilgisayarda Firefox'un uyarması, Chrome'un uyarmaması

Firefox kendi sertifika listesini tutar. **Sertifikayı kur** içindeki Firefox adımlarını yineleyin.

### Bir ayar değişikliğinden sonra her tarayıcının uyarması

Biri **Sertifikayı yeniden oluştur** düğmesine tıkladı. Her cihazın sertifikayı yeniden kurması ve tarayıcıyı yeniden başlatması gerekir.

### Tarayıcının sertifikayı başka bir ada ait bulması

Adres çubuğundaki adres sertifikada yok. Sertifika hiçbir genel adres içermez. Paneli sertifikada listelenen bir ad veya adresle açın.

### `https_authority_missing`

Bu hub'ın henüz bir sertifika yetkilisi yok. Önce **Ayarlar** sayfasında bir tane oluşturun.

### `https_reset_over_https`

Sertifika yalnızca HTTP adresinden yeniden oluşturulabilir. Paneli `http://` adresinden açın ve yeniden deneyin.

## Ayarlar sayfası ve sihirbaz

Bir yedeği geri yüklerken hata kodu `backup_` veya `vault_passphrase_` ile başlayabilir. Böyle bir kod, hub'ın hiçbir şeyi geri yüklemediğini ve ayarlarınızın değişmediğini gösterir. Bu bölümün son üç kodu hub'ı güncellerken görünür.

### `backup_wrong_extension`

Seçilen dosya panelin dışa aktardığı bir yedek değil. Panelin indirdiği bir yedek dosyası seçin.

### `backup_unrecognized`, `backup_corrupt`

Hub bu dosyayı tanıyamıyor ya da dosya bozuk. Başka bir yedek kullanın.

### `backup_mode_unavailable`

Bu hub'da yedekteki ağ modu yok. Başka bir yedek ya da eşleşen sürümün hub'ını kullanın.

### `vault_passphrase_needed`, `vault_passphrase_wrong`

Parola ifadesi boş ya da yanlış. Bu yedek alınırken belirlenen kasa parola ifadesini girin.

### Geri yüklemeden sonra uygulama işleminin bitmemesi

Dosyalar geri yüklendi, ancak uygulama işleminin adımlarından biri başarısız oldu. İletişim kutusunun gösterdiği nedeni giderin, sonra `sudo nhub apply` komutunu çalıştırın.

### `health_gate_failed`

Yeni sürüm süre sınırı içinde yanıt döndürmedi. Bu yüzden hub eski sürümü geri yükledi. Nedeni bulmak için günlükleri okuyun, sonra yeniden güncelleyin.

### `disk_space_short`

Diskte yeni sürümü kaydedecek yer yok. Biraz yer açın, sonra yeniden güncelleyin.

### `release_major`

Yeni bir ana sürüme panelden yükseltilemez. O sürümün yükseltme kılavuzunu elle izleyin, örneğin [0.5 sürümünden yükseltme](/tr/hub/upgrade).

## Kimlik bilgileri sayfası

### `key_is_public`

Yapıştırılan anahtar bir açık anahtar. Buraya eşleşen özel anahtarı, yani `.pub` uzantısı olmayan dosyayı yapıştırın.

### `key_passphrase_needed`

Bu özel anahtar bir parola ifadesiyle korunuyor. Anahtarla birlikte parola ifadesini de girin.

## Ajanlar sayfası

### `unsupported_remote_install`

**SSH ile ekle** yalnızca Linux'a kurar. Önce o makineye ajanı kurun, sonra **Bağlantıyla ekle** yolunu kullanın.

### `key_passphrase_not_stored`

**SSH ile ekle** veya **Yeniden kur** iletişim kutusu **Bu anahtar parola ifadesiyle korunuyor ve hub onu açamıyor. Anahtarı Kimlik bilgileri sayfasında parola ifadesiyle birlikte ekleyin.** iletisini gösterir. Hub bu anahtarı parola ifadesi olmadan saklıyor. **Kimlik bilgileri** sayfasında **Anahtar ekle** düğmesine tıklayın. Özel anahtarı yapıştırın ve **Anahtar parola ifadesi** alanını doldurun. Ardından iletişim kutusunda yeni anahtarı seçin.

### `install_credentials_invalid`

O makine bu oturum açma bilgilerini reddediyor. Kullanıcı adını, anahtarı veya parolayı denetleyin.

### `agent_package_missing`

Hub'da bu platform için ajan paketi yok. O makinede ajanı kurulum betiğiyle kurun.

### `transport_key_missing`

Bağlantı portu henüz hazır değil. Bağlantıyı daha sonra yeniden oluşturun.

### `wol_no_mac`

Bu makine hiç MAC adresi bildirmedi. Bu yüzden uyandırılamaz. Makine bir kez çevrimiçi olduktan sonra uyandırılabilir.

### `reinstall_failed`, `update_failed`

Ajanın yeniden kurulumu veya güncellemesi başarısız oldu. O makinede kurulum betiğini yeniden çalıştırın.

## Dış erişim sayfası

Bu gruptaki maddeler her dış erişim yolu için geçerlidir.

### Kasa kilitli

Bu, önceki `vault_locked` maddesiyle aynıdır. **Ayarlar** sayfasında bir yedeği geri yükleyin.

### `overlay_switch_failed`

Hub bir dış erişim yolunun programını başlatamadı veya durduramadı. Neden koddan sonra görünür. Nedeni giderin, sonra uygulama düğmesine yeniden tıklayın.

## Dış erişim sayfası: sanal ağlar

### `overlay_subnet_overlap`

Sanal ağın alt ağı başka bir sanal ağla veya bu makinenin ağıyla çakışıyor. EasyTier adresini değiştirin ya da **Ağ** sayfasında yerel ağ adresini değiştirin. NetBird'ün adres aralığı kendi konsolunda değişir. Ayrıntılar için [NetBird'ün atadığı adres aralığını değiştirme](/tr/access/netbird#netbird-un-atadıgı-adres-aralıgını-degistirme) bölümüne bakın.

### `overlay_range_blocked`

Bu sanal ağın adres aralığı bu makinenin kendi ağlarından biriyle çakışıyor. Bu yüzden sanal ağ başlamadı. Dış erişim sayfasındaki **Sanal ağ adres aralıkları** tablosunda çakışan satırda **Çakışma** görünür ve nerede değiştirileceğini belirtir. EasyTier elle moddaysa ayarlarında **Başka bir aralık seç** düğmesine tıklayın.

### `easytier_range_exhausted`

`10.0.0.0/8` içindeki her aralığı bir sanal ağ kullanıyor. Bu yüzden **Başka bir aralık seç** boş aralık bulamıyor. Bir aralığı boşaltmak için kullanmadığınız bir sanal ağı kapatın, sonra yeniden deneyin.

### `easytier_range_console`

Konsol modundaki EasyTier'ın adres aralığı, EasyTier konsolunda bu ağın ayarlarından değişir. Panelden değiştirilemez.

### `overlay_route_overlap`

Bir sanal ağ rotası bu makinenin ağıyla çakışıyor. Bu rotayı, sanal ağı yöneten konsolda değiştirin.

### `overlay_default_route_refused`

Konsol hub'a bir varsayılan rota gönderdi. Hub bu rotayı kaldırdı ve internete her zamanki gibi kendi üst bağlantısıyla çıkar. Bu rotayı konsolda da silin.

### `overlay_not_integrated`, `overlay_not_supported`

Hub'ın paketinde bu sanal ağın derlemesi yok ya da bu makine için bir derleme yok. Başka bir dış erişim yolu kullanın.

### `overlay_leave_failed`

**Ayrıl** düğmesine tıkladıktan sonra hub NetBird veya Tailscale ağından ayrılamadı. Neden koddan sonra görünür. Nedeni giderin, sonra **Ayrıl** düğmesine yeniden tıklayın.

### `easytier_config_server_invalid`

Konsol adresi yanlış. Adresi EasyTier konsolundan yeniden kopyalayın.

### `easytier_invalid`

Elle modda önyükleme eşi yok. En az bir tane girin.

### `easytier_secret_missing`

Elle modda ağ parolası yok. Bu durum, parolayı **Unut** düğmesiyle sildikten sonra görülür. **Ağ parolası** alanını doldurun, sonra **EasyTier ayarlarını uygula** düğmesine tıklayın.

### NetBird'de katılmadı durumu

Hub'ın NetBird kimliği yok ya da oturumunun süresi doldu. Yeni bir setup key ile yeniden katılın.

### NetBird'de Yönetim düzlemine ulaşılamıyor iletisi

Hub NetBird yönetim düzlemine bağlanamıyor. Bu makinenin üst bağlantısını ve DNS'ini denetleyin.

### NetBird'de çalışmıyor durumu

NetBird çalışmıyor. Kartı kapatıp yeniden açın, sonra **Dış erişimi uygula** düğmesine tıklayın.

### EasyTier'da Henüz hiçbir makine katılmadı iletisi

Diğer makinedeki ağ adı veya parola farklı. Komutu yeniden kopyalayın ve o makinede yeniden çalıştırın.

### `tailscale_invalid`

**İstemci kimliği** ya da **Etiket** yanlış biçimde ya da **İstemci gizli anahtarı** boş. İstemci kimliğini ve gizli anahtarı Tailscale konsolundan yeniden kopyalayın. Etiketi `tag:neutrino` biçiminde yazın, sonra **OAuth istemcisini kaydet** düğmesine tıklayın.

### `tailscale_join_failed`

Hub'ın tailscaled programı tailnet'e katılamadı. Neden koddan sonra görünür. Nedeni giderin, sonra **OAuth istemcisini kaydet** düğmesine yeniden tıklayın.

### Tailscale'de Yapılandırılmadı durumu (`tailscale_not_configured`)

Hub bir tailnet'e katılmadı ve kayıtlı eksiksiz bir OAuth istemcisi yok. **İstemci kimliği**, **İstemci gizli anahtarı** ve **Etiket** alanlarını doldurun, sonra **OAuth istemcisini kaydet** düğmesine tıklayın.

### OAuth istemcisi reddedildi (`tailscale_oauth_refused`)

Tailscale bu OAuth istemcisini reddediyor. İstemci silinmiş ya da `auth_keys` için yazma izni yok.

1. Tailscale konsolunda **Trust credentials** sayfasını açın. `auth_keys` için yazma izni ve etiketinizle bir OAuth istemcisi oluşturun.
1. **İstemci gizli anahtarı** satırında **Değiştir** düğmesine tıklayın, sonra yeni istemci kimliğini ve gizli anahtarı girin.
1. **OAuth istemcisini kaydet** düğmesine tıklayın. Kart ardından **Bağlandı** gösterir.

### Etikete izin verilmiyor (`tailscale_tag_refused`)

Bu OAuth istemcisi girdiğiniz etiketi veremez. Tailscale konsolunda etiketi tailnet ilkesinin `tagOwners` bölümüne yazın ve OAuth istemcisine ekleyin. İsterseniz **Etiket** alanını istemcinin zaten sahip olduğu bir etiketle değiştirin. Sonra **OAuth istemcisini kaydet** düğmesine tıklayın.

### Denetim sunucusuna ulaşılamıyor (`tailscale_unreachable`)

Tailscale sunucuları geçerli bir yanıt döndürmedi. Bu makinenin üst bağlantısını ve DNS'ini denetleyin, sonra **OAuth istemcisini kaydet** düğmesine tıklayın.

### Sanal ağ üzerinden hub'a bağlanamama

**Erişim kapsamı** içinde sanal ağ kapalı. **Ağ** sayfasında sanal ağı açın, sonra **Erişim kapsamını uygula** düğmesine tıklayın.

## Dış erişim sayfası: frp

### `frpc_missing`

Hub'ın paketinde frpc yok. Hub'ı aynı makineye yeniden kurun.

### `frps_host_invalid`

**Sunucu adresi** ne bir IP adresi ne de bir ana makine adı. Düzeltin, sonra **Kendi frp sunucusunu uygula** düğmesine tıklayın.

### Kendi frp sunucusunda Yapılandırılmadı durumu

**Sunucu adresi** boş. Doldurun, sonra **Kendi frp sunucusunu uygula** düğmesine tıklayın.

### `frp_credential_refused`

Sağlayıcı bu oturum açma bilgilerini reddediyor. Erişim anahtarını yeniden kopyalayın ya da yeniden oturum açın.

### `frp_not_signed_in`, Oturum açılmadı

Sağlayıcıda oturum açmadınız ya da oturumun süresi doldu. [OpenFrp](/tr/access/openfrp) ve [ChmlFrp](/tr/access/chmlfrp) sayfalarındaki gibi yeniden oturum açın. SakuraFrp için erişim anahtarını yeniden kaydedin.

### `frp_tunnel_unknown`

Seçili tünel hesabın listesinde artık yok. Listeyi yenileyin ve listelenen bir tüneli seçin.

### `frp_vendor_unreachable`

Hub sağlayıcıdan kullanılabilir bir yanıt almadı. Hub'ın üst bağlantısını ve DNS'ini denetleyin, sonra yeniden deneyin.

### `frp_config_unusable`

Sağlayıcının döndürdüğü yapılandırmada bu tünel yok. Sağlayıcının konsolunda denetleyin, sonra listeyi yenileyin.

### Etkin, bağlı değil

Oturum açtınız, ancak henüz tünel seçmediniz. Bir satır seçin, sonra **Tüneli uygula** düğmesine tıklayın.

### Yerel port kullanımda

Yerel portu başka bir program kullanıyor. SakuraFrp 18443, OpenFrp 18444, ChmlFrp 18445, kendi frp sunucusu 18446 portunu kullanır. O programı durdurun, sonra kartı kapatıp yeniden açın.

### Karttaki diğer kırmızı yazılar

Sağlayıcının tünelinde veya sunucusunda bir sorun var. O sağlayıcının sayfasını [Dış erişim yolu seçme](/tr/access/ways_in) sayfasından açın. Kendi frp sunucusunda her kırmızı yazının kendi nedeni vardır:

- **Düğümde oturum açılamadı**: Sunucu token'ı reddediyor ya da token gerektiriyor ve kayıtlı token yok. **Token** satırında **Değiştir** düğmesine tıklayın ve sunucunun `auth.token` değerini girin.
- **Düğüm tüneli reddetti**: Sunucunun `allowPorts` ayarında **Dış port** yok. Portu sunucuya ekleyin ya da başka bir port seçin.
- **Düğüme ulaşılamıyor**: Sunucu çalışmıyor ya da güvenlik duvarı **Sunucu portu** değerini engelliyor.

## Dış erişim sayfası: SSH rölesi

### `relay_host_invalid`, `relay_account_invalid`

**Sunucu** ya da **Hesap** boş, boşluk içeriyor ya da kısa çizgiyle başlıyor. Hesap ayrıca `@` içeremez. Sunucu olarak yalnızca ana makine adını veya IP adresini girin. Hesabı kendi alanına girin.

### `relay_ssh_missing`

Bu makinede OpenSSH istemcisi yok. OpenSSH istemcisini kurun, sonra SSH rölesini yeniden açın.

### `relay_apply_failed`

Hub SSH rölesinin ayarlarını uygulayamadı. Neden koddan sonra görünür. Nedeni giderin, sonra **SSH rölesini uygula** düğmesine yeniden tıklayın.

### SSH rölesinde Bağlanıyor durumu

İlk denetim henüz bitmedi. Bir dakika sonra yeniden bakın.

### SSH rölesinde Yapılandırılmadı durumu

Sunucu, hesap veya kimlik bilgisi boş. Bunları doldurun, sonra **SSH rölesini uygula** düğmesine tıklayın.

### Kimlik doğrulama başarısız

Sunucu bu anahtarı veya bu parolayı reddediyor. Sunucudaki `authorized_keys` dosyasını ya da parolayı denetleyin.

### Sunucu dinlemeye izin vermedi

Sunucu dinleme isteğini reddediyor, bu portu başka bir program kullanıyor ya da hub'ın eski bir bağlantısı portu hâlâ tutuyor. `permitlisten` ayarını denetleyin, sonra portu boşaltın. Sunucunun SSH ayarlarına `ClientAliveInterval 15` ve `ClientAliveCountMax 3` ekleyin, sonra SSH'ı yeniden başlatın. Sunucu eski bir bağlantıyı yaklaşık 45 saniyede temizler. Port zaten takılı kaldıysa portu tutan sshd oturumunu sonlandırın ya da başka bir port seçin.

### Dış port kapalı

Yönlendirme çalışıyor, ancak genel adres yanıt döndürmüyor. SSH rölesinde `GatewayPorts` ayarını ve güvenlik duvarını denetleyin. Kendi frp sunucusunda sunucunun güvenlik duvarının dış portu geçirdiğini denetleyin. Başka bir frp hizmetinde sağlayıcıya danışın.

### Ana makine anahtarı değişti

Sunucunun sunduğu anahtar değişti. Sunucuyu yeniden kurduğunuzu doğrulayın, sonra **Ana makine anahtarını unut** düğmesine tıklayın. Sunucuyu yeniden kurmadıysanız durun ve devam etmeyin.

### Sunucuya ulaşılamıyor

SSH sunucuya bağlanamıyor. Sunucunun çalıştığını ve SSH portunun doğru olduğunu denetleyin.

## Dış erişim sayfası: Doğrudan ve DDNS

### `direct_host_invalid`

**Dış adres** ne bir IP adresi ne de bir ana makine adı. Düzeltin, sonra **Doğrudan'ı uygula** düğmesine tıklayın.

### `direct_apply_failed`

Hub Doğrudan yolunun ayarlarını uygulayamadı. Neden koddan sonra görünür. Nedeni giderin, sonra **Doğrudan'ı uygula** düğmesine yeniden tıklayın.

### DDNS'te Yapılandırılmadı durumu

Kimlik bilgisi, alan adı veya alt alan adı eksik ya da iki kayıt türünden hiçbiri işaretli değil. Hurricane Electric için doldurulacak alan **Ana makine adı** alanıdır. Alanları doldurun, sonra **DDNS'i uygula** düğmesine tıklayın.

### `ddns_subdomain_invalid`

**Alt alan adı** ne `@` ne de bir ana makine adı. Yalnızca harf, rakam ve kısa çizgi kullanın. `@` alan adının kendisini gösterir.

### `ddns_hostname_invalid`

**Ana makine adı** tam bir alan adı değil. dns.he.net üzerinde oluşturduğunuz kaydın tam adını girin, örneğin `home.example.com`.

### `ddns_zone_unknown`

Kayıtlı kimlik bilgisi bu alan adını okuyamıyor. Listeden bir alan adı seçin. Alan adı listede yoksa sağlayıcıda kimlik bilgisine o alan adı için erişim verin. Sonra kimlik bilgisinin satırında **Değiştir** düğmesine tıklayın.

### `ddns_provider_unreachable`

Sağlayıcı geçerli bir yanıt döndürmedi. Neden koddan sonra görünür. Hub'ın üst bağlantısını ve DNS'ini denetleyin, sonra **DDNS'i uygula** düğmesine tıklayın.

### `ddns_apply_failed`

Hub DDNS ayarlarını uygulayamadı. Neden koddan sonra görünür. Nedeni giderin, sonra **DDNS'i uygula** düğmesine yeniden tıklayın.

### DDNS'te Güncelleme başarısız durumu

Sağlayıcı güncellemeyi reddetti. Kart, sağlayıcının kendi sözlerini ya da hub'ın nedenini gösterir. Eşleşen durumu düzeltin, sonra **DDNS'i uygula** düğmesine tıklayın:

- Kimlik bilgisi reddediliyor ya da kayıtlara yazma izni yok: Sağlayıcıda izni ekleyin, sonra **Değiştir** düğmesine tıklayın.
- Bu ad için zaten bir CNAME kaydı veya URL yönlendirmesi var ve hub bunun üzerine yazmaz: Başka bir alt alan adı seçin ya da sağlayıcıda bu kaydı silin.
- Bu ad için aynı türden birden fazla kayıt var: Sağlayıcıda yalnızca birini bırakın.
- Hurricane Electric `badauth` döndürüyor: DDNS anahtarı yanlış ya da kayıtta **Enable entry for dynamic dns** işaretli değil.
- Hurricane Electric `abuse` döndürüyor: Güncellemeler çok sık gönderildi. Gönderim bir saat sonra yeniden başlar.

## Dış erişim sayfası: Cloudflare Tunnel

### `cloudflared_missing`

Hub'ın paketinde cloudflared yok. Hub'ı aynı makineye yeniden kurun.

### `cloudflare_no_token`

Kayıtlı API token'ı yok. **API token'ı** alanını doldurun, sonra **Cloudflare Tunnel'ı uygula** düğmesine tıklayın.

### Token reddedildi (`cloudflare_token_refused`)

Cloudflare bu API token'ını reddediyor. Cloudflare'in kendi sözleri koddan sonra görünür.

1. Cloudflare panosunda Account / Cloudflare Tunnel / Edit, Zone / DNS / Edit ve Zone / Zone / Read izinleriyle bir API token'ı oluşturun.
1. **API token'ı** satırında **Değiştir** düğmesine tıklayın ve yeni token'ı yapıştırın.
1. **Cloudflare Tunnel'ı uygula** düğmesine tıklayın. Kart ardından **Bağlandı** gösterir.

### `cloudflare_zone_unknown`

Bu API token'ı seçtiğiniz alan adını okuyamıyor. Token'a o alan adı için Zone / Zone / Read izni verin ya da listeden başka bir alan adı seçin.

### `cloudflare_subdomain_invalid`

**Alt alan adı** Cloudflare Tunnel'ın kullanamadığı bir karakter içeriyor. Yalnızca harf, rakam, kısa çizgi ve nokta kullanın.

### Ana makine adı kullanımda (`cloudflare_hostname_taken`)

Ana makine adında hub'ın oluşturmadığı bir DNS kaydı var ve hub bu kaydın üzerine yazmaz. Başka bir alt alan adı seçin. O kaydı artık hiçbir şey kullanmıyorsa Cloudflare'in DNS sayfasında silin. Sonra **Cloudflare Tunnel'ı uygula** düğmesine tıklayın.

### `cloudflare_api_failed`

Cloudflare isteği reddetti. Sözleri çoğu zaman eksik izni adlandırır. Token'ın üç iznini denetleyin, sonra yeniden deneyin. Bu hata token'ı **Unut** düğmesiyle silerken görülürse hub her ayarı korur. **Unut** düğmesine daha sonra yeniden tıklayabilirsiniz.

### `cloudflare_unreachable`

Cloudflare yanıt döndürmedi. Hub'ın üst bağlantısını ve DNS'ini denetleyin, sonra yeniden deneyin. Bu hata token'ı **Unut** düğmesiyle silerken görülürse hub her ayarı korur. **Unut** düğmesine daha sonra yeniden tıklayabilirsiniz.

### Cloudflare Tunnel'da Yapılandırılmadı durumu

Kayıtlı API token'ı yok ya da alan adı ve alt alan adı seçilmedi. Bunları doldurun, sonra **Cloudflare Tunnel'ı uygula** düğmesine tıklayın.

### Cloudflare Tunnel'da Hata durumu

cloudflared kapandı ve kart yazdığı son satırı gösterir. Bu satırın adlandırdığı sorunu giderin. Kartı kapatıp yeniden açın, sonra **Dış erişimi uygula** düğmesine tıklayın.

## Ağ sayfası

### `network_invalid`

**Erişim kapsamı** içinde açılan bir portun rolü **Devre dışı**. Portun rolünü değiştirin ya da bu port için erişimi kapatın.

### `port_out_of_range`

Port izin verilen aralığın dışında. İletinin gösterdiği aralıktan bir port kullanın.

### `port_already_in_use`

Sayfa portun **zaten kullanımda** olduğunu gösterir, çünkü portu başka bir program kullanıyor. Portu değiştirin ya da o programı durdurun. 18443 ile 18448 arasındaki portlar frp ve Cloudflare Tunnel'a ayrılmıştır. Bu yüzden bağlantı portu da panel portu da bunları kullanamaz.

### `lan_subnet_overlaps`

İki ağın alt ağları çakışıyor. Birini değiştirin.

### `dhcp_range_invalid`

DHCP aralığı yanlış. Bu alt ağın içinde kalan bir aralık kullanın.

### `interface_not_ap_capable`

Bu kablosuz ağ kartı yalnızca başka ağlara katılabilir. Başka bir kart kullanın ya da bu kartla başka bir ağa katılın.

### `wifi_join_failed`

Bu makine kablosuz ağa katılamıyor. Ağ adını ve parolayı denetleyin.

### `resolver_required`, `no_exit_node_enabled`, `xray_refused`

Bu kodlar yalnızca çıkış ayarlarında görünür. `resolver_required` uzak çözümleyici olmadığını, `no_exit_node_enabled` hiçbir çıkışın etkin olmadığını gösterir. `xray_refused` xray'in ham çıktısıyla birlikte gelir.

## Makine sayfası: kurma, başlatma, kaldırma

Nedeni giderdikten sonra yeniden denemek için aynı düğmeye yeniden tıklayın.

### `download_failed`

Hiçbir indirme kaynağı bu dosyayı sağlayamadı. İleti her kaynağı nedeniyle birlikte listeler. Yeniden denemek için:

1. Bu makinenin ve hub'ın internete ulaşabildiğini denetleyin.
1. Ağ yeniden çalıştıktan sonra aynı düğmeye yeniden tıklayın.

### `no_platform_build`, `module_architecture_unsupported`

Bu işletim sistemi veya mimari bu uygulamayı çalıştıramaz. Ayrıntılar için [Desteklenen platformlar](/tr/reference/platforms) sayfasına bakın.

### `install_failed`

Kurulum başarısız oldu ve ileti nedenini gösterir. Nedeni giderin, sonra **Yükle** düğmesine yeniden tıklayın.

### `install_unconfirmed`

Kurulum bitti, ancak yazılım bulunamıyor. **Yükle** düğmesine yeniden tıklayın.

### `uninstall_unconfirmed`

Kaldırma bitti, ancak yazılım hâlâ duruyor. **Kaldır** düğmesine yeniden tıklayın.

### `module_digest_mismatch`

İndirilen dosya sağlama toplamıyla eşleşmiyor. Yeniden deneyin. Yine başarısız olursa başka bir ağa geçin ve yeniden deneyin.

### `package_manager_busy`

Başka bir program, örneğin otomatik bir sistem güncellemesi, sistemin paket yöneticisini 5 dakikadır tutuyor. Güncelleme bitene kadar bekleyin, sonra yeniden deneyin.

### `module_needed`

Bu uygulamanın bağlı olduğu bir uygulama çalışmıyor ve ileti o uygulamayı adlandırır. İleti **Yükle** düğmesine tıklamanızı söylüyorsa **Yükle** düğmesine tıklayın. **Başlat** düğmesine tıklamanızı söylüyorsa **Başlat** düğmesine tıklayın. İki uygulama birlikte yeniden denenir.

### `containers_not_applied`

**Konteynerler** bu uygulamanın konteynerlerini çalıştıramıyor. Önce **Konteynerler** sekmesindeki hatayı giderin, sonra **Başlat** düğmesine tıklayın.

### `module_in_use`

Başka bir uygulama hâlâ bu uygulamaya bağlı ve ileti o uygulamayı adlandırır. Önce o uygulamayı, sonra bu uygulamayı kaldırın.

### `state_not_settled`

Bu uygulama hâlâ yapılandırmasını uyguluyor. Daha sonra yeniden deneyin.

### `version_switch_failed`

Yeni sürüm başlatılamadı ve önceki sürüm geri yüklendi. Koddan sonraki nedeni okuyun ya da önceki sürümü kullanmaya devam edin.

### `version_locked`

Bu uygulamanın sürümü sabittir ve seçilemez.

Sürüm işletim sistemine veya ajana bağlıysa olduğu gibi bırakın.

Programı bu makineye kendiniz kurduysanız hub yalnızca programın sahip olduğu sürümü listeler. Kendi kurduğunuz Podman ya da Ollama, Windows'ta tüm bilgisayar için kurduğunuz VSCodium, OpenIDEA ya da Grok Build Masaüstü buna örnektir. Uygulamanın sürüm değiştirebilmesi için önce kendi kopyanızı kaldırın.

### `apply_failed`

Bu makine bu yapılandırmayı uygulayamıyor ve ileti nedenini gösterir. Nedeni giderin, sonra yeniden deneyin.

### `module_obsolete`

Bu modül artık desteklenmiyor. Ayrıntılar için [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds#destegi-sona-erdi) sayfasına bakın. Kurulu bir kopya başlatılabilir, durdurulabilir ve kaldırılabilir. Yeni kurulum, sürüm değişikliği, bileşen değişikliği veya yeni hesap etkinleştirme kabul etmez. code-server yerine [VSCodium](/tr/deploy/vs_codium) kullanın.

### `components_empty`

En az bir bileşen işaretli kalmalıdır. Uygulamanın tamamını kaldırmak için **Kaldır** düğmesine tıklayın.

### `component_unsupported`, `component_unknown`

Bu makine bu bileşeni kuramaz. Örneğin masaüstü olmayan bir makine masaüstü programı kuramaz. Böyle bir bileşenin onay kutusu gridir.

### `network_app_not_chosen`

Modülün **Web hizmeti** seçeneği işaretli değil. Bu yüzden hiçbir hesap etkinleştirilemez. Önce **Web hizmeti** seçeneğini işaretleyin, sonra hesabı etkinleştirin.

### `module_make_failed`

Hub, yayıncının dosyalarından OpenIDEA modül dosyalarını oluşturamadı. Dosya adı ve neden koddan sonra görünür. Hub'ın makinesindeki boş disk alanını denetleyin. Sonra **Yükle** düğmesine yeniden tıklayın ya da başka bir sürüm seçin.

### Gri kartlar

Bu makine bu uygulamayı çalıştıramaz. Ayrıntılar için [Desteklenen platformlar](/tr/reference/platforms) sayfasına bakın.

### Sistemin paket yöneticisi bekleniyor gibi bekleme iletileri

**Sistemin paket yöneticisi bekleniyor** gibi bir ileti, işlemin sırada olduğunu gösterir. İşlemin bitmesini bekleyin.

## Makine sayfası: hesaplar

### `account_unknown`

Makinede böyle bir hesap yok. Başka bir hesap seçin ya da hesabı önce makinede oluşturun.

### `account_invalid`

Bu ad bu uygulamada kullanılamaz. Başka bir hesap seçin.

### `account_duplicate`

Bu hesap zaten eklendi. Yeniden eklemeyin.

### `account_no_profile`

Bu Windows hesabıyla hiç oturum açılmadı ve bu uygulamanın hesabın ana klasörüne ihtiyacı var. Bu hesapla bilgisayarda bir kez oturum açın, sonra aynı düğmeye yeniden tıklayın. Konteynerler bu sınırın dışındadır.

### `account_no_login`

Bu hesabın oturum açma kabuğu yok ya da ana klasörü yok. Bu yüzden hesapla oturum açılamaz. Makinede hesaba bir oturum açma kabuğu ve ana klasör verin ya da başka bir hesap seçin.

### `default_account_missing`

Bu makinenin henüz varsayılan hesabı yok ve her modül gri görünür. İlk hesabı **Kullanılabilir hesaplar** altında ekleyin. Bu hesap varsayılan hesap olur. Ayrıntılar için [İlk hesabı ekleme](/tr/deploy/on_a_machine#ilk-hesabı-ekleme) bölümüne bakın.

### `credential_missing`

Bu Windows hesabının kayıtlı parolası yok. **Kullanılabilir hesaplar** altında bu satırdaki **Düzenle** düğmesine tıklayın ve **Parola** alanını doldurun.

### `credential_invalid`

Windows bu parolayı reddediyor. Örneğin parola değişmiş olabilir. Doğru parolayı hesap formuna ya da kurulum sihirbazına girin.

### `account_logon_refused`

Bu hesap kilitli, devre dışı ya da parolasının süresi dolmuş. Windows'un ham iletisi koddan sonra görünür. Hesabı Windows'ta düzeltin.

## Makine sayfası: tek tek uygulamalar

### `page_silent`

Konteynerlerin hepsi çalışıyor, ancak uygulamanın sayfası 5 dakikadır yanıt döndürmüyor. Bu portu başka hangi programın dinlediğini denetleyin.

### `gitea_git_missing`

Apple komut satırı araçları kurulu bir Mac'te Gitea git'i hâlâ bulamıyor. Geliştirici araçlarını ya da Homebrew'dan git'i kurun, sonra **Yükle** düğmesine tıklayın.

### `terms_not_accepted`

Microsoft'un koşulları bu makinede henüz kabul edilmedi. **VS Code** sekmesinde **Koşulları aç ve kabul et** düğmesine tıklayın.

### `cloudcli_npm_install_failed`

npm kurulumu başarısız oldu ve ileti nedenini gösterir. Nedeni giderin, sonra **CloudCLI'ı uygula** düğmesine tıklayın.

### `dsh_npm_install_failed`, `dsh_install_out_of_memory`

npm bu hesap için DeepSeek Harness'ı kuramadı ya da kurulum sırasında makinenin belleği bitti. Neden koddan sonra görünür. Nedeni giderin ya da bellek boşaltın, sonra **DeepSeek Harness'ı uygula** düğmesine yeniden tıklayın.

### `grok_build_npm_install_failed`, `grok_build_install_out_of_memory`

npm bu hesap için Grok Build'i kuramadı ya da kurulum sırasında makinenin belleği bitti. Neden koddan sonra görünür. Nedeni giderin ya da bellek boşaltın, sonra aynı düğmeye yeniden tıklayın.

### `minimax_code_npm_install_failed`, `minimax_code_install_out_of_memory`

npm bu hesap için MiniMax Code'u kuramadı ya da bellek bitti. Koddan sonraki nedeni giderin ya da bellek boşaltın, sonra aynı düğmeye yeniden tıklayın.

### `qoder_cli_npm_install_failed`, `qoder_cli_install_out_of_memory`

Bu hesap için Qoder CLI'ın npm kurulumu başarısız oldu ya da bellek bitti. Gösterilen nedeni giderin, sonra aynı düğmeye yeniden tıklayın.

### `codebuddy_code_npm_install_failed`, `codebuddy_code_install_out_of_memory`

CodeBuddy Code'un bu hesap için npm ile kurulumu başarısız oldu ya da belleği tüketti. Nedeni giderin ya da bellek boşaltın, sonra **CodeBuddy Code'u uygula** düğmesine tıklayın.

### `dsh_gateway_failed`

Ajan bu hesabın `~/.dsh` klasöründeki ağ geçidi ayarlarını değiştiremedi. Neden koddan sonra görünür. Nedeni giderin, sonra bu hesabı düzenleyin. **AI araçları hub'ın ağ geçidini kullanır** altında **Kodlama ajanı** sekmesini açın. DeepSeek Harness satırını kapatıp yeniden açın ve **Kaydet** düğmesine tıklayın.

### `cloudcli_native_module_failed`

Önceden derlenmiş bir dosya indirilemedi. Bu makinenin GitHub'a ulaşabildiğini denetleyin, sonra **CloudCLI'ı uygula** düğmesine tıklayın.

### `cloudcli_install_out_of_memory`

npm kurulumu sırasında bellek bitti. Bellek boşaltmak için diğer programları kapatın, sonra **CloudCLI'ı uygula** düğmesine tıklayın.

### `cloudcli_register_failed`

Bu CloudCLI'da parolası farklı bir yönetici zaten var. Hub sıfırlandıktan veya yeniden kurulduktan sonra CloudCLI otomatik olarak yeni bir veritabanı kullanır ve eski dosyaları korur.

### `cloudcli_port_taken`, `code_server_port_taken`, `codeg_port_taken`, `siyuan_port_taken`, `codebuddy_code_port_taken`, `openidea_port_taken`

Sayfa portun **dolu** olduğunu gösterir, çünkü portu başka bir program kullanıyor. O programı durdurun, sonra yeniden deneyin.

### `ayakaleaf_setup_failed`

İlk başlatma bir adımda durdu ve ileti o adımı adlandırır. Nedeni giderin, sonra **Yükle** düğmesine tıklayın.

### `ayakaleaf_guest_failed`

Konuk hesabı oluşturulamadı. Bu yüzden paylaşım **başarısız** gösterir. Sonraki uygulama işlemi otomatik olarak yeniden dener. Koddan sonraki ileti nedeni verir.

### `share_name_taken`

Bu makinede aynı adda bir paylaşım zaten var. Bir paylaşım eklerken yeni paylaşıma başka bir ad verin. Aynı adlı paylaşımı siz oluşturduysanız yalnızca Neutrino paylaşımı çevrimdışı kalır ve diğer paylaşımlar çalışmaya devam eder. Neutrino paylaşımını yeniden adlandırın ya da kendi paylaşımınızı değiştirin.

### `share_path_missing`

Paylaşılan klasör yok ya da ajan klasörü okuyamıyor. Bir paylaşım eklerken veya değiştirirken form hiçbir şey kaydetmez, bu yüzden var olan bir klasör seçin. Klasör paylaşım eklendikten sonra kaybolursa paylaşım kalır ve klasör dönene kadar çevrimdışı olur. Klasör döndüğünde paylaşım otomatik olarak çevrimiçi olur.

Paylaşıma artık ihtiyacınız yoksa **Kaldır** düğmesine tıklayın ya da bu hesabın onay kutusundaki işareti kaldırın.

### `share_path_link`

Paylaşılan klasör sembolik bir bağlantıdır ya da yolunda sembolik bağlantı var. Bağlantının gösterdiği klasörü seçin.

### `share_not_served`

Windows ve macOS'ta sistemin SMB hizmeti bu paylaşımı reddetti. Sistemin nedeni koddan sonra görünür. Diğer paylaşımlar çalışmaya devam eder. Nedeni giderin, sonra **Dosya paylaşımını uygula** düğmesine tıklayın.

### `user_name_taken`

Bu makinede aynı adda bir hesap zaten var ve bu hesabı dosya paylaşımı oluşturmadı. O hesabı değiştirin.

### `share_users_unknown`

Bir klasör paylaşımında hiçbir hesap seçili değil. Bu yüzden hub bu paylaşımı sunmuyor. Paylaşım için bir hesap seçin ya da paylaşımı kaldırın.

### `samba_domain_member`

Bu makinedeki Samba bir etki alanı üyesi. Böyle bir makine dosya paylaşımını kullanamaz.

### `samba_hosts_allow_no_loopback`, `samba_interfaces_no_loopback`

Samba yapılandırması bu bilgisayarın kendisini dışarıda bırakıyor. Samba yapılandırmasına `127.0.0.1` ve `lo` ekleyin.

### `reboot_required`

WSL kurulumu bilgisayarın yeniden başlatılmasını gerektirir. **Şimdi yeniden başlat** düğmesine tıklayın. Kurulum yeniden başlatmadan sonra otomatik olarak devam eder.

### `windows_feature_failed`

Windows, WSL'nin gerektirdiği özellikleri açamıyor. Windows derlemesinin 19041 veya sonrası olduğunu denetleyin, sonra **Yükle** düğmesine tıklayın.

### `podman_install_failed`

WSL veya Podman yükleyicisi bir hata döndürdü. Çıkış kodunu araştırın, sonra **Yükle** düğmesine tıklayın.

### `machine_account_missing`

Bu makinenin henüz varsayılan hesabı yok. Windows ve macOS'ta konteynerler varsayılan hesapla çalışır. Önce ilk hesabı ekleyin. Ayrıntılar için [İlk hesabı ekleme](/tr/deploy/on_a_machine#ilk-hesabı-ekleme) bölümüne bakın.

### `machine_image_missing`

Sanal makine imajı kayboldu. **Kaldır** düğmesine, sonra **Yükle** düğmesine tıklayın.

### `machine_init_failed`, `machine_set_failed`

Podman sanal makineyi oluşturamıyor veya değiştiremiyor. Bilgisayarın donanım yazılımında (firmware) sanallaştırmanın açık olduğunu denetleyin. Sonra koddan sonraki çıktıyı okuyun.

### `machine_unreachable`

Sanal makine yanıt döndürmüyor. Açılıştan hemen sonra 30 saniye bekleyin. Hiç yanıt döndürmezse **Başlat** düğmesine tıklayın.

### `machine_cpus_invalid`, `machine_memory_invalid`

Sayı, bilgisayarda bulunandan büyük. İletinin gösterdiği sınırın içinde bir değer kullanın.

### `machine_disk_shrink`, `machine_disk_invalid`

Disk sınırı geçerli boyuttan küçük ya da Windows'ta 0. Geçerli boyutu ya da daha büyük bir değer girin.

### `volume_not_shared`

Sanal makine birimin klasörüne erişemiyor. Windows'ta sabit bir disk, macOS'ta `/Users` altındaki bir klasör kullanın ya da adlandırılmış bir birim kullanın.

### `udp_not_forwarded`

Windows'ta bir UDP portu yayımlandı ve Windows bunu desteklemez. Portu TCP olarak yayımlayın.

### `container_name_invalid`, `container_name_duplicate`, `container_name_reserved`

**Ad** geçersiz, zaten kullanılıyor ya da `neutrino_` ile başlıyor. **Ad** alanını değiştirin.

### `container_hub_owned`

Bu konteyneri bir uygulama çalıştırıyor. Konteyneri o uygulamanın sekmesinde değiştirin.

### `image_invalid`

**İmaj etiketi** boş ya da boşluk içeriyor. Geçerli bir etiket girin, örneğin `redis:7`.

### `port_mapping_invalid`

**Portlar** alanının biçimi yanlış. `8080:80` biçiminde yazın. UDP için sonuna `/udp` ekleyin.

### `service_invalid`, `service_protocol_none`

**Hizmetler** içindeki bir port yanlış ya da ne TCP ne UDP seçili. Her port için bir satır bırakın ve protokolünü seçin.

### `volume_invalid`, `environment_invalid`, `command_invalid`

**Birimler**, **Ortam değişkenleri** veya **Komut (isteğe bağlı)** alanının biçimi yanlış. İletinin söylediği gibi düzeltin.

### `mirror_invalid`

**Kayıt defteri yansıları** ana makine adı olmayan bir değer içeriyor. Yalnızca ana makine adını, `http://` olmadan girin.

### `rdp_takeover_failed`, `rdp_restore_failed`

RustDesk'i başlatma veya geri yükleme adımlarından biri başarısız oldu. Koddan sonraki nedeni giderin, sonra **Uzak masaüstünü uygula** düğmesine tıklayın.

### `terminal_account_missing`

Bu makinede henüz hesap yok. Bu yüzden terminalinin etkin bir hesabı yok. İlk hesabı ekleyin. Ayrıntılar için [İlk hesabı ekleme](/tr/deploy/on_a_machine#ilk-hesabı-ekleme) bölümüne bakın.

### `key_missing`

SSH sunucusunda hub'ın oluşturduğu anahtar yok. **SSH sunucusunu uygula** düğmesine yeniden tıklayın.

## Hizmetler sayfası

### `entry_unknown`

Uygulama sayfasını yayımlamayı bıraktı. Örneğin uygulama durdu ya da kaldırıldı. Sayfayı yeniden yükleyin. Satır hâlâ duruyorsa **Aç** düğmesine yeniden tıklayın.

### `declared_service_name_invalid`

Bir hizmet adı yalnızca İngilizce harfler, rakamlar, boşluk, `-`, `_` ve `.` kullanır. Adı değiştirin ve yeniden deneyin.

### `forward_port_unavailable`

Hub'ın **Aç** için kullandığı 19000 ile 19099 arasındaki her port dolu. Kullanmadığınız uygulama sekmelerini kapatın. Boştaki bir port 30 dakika sonra kendiliğinden boşalır. Sonra **Aç** düğmesine yeniden tıklayın.

## AI

Telefonlarda AI sayfası yoktur.

### `gateway_not_serving`, `gateway_no_models`

AI ağ geçidinde henüz kullanılabilir bir model yok. Önce **AI** sayfasında bir sağlayıcı ekleyin ya da bir aboneliğe oturum açın.

### `gateway_unreachable`

Ağ geçidi yanıt döndürmüyor. **AI** sayfasındaki günlükleri okuyun ya da Linux'ta şu komutu çalıştırın:

```bash
systemctl status neutrino_hub_cliproxyapi
```

### `gateway_settings_refused`

Ağ geçidi bu ayarları reddediyor. Ayarları, koddan sonraki nedenin söylediği gibi değiştirin.

### `login_expired`

Bu oturum açmanın süresi doldu. **Oturum aç** düğmesine yeniden tıklayın ve işlemi hızlıca bitirin.

### `quota_read_failed`

Satıcı **Yenile** isteğine geçerli bir yanıt döndürmedi. Koddan sonraki sayı satıcının döndürdüğü durum kodudur. 0, isteğin satıcıya hiç ulaşmadığını gösterir. Hesabın satırı en son okuduğu kotayı korur. **Yenile** düğmesine daha sonra yeniden tıklayın.

### `quota_read_unparsed`

Satıcının yanıtında hub'ın okuyabileceği bir kota yok. Bu durum, satıcı biçimini değiştirdiğinde görülür. Hesabın satırı en son okuduğu kotayı korur ve hesap her zamanki gibi çalışır.

### `quota_read_unsupported`

Bu tür hesabın, örneğin bir xAI hesabının, okunacak bir kotası yok.

### `price_invalid`, `currency_invalid`

Fiyat, 0 ile 10000 arasında ve en fazla 6 ondalık basamaklı bir sayıdır. Girdi ve çıktı fiyatları birlikte doldurulur. Para birimi USD veya CNY'dir.

### `switch_failed`

cc-switch bir aracı ağ geçidine yönlendiremiyor. Başarısız olan araçlar ve neden koddan sonra görünür. Nedeni giderin, sonra o aracın satırını kapatıp yeniden açın.

### `no_exit_hub`

Anahtar açıldığında o hub bağlı değildi. Hub'ın satırı **Bağlı** gösterene kadar bekleyin.

### `no_endpoint`

Hub bu istemciye henüz bir anahtar vermedi. **AI** sayfasında istemcinin anahtarını iptal edin. Hub istemciye yeni bir anahtar verir.

### `ai_tools_managed`

Bu bilgisayarda ajan kurulu, bu yüzden araçlarını hub ayarlar. Araçları, makine sayfasındaki hesap formunda ayarlayın.

### Bir aracın bağlanamaması

Araç istemcinin yönlendirmesine bağlanır ve istemci kapandığında yönlendirme de kapanır. İstemciyi çalışır durumda tutun.

## Paylaşım bağlantıları

### Bu bağlantı eksik

Bağlantının bir kısmı kopyalanırken kayboldu. Bağlantının tamamını yeniden kopyalayın.

### Bu bağlantı artık geçerli değil

Paylaşım, sayfa açıkken sona erdi. Yeni bir paylaşım bağlantısı oluşturun.

### Hub çevrimdışı

Hub'ın bilgisayarına ulaşılamıyor ya da paylaşım sona erdi. Sayfa otomatik olarak yeniden dener. İleti kalıyorsa yeni bir paylaşım bağlantısı oluşturun.

### Uygulama şu anda açılamıyor

Uygulamanın makinesi çevrimdışı ya da uygulama durdu. Makine veya uygulama geri geldiğinde sayfa uygulamayı otomatik olarak açar.

### Hat yavaş, hâlâ bağlanıyor

Hat yavaş ve sayfa hâlâ bağlanıyor. 30 saniye sonra bağlanmamışsa sayfa **Hub çevrimdışı.** iletisini gösterir.

### `web_share_entry_invalid`

Bu uygulamanın sayfası paylaşılamaz. Listeden bir uygulama seçin.

### `web_share_site_invalid`

Site bir `https://` adresi değil. Adresi `https://` ile başlayan bir adresle değiştirin.

### `web_share_unknown`

Bu paylaşım artık yok. Sayfayı yenileyin.

### `web_share_no_public_address`

Dış ağların ulaşabildiği hiçbir dış erişim yolu açık değil. Bu yüzden hub paylaşım bağlantısı oluşturmaz. Panel **Önce internetten bir dış erişim yolunu açın: Doğrudan, DDNS, frps, SakuraFrp, OpenFrp, ChmlFrp ya da SSH rölesi.** iletisini gösterir. Yalnızca NetBird, EasyTier, Tailscale veya Cloudflare Tunnel açıkken de sonuç aynıdır. Düzeltmek için:

1. Kendi frp sunucusu, SakuraFrp, OpenFrp, ChmlFrp, SSH rölesi, Doğrudan veya DDNS yollarından birini açın. Ayrıntılar için [Dış erişim yolu seçme](/tr/access/ways_in) sayfasına bakın.
1. Paylaşım bağlantısını [Uygulama paylaşımı](/tr/share/web_share) sayfasındaki gibi yeniden oluşturun.

## İstemci: hub satırı

Geri sayımlı bir durumda istemci, geri sayım 0'a ulaştığında otomatik olarak yeniden bağlanır.

### Bağlanıyor… ile Hub yanıt vermedi arasında sürekli geçiş

Bağlantıdaki adreslerin hiçbirine ulaşılamıyor. Örneğin telefon hub'ın yerel ağının dışında. Hub'ın ağına dönün ya da sanal ağa bağlanın.

### Hub yanıt vermedi · 5 sn sonra yeniden denenecek

Bu turda denenen hiçbir adres bağlanmadı. Hub'ın çalıştığını denetleyin. Hub'ın yerel ağının dışındaysanız bir dış erişim yolunun açık olduğunu denetleyin. Ayrıntılar için [Dış erişim yolu seçme](/tr/access/ways_in) sayfasına bakın.

### Hub sanal ağda değil · 5 sn sonra yeniden denenecek

Bu cihaz sanal ağda, ancak hub'a sanal ağ üzerinden ulaşamıyor. Panelde bu sanal ağın durumunu ve **Erişim kapsamı** ayarını denetleyin.

### Ağ yok

Bu cihazın ağı yok. Bir ağa bağlandığınızda satır düzelir.

### Hub anahtarı uyuşmuyor · 60 sn sonra yeniden denenecek (`hub_untrusted`)

Hub sıfırlandı ya da yeniden kuruldu ve anahtarı değişti. Yeniden katılmak için:

1. Bu satırda **Ayrıl** düğmesine tıklayın.
1. Panelin **İstemciler** sayfasında yeni bir bağlantı oluşturun ve yeniden katılın.

### Hub yeni cihaz kabulünü duraklattı · 60 sn sonra yeniden denenecek (`admission_paused`)

Çok fazla katılma denemesi başarısız oldu ve hub bir süre yeni katılma isteği kabul etmez. Geri sayım 0'a ulaştığında istemci otomatik olarak yeniden katılır.

### Hub bu cihazı tanımıyor (`binding_unknown`)

Bu istemci hub'ın **İstemciler** sayfasında yok. **Ayrıl** düğmesine tıklayın, sonra yeni bir bağlantıyla katılın.

### Sürüm çok eski · istemciyi güncelleyin (`protocol_too_old`)

İstemci hub'dan eski. Yeni istemciyi kurun. Yeni istemci katıldığınız her hub'ı korur.

### Sürüm çok eski (`protocol_too_new`)

İstemci hub'dan yeni. Bu yüzden hub'ın yükseltilmesi gerekir.

### Katılma reddedildi (`ticket_spent`, `role_mismatch`, `hub_key_missing`)

Bağlantının süresi doldu, bağlantı zaten kullanıldı ya da bir istemci bağlantısı değil. Bir başka olasılık, eşleştirmenin 0.5 sürümünden kalmasıdır. **Ayrıl** düğmesine tıklayın, sonra yeni bir bağlantıyla katılın.

### Yerini başka bir istemci aldı · Yeniden bağlan (`replaced`)

Başka bir istemci aynı eşleştirmeyle hub'a bağlandı. **Yeniden bağlan** düğmesine tıklayın.

### Hub tarafından devre dışı bırakıldı (`client_disabled`)

Ekran **Hub bu istemciyi devre dışı bıraktı.** iletisini gösterir. Bu cihaz panelde devre dışı bırakıldı. Panelin **İstemciler** sayfasında **Etkinleştir** düğmesine tıklayın.

### `channel_full`

Hub bağlantı sınırına ulaştı. Program bunu bir gecikme sayar ve otomatik olarak yeniden dener.

## İstemci: katılma kutusu

### `link_not_for_client`

Yapıştırılan bağlantı bir ajan bağlantısı. Panelin **İstemciler** sayfasında bir istemci bağlantısı oluşturun.

### `link_unreadable`, `link_incomplete`

Bağlantı tam yapıştırılmadı. Bağlantının tamamını panelden kopyalayın.

## İstemci: sanal ağ satırı

Bir hatadan sonra istemci otomatik olarak yeniden denemez. Nedeni giderin, sonra **Kullan** düğmesine tıklayın.

### `overlay_join_failed`

Katılma başarısız oldu. En sık neden, yalnızca bir kez kullanılabilen bir setup key'dir. Yeniden kullanılabilen bir setup key oluşturun, sonra **NetBird** kartında **Değiştir** düğmesine tıklayın.

### `overlay_other_network`

Bu cihaz zaten başka bir sanal ağda. Önce o ağla bağlantıyı kesin.

### `overlay_no_address`

90 saniye içinde adres gelmedi. Bu cihazın internete ulaşabildiğini denetleyin, sonra **Kullan** düğmesine tıklayın.

### `overlay_daemon_down`, `bundle_missing`

Kurulum eksik. İstemciyi yeniden kurun.

### `overlay_console_invalid`

Hub'dan gelen EasyTier konsol adresi kullanılamıyor. Adresi **EasyTier** kartında denetleyin.

### `overlay_withdrawn`

Hub bu ağı artık sunmuyor. Ağı **Dış erişim** sayfasında yeniden açın.

### `overlay_not_authorized`

İzin telefonda verilmedi ya da sistem ayarlarında geri alındı. İzni sistem ayarlarında verin, sonra **Kullan** düğmesine tıklayın.

### Bağlanıyor… durumunda kalma ve makinenin konsola kaydedildiği iletisi

EasyTier konsolu bu cihazı henüz bir ağa eklemedi. Konsolda cihazı hub'ın ağına ekleyin.

### `overlay_key_failed`

Tailscale'e katılmak için hub'dan bir anahtar gerekir, ancak istemci hub'a bağlı değil. Hub'a yerel ağ ya da başka bir dış erişim yolu üzerinden bağlanın, sonra **Kullan** düğmesine tıklayın.

### `overlay_key_refused`

Tailscale hub'ın verdiği anahtarı reddediyor. **Kullan** düğmesine yeniden tıklayın. Hub yeni bir anahtar oluşturur.

### `overlay_unknown`

Hub Tailscale çalıştırmıyor. Hub'ın **Dış erişim** sayfasında Tailscale'i açın, sonra **Kullan** düğmesine tıklayın.

### `tailscale_` ile başlayan kodlar

Hub'ın OAuth istemcisinde bir sorun var, bu yüzden istemci anahtar alamıyor. İstemci şu kodlardan birini gösterir. Sorunu [Dış erişim sayfası: sanal ağlar](#dıs-erisim-sayfası-sanal-aglar) bölümündeki gibi hub'da giderin.

- `tailscale_not_configured`
- `tailscale_oauth_refused`
- `tailscale_tag_refused`
- `tailscale_unreachable`

## İstemci: hub yapılandırması ve ayrıntıları

### `overlay_auto_connect_other`

Başka bir hub'da **Başlangıçta kullan** zaten açık ve bu seçenek aynı anda yalnızca bir hub'da açık olabilir. Önce o hub'ın **Yapılandır** penceresinde kapatın, sonra burada açın.

### `path_last`

**Yollar** altındaki her anahtar kapalı. En az bir yolu açık bırakın, sonra **Kaydet** düğmesine tıklayın.

### `config_unwritable`

İstemci ayar dosyasını yazamadı. Neden koddan sonra görünür. Nedeni giderin, örneğin dolu bir diski boşaltın. Sonra **Kaydet** düğmesine yeniden tıklayın.

### `bench_busy`

Hub başka bir istemcinin performans testini çalıştırıyor ve aynı anda tek test çalıştırır. Biraz bekleyin, sonra **Testi başlat** düğmesine yeniden tıklayın.

### `test_missing`

Bu hub'ın bitmiş bir performans testi yok. Bu yüzden dışa aktarılacak rapor yok. **Testi başlat** düğmesine tıklayın ve testin bitmesini bekleyin.

### `export_failed`

Rapor seçtiğiniz yere kaydedilemedi. Neden koddan sonra görünür. Yazabileceğiniz bir klasör seçin, sonra yeniden dışa aktarın.

## İstemci: programın kendisi

### `client_not_running`

İstemci çalışmıyor. `nclient gui` komutunu çalıştırın.

### `client_held`

Bu bilgisayarda başka bir hesabın istemcisi çalışıyor. O hesabın kullanıcısından istemciyi sistem tepsisinden kapatmasını isteyin.

### `root_refused`

İstemci `sudo` ile başlatıldı. İstemciyi kendi hesabınızla başlatın.

### `gui_webkitgtk_missing`, `gui_webview2_missing`

Pencerenin gerektirdiği bir bileşen eksik. İletinin listelediği paketleri kurun.

### `transport_unavailable`

İstemcinin aktarım katmanı çalışmıyor. İstemciden çıkın ve istemciyi yeniden açın. Yine başarısız olursa istemciyi yeniden kurun.

## İstemci: Uygulamalar sayfası

### Şu anda erişilemiyor

Uygulamayı sağlayan makineye veya hizmete ulaşılamıyor. Makineyi veya hizmeti yeniden çevrimiçi duruma getirin.

### `connect_failed`

O hizmet yanıt döndürmüyor. Hizmetin çalıştığını denetleyin. Bildirilen bir uygulamada adresi de denetleyin.

### `port_not_published`

O makine bu portu artık yayımlamıyor. Uygulamayı makinenin sayfasında yeniden başlatın.

### `service_unknown`

Hub bu öğeyi artık yayımlamıyor. İstemciyi yenileyin.

### `connect_limit`

Bu istemcinin çok fazla açık bağlantısı var. Gerekmeyen yönlendirmeleri veya programları kapatın.

### `port_taken`

Sayfa yerel portun **kullanımda** olduğunu gösterir, çünkü portu başka bir program kullanıyor. Portu değiştirmek için **Yapılandır** düğmesine tıklayın.

### `app_in_use`

Uygulama kullanılırken yerel port değiştirilemez. Önce **Durdur** düğmesine tıklayın.

### `app_not_in_use`

**Kullan** henüz seçilmedi. Önce **Kullan** düğmesine tıklayın.

### `web_token_missing`

Hub bu web sayfası için token sağlamadı. **Aç** düğmesine yeniden tıklayın.

## İstemci: Dosyalar sayfası

### `mountpoint_invalid`

Yol ana klasörünüzün dışında. Ana klasörünüzün altındaki bir klasörü girin.

### `mountpoint_not_drive_letter`

Windows'ta seçilen değer boş bir sürücü harfi değil. Boş bir sürücü harfi seçin.

### `mountpoint_not_empty`

Bu klasörde dosyalar var. Boş bir klasör seçin.

### `mountpoint_in_use`

Başka bir paylaşım zaten buraya bağlanacak şekilde ayarlı. Başka bir konum seçin.

### `mount_not_authorized`

Oturum açma iletişim kutusu kapatıldı ya da istemci ssh gibi masaüstü olmayan bir oturumdan başladı. **Bağla** düğmesine yeniden tıklayın. Linux'ta istemciyi masaüstünden başlatın.

### `mount_timed_out`

Sistem bağlamayı on dakika içinde bitirmedi. **Bağla** düğmesine yeniden tıklayın.

### `mount_tooling_missing`

Bağlama aracı eksik. İstemcinin paketini yeniden kurun.

### `share_not_mounted`

Paylaşım bağlı değil, bu yüzden açılamıyor. Pencere **Önce paylaşımı bağlayın.** iletisini gösterir. Önce **Bağla** düğmesine tıklayın ya da `nclient file mount` komutunu çalıştırın.

### `folder_open_failed`

Sistemin dosya yöneticisi bağlı klasörü açamadı. Pencere **Dosya yöneticisi şu yolu açamadı** iletisini ve ardından klasörün yolunu gösterir. Bu bilgisayarda bir dosya yöneticisi olduğunu denetleyin, sonra **Aç** düğmesine yeniden tıklayın.

### `pkexec_missing`

Bu Linux makinede `pkexec` yok. Paket yöneticisiyle kurun.

### `credentials_missing`

Kayıtlı oturum açma bilgileri kayboldu. **Yapılandır** düğmesine tıklayın ve bilgileri yeniden girin.

### `share_login_rejected`

Kullanıcı adı veya parola yanlış. Bunları **Yapılandır** penceresine yeniden girin.

### `share_hub_login_rejected`

Ekran **Paylaşım, hub'ın verdiği oturum açma bilgilerini reddetti. Panelde bu makinenin dosya paylaşımını denetleyin.** iletisini gösterir. Panelde bu makinenin **Dosya paylaşımı** sekmesini açın. **Yapılandır** düğmesine, sonra **Dosya paylaşımını uygula** düğmesine tıklayın.

### `share_access_denied`

Ekran **Paylaşım bu oturum açmayı reddetti: parola yanlış ya da bu hesap paylaşımı kullanamaz.** iletisini gösterir. Parolayı ve bu paylaşım için seçili hesapları denetleyin.

### `share_not_found`

Ana makinede böyle bir paylaşım yok. Panelde paylaşımın var olduğunu denetleyin.

### `share_unreachable`

Ana makineye ulaşılamıyor. Bu durum bilgisayarda da telefonda da görülür. Önce hub satırını denetleyin, sonra o makineyi çevrimiçi duruma getirin.

### `share_session_conflict`

Windows bu sunucuya zaten başka bir hesapla bağlı. Önce o bağlantıyı kesin.

### `files_adapter_unavailable`

Dosya bağdaştırıcısını çalıştıran Windows istemci arka plan hizmeti eksik ya da durmuş. `sc query NeutrinoClientDaemon` komutunu çalıştırın. Hizmet eksikse istemciyi yeniden kurun.

### `client_not_holder`

Bağlama satırı **İstemcinin sistem hizmeti bu istemciyi kabul etmedi; istemciden çıkıp yeniden açın** iletisini gösterir. İstemcinin sistem hizmeti paylaşımları yalnızca bu bilgisayarı tutan istemci için bağlar. İstemciden çıkın ve istemciyi yeniden açın.

## İstemci: Terminaller sayfası

### Bu makinenin terminali için etkin bir hesap yok

Bu makinede henüz hesap yok. Makinenin sayfasında ilk hesabı ekleyin. Ayrıntılar için [İlk hesabı ekleme](/tr/deploy/on_a_machine#ilk-hesabı-ekleme) bölümüne bakın.

### `account_not_enabled`

Bu hesap etkin değil. Hesabı **Terminal** sekmesinde seçin.

### `session_not_owned`

Bu oturum başka bir yerde açıldı. Diğer kişiden **Paylaşılan** seçeneğini açmasını isteyin ya da yeni bir terminal açın.

### `session_unknown`

Oturum sona erdi. Örneğin ajan yeniden başladı. Yeni bir terminal açın.

### `unknown_terminal`

Hub o makine için terminal sağlamıyor. Listeden bir makine seçin.

### Hub bu istemciyi devre dışı bıraktı ve bu terminal sona erdi

Bu cihaz panelde devre dışı bırakıldı ve bu durum normal terminalleri sonlandırır. Panelin **İstemciler** sayfasında **Etkinleştir** düğmesine tıklayın, sonra yeni bir terminal açın. **Kalıcı** veya **Paylaşılan** seçeneği açık bir terminal **Bağlantı koptu; hub bekleniyor** gösterir. Cihaz etkinleştirildikten sonra otomatik olarak yeniden bağlanır.

### Hub'da bu istemcinin kaydı yok ve bu terminal sona erdi

Hub'da bu cihazın kaydı artık yok. Örneğin cihaz silindi. Hub'a [Hub'a katılma](/tr/access/join) sayfasındaki gibi yeni bir bağlantıyla yeniden katılın. Ekran **Hub'da bu istemcinin kaydı yok; bu terminal kendi makinesinde hâlâ çalışıyor.** gösteriyorsa terminal kalıcı veya paylaşılan bir terminaldir. Yeniden katıldıktan sonra oturumuna yeniden bağlanabilirsiniz.

### Bağlantı koptu ve bu terminal sona erdi

Ağ bağlantısı koptu ve bu durum normal terminalleri sonlandırır. Bağlantı geri geldikten sonra yeni bir terminal açın. Bir oturumu ağ kesintisi boyunca korumak için terminalin altındaki **Kalıcı** seçeneğini açın.

### Bağlantı koptu; hub bekleniyor

Kalıcı veya paylaşılan bir terminal, bağlantı geri gelene kadar açık kalır. Komutu makinede çalışmaya devam eder. Bağlantı geri geldiğinde istemci özgün kabuğa otomatik olarak yeniden bağlanır. Sizin bir şey yapmanız gerekmez.

### `shell_program_unusable`

Bu program yok ya da çalışamıyor. Başka bir program seçin ya da **Kabuk** alanını boş bırakın.

## İstemci: Uzak masaüstleri sayfası

### `rdp_viewer_open`

Bu masaüstü için zaten bir görüntüleyici açık. O pencereyi kapatın, sonra **Bağlan** düğmesine tıklayın.

### `rdp_not_shared`

O makine paylaşımı durdurdu. Makinenin **Uzak masaüstü** sekmesinde paylaşımı açın.

### `rdp_nobody_seated`

Ekranın başında oturum açmış kimse yok. O bilgisayarda masaüstüne oturum açın. Kimsenin oturum açmadığı bir Linux makine bunun yerine oturum açma ekranını paylaşır. Bağlandıktan sonra oturumu orada açarsınız.

### `rdp_screen_not_allowed`

Bu Linux makinenin Wayland masaüstü henüz ekran paylaşımına izin vermedi. Ekranın başında bir kez izin verin.

### RustDesk'in `Login screen using Wayland is not supported` göstermesi

Bu Linux makinenin oturum açma ekranı Wayland üzerinde çalışıyor ve makineye bağlı, açık bir ekran yok. Bu yüzden RustDesk görüntü okuyamaz. Makineye bir monitör ya da HDMI sahte fişi (dummy plug) takın, sonra **Bağlan** düğmesine yeniden tıklayın. İsterseniz önce o bilgisayarda masaüstüne oturum açın.

### `rdp_permissions_needed`

RustDesk'in Mac'te henüz izni yok. RustDesk için **Ekran Kaydı** ve **Erişilebilirlik** izinlerini açın.

### `rdp_no_desktop`

Bu oturumda ekran yok. Masaüstü olan bir oturumda açın.

### `rdp_launch_failed`

Görüntüleyici başlatılamadı. Koddan sonraki nedeni giderin. Yine başarısız olursa istemciyi yeniden kurun.

### `rdp_no_address`

O makine bağlanılacak bir adres yayımlamadı. Makinenin **Uzak masaüstü** sekmesinde **Uzak masaüstünü uygula** düğmesine yeniden tıklayın.

## İstemci: SSH sayfası

### `ssh_jump_invalid`

Atlama sunucusunun bir alanı yanlış ve ileti o alanı adlandırır. Ad harf, rakam, nokta, kısa çizgi ve alt çizgi kullanır ve `.nt` ile bitmez. Ana makine ve hesap boşluk, tırnak işareti veya @ içermez. Port 1 ile 65535 arasındadır. Alanı düzeltin, sonra **Kaydet** düğmesine tıklayın.

### `ssh_jump_name_taken`

Başka bir atlama sunucusu bu adı kullanıyor. Farklı bir ad seçin.

### `ssh_jump_unknown`

Düzenlediğiniz atlama sunucusu, örneğin başka bir pencerede ya da `nclient` ile silindi. Yeniden eklemek için **Ekle** düğmesine tıklayın.

### `ssh_jump_via_unknown`

**Üzerinden** altında seçilen makine, bağlı hiçbir hub'ın listesinde yok. O hub bağlanana kadar bekleyin ya da **Üzerinden** altında SSH'ı açık olan başka bir makine seçin.

## İstemci: Ayarlar sayfası

### `update_not_packaged`

Bu istemci bir sürüm paketinden kurulmadı. Örneğin kaynak koddan çalışıyor. Bu yüzden güncelleme denetlemez. Yayımlanmış bir istemciyi [İstemci kurulumu](/tr/access/install_client) sayfasındaki gibi kurun.

### `download_failed`

Hiçbir yayın sitesi, koddan sonra adı geçen dosyayı (örneğin `latest.json` ya da paketi) sunmadı. Bu bilgisayarın ağını denetleyin, sonra **Güncellemeleri denetle** düğmesine daha sonra tıklayın.

### `update_no_package`

En yeni sürümde bu işletim sistemi ve mimari için istemci paketi yok. Geçerli sürümü kullanmaya devam edin.

### `update_declined`

Yönetici onayı reddedildi ve hiçbir şey kurulmadı. **X sürümüne güncelle** düğmesine yeniden tıklayın ve sistemin açtığı pencerede izin verin.

### `update_install_failed`

Sistemin yükleyicisi bir hatayla sonlandı. Çıkış kodu koddan sonra görünür. **X sürümüne güncelle** düğmesine yeniden tıklayın. Yine başarısız olursa yeni istemciyi elle kurun.

### `update_pkexec_missing`

Bu Linux bilgisayarda pkexec yok ve istemci güncellemesi pkexec üzerinden çalışır. pkexec'i sistemin paket yöneticisiyle kurun ya da yeni istemciyi elle kurun.

## Ajanın makinesi

`nagent status` çıktısının anlamını [nagent komutları](/tr/reference/nagent) sayfası açıklar.

### `hub_key_missing`

Bu eşleştirme 0.5 sürümünden kalma. [0.5 sürümünden yükseltme](/tr/hub/upgrade) sayfasındaki gibi yeni bir bağlantıyla `sudo nagent join` komutunu çalıştırın.

### `binding_unknown`, `hub_untrusted`

Hub'da bu makinenin kaydı yok ya da hub'ın anahtarı değişti. Yeniden katılmak için:

1. Panelin **Ajanlar** sayfasında yeni bir bağlantı oluşturmak için **Bağlantıyla ekle** düğmesine tıklayın.
1. Bu makinede `sudo nagent join '<link>'` komutunu çalıştırın.

### `replaced`

Bu eşleştirmeyi başka bir oturum tutuyor. Hizmeti yeniden başlatın ya da yeni bir bağlantıyla katılın.

## Günlüklerin konumları

Önceki maddelerin kapsamadığı bir sorun için günlükleri okuyun:

| Günlük      | Linux                                                                   | macOS                                       | Windows                                       |
| ----------- | ----------------------------------------------------------------------- | ------------------------------------------- | --------------------------------------------- |
| Hub         | `journalctl -u neutrino_hub_web -n 200`, diğer hizmetler için de aynısı | `/Library/Logs/Neutrino/hub/`               | `C:\ProgramData\Neutrino\hub\log\`            |
| Ajan        | `journalctl -u neutrino_agent -n 200`                                   | `/Library/Logs/Neutrino/agent/agent.log`    | `C:\ProgramData\Neutrino\agent\log\agent.log` |
| İstemci     | `~/.config/neutrino/client/client.log`                                  | `~/Library/Logs/Neutrino/client/client.log` | `%LOCALAPPDATA%\Neutrino\client\client.log`   |
| İlk kurulum | `/var/log/neutrino/hub/setup.log`                                       |                                             |                                               |

AI ağ geçidinin günlüğü panelin **AI** sayfasında da bulunur.
