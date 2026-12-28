---
description: "Neutrino Hub, anahtarları ve parolaları şifreli olarak kendi bilgisayarınızda saklar. Bu sayfa neleri sakladığını ve hangi dış adreslere bağlandığını listeler."
---

# Veriler ve dış bağlantılar

Hub, anahtarları ve parolaları şifreli olarak kendi bilgisayarınızda saklar ve sonraki tablolarda listelenen dış adreslere bağlanır. Bunların hiçbiri sizin bir şey yapmanızı gerektirmez.

Dosyalarınız, Gitea depolarınız ve konteyner birimleriniz kendi bilgisayarlarında kalır, hub'a girmez. Hub, paylaşım ziyaretçilerinin kimliğini ve adresini kaydetmez.

## Saklanan veriler

| Veri                                                                                                     | Nasıl saklanır                                                | Kim okuyabilir                                                                                                                              |
| -------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| **Kimlik bilgileri** sayfasındaki **SSH anahtarları**, **Giriş bilgileri** ve **Token'lar**              | Kasada saklanır, kaydedildikten sonra bir daha gösterilmez    | Çalışan hub; bu bilgisayarın yöneticisi                                                                                                     |
| **Hub tarafından oluşturulanlar** bölümü: **SMB parolası**, **Uzak masaüstü parolası**, **SSH anahtarı** | Kasada saklanır, her makine için bir takım                    | Parolalar bu bölümdeki **Göster** düğmesiyle görülebilir ve hub her gösterimi günlüğe yazar; SSH anahtarlarının yalnızca parmak izi görünür |
| Dış erişimin kullandığı üçüncü taraf anahtarları (tablodan sonraki listeye bakın)                        | Yapılandırma dizininde, kasa anahtarıyla şifreli              | Çalışan hub; bu bilgisayarın yöneticisi                                                                                                     |
| Panel parolası                                                                                           | Yalnızca özet değeri saklanır                                 | Kimse okuyamaz                                                                                                                              |
| İstemciler, ajanlar                                                                                      | Token'ın yalnızca özet değeri ve ayrıca açık anahtar saklanır | Kimse okuyamaz                                                                                                                              |
| Katılma bağlantıları, paylaşım bağlantıları                                                              | Yalnızca özet değeri saklanır                                 | Panel bunları bir daha gösteremez                                                                                                           |
| AI aboneliklerinin oturum açma dosyaları                                                                 | Durum dizininde saklanır, yedeğe dâhil edilmez                | Bu bilgisayarın yöneticisi                                                                                                                  |

![Kimlik bilgileri sayfasının Hub tarafından oluşturulanlar bölümü, parolalar gizli](/guide/en/hub_what_it_holds_05_generated.webp)

Dış erişim şu üçüncü taraf anahtarlarını saklar:

- Sanal ağ: NetBird'ün setup key'i, EasyTier'ın ağ parolası ve konsol adresi, Tailscale'in OAuth istemci anahtarı.
- frp: kendi frp sunucunuzun token'ı, SakuraFrp'nin erişim anahtarı, OpenFrp ve ChmlFrp'de oturum açınca alınan kimlik bilgileri. ChmlFrp için yalnızca QZhua hesabının yenileme token'ı saklanır.
- DDNS: Cloudflare API token'ı, Alibaba Cloud AccessKey Secret, DNSPod SecretKey ya da Hurricane Electric DDNS anahtarı. AccessKey ID ve SecretId şifrelenmez.
- Cloudflare Tunnel: API token'ı ve tünel token'ı.

frpc ve cloudflared programlarının çalışırken okuduğu dosyalar da token içerir. Bu dosyalar ve Tailscale düğüm anahtarı durum dizininde saklanır. Bu dizini yalnızca yöneticiler okuyabilir.

Kasa, kurulum sihirbazında belirlediğiniz **Kasa parola ifadesi** ile şifrelenir. Parola ifadesini değiştirmek için `sudo nhub vault rekey` komutunu çalıştırın.

Bu bilgisayar bir çalışma anahtarı saklar. Bu yüzden hub çalışırken parola ifadesini girmeniz gerekmez. Bu anahtarı yalnızca yöneticiler okuyabilir: Linux ve macOS'ta root, Windows'ta SYSTEM ve Administrators.

EasyTier konsol modunda token, işlemin başlatma komutunda yer alır. Bu bilgisayardaki tüm yerel hesaplar onu okuyabilir.

Hub anahtarı yedekte şifreli olarak saklanır. Bu yüzden yedeği başka bir bilgisayara geri yüklediğinizde cihazların yeniden katılması gerekmez.

Hub bu verileri şu dizinlerde saklar:

| Dizin        | Linux                   | macOS                                              | Windows                              |
| ------------ | ----------------------- | -------------------------------------------------- | ------------------------------------ |
| Yapılandırma | `/etc/neutrino/hub`     | `/Library/Application Support/Neutrino/hub/config` | `C:\ProgramData\Neutrino\hub\config` |
| Durum        | `/var/lib/neutrino/hub` | `/Library/Application Support/Neutrino/hub/state`  | `C:\ProgramData\Neutrino\hub\state`  |

Windows'ta yükleyici `C:\ProgramData\Neutrino` altındaki klasörleri denetler. Bir klasörü başka bir hesap oluşturduysa ya da klasör bir bağlantıysa yükleyici onu yeniden adlandırır ve klasörü yeniden oluşturur. Bu yüzden bu klasörleri bir dizin bağlantısıyla (junction) başka bir sürücüye taşıyamazsınız.

## Hub'ın kurduğu bağlantılar

Hub'ın kendisinin kurduğu bağlantılar şunlardır:

| Ne zaman                                                                                                                               | Hedef                                                                                                                                                                                                                                                                               |
| -------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Güncellemeler denetlenirken ve kurulurken                                                                                              | GitHub, CNB                                                                                                                                                                                                                                                                         |
| Her uygulamanın sürüm listesi günde bir kez okunurken; bir uygulamanın henüz sürüm listesi yoksa bir saat sonra yeniden                | Her uygulamanın yayıncısı, çoğunlukla api.github.com                                                                                                                                                                                                                                |
| Bir uygulama kurulurken ya da sürümü değiştirilirken, dosyalar önce hub'a indirildiğinde                                               | Yayıncılar ve yansılar: GitHub, nodejs.org, npmmirror, USTC yansısı, Microsoft, dl.gitea.com, release.liuyun.io, SourceForge, code.kimi.com; her indirme en hızlı kaynağı seçer                                                                                                     |
| Başka türde bir işletim sistemi için ajan paketi alınırken                                                                             | GitHub, CNB                                                                                                                                                                                                                                                                         |
| **Konteynerler** bir imajın etiketlerini listelerken                                                                                   | Docker Hub                                                                                                                                                                                                                                                                          |
| NetBird, EasyTier ya da Tailscale çalışırken                                                                                           | NetBird yönetim sunucusu; EasyTier konsolu ya da girdiğiniz önyükleme eşleri; Tailscale koordinasyon sunucusu controlplane.tailscale.com ve röle sunucuları                                                                                                                         |
| Tailscale OAuth istemcisi kaydedilirken, hub tailnet'e katılırken, istemci bağlantısı oluşturulurken, bir istemci tailnet'e katılırken | Tek kullanımlık anahtar oluşturmak için api.tailscale.com                                                                                                                                                                                                                           |
| Kendi frp sunucusu yolunu açtıktan sonra                                                                                               | Girdiğiniz sunucu                                                                                                                                                                                                                                                                   |
| SakuraFrp, OpenFrp ya da ChmlFrp'de oturum açılırken veya oturum yenilenirken                                                          | api.natfrp.com; api.openfrp.net, access.openfrp.net; QZhua hesabı için account-api.qzhua.net, cf-v2.uapis.cn; listedeki her sunucu (gecikmeyi ölçmek için)                                                                                                                          |
| SakuraFrp, OpenFrp ya da ChmlFrp'yi açıp bir tünel seçtikten sonra                                                                     | O tünelin bulunduğu sunucu                                                                                                                                                                                                                                                          |
| SSH rölesi çalışırken                                                                                                                  | VPS'iniz                                                                                                                                                                                                                                                                            |
| DDNS'i açtıktan sonra 5 dakikada bir ve ayarlar kaydedilirken                                                                          | Genel IPv4 adresini sorgulayan hizmetler: sırayla 1.1.1.1, api.ipify.org, ipv4.icanhazip.com, hiçbiri yanıt vermezse myip.ipip.net, ddns.oray.com, ipv4.ddnspod.com; seçtiğiniz sağlayıcı: api.cloudflare.com, alidns.aliyuncs.com, dnspod.tencentcloudapi.com ya da dyn.dns.he.net |
| Cloudflare Tunnel API token'ı uygulanırken ya da unutulurken; hub başladıktan sonra alan adı listesi bir kez okunurken                 | api.cloudflare.com                                                                                                                                                                                                                                                                  |
| Cloudflare Tunnel'ı açtıktan sonra                                                                                                     | Cloudflare'in uç ağı; cloudflared bağlantıyı sürekli açık tutar                                                                                                                                                                                                                     |
| AI ağ geçidi bir isteği iletirken                                                                                                      | Eklediğiniz sağlayıcılar ya da abonelik hesabının ait olduğu hizmet                                                                                                                                                                                                                 |
| Proxy'yi açtıktan sonra                                                                                                                | Çıkışlarınız; varsayılan olarak www.msftconnecttest.com olan referans adresi; **Geodata'yı güncelle** düğmesine tıkladığınızda GitHub                                                                                                                                               |

## Hub'ın kurmadığı bağlantılar

Bazı dosyaları uygulamayı kuran makine doğrudan indirir. Kaynakları npm kayıt defterleri, konteyner kayıt defterleri, PyPI ve CTAN yansılarıdır.

Bir ziyaretçi paylaşım bağlantısını açtığında tarayıcı sayfayı paylaşım sitesinden yükler, ardından bağlantı portunuza bağlanır.

Makinenin DNS ve saat eşitlemesini işletim sistemi yönetir.

Önceki tablolar yalnızca Neutrino Hub'ın kendi bağlantılarını listeler. Kurulum paketiyle gelen programların ve her uygulamanın başka hangi adreslere bağlandığını öğrenmek için kendi belgelerine bakın.
