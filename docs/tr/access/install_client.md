---
description: "Neutrino Hub'ın Windows, macOS, Linux, Android ve iPhone için istemcileri vardır. Birini kurun, QR kodu taratıp katılın ve evdeki bilgisayarın uygulamalarını ve dosyalarını açın."
---

# İstemci kurulumu

Makinelerinizdeki uygulamaları ve dosyaları kullanmak için istemciyi bir telefona veya bilgisayara kurarsınız.

Telefonda istemci, **Neutrino** adlı bir uygulamadır. Bilgisayarda **Neutrino Client** adlı pencereli bir programdır. İstemciyi kullanmak istediğiniz her cihaza kurun. Kurulumdan sonra cihazı hub'a katın ([Hub'a katılma](/tr/access/join) sayfasına bakın).

## Desteklenen sistemler

| Cihaz              | Sistem gereksinimi                                                                                                     | Desteklendiği ilk Neutrino Hub sürümü |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------- | ------------------------------------- |
| Linux bilgisayar   | Masaüstü olan Debian 12, Ubuntu 22.04, Fedora, RHEL 9 veya AlmaLinux 9 ya da daha yeni bir sürüm; Arch tabanlı (amd64) | 0.2.0                                 |
| Windows bilgisayar | Windows 10 1809 veya daha yenisi, amd64                                                                                | 0.2.0                                 |
| Mac                | macOS 13 veya daha yenisi, Apple çipi veya Intel                                                                       | 0.2.0                                 |
| Android            | Android 8.0 veya daha yenisi, 64 bit ARM                                                                               | 0.5.0                                 |
| iPhone             | iOS 16 veya daha yenisi                                                                                                | 0.6.0                                 |

## Android telefona kurma

QR kodunu telefonun kamerasıyla veya WeChat ile tarayın, ardından uygulamayı indirip kurun.

![Android istemcisinin indirme sayfasının QR kodu](/home/qr_app.svg)

## iPhone'a kurma

iPhone uygulaması, App Store ve TestFlight dışından gelen bir `.ipa` dosyasıdır. Dosyayı indirir, kendi Apple Kimliğinizle imzalar ve kurarsınız. Adımlar [iOS uygulaması](/tr/access/ios) sayfasındadır.

## Bilgisayara kurma

1. Bir terminal açın. Linux'ta Terminal programını açın. macOS'ta Uygulamalar içindeki İzlenceler klasöründen Terminal'i açın. Windows'ta Başlat menüsünde PowerShell'i arayın ve açın.

   Sonraki komutları her gün kullandığınız hesapla, root olmadan ve `sudo` olmadan çalıştırın.

1. Sisteminize uygun komutu kopyalayın, terminale yapıştırın ve Enter tuşuna basın. Dört komut da aynı istemciyi kurar. Betik, dosyaları daha hızlı olan siteden indirir. Çin anakarasındaysanız betiği daha hızlı getiren bir CNB komutu seçin.

   ::: code-group

   ```bash [Linux, macOS]
   curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh -s -- client
   ```

   ```powershell [Windows]
   & ([scriptblock]::Create((irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1))) client
   ```

   ```bash [CNB, Linux and macOS]
   curl -fsSL https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.sh | sh -s -- client
   ```

   ```powershell [CNB, Windows]
   & ([scriptblock]::Create((irm https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.ps1))) client
   ```

   :::

1. Yönetici izni istemi açıldığında bir kez izin verin. Linux ve macOS'ta istemde bu bilgisayarın oturum açma parolasını girin ve Enter tuşuna basın. Yazarken terminal hiçbir karakter göstermez. Windows'ta izin iletişim kutusunda **Evet** düğmesine tıklayın.

1. Betiğin bitmesini bekleyin. Terminal `Installed` gösterdiğinde ve sonraki satırda hub'a katılma komutunu yazdığında kurulum tamamlanmıştır.

   ```text
   neutrino-client_0.7.6_amd64.deb matches its SHA256SUMS line
   Installing neutrino-client_0.7.6_amd64.deb
   ...
   Installed neutrino-client_0.7.6_amd64.deb
   Next, join this computer to a hub: nclient hub join '<client link from the hub's Clients page>'
   ```

1. İstemciyi uygulama menüsündeki veya Başlat menüsündeki **Neutrino Client** öğesinden açın ya da `nclient gui` komutunu çalıştırın. Pencere **Hub'lar** sayfasında açılır. Üstte **Henüz hiçbir hub'a katılınmadı** yazar, altında bağlantıyı yapıştıracağınız bir kutu bulunur.

   ![İstemci penceresi, henüz hiçbir hub'a katılınmadı, giriş kutusu kırmızıyla işaretli](/guide/en/access_install_client_02_empty.webp)

İstemcinin tepside bir simgesi vardır. Pencereyi kapatmak istemciyi durdurmaz. İstemciden tamamen çıkmak için tepsi menüsünde **Çık** öğesini seçin.

## Betik olmadan kurma

Betiği çalıştırmak istemiyorsanız sürümler sayfasından bir paket indirin. Dosya adı `neutrino-client` ile başlar. Uzantısı `.deb`, `.rpm`, `.pkg.tar.zst`, `.pkg` veya `.msi` olur. Sisteminize uygun olanı seçin.

İndirdikten sonra paketi sisteminize göre kurun. `<file>` yerine indirdiğiniz dosyanın adını yazın:

- **Debian tabanlı:** `sudo apt install ./<file>` komutunu çalıştırın.
- **RHEL tabanlı:** `sudo dnf install ./<file>` komutunu çalıştırın.
- **Arch tabanlı:** `sudo pacman -U <file>` komutunu çalıştırın.
- **macOS ve Windows:** Dosyayı açın.

## Yükseltme

Masaüstü istemcisi ve Android uygulaması kendilerini **Ayarlar** sayfasından günceller ([Ayarlar](/tr/access/desktop#ayarlar) bölümüne bakın). Hub yükseltildikten sonra istemcideki hub satırı **Sürüm çok eski · istemciyi güncelleyin** gösterebilir. Bu durumda **Ayarlar** sayfasından güncelleyin ya da kurulum komutunu yeniden çalıştırın. Yeni paketi indirip eski sürümün üzerine de kurabilirsiniz.

Android'de yeni apk dosyasını indirin ve kurmak için açın. iPhone'da yeni `.ipa` dosyasını imzalayıp kurun. Katıldığınız tüm hub'lar korunur, yeniden katılmanız gerekmez.

0.5 sürümünden yükseltmenin adımları farklıdır ([0.5 sürümünden yükseltme](/tr/hub/upgrade) sayfasına bakın).
