---
description: "Neutrino Hub'da yalnızca bir uygulamayı veya tüm sistemi kaldırabilirsiniz. Bu sayfa hangi verilerin kaldığını, hangilerinin silindiğini ve her adımı listeler."
---

# Kaldırma

Tek bir uygulamayı veya Neutrino Hub'ın tamamını kaldırabilirsiniz:

- Tek bir uygulamayı kaldırmak için paneli kullanın.
- Neutrino Hub'ın tamamını kaldırmak için istemcileri, ajanları ve hub'ı bu sırayla kaldırın.

## Bir uygulamayı kaldırma

Makinenin sayfasını açın, **Modül yapılandırması** alanında uygulamanın sekmesini seçin ve **Kaldır** düğmesine tıklayın. Açılan iletişim kutusu verilerin kalıp kalmayacağını veya silinip silinmeyeceğini belirtir. Okuduktan sonra **Kaldır** düğmesine tıklayın.

![Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_39_uninstall.webp "Kaldır düğmesine tıklayın")
![Kaldırma iletişim kutusu, Kaldır düğmesi kırmızıyla işaretli](/guide/en/deploy_on_a_machine_40_uninstall_dialog.webp "Okuyun ve Kaldır düğmesine tıklayın")

Çoğu uygulamanın verileri yerinde kalır. Ayakaleaf, Hermes WebUI ve AstrBot farklıdır: iletişim kutusundaki kırmızı yazı, verilerin silineceğini ve geri getirilemeyeceğini belirtir. Saklamak istediğiniz verileri önce başka bir yere kopyalayın.

![Ayakaleaf kaldırma iletişim kutusundaki kırmızı yazı](/guide/en/deploy_ayakaleaf_51_uninstall_dialog.webp)

## Neutrino Hub'ın tamamını kaldırma

Şu sırayla ilerleyin: istemciler, ajanlar, hub.

### 1. adım: istemciler

Her cihazda istemcinin **Hub'lar** sayfasını açın ve **Ayrıl** düğmesine tıklayın. Düğme **Ayrılmak için yeniden basın** olarak değişir ve ikinci tıklama istemciyi hub'dan ayırır. Ardından programı [Programları kaldırma](#programları-kaldırma) bölümündeki gibi kaldırın. Android'de ve iOS'ta uygulamayı doğrudan silin.

![Hub'lar sayfası, Ayrıl düğmesi kırmızıyla işaretli](/guide/en/hub_uninstall_01_leave.webp "Ayrıl düğmesine tıklayın")
![Düğme Ayrılmak için yeniden basın olarak değişmiş](/guide/en/hub_uninstall_01b_leave_armed.webp "Yeniden tıklayın")

İstemci hub'a bağlanamıyorsa paneldeki **İstemciler** sayfasında o satırın **Sil** düğmesine tıklayın. Komut satırından ayrılmak için `nclient hub leave <hub>` komutunu çalıştırın. Burada `<hub>`, hub'ın adı ya da `nclient hub list` çıktısındaki numarasıdır.

### 2. adım: ajanlar

Paneldeki **Ajanlar** sayfasında her makinenin satırındaki **Unut** düğmesine tıklayın, ardından açılan iletişim kutusunda yeniden **Unut** düğmesine tıklayın. Sonra o bilgisayarda programı kaldırın. Komut satırından ayrılmak için `sudo nagent leave` komutunu çalıştırın.

![Satırın Unut düğmesi kırmızıyla işaretli](/guide/en/hub_uninstall_02_forget.webp)

### 3. adım: hub

Bir yedek saklamak istiyorsanız önce **Ayarlar** sayfasında **Yedeği indir** düğmesine tıklayın ve kasa parola ifadesini not edin. Ardından programı kaldırın. Bu bilgisayardaki ajanı ayrıca kaldırmanız gerekir.

![Yapılandırma arşivi bölümü, Yedeği indir düğmesi kırmızıyla işaretli](/guide/en/hub_uninstall_03_backup.webp)

Dosyalarınız, Gitea depoları ve konteyner verileri bilgisayarda kalır.

## Programları kaldırma

Kurulum paketlerinin adları `neutrino-hub`, `neutrino-agent` ve `neutrino-client` şeklindedir. Sonraki tablodaki `<package-name>` bunlardan biridir.

| Sistem         | Kaldırma yöntemi                                                                                                                    |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| Debian tabanlı | `sudo apt remove <package-name>`, yapılandırma ve durum korunur                                                                     |
| RHEL tabanlı   | `sudo dnf remove <package-name>`, yapılandırma ve durum korunur                                                                     |
| Arch tabanlı   | `sudo pacman -R <package-name>`, yapılandırma ve durum korunur                                                                      |
| Windows        | Sistem ayarlarındaki **Uygulamalar** bölümünden **Neutrino Hub**, **Neutrino Agent** veya **Neutrino Client** uygulamasını kaldırın |
| macOS          | Kaldırma programı yoktur. Sonraki macOS bölümündeki ilgili komutları çalıştırın                                                     |

Debian tabanlı sistemlerde `sudo apt purge <package-name>` komutu yapılandırmayı ve durumu da siler. Bu işlem hub'ın kasasını da siler ve kasayı yalnızca bir yedek geri getirebilir.

Windows'ta istemciyi kaldırırken **Keep my configuration** seçeneğini işaretlerseniz katıldığı hub'lar korunur.

Kurulum betiği kaldırma da yapabilir. macOS ve Linux'ta şunu çalıştırın:

```sh
curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh -s -- --uninstall
```

Windows'ta şunu çalıştırın:

```powershell
& ([scriptblock]::Create((irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1))) -Uninstall
```

Betik bu sistemdeki Neutrino Hub programlarını listeler ve size bir soru sorar. Ardından onları istemci, ajan, hub sırasıyla kaldırır ve tüm yapılandırmayı korur. Yalnızca birini kaldırmak için sona `hub`, `agent` veya `client` ekleyin; soruyu atlamak için `--yes` (Windows'ta `-Yes`) ekleyin.

## macOS'ta kaldırma

Hub'ı kaldırmak için önce `sudo nhub reset network` komutunu, ardından şu komutları çalıştırın:

```bash
sudo launchctl bootout system/com.neutrino.hub
sudo rm -rf "/Library/Application Support/Neutrino/hub/app" "/Applications/Neutrino Hub.app"
sudo rm -f /Library/LaunchDaemons/com.neutrino.hub.plist /usr/local/bin/nhub
```

Ajanı kaldırmak için şu komutları çalıştırın:

```bash
sudo nagent service uninstall
sudo rm -rf "/Library/Application Support/Neutrino/agent" /Library/Logs/Neutrino/agent
```

İstemciyi kaldırmak için şu komutları çalıştırın:

```bash
sudo launchctl bootout system/com.neutrino.client.daemon
sudo rm -f /Library/LaunchDaemons/com.neutrino.client.*.plist /usr/local/bin/nclient
sudo rm -rf "/Applications/Neutrino Client.app"
```

## Her kaldırmanın sildikleri

Hub kaldırılırken paketin kaldırma betiği önce ağı sisteme geri verir, ardından programı siler.

Ajanı kaldırma işlemi uygulamaların eklediği hizmetleri ve zamanlanmış görevleri siler. AI araçlarını kendi ayarlarına döndürür ve masaüstü paylaşımını kapatır. Paylaşımları ve hesapları korur, sistemin SMB hizmeti bunları sunmaya devam eder. Depoları, hesaplardaki verileri ve konteyner verilerini de korur.

Hesabınızdaki Claude Code, oturumları ve dosyalarınız etkilenmez.

SELinux etkin olan sistemlerde dosya paylaşımı `samba_export_all_rw` sistem anahtarını açmıştır. `sudo nagent service uninstall` komutunu çalıştırdıktan sonra bu anahtar açık kalır. Kapatmak için şu komutu çalıştırın:

```bash
sudo setsebool -P samba_export_all_rw off
```

## Kurulumdan hemen sonraki duruma dönme

Programları kaldırmadan yalnızca kurulumdan hemen sonraki duruma dönmek istiyorsanız şu komutlardan birini çalıştırın. Her komut önce `[y/N]` sorusunu gösterir. `--yes` eklerseniz soru gösterilmez. Windows'ta yönetici PowerShell penceresini kullanın ve `sudo` kısmını çıkarın.

- `sudo nhub reset network` ağı bu bilgisayara geri verir ve paneli durdurur. Yapılandırma değişmez.
- `sudo nhub reset all` yapılandırmayı örneklere döndürür ve kasa anahtarını, hub anahtarını ve panelin sertifikasını siler. Hizmetleri de durdurur. Ardından yeniden ayarlamak için `sudo nhub setup` komutunu çalıştırın. Tüm cihazların yeni bağlantılarla yeniden katılması gerekir.

## Kaldırmadan sonra kalanlar

Bunlara artık ihtiyacınız yoksa elle silin. Sonraki tabloda `<part>` yerine `hub`, `agent` veya `client` gelir.

| İçerik                             | Linux                           | macOS                                                 | Windows                                 |
| ---------------------------------- | ------------------------------- | ----------------------------------------------------- | --------------------------------------- |
| Yapılandırma                       | `/etc/neutrino/<part>`          | `/Library/Application Support/Neutrino/<part>/config` | `C:\ProgramData\Neutrino\<part>\config` |
| Durum                              | `/var/lib/neutrino/<part>`      | `/Library/Application Support/Neutrino/<part>/state`  | `C:\ProgramData\Neutrino\<part>\state`  |
| Günlükler                          | `/var/log/neutrino/<part>`      | `/Library/Logs/Neutrino/<part>`                       | `C:\ProgramData\Neutrino\<part>\log`    |
| Her hesabın istemci yapılandırması | `~/.config/neutrino/client`     | `~/Library/Application Support/Neutrino/client`       | `%APPDATA%\Neutrino\client`             |
| CloudCLI, Codeg ve SiYuan verileri | `~/.local/share/neutrino/agent` | `~/Library/Application Support/Neutrino/agent`        | `%LOCALAPPDATA%\Neutrino\agent`         |

Windows'ta yükleyici `C:\ProgramData\Neutrino` altındaki klasörleri denetler. Bir klasörü başka bir hesap oluşturduysa ya da klasör bir bağlantıysa yükleyici onu yeniden adlandırır ve klasörü yeniden oluşturur. Bu yüzden bu klasörleri bir dizin bağlantısıyla (junction) başka bir sürücüye taşıyamazsınız.
