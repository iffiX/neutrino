---
description: "Neutrino Hub, ajanın bulunduğu makinede durumu görmek, hub'a katılmak ya da hub'dan ayrılmak için nagent komutunu kullanır."
---

# nagent komutları

`nagent`, ajanla birlikte gelen komuttur ve üç işletim sisteminde de aynı adı taşır. Bir makine hub'a bağlanamadığında bu komutla o makinede nedeni bulabilir ve yeniden katılabilirsiniz.

Sonraki komutların hepsi ajanın bulunduğu makinede çalıştırılır. Linux ve macOS'ta başına `sudo` ekleyin. Windows'ta yönetici olarak bir terminal açıp çalıştırın, `sudo` yazmayın. Yetki yetmediğinde komut nedeni ve çalıştırılması gereken satırı yazar, 2 değeriyle çıkar.

```bash
nagent status
```

```text
nagent status needs root (it asks the agent over its root-only control socket):
    sudo nagent status
```

## Durumu görme

Makine hub'a bağlanamıyorsa önce `sudo nagent status` komutunu çalıştırın. Sağlıklı bir ajan şu çıktıyı yazar ve 0 değeriyle çıkar.

```bash
sudo nagent status
```

```text
neutrino-agent 0.7.8
hub        tcp://192.168.1.20:8443
binding    486e750d56454a11b1e71d7179789450
service    running
heartbeat  ok. The service holds its session to the hub
```

Satırların anlamı şöyledir:

| Satır       | Anlamı                                          |
| ----------- | ----------------------------------------------- |
| İlk satır   | Ajanın sürümü                                   |
| `hub`       | Bu makinenin katıldığı hub'ın adresi            |
| `binding`   | Bu makinenin hub'daki kimliği                   |
| `service`   | Ajan hizmetinin çalışıp çalışmadığı             |
| `heartbeat` | Hub ile bağlantının durumu; `ok` bağlı demektir |

Bir sorun varsa komut 1 değeriyle çıkar. Çıktı, makinenin bir hub'a katılmadığını, hizmetin çalışmadığını ya da hub'a bağlanılamadığını gösterir. Son durumda `heartbeat` satırında sonraki tablodaki kodlardan biri görünür. Ayrıntılı adımlar [Sorun giderme](/tr/reference/troubleshooting) sayfasındadır.

| Kod                     | Anlamı                                                                            | Çözüm                                                                                                                             |
| ----------------------- | --------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| `hub_untrusted`         | Hub'ın anahtarı uyuşmuyor; genellikle hub sıfırlanmış ya da yeniden kurulmuştur   | Panelde yeni bir bağlantı oluşturun ve `sudo nagent join` komutunu çalıştırın                                                     |
| `hub_key_missing`       | Bu eşleştirme 0.5 sürümünden kalmadır                                             | Yeni bir bağlantıyla `sudo nagent join` komutunu çalıştırın. Ayrıntılar [0.5 sürümünden yükseltme](/tr/hub/upgrade) sayfasındadır |
| `binding_unknown`       | Hub'da bu makinenin kaydı yok; genellikle panelde **Unut** düğmesine tıklanmıştır | Yeni bir bağlantıyla `sudo nagent join` komutunu çalıştırın                                                                       |
| `replaced`              | Bu eşleştirmeyi başka bir oturum kullanıyor                                       | Hizmeti yeniden başlatın ya da yeni bir bağlantıyla katılın                                                                       |
| `hub_unreachable`       | Hub'a bağlanılamıyor                                                              | Bu makineden hub'a giden ağı denetleyin. Güvenlik duvarı bağlantı portuna izin vermelidir                                         |
| `protocol_too_old`      | Ajanın sürümü çok eski                                                            | Makinenin sayfasında **Ajanı güncelle** düğmesine tıklayın                                                                        |
| `protocol_too_new`      | Hub'ın sürümü çok eski                                                            | Önce hub'ı güncelleyin                                                                                                            |
| `control_unavailable`   | Hub meşgul ve yanıt döndürmedi                                                    | Bekleyin. Ajan otomatik olarak yeniden bağlanır                                                                                   |
| `transport_unavailable` | Ajanın aktarım programı eksik ya da bozuk                                         | Ajanı yeniden kurun                                                                                                               |

## Katılma ve ayrılma

Bu makineyi bir hub'a katmak için önce panelde **Ajanlar** sayfasını açın. Bir bağlantı oluşturmak için **Bağlantıyla ekle** düğmesine tıklayın. Ardından sonraki komutu çalıştırın. `<link>` yerine bu bağlantıyı tek tırnak içinde yazın.

```bash
sudo nagent join '<link>'
```

Bağlantı yazılmazsa komut yapıştırmanız için bir istem gösterir. Katıldıktan sonra makine paneldeki eski satırına döner. Adı ve ayarları korunur.

Bu makine daha önce başka bir hub'a katıldıysa komut `this machine is bound to ...; replace it? [y/N]` gösterir. `y` yanıtı eski hub'ı yenisiyle değiştirir. `--yes` eklerseniz bu soru gösterilmez.

Hub'dan ayrılmak için `sudo nagent leave` komutunu çalıştırın. Bu komut eşleştirmeyi siler, ajanı ve hizmetini korur. Eşleştirme yoksa komut 1 değeriyle çıkar.

## Tüm komutlar

Sıra `nagent -h` ile aynıdır.

| Komut                      | İşlevi                                                                                                  | Seçenekler                              |
| -------------------------- | ------------------------------------------------------------------------------------------------------- | --------------------------------------- |
| `nagent join [<link>]`     | Bağlantının belirttiği hub'a katılır                                                                    | `--yes`: mevcut eşleştirmeyi değiştirir |
| `nagent leave`             | Hub'dan ayrılır, eşleştirmeyi siler, ajanı ve hizmetini korur                                           | `--yes`                                 |
| `nagent status`            | Sürümü, bağlı hub'ı, hizmeti ve bağlantı durumunu yazar                                                 | Yok                                     |
| `nagent sync`              | Hub'a hemen bir rapor gönderir. Hizmet çalışmıyorsa ya da eşleştirme yoksa 1 değeriyle çıkar            | Yok                                     |
| `nagent start`             | Ajan hizmetini başlatır                                                                                 | `--yes`                                 |
| `nagent stop`              | Hizmeti durdurur, eşleştirmeyi korur. Hizmet bir sonraki açılışta yeniden başlar                        | `--yes`                                 |
| `nagent run`               | Ön planda çalışır. Onu yalnızca systemd ve macOS LaunchDaemon çağırır                                   | Yok                                     |
| `nagent service run`       | Yalnızca Windows hizmet yöneticisinin çağırdığı giriş noktası                                           | Yok                                     |
| `nagent service uninstall` | Ajanın ve uygulamaların eklediği hizmetleri, zamanlanmış görevleri ve güvenlik duvarı kurallarını siler | `--yes`                                 |
| `nagent answer`            | Onu yalnızca ajan çağırır                                                                               | `--prompt`, `--answer`                  |
| `nagent step-down`         | Onu yalnızca ajan çağırır                                                                               | `--uid`, `--gid`                        |

`nagent service uninstall` paylaşımları, hesapları ve uygulama verilerini korur. Paket kaldırılırken otomatik olarak çalışır, yükseltmede çalışmaz. macOS'ta kaldırma programı yoktur, bu yüzden bu komut macOS'ta ajanı da siler. Ayrıntılar [Kaldırma](/tr/hub/uninstall) sayfasındadır.

## Yetkiler, onay ve dönüş değerleri

`--version`, `nagent answer` ve `nagent step-down` dışındaki tüm komutlar yönetici hakları gerektirir.

`nagent leave`, `nagent start`, `nagent stop` ve `nagent service uninstall` önce `[y/N]` gösterir. `--yes` eklerseniz gösterilmez. `nagent join` bunu yalnızca makine zaten bir hub'a bağlıysa gösterir. Terminal yoksa ve `--yes` de eklenmemişse komut yalnızca bir satır açıklama yazar ve hiçbir işlem yapmaz.

Alt komut verilmezse ya da `nagent service` bir eylem olmadan çalıştırılırsa komut yardımı yazar ve 2 değeriyle çıkar.
