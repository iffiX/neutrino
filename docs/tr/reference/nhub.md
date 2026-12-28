---
description: "Neutrino Hub, hub'ın bulunduğu bilgisayarda kurulum, ayar, yedekleme ve sorun giderme için nhub komutunu kullanır."
---

# nhub komutları

`nhub`, Neutrino Hub ile birlikte gelen komuttur ve hub'ın kurulum paketiyle kurulur. Panel açılmadığında hub'ın bulunduğu bilgisayarın terminalinde bu komutla hub'ı onarabilirsiniz.

Sonraki komutların hepsi hub'ın bulunduğu bilgisayarda çalıştırılır. Linux ve macOS'ta yönetici hakları gereken komutların başına `sudo` ekleyin. Windows'ta yönetici olarak bir terminal açıp çalıştırın, `sudo` yazmayın. Yetki yetmediğinde komut çalıştırılması gereken satırı yazar.

Her komut düzeyinin sonuna `-h` ekleyerek yardımını görebilirsiniz. Yardım İngilizcedir.

## Sık kullanılan komutlar

Her hizmetin çalışıp çalışmadığını görmek için `nhub status` komutunu çalıştırın; bu komut yönetici hakları gerektirmez. Linux'ta komut her hizmet için bir satır yazar: `running, enabled` hizmetin çalıştığını ve açılışta başladığını, `not installed` bu özelliğin hiç açılmadığını gösterir. macOS ve Windows'ta komut tek bir satır yazar.

```bash
nhub status
```

```text
  xray: running, enabled
  router: running, enabled
  transport: running, enabled
  dnsmasq: running, enabled
  web: running, enabled
  cliproxyapi: running, enabled
  netbird: stopped, disabled
  easytier: stopped, disabled
  tailscale: not installed
  relay: not installed
  frps: not installed
  sakurafrp: not installed
  openfrp: not installed
  chmlfrp: not installed
  cloudflared: not installed
```

Her satırın hangi hizmete karşılık geldiğini [Hizmet adları](#hizmet-adları) bölümünde bulabilirsiniz.

Panel adresini unuttuysanız sonraki komutu çalıştırın. Komut yalnızca adresi yazar, tarayıcıyı açmaz. `sudo` ile çalıştırılırsa yapılandırmadaki adresi ve kurulum token'ını yazar. `sudo` olmadan çalıştırılırsa altına bir satır ipucu ekler.

```bash
nhub open --print
```

```text
http://192.168.1.20:8080/
for the panel's configured address and the setup token, run: sudo nhub open --print
```

Panel parolasını unuttuysanız `sudo nhub reset password` komutunu çalıştırın. Komut önce bir onay istemi gösterir ve `y` yanıtından sonra yeni parolayı okur. Herkesin oturumu kapanır, diğer ayarlar değişmez.

Parola birkaç kez yanlış girildiği için panel kilitlendiyse `sudo nhub unlock` komutunu çalıştırın. Bu komut panelin oturum açma kilidini ve SSH engelini kaldırır.

## Tüm komutlar

Sıra `nhub -h` ile aynıdır.

| Komut                 | İşlevi                                                                                                                                      | Seçenekler                                                                              |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| `nhub setup`          | Bu makineyi ilk kez yapılandırır ve yalnızca bir kez çalışır. Genellikle bunun yerine tarayıcıdaki sihirbaz kullanılır                      | `--stdin`, `--json <file>`: bir JSON dosyasını tüm yanıtlar olarak okur                 |
| `nhub run`            | Bir işlemi ön planda çalıştırır. Onu yalnızca hizmet yöneticisi çağırır                                                                     | `--only-<name>`                                                                         |
| `nhub open`           | Paneli tarayıcıda açar; kurulum henüz yapılmadıysa sihirbazı açar                                                                           | `--print`: yalnızca adresi yazar                                                        |
| `nhub start`          | Etkin olan tüm hizmetleri başlatır                                                                                                          | `--yes`, `--only-<name>`, `--interface <interface>`                                     |
| `nhub stop`           | Hub'ın çalıştırdığı hizmetleri durdurur; hizmetler bir sonraki açılışta yeniden başlar. Linux'ta NetBird, EasyTier ve Tailscale durdurulmaz | `--yes`, `--only-<name>`, `--interface <interface>`                                     |
| `nhub status`         | Her hizmetin çalışıp çalışmadığını gösterir                                                                                                 | Yok                                                                                     |
| `nhub service run`    | Yalnızca Windows hizmet yöneticisinin çağırdığı giriş noktası                                                                               | Yok                                                                                     |
| `nhub apply`          | Her yapılandırmayı `config/` dizininden yeniden oluşturur, doğrular ve uygular                                                              | `--dry-run`: yalnızca oluşturur ve doğrular, uygulamaz. `--skip-apply`, `--only <part>` |
| `nhub unlock`         | Panelin oturum açma kilidini ve SSH engelini kaldırır                                                                                       | Yok                                                                                     |
| `nhub reset <target>` | Bir bölümü kurulumdan hemen sonraki durumuna döndürür. Hedefler sonraki bölümdedir                                                          | `--yes`, `--stdin`                                                                      |
| `nhub update`         | En son sürümü kurar; yeni sürüm yanıt döndürmezse eski sürümü geri yükler                                                                   | `--yes`, `--package <file>`: bu dosyayı kurar                                           |
| `nhub vault rekey`    | Kasa parola ifadesini değiştirir. Eski yedekler eski parola ifadesini kullanmaya devam eder                                                 | `--stdin`                                                                               |

Genel seçenekler `--version` ve `--dev` seçenekleridir:

- `--version` sürümü yazar.
- `--dev` alt komuttan önce yazılır ve hub'ı bir kaynak kod kopyasından çalıştırır.

## Sıfırlama hedefleri

`sudo nhub reset` hedef verilmeden çalıştırılırsa yalnızca sıfırlanabilecek şeyleri listeler ve hiçbir şeyi değiştirmez. Komut şunu yazar ve 2 değeriyle çıkar:

```bash
sudo nhub reset
```

```text
nhub reset <target>, where target is one of:

  all       every module's config, the panel password, and the keys and tokens this box collected; stops the hub's services too
  network   hands the machine's network back (the firewall, the engines, the resolver) and changes no config; removing the package runs it
  password  the panel password, leaving every other setting alone

Nothing was reset.
```

| Hedef      | İşlevi                                                                                                                                                     | Sonra yapılacak                                                          |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| `password` | Panel parolasını değiştirir ve herkesin oturumunu kapatır. `--stdin` ile yeni parolayı standart girdiden okur                                              | Yeni parolayla oturum açın                                               |
| `network`  | Bu makinenin ağını işletim sistemine geri verir, yapılandırmayı değiştirmez. Panel durur                                                                   | Ağ düzeldikten sonra `sudo nhub start` komutunu çalıştırın               |
| `all`      | Hub'ın Cloudflare'de oluşturduğu tüneli ve DNS kaydını siler, tüm yapılandırmayı örneklere döndürür, parolayı ve anahtarları temizler, hizmetleri durdurur | `sudo nhub setup` komutunu çalıştırın ya da sihirbazı yeniden tamamlayın |

`nhub reset all` çalıştırıldıktan sonra hub anahtarı değiştiği için tüm ajanların ve istemcilerin yeni bağlantılarla yeniden katılması gerekir. `all` şu dış erişim yollarının verilerini de temizler:

- Sanal ağ: NetBird kimliği ve Tailscale düğüm anahtarı. Hub'ın tailnet'teki cihazı Tailscale konsolunda listelenmeye devam eder. Onu konsoldan silebilirsiniz.
- frp: kendi frp sunucusu, SakuraFrp, OpenFrp ve ChmlFrp için ayrı ayrı frpc yapılandırma dosyaları. Bu dosyalarda hesap ya da sunucu token'ları bulunur.
- DDNS: DNS sağlayıcısındaki kayıtlar olduğu gibi kalır.
- Cloudflare Tunnel: önce tünel ve DNS kaydı silinir, ardından API token'ı temizlenir. Cloudflare reddederse ya da yanıt döndürmezse komut nedeni yazar ve sıfırlamaya devam eder.

## Hizmet adları

`--only-<name>` yalnızca bir hizmeti başlatır ya da durdurur, örneğin `sudo nhub stop --only-web`. Bu seçenek yalnızca Linux'ta vardır ve `nhub status` aynı adları kullanır. `nhub stop` komutu `--only-` olmadan önce paneli, sonra bağlantı portunu dışarıya yayımlayan programları (her frpc, SSH rölesi ve cloudflared) durdurur. En son bağlantı portunu ve diğer hizmetleri durdurur.

| Ad                                        | Anlamı                                                                             |
| ----------------------------------------- | ---------------------------------------------------------------------------------- |
| `web`                                     | Panel                                                                              |
| `transport`                               | Bağlantı portu; istemciler ve ajanlar buna bağlanır                                |
| `netbird`, `easytier`, `tailscale`        | Üç sanal ağ. Yalnızca `nhub status` çıktısında görünür, `--only-` ile kullanılamaz |
| `frps`, `sakurafrp`, `openfrp`, `chmlfrp` | Kendi frp sunucusu, SakuraFrp, OpenFrp ve ChmlFrp için ayrı ayrı frpc              |
| `relay`                                   | SSH rölesi                                                                         |
| `cloudflared`                             | Cloudflare Tunnel'ın cloudflared programı                                          |
| `cliproxyapi`                             | AI ağ geçidi                                                                       |
| `dnsmasq`, `router`                       | DNS ve yönlendirme                                                                 |
| `xray`                                    | Çıkış programı                                                                     |
| `supplicant`, `dhcpcd`                    | Her port için ayrı çalışır; ayrıca `--interface <interface>` seçeneğini alır       |

`nhub apply --only` seçeneği `router`, `dnsmasq`, `cliproxyapi`, `overlay`, `transport` ya da `xray` değerini alır.

## Yetkiler, onay ve dönüş değerleri

`nhub status` ve `nhub run` dışındaki tüm komutlar yönetici hakları gerektirir. `nhub open` bir istisnadır: panel çalışırken yönetici hakları gerektirmez. `nhub open --print` için de aynısı geçerlidir.

`nhub start`, `nhub stop`, `nhub reset <target>` ve `nhub update` önce `[y/N]` gösterir ve ancak `y` yanıtından sonra çalışır. `--yes` eklerseniz soru gösterilmez. Terminal yoksa ve `--yes` de eklenmemişse komut hiçbir şeyi değiştirmez. Bu yüzden betiklerde `--yes` ekleyin.

| Dönüş değeri | Anlamı                                         |
| ------------ | ---------------------------------------------- |
| 0            | Tamamlandı                                     |
| 1            | Yanıt hayır oldu ya da bir adım başarısız oldu |
| 2            | Yetki yetmiyor ya da hedef yazılmadı           |
| 130          | Ctrl-C tuşlarına basıldı                       |
