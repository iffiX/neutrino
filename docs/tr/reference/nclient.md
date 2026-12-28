---
description: "Neutrino Hub'ın nclient komutu, Windows, macOS ve Linux'ta komut satırından uygulamaları, terminalleri, SSH'ı, dosyaları ve uzak masaüstlerini açar. Betiklerde de çalışır."
---

# nclient komutları

`nclient`, istemcinin komut satırı programıdır ve istemci penceresindeki her işlemi terminalde ya da bir betikte bu komutla da yapabilirsiniz. `nclient` istemciyle birlikte kurulur; telefon uygulamalarında `nclient` yoktur. Komut kendi hesabınızla çalışır ve `sudo` ile çalıştırılırsa `root_refused` döndürür.

`nclient gui` dışındaki her komut için istemcinin çalışıyor olması gerekir. Aksi hâlde komut 1 değeriyle çıkar ve `client_not_running` döndürür; istemciyi `nclient gui` açar. Yardım ve iletiler, istemci penceresinin dili ne olursa olsun İngilizcedir. Sonraki çıktılar, adı `my-computer` olan bir makinede gerçek çalıştırmalardan alınmıştır.

Her komut düzeyi `-h` ile kendi yardımını yazar. Örneğin:

```bash
nclient settings -h
```

```text
Usage: nclient settings <command> [arguments]

The client's own settings, the same as the Settings page.

  show         every setting and its value
  set          change one

Example: nclient settings set language zh-CN
```

## Genel seçenekler

Bu seçenekler alt komuttan önce yazılır.

| Seçenek        | İşlevi                                                                                              |
| -------------- | --------------------------------------------------------------------------------------------------- |
| `-h`, `--help` | Bu düzeyin yardımını gösterir                                                                       |
| `--version`    | İstemcinin sürümünü yazar                                                                           |
| `--hub <hub>`  | Birden çok hub'a katıldığınızda komutun hangi hub'a uygulanacağını belirtir. Tek hub varsa gerekmez |

## İstemcinin kendisi

| Komut          | İşlevi                                                                                    |
| -------------- | ----------------------------------------------------------------------------------------- |
| `nclient gui`  | İstemciyi çalıştırır ve penceresini açar; istemci zaten çalışıyorsa pencereyi öne getirir |
| `nclient quit` | Pencereyi kapatır, tüm iletmeleri kapatır ve tüm paylaşımları ayırır                      |

## hub: hub'lar

`nclient hub list` her hub için bir satır yazar: sıra numarası, ad, bağlantı durumu, bağlantı yolu ve gidiş dönüş süresi.

```bash
nclient hub list
```

```text
1  my-computer  Connected · LAN · 0 ms
```

Bağlantı yolları şunlardır: LAN, NetBird, EasyTier, Tailscale, Own frp server, SakuraFrp, OpenFrp, ChmlFrp, SSH relay, Direct ve Cloudflare. DDNS adresi üzerinden kurulan bir bağlantı Direct olarak görünür.

| Komut                                                             | İşlevi                                                                                                                                                                                                                                |
| ----------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `nclient hub list`                                                | Her hub'ı ve durumunu listeler                                                                                                                                                                                                        |
| `nclient hub join '<link>'`                                       | Paneldeki **Yeni istemci bağlantısı** ile oluşturulan bağlantıyla katılır. Bir bağlantı yalnızca bir kez çalışır ve 30 dakika geçerlidir                                                                                              |
| `nclient hub leave <hub> [--yes]`                                 | İletmeleri kapatır, paylaşımları ayırır, sanal ağdan çıkar ve eşleştirmeyi siler. Önce `[y/N]` gösterir                                                                                                                               |
| `nclient hub open <hub>`                                          | Paneli tarayıcıda açar. Bu istemcinin panel izni olması gerekir                                                                                                                                                                       |
| `nclient hub show <hub>`                                          | Hub'ın **Ayrıntılar** bilgilerini yazar: bağlantı, özelliklere göre bugünkü kullanım, her yolun sonucu ve son testin özeti                                                                                                            |
| `nclient hub set <hub> --path <path>=on\|off`                     | Bir yolu açar ya da kapatır; birden çok yol için tekrarlanır. Yollar: `lan`, `netbird`, `easytier`, `tailscale`, `frps`, `sakurafrp`, `openfrp`, `chmlfrp`, `ssh_relay`, `direct` ve `cloudflare`. En az bir yol her zaman açık kalır |
| `nclient hub set <hub> --auto-connect on\|off`                    | **Başlangıçta kullan** ayarını açar ya da kapatır. Bu ayar aynı anda yalnızca bir hub'da açıktır                                                                                                                                      |
| `nclient hub test <hub> [--traffic 1\|10\|100] [--export <file>]` | Performans testini çalıştırır ve özet tabloyu yazar. `--traffic` her yol için MB cinsinden trafiktir, varsayılan değeri 10'dur; `--export` JSON raporunu dosyaya yazar                                                                |

`<hub>` hub'ın adı ya da `nclient hub list` çıktısındaki sıra numarasıdır. Değer yanlışsa komut kullanılabilir hub'ları listeler:

```bash
nclient hub leave 9
```

```text
no hub named 9; there are: my-computer
```

## app: uygulamalar

`nclient app list` uygulamaları gösterir. Her makinenin altında her uygulama için bir satır yazar: kaynağı ve kullanımda olup olmadığı. Her uygulamanın altında her giriş için yerel adresiyle bir satır yazar.

```bash
nclient app list
```

```text
my-computer
  whoami  declared  not in use
    8088  web  http://whoami.my-computer.localhost:24110/
```

`use`, bir uygulamanın her girişi için bir iletme açar ve yerel adresi yazar. Bu adresi bir tarayıcıya ya da programınıza girin.

```bash
nclient app use whoami
```

```text
forwarding http://whoami.my-computer.localhost:24110/
```

`stop` uygulamanın kullanımını sonlandırır.

```bash
nclient app stop whoami
```

```text
stopped whoami
```

Uygulama kullanımda değilken `open` onu açamaz ve komut 1 değeriyle çıkar.

```bash
nclient app open whoami
```

```text
use the app first: nclient app use
```

| Komut                                         | İşlevi                                                                                                        |
| --------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| `nclient app list`                            | Uygulamaları makineye göre listeler: kaynak, girişler, yerel adresler ve her birinin kullanımda olup olmadığı |
| `nclient app use <app>`                       | Her giriş için bir iletme açar ve yerel adresleri yazar                                                       |
| `nclient app open <app>`                      | İlk web girişini tarayıcıda açar                                                                              |
| `nclient app stop <app>`                      | Bu uygulamanın iletmelerini kapatır                                                                           |
| `nclient app set <app> --port <entry>=<port>` | Bir girişin yerel portunu sabitler; birden çok giriş için tekrarlanır. Boş bir port varsayılanı geri getirir  |

İki makinede aynı adlı uygulama varsa uygulama `<system>/<app>` biçiminde yazılır.

Bir web girişinin adresi `<app>.<system>.localhost:<port>` biçimindedir. macOS'ta ajanın kurduğu bir uygulama `127.0.0.1:<port>` adresindedir; bildirilen bir uygulamanın, Gitea'nın ya da bir konteynerin web girişi ise `[::1]:<port>` adresindedir. Bir port girişinin adresi `127.0.0.1:<port>` biçimindedir. Port 24000 ile 31999 arasındadır ve ilk atamadan sonra değişmez.

## ssh

`nclient ssh list`, SSH'ı açık makineleri ve bu makinelerin etkin hesaplarını listeler. İlk hesap varsayılan hesaptır. Hesaplardan sonra yerel adres gelir.

```bash
nclient ssh list
```

```text
my-computer  lab 127.0.0.1:26261
```

| Komut                                                  | İşlevi                                                                                                                                                      |
| ------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `nclient ssh list`                                     | Makineleri, hesapları ve yerel adresleri listeler                                                                                                           |
| `nclient ssh open [<account>@]<system> [-- <command>]` | Bir makinede oturum açar. `--` ile yalnızca o komutu çalıştırır ve komutun çıkış kodunu korur                                                               |
| `nclient ssh config show`                              | `~/.ssh/neutrino_config` dosyasının yolunu ve içeriğini yazar                                                                                               |
| `nclient ssh config install`                           | `~/.ssh/config` dosyasının başına bir `Include` satırı ekler. Bundan sonra ssh, scp ve VS Code `<system>.nt` adını doğrudan kullanabilir                    |
| `nclient ssh config uninstall`                         | O `Include` satırını kaldırır ve Neutrino Hub'ın yapılandırma dosyasını korur                                                                               |
| `nclient ssh proxy`                                    | Yalnızca `ProxyCommand` tarafından çağrılır                                                                                                                 |
| `nclient ssh jump list`                                | Atlama sunucularını listeler: ad, `[<account>@]<host>:<port>`, üzerinden bağlanılan makine ve anahtar dosyası                                               |
| `nclient ssh jump add <name> <host> --via <system>`    | Bir atlama sunucusu ekler; **SSH** sayfasındaki **Ekle** düğmesiyle aynı işi yapar. `--port` (varsayılan 22), `--account` ve `--key` seçeneklerini alır     |
| `nclient ssh jump edit <name>`                         | Yalnızca verilen seçenekleri değiştirir: `--name`, `--host`, `--port`, `--via`, `--account` ve `--key`. Boş bir `--account` ya da `--key` o değeri kaldırır |
| `nclient ssh jump remove <name>`                       | Atlama sunucusunu ve yapılandırma bloğunu kaldırır                                                                                                          |

Örneğin `nclient ssh jump add server1 server1.example.org --via my-computer --account alice` komutu `server1` atlama sunucusunu ekler ve `saved server1` yazar.

Bu programlarla bağlanmayı ve atlama sunucularının çalışmasını [SSH bağlantıları](/tr/access/ssh) sayfası anlatır.

## terminal: terminaller

`exec` bir komut çalıştırır ve hemen döner. Girdiyi, çıktıyı ve çıkış kodunu değiştirmeden aktarır. Bu yüzden betiklere uygundur.

```bash
nclient terminal exec my-computer -- uname -sr
```

```text
Linux 5.15.0-198-generic
```

| Komut                                         | İşlevi                                                                               |
| --------------------------------------------- | ------------------------------------------------------------------------------------ |
| `nclient terminal list <system>`              | Bir makinedeki oturumları listeler                                                   |
| `nclient terminal open <system>`              | Yeni bir kabuk açar; kabuktan çıkınca oturum sona erer                               |
| `nclient terminal attach <system> <session>`  | Çalışan bir oturuma bağlanır. Ctrl+] bağlantıyı keser ve oturum çalışmaya devam eder |
| `nclient terminal exec <system> -- <command>` | Bir komut çalıştırır                                                                 |
| `nclient terminal set <system> <session>`     | Bir oturumu değiştirir: `--persist on\|off`, `--share on\|off`                       |
| `nclient terminal stop <system> <session>`    | Oturumu ve içindeki programları sonlandırır                                          |

`--account` etkin hesaplardan birini seçer; varsayılan değeri makinenin varsayılan hesabıdır. `open` ve `exec` bu seçeneği alır. `exec`, `--tty` ile komuta bir terminal verir; htop ve vim bunu gerektirir.

`exec`, uzaktaki komutun çıkış kodunu döndürür. 125, isteğin reddedildiğini gösterir. 126, bu makineyi sunan bir hub olmadığını gösterir. Makine adı yanlışsa komut **no machine named lab-gpu; there are: my-computer** yazar ve 126 döndürür.

## file: dosyalar

| Komut                                     | İşlevi                                                                                                                                                 |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `nclient file list`                       | Paylaşımları makineye göre listeler: paylaşım adı, yerel bağlama konumu, bağlama durumu                                                                |
| `nclient file mount <system>[/<share>]`   | Parola olmadan bağlar. Varsayılan konum `~/remote/<system>-<share>`, Windows'ta ise ilk boş sürücü harfidir                                            |
| `nclient file unmount <system>[/<share>]` | Ayırır. Bir klasör paylaşımı birden çok hesap için bağlıysa hesabı `--account` belirtir                                                                |
| `nclient file open <system>[/<share>]`    | Bağlı bir paylaşımı sistemin dosya yöneticisinde açar. Paylaşım bağlı değilse **mount the share first: nclient file mount** yazar ve 1 değeriyle çıkar |

`nclient file mount` şu seçenekleri de alır: `--account` hesabı, `--path` klasörü (Linux, macOS), `--drive` sürücü harfini (Windows) seçer. `nclient file open` da `--account` seçeneğini alır.

## ai

| Komut             | İşlevi                                                                                                                                   |
| ----------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| `nclient ai show` | Her AI aracı için bir satır yazar: aracın işaret ettiği ağ geçidi adresi ve bunun hub'ın ağ geçidi mi yoksa aracın kendi ayarı mı olduğu |
| `nclient ai set`  | Hub'ın AI ağ geçidini, **AI** sayfasındaki **Yapılandır** içinde açık olan her araca yazar. Yeniden çalıştırmak ayarı yeniler            |

Ajanı kurulu bir bilgisayar bu ayarları paneldeki makine sayfasından alır ve bu iki komut orada kullanılmaz. Ayrıntılar [AI ağ geçidi](/tr/hub/ai_gateway) sayfasındadır. Böyle bir bilgisayarda `nclient ai show` bir satır daha yazar: **This is a managed device: set its AI tools on the hub's panel, on its machine page.**

## rdp: uzak masaüstü

| Komut                          | İşlevi                                                                              |
| ------------------------------ | ----------------------------------------------------------------------------------- |
| `nclient rdp list`             | Masaüstü paylaşan makineleri listeler: ekran başındaki kullanıcı ve izleyici sayısı |
| `nclient rdp connect <system>` | Görüntüleyiciyi açar. İstemci parolayı otomatik olarak alır                         |

## settings: ayarlar

`nclient settings show` her ayar için bir satır yazar: ayarın adı, geçerli değeri ve izin verilen değerler.

```bash
nclient settings show
```

```text
language        en  en, zh-CN, zh-TW, ja, ko, tr, ru, de
theme           system  system, dark, light
overlay_routes  off  on, off
ssh_include     off  on, off
```

`nclient settings set <setting> <value>` bir ayarı değiştirir, örneğin `nclient settings set theme dark`. `overlay_routes`, **Ayarlar** sayfasının **Ağ** kartındaki **Bu sanal ağın rotalarını kabul etmeyi dene** ayarıdır ve varsayılan değeri `off` olur. `ssh_include`, istemcinin **SSH** sayfasındaki **SSH programları makinelere ulaşsın** ayarıdır.

## update: istemci güncellemeleri

| Komut                            | İşlevi                                                                                                                                              |
| -------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| `nclient update check`           | Yayın sitelerinde daha yeni bir istemci arar. Bu istemcinin sürümünü ve yeni sürümü yazar                                                           |
| `nclient update install [--yes]` | Yeni istemciyi indirir, `SHA256SUMS` ile doğrular ve sistemin kurulum programına verir. Kurulum programı yönetici onayı alır. Önce `[y/N]` gösterir |

## Yetkiler ve onay

Bir bilgisayar aynı anda yalnızca bir hesabın istemcisini çalıştırır. Bu bilgisayarda başka bir hesabın istemcisi çalışırken komutlar `client_held` döndürür.

Önce `[y/N]` gösteren komutlar yalnızca `nclient hub leave` ve `nclient update install` komutlarıdır. Diğer tüm komutlar hemen çalışır.
