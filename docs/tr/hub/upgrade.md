---
description: "Neutrino Hub, 0.5 sürümünden 0.6 sürümüne yükseltmede yapılandırmayı ve kasayı korur. Hub'ı, ajanları ve istemcileri adım adım yükseltin."
---

# 0.5 sürümünden yükseltme

0.5 sürümünü 0.6 sürümüne yükselttiğinizde hub yapılandırmanızı ve kasanızı korur.

0.5 sürümündeki cihazlar bir 0.6 hub'ına bağlanamaz ve hub bu cihazları yükseltmez. Bu yüzden her makineyi ve her istemciyi ayrı ayrı yükseltmeniz gerekir. Başlamadan önce yedek alın. Yükseltme sırası şöyledir:

1. **Settings** sayfasında **Download backup** düğmesine tıklayın ve kasa parola ifadesini not edin.
1. Hub'ı yükseltmek için kurulum komutunu yeniden çalıştırın.
1. Diğer makinelere yeni ajanı kurun ve yeni bir bağlantıyla katılın.
1. İstemcilere yeni sürümü kurun, **Ayrıl** düğmesine tıklayın ve yeni bir bağlantıyla katılın.

## Bileşenlere göre değişiklikler

| Bileşen                               | Otomatik olarak değişen                                                           | Sizin yapacağınız                                                              |
| ------------------------------------- | --------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| Hub                                   | Yapılandırmayı ve kasayı önceki gibi okur                                         | 0.6 hub'ını kurun                                                              |
| Hub'ın makinesindeki ajan             | Panel başlarken 0.6 sürümüne güncellenir ve hub'a otomatik olarak yeniden katılır | Bir şey yapmanız gerekmez                                                      |
| Diğer makineler                       | Bir şey değişmez, çevrimdışı kalırlar                                             | 0.6 ajanını kurun ve yeni bir bağlantıyla katılın                              |
| Bilgisayar ve Android'deki istemciler | Bir şey değişmez, bağlanamazlar                                                   | 0.6 sürümünü kurun, **Ayrıl** düğmesine tıklayın, yeni bir bağlantıyla katılın |
| Tarayıcıdaki panel                    | Önceki oturum geçersiz olur                                                       | Panel parolasını yeniden girin                                                 |

## Birinci adım: yedek alma

0.5 panelini açın. **Settings** sayfasının **Configuration archive** bölümünde **Download backup** düğmesine tıklayın. Kasa parola ifadesini not edin. Yedeği geri yüklemek için bu ifade gerekir.

![0.5 panelinin Yapılandırma arşivi bölümü, Yedeği indir düğmesi işaretli](/guide/en/hub_upgrade_01_backup_05.webp)

## İkinci adım: hub'ı yükseltme

Hub'ın bulunduğu bilgisayarda kurulum komutunu çalıştırın. Elinizdeki sürümün komutunu kullanın: uluslararası sürüm için GitHub, Çin sürümü için CNB.

::: code-group

```bash [Linux, macOS]
curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh
```

```powershell [Windows]
irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1 | iex
```

```bash [Çin sürümü, Linux ve macOS]
curl -fsSL https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.sh | sh
```

```powershell [Çin sürümü, Windows]
irm https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.ps1 | iex
```

:::

Terminal en sonda `The hub was upgraded` satırını ve ardından panelin adresini yazar. Bu adresi açın ve panel parolasını yeniden girin.

0.6 sürümü macOS 13 gerektirir. Daha eski bir macOS'u önce yükseltin. Ubuntu 22.04 üzerindeki bir 0.5.2 hub'ı internet erişimini kaybettiyse yükseltmeden sonra bilgisayarı bir kez yeniden başlatın.

Hub'ın makinesindeki ajan, panel başladıktan sonra otomatik olarak güncellenir ve hub'a yeniden katılır. **Ajanlar** sayfasındaki satırı adını ve modüllerini korur. Yeni bağlantı gerekmez.

## Üçüncü adım: diğer makineler

Her bağlantı 30 dakika geçerlidir. Şu adımları her makinede, her makine için bir bağlantıyla tekrarlayın:

1. Ajanın kurulum komutunu çalıştırın. Yeni sürüm eski sürümün üzerine kurulur. Komutlar [Ajanlar](/tr/hub/agents) sayfasındadır.
1. Panelde **Bağlantıyla ekle** düğmesine tıklayın, **Ad** alanını boş bırakın ve **Bağlantı oluştur** düğmesine tıklayın.
1. Diğer bilgisayarda `sudo nagent join '<link>'` komutunu çalıştırın. `<link>` yerine oluşturulan bağlantıyı yazın. Komut hub'ı değiştirmek için onay istemi gösterdiğinde `y` girin.

Makine eski satırına döner ve adını, simgesini, kimlik bilgilerini ve uygulama ayarlarını korur. İşletim sistemi yeniden kurulmuş bir bilgisayar yeni makine sayılır ve yeni bir satır alır. Eski satırı kaldırmak için o satırda **Unut** düğmesine tıklayın.

İsterseniz Linux'ta bunun yerine makine sayfasının **Ajanın kendisi** bölümünde **Yeniden kur** düğmesine tıklayın. Hub, ajanı SSH üzerinden kurar ve hub'a katar.

## Dördüncü adım: istemciler

1. 0.6 sürümünü eski sürümün üzerine kurun. Adımlar [İstemci kurulumu](/tr/access/install_client) sayfasındadır.
1. Hub'ın satırı 0.5 sürümünden geldiğini gösterir ve yalnızca **Ayrıl** düğmesi kullanılabilir. **Ayrıl** düğmesine tıklayın, onaylamak için bir kez daha tıklayın.

   ![İstemcinin Hub'lar sayfası, 0.5 sürümünden gelen bir satır, Ayrıl düğmesi işaretli](/guide/en/hub_upgrade_03_client_05_row.webp)

1. Panelin **İstemciler** sayfasında **Yeni istemci bağlantısı** düğmesine tıklayın, **Ad** alanını doldurun ve **Bağlantı oluştur** düğmesine tıklayın.
1. Bağlantıyı bilgisayarda yapıştırın ya da kodu telefonla tarayın. Her bağlantı yalnızca bir cihazı katar. Adımlar [Hub'a katılma](/tr/access/join) sayfasındadır.

**İstemciler** sayfasında eski bir satır kalırsa onu kaldırmak için **Sil** düğmesine tıklayın. 0.5 sürümünün iOS uygulaması yoktur. Bu yüzden iPhone'u yeni kurulum adımlarıyla ayarlayın.

## Yükseltmeden sonraki değişiklikler

Panelde ve komutlarda şunlar değişir:

- **Devices** sayfasının yeni adı **Ajanlar**.
- Panelde **Terminals**, **Files** ve **Modules** sayfaları bulunmaz. Terminaller ve dosyalar istemcide, modüller her makinenin sayfasındadır.
- **Declare service** düğmesinin yeni adı **Uygulama bildir**.
- Her izin ya açık ya kapalıdır. Terminal içeren bir izin takımına otomatik olarak **SSH** eklenir.
- Hesaplar otomatik olarak her makine sayfasının **Kullanılabilir hesaplar** bölümüne taşınır. AI araçlarının açma/kapama düğmesi hesap başına ayarlanır.
- ZFS modülü yoktur.
- SOCKS portu yoktur. Bir program bu portu kullanıyorsa programın ağ ayarlarını değiştirin. Trafiğin bir çıkışa gidip gitmediğini yalnızca **Yönlendirme** belirler. Ayrıntılar [Proxy](/tr/hub/proxy) sayfasındadır.
- `nclient join` komutunun yeni biçimi `nclient hub join`.

Uygulamalarda ve paylaşımlarda şunlar değişir:

- İstemcinin kullandığı adresler farklıdır. VS Code'u, code-server'ı ve CloudCLI'ı **Uygulamalar** sayfasından yeniden açın.
- Yükseltmeden sonra ajan, yapılandırmayı ilk kez uyguladığında 0.5 sürümünün oluşturduğu paylaşımları ve Samba oturum açma bilgilerini siler. Paylaşılan klasörleri ve içlerindeki dosyaları korur. Paylaşmaya devam etmek için hub'da hesabın dosya paylaşımını yeniden açın ya da klasör paylaşımlarını yeniden ekleyin.
- Neutrino Hub, dosya paylaşımının önceden oluşturduğu SMB kullanıcılarını siler. Bu kullanıcıların adı `neutrino-<account>` biçimindedir, `<account>` hesabın adıdır. Hub onları yeni yapılandırmaya göre `neutrino_<account>` adıyla yeniden oluşturur. Sizin bir şey yapmanız gerekmez.
