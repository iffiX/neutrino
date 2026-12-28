---
title: "Tek tıkla SSH dağıtımı"
description: "Neutrino Hub, kendisine katılan her makineye Windows, macOS ve Linux'ta bir SSH sunucusu verir ve anahtarları yönetir. ssh ve VS Code her yerden bağlanır."
---

# SSH

SSH, bir bilgisayarda uzaktan oturum açmanın standart yoludur. Her makine bir SSH sunucusu içerir ve hub onun anahtarlarını sizin için ayarlar.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

Neutrino Hub'ın SSH sunucusu ile sistemin sshd hizmeti birbirinden bağımsız çalışır. SSH sunucusu yalnızca hub'ın oluşturduğu anahtarları kabul eder ve parolaları reddeder.

## Desteklenen sistemler

| Sistem  | Mimari            | İlk Neutrino Hub sürümü |
| ------- | ----------------- | ----------------------- |
| Linux   | amd64, arm64      | 0.6.0                   |
| Windows | amd64             | 0.6.0                   |
| macOS   | Apple çipi, Intel | 0.6.0                   |

## Birden çok hesap

SSH sunucusu, makinenin varsayılan hesabı için çalışır. Başka bir hesap için **SSH sunucusu** sekmesindeki **Etkin hesaplar** altında hesabı işaretleyin. Ardından **SSH sunucusunu uygula** düğmesine tıklayın. Ayrıntılar için [Daha fazla hesap ekleme](/tr/deploy/on_a_machine#daha-fazla-hesap-ekleme) bölümüne bakın.

## Kurulum

SSH sunucusu zaten kuruludur. Makinenin varsayılan hesabı olduğunda SSH sunucusu bu hesap için çalışır.

1. Paneli tarayıcıda açın ve oturum açın. Kenar çubuğunun alt yarısında bağlanılacak makineyi seçin.
1. **Modül yapılandırması** alanındaki listede **SSH sunucusu** satırını seçin. Bu sekme her zaman vardır, eklemeniz gerekmez.

   ![Modül listesi, SSH sunucusu satırı kırmızı çerçeveli](/guide/en/deploy_ssh_01_tab.webp)

1. Sekmede **çalışıyor** görünür. Varsayılan hesap lab'ın satırında da **çalışıyor** ve bu hesabın ana makine anahtarı parmak izi görünür. Bu durumda bağlanabilirsiniz.

   ![lab satırında çalışıyor ve ana makine anahtarı görünüyor](/guide/en/deploy_ssh_02_default_row.webp)

## Kullanım

SSH'ı yalnızca bilgisayar istemcisi kullanabilir. Telefonda [Terminal](/tr/deploy/terminal) özelliğini kullanabilirsiniz. Başlamadan önce bilgisayarınızı hub'a ekleyin. Ayrıntılar için [Hub'a katılma](/tr/access/join) sayfasına bakın. İstemciyi çalışır durumda tutun.

Bir terminalde sonraki komutu çalıştırın. `my-computer` yerine makinenizin adını yazın:

```bash
nclient ssh open my-computer
```

Tek bir komut çalıştırmak için `--` ekleyin ve komutu ondan sonra yazın:

```bash
nclient ssh open my-computer -- uname -sr
```

ssh, scp, git ve VS Code gibi araçların doğrudan `my-computer.nt` adıyla bağlanması için sonraki komutu bir kez çalıştırın:

```bash
nclient ssh config install
```

```text
added Include ~/.ssh/neutrino_config to ~/.ssh/config
```

İstemcinin **SSH** sayfasındaki **SSH programları makinelere ulaşsın** anahtarı da aynı sonucu verir. Bu araçların nasıl bağlandığını [SSH bağlantıları](/tr/access/ssh) sayfası anlatır. Aynı sayfa, bu makineyi atlama sunucusu olarak kullanıp hub dışındaki bir ana bilgisayara ulaşmayı da anlatır.

## Paylaşım

SSH için [Uygulama paylaşımı](/tr/share/web_share) bağlantı oluşturamaz. Uygulama paylaşımı yalnızca web sayfası olan uygulamalarda çalışır.

Başka birinin bağlanması için o kişi bilgisayar istemcisini kurup hub'a katılmalıdır. Ardından onun cihazı için **SSH** iznini açın. Ayrıntılar için [İstemciler](/tr/hub/clients) sayfasına bakın.

## Riskler ve sınırlar

Bağlanan kişi bu hesabın yapabildiği her şeyi yapabilir. Bu yüzden **SSH** iznini yalnızca güvendiğiniz cihazlara verin.

Etkin her hesabın kendi ana makine anahtarı vardır ve istemci onu otomatik olarak alır. Bir hesabın seçimini kaldırmak onun ana makine anahtarını siler. Hesabı yeniden seçmek yeni bir ana makine anahtarı oluşturur.

Ajan 0.7.2'den itibaren ssh, `ssh -J` ya da `ProxyJump` ile bu makine üzerinden makinenin ulaştığı her ana bilgisayara ve porta bağlanabilir.

## Ayarlar

Şu ayarlar varsayılan değerlerinde kalabilir:

| Ayar                     | Yeri                                                                     | Amacı                                                                                               |
| ------------------------ | ------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------- |
| **Etkin hesaplar**       | **SSH sunucusu** sekmesi                                                 | Seçilen her hesap bir örnek çalıştırır. İlki varsayılan hesaptır                                    |
| **Kabuk**                | **Kullanılabilir hesaplar** altındaki hesap formu                        | Oturum açtıktan sonra kullanılan kabuk. Terminal ile ortaktır                                       |
| **SSH anahtarı · hesap** | **Kimlik bilgileri** sayfasının **Hub tarafından oluşturulanlar** bölümü | Anahtarı değiştirmek için **Yenile** düğmesine tıklayın. İstemci yeni anahtarı otomatik olarak alır |

## Kaldırma

SSH sunucusu kaldırılamaz ve korunacak verisi yoktur. Varsayılan hesap her zaman etkin kalır. Başka bir hesap için SSH'ı kapatmak üzere hesabın seçimini kaldırın, ardından **SSH sunucusunu uygula** düğmesine tıklayın.

Bağlanamıyorsanız [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın.
