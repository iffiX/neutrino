---
description: "Neutrino Hub kendi sunucunuzdaki frps'e bağlanır. Genel IP adresi olmadan telefonunuz ve dizüstü bilgisayarınız eve ulaşır, ziyaretçiler de paylaşım bağlantılarını açar."
---

# Kendi frp sunucusu

Kendi frp sunucusu, cihazların hub'a sizin çalıştırdığınız frps üzerinden bağlandığı dış erişim yoludur. frp, açık kaynaklı bir port yönlendirme programıdır. frps ise onun sunucu tarafıdır.

Hub'ın frpc'si frps'inizde oturum açar ve frps'e bir TCP portu açtırır. Cihazlar bu porta bağlanarak hub'a ulaşır.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.7.5" />

Cihazlar ile hub arasındaki içerik şifrelidir ve frps onu okuyamaz. Dış ağlardaki ziyaretçiler de paylaşım bağlantılarını açabilir. Genel adresi olan, program kurabildiğiniz ve güvenlik duvarını değiştirebildiğiniz bir sunucunuz olmalıdır. Hub bu sunucuda hiçbir şey çalıştırmaz.

## Sunucuda frps çalıştırma

Adımlarda bir Linux sunucusu kullanılır. frps, frpc oturum açmalarını 7000 portunda kabul eder. Hub'ın frps'e açtırdığı dış port 8443'tür.

1. frp'nin [sürümler sayfasından](https://github.com/fatedier/frp/releases) sunucunuza uygun arşivi indirin ve arşivden çıkarın. Hub'la gelen frpc 0.71.1 sürümüdür. Bu komutlar aynı sürümün amd64 arşivini kullanır. ARM sunucuda arm64 arşivini kullanın:

   ```bash
   curl -LO https://github.com/fatedier/frp/releases/download/v0.71.1/frp_0.71.1_linux_amd64.tar.gz
   tar -xzf frp_0.71.1_linux_amd64.tar.gz
   sudo install frp_0.71.1_linux_amd64/frps /usr/local/bin/frps
   sudo mkdir -p /etc/frp
   ```

1. Bir token oluşturun ve çıktıdaki dizeyi kopyalayın. Hub ve frps birbirini bu token'la doğrular.

   ```bash
   openssl rand -hex 16
   ```

1. `/etc/frp/frps.toml` dosyasını oluşturun ve şu satırları yazın. `<token>` yerine önceki adımdaki token'ı koyun. `allowPorts`, frpc'nin yalnızca 8443 portunu açmasına izin verir.

   ```toml
   bindPort = 7000
   auth.token = "<token>"
   allowPorts = [{ single = 8443 }]
   ```

1. frps'in bilgisayar açılınca başlaması ve durduğunda yeniden başlaması için `/etc/systemd/system/frps.service` dosyasını oluşturun:

   ```ini
   [Unit]
   Description=frps
   After=network-online.target

   [Service]
   ExecStart=/usr/local/bin/frps -c /etc/frp/frps.toml
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```

1. frps'i başlatın:

   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable --now frps
   ```

1. TCP 7000 ve TCP 8443 portlarına izin verin. Hem sunucunun güvenlik duvarında hem de sağlayıcınızın konsolundaki güvenlik grubunda izin vermeniz gerekir. Sunucu ufw kullanıyorsa şu komutları çalıştırın:

   ```bash
   sudo ufw allow 7000/tcp
   sudo ufw allow 8443/tcp
   ```

## Panelden frps'e bağlanma

1. Panelin sol kenar çubuğunda **Dış erişim** sayfasını açın. **Dış erişim ekle** düğmesine tıklayın, **Kendi frp sunucusu** kutusunu işaretleyin, ardından pencerenin altındaki **Kapat** düğmesine tıklayın.

   ![Dış erişim ekle listesi, Kendi frp sunucusu kırmızıyla işaretli](/guide/en/access_frps_01_add.webp)

1. **Kendi frp sunucusu** kartındaki **Etkinleştir** anahtarını açın, ardından **Dış erişimi uygula** düğmesine tıklayın.

   ![Kendi frp sunucusu kartının Etkinleştir anahtarı kırmızıyla işaretli](/guide/en/access_frps_02_enable.webp)

1. Kartların altında **Durum** ve **Ayarlar** bölümleri belirir. Durum alanında **Yapılandırılmadı** görünür.

   ![Durum bölümünde Yapılandırılmadı görünüyor](/guide/en/access_frps_03_status.webp)

1. **Sunucu adresi** alanına sunucunun ana makine adını veya IP adresini girin. **Sunucu portu**, frps'in `bindPort` değeridir. 7000 olarak bırakın.

   **Dış port**, `allowPorts` içindeki porttur. 8443 olarak bırakın. Ardından frps'in token'ını **Token** alanına yapıştırın.

   ![Sunucu adresi kutusu kırmızıyla işaretli](/guide/en/access_frps_10_host.webp "Sunucu adresi alanını doldurun")
   ![Token satırı kırmızıyla işaretli](/guide/en/access_frps_11_token.webp "Token'ı yapıştırın")

1. İsterseniz frpc ile frps arasındaki bağlantıyı TLS ile sarmak için **TLS** anahtarını açın. frps varsayılan olarak hem TLS bağlantılarını hem de normal bağlantıları kabul eder. Ardından **Kendi frp sunucusunu uygula** düğmesine tıklayın.

   ![TLS anahtarı kırmızıyla işaretli](/guide/en/access_frps_12_tls.webp "TLS anahtarını açın")
   ![Kendi frp sunucusunu uygula düğmesi kırmızıyla işaretli](/guide/en/access_frps_13_apply.webp "Kendi frp sunucusunu uygula düğmesine tıklayın")

1. Durumun **Bağlandı** olmasını bekleyin. Sonuç bir dakika içinde gelir. **İstemciler için adres**, cihazların kullandığı adrestir.

   ![Durum alanında Bağlandı görünüyor, istemci adresi bir örnektir](/guide/en/access_frps_14_connected.webp)

Bu durumlarda düğüm, sizin frps'inizdir.

| Durum                        | Anlamı                                                                                                       |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------ |
| **Yapılandırılmadı**         | **Sunucu adresi** henüz girilmedi                                                                            |
| **Kasa kilitli**             | Hub kayıtlı token'ı okuyamıyor                                                                               |
| **Yerel port kullanımda**    | Hub'ın frpc için ayırdığı yerel portu başka bir program kullanıyor                                           |
| **Bağlanıyor**               | İlk denetim henüz bitmedi, sonuç bir dakika içinde gelir                                                     |
| **Bağlandı**                 | Dış ağlardan bu hub'a bağlanılabiliyor                                                                       |
| **Düğüm tüneli reddetti**    | frps dış portu açmadı, örneğin port `allowPorts` içinde değil                                                |
| **Dış port kapalı**          | frpc çalışıyor ama dış ağlardan dış porta bağlanılamıyor. Güvenlik duvarını ve güvenlik grubunu kontrol edin |
| **Düğümde oturum açılamadı** | frps bu token'ı kabul etmiyor                                                                                |
| **Düğüme ulaşılamıyor**      | Hub frps'in `bindPort` portuna bağlanamıyor ya da bağlantı koptu                                             |

**Bağlandı** dışındaki bir durumda bölüm frpc'nin son satırını gösterir. Ne yapacağınız [Sorun giderme](/tr/reference/troubleshooting) sayfasında anlatılır.

## Bağlantıyı doğrulama

Katılmış cihazlar bu adresi otomatik olarak alır. Wi-Fi bağlantısı kapalı bir telefonda istemciyi açın ve hub satırındaki **Ayrıntılar** düğmesine dokunun. **Yollar** altındaki **Kendi frp sunucusu** satırında **El sıkışma tamamlandı** görünüyorsa sunucu çalışıyordur.

![İstemci ayrıntılarındaki Yollar, Kendi frp sunucusu satırı kırmızıyla işaretli](/guide/en/access_frps_60_client_paths.webp)

## Bakım

- **Dış portu değiştirme:** Önce yeni portu `frps.toml` içindeki `allowPorts` listesine ekleyin, frps'i yeniden başlatın ve güvenlik duvarında porta izin verin. Ardından paneldeki **Dış port** değerini değiştirin.
- **Token'ı değiştirme:** `frps.toml` dosyasını değiştirin ve frps'i yeniden başlatın. Ardından panelde **Değiştir** düğmesine tıklayın, yeni token'ı girin ve **Kendi frp sunucusunu uygula** düğmesine tıklayın.
- **Geçici olarak durdurma:** Karttaki **Etkinleştir** anahtarını kapatın, ardından **Dış erişimi uygula** düğmesine tıklayın. Ayarlar korunur.
- **Birden fazla hub'ın tek bir frps'i paylaşması:** Her hub farklı bir dış port kullanmalıdır, örneğin 8443 ve 8444. İkisini de `allowPorts` içine `[{ single = 8443 }, { single = 8444 }]` biçiminde yazın, frps'i yeniden başlatın ve yeni porta izin verin.
