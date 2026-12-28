---
description: "Neutrino Hub birden çok bilgisayarı tek bir panelden yönetir. Windows, macOS ve Linux makineler hub'a katılır ve durumlarını bildirir. Bu makinelere panelden uygulama kurar ve onları uyandırırsınız."
---

# Ajanlar

Ajan, bir makinede çalışan programdır. Uygulamaları kurar ve çalıştırır, makinenin durumunu hub'a bildirir. Paneldeki **Ajanlar** sayfasında makine ekler, durumlarını görür ve onları yönetirsiniz.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.1.0" />

Hub'ı kurduğunuzda aynı bilgisayara bir ajan da kurulur, bu yüzden başlangıçta bir makineniz olur. Başka bir bilgisayarı yönetmek için o bilgisayara ajanı kurun ve onu hub'a katın.

Bilgisayar ardından panelin kenar çubuğunun alt kısmında görünür. Bu bilgisayarda olduğu gibi ona da [uygulama kurabilirsiniz](/tr/deploy/on_a_machine).

## Desteklenen sistemler

| Sistem                                                                   | Mimari            | İlk Neutrino Hub sürümü |
| ------------------------------------------------------------------------ | ----------------- | ----------------------- |
| Debian 12, Ubuntu 22.04, Fedora, RHEL 9, AlmaLinux 9, Rocky 9 veya üzeri | amd64, arm64      | 0.1.0                   |
| Arch, EndeavourOS, Manjaro                                               | amd64             | 0.1.0                   |
| Windows 10 1809 veya üzeri                                               | amd64             | 0.5.0                   |
| macOS 13 veya üzeri                                                      | Apple çipi, Intel | 0.5.0                   |

## Sayfanın içeriği

Panelin kenar çubuğunda **Ajanlar** sayfasını açın. Başlıkta toplam makine sayısı ve çevrimiçi makine sayısı görünür.

Pencere yeterince genişse her makine tablonun bir satırıdır, dar olduğunda ise bir karttır. Kartın üstünde simge, durum noktası ve ad, altında diğer alanlar, sağ altında da düğmeler bulunur.

![Ajanlar sayfası, iki makinenin her biri bir kart](/guide/en/hub_agents_01_page.webp)

| Alan            | İçerik                                                                                                                                                       |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Ad**          | Simge, durum noktası ve makinenin adı                                                                                                                        |
| **Adres**       | Makinenin adresi                                                                                                                                             |
| **MAC**         | Makinenin MAC adresi. **Uyandır** düğmesi bu adresi kullanır                                                                                                 |
| **Durum**       | Çevrimiçiyken CPU, bellek, disk ve sıcaklık halkaları, ekran kartı olan makinede GPU da. Çevrimdışıyken **çevrimdışı** ve ne kadar süredir çevrimdışı olduğu |
| **Sürüm**       | Ajanın sürümü                                                                                                                                                |
| **Son görülme** | Ajanın hub'a en son bağlandığı zaman. Çevrimiçiyken **çevrimiçi** gösterir                                                                                   |

## Makine ekleme

Eklemeden önce o bilgisayarın hub'a bağlanabildiğinden emin olun. İki bilgisayar aynı yerel ağda olmalı ya da hub'da bir [dış erişim](/tr/access/ways_in) yolu açık olmalıdır.

**Bağlantıyla ekle** tüm sistemlerde çalışır ve o bilgisayarda iki komut çalıştırırsınız. **SSH ile ekle** yalnızca Linux'ta çalışır; hub o bilgisayara SSH ile oturum açar, ajanı kurar ve bilgisayarı hub'a katar.

O bilgisayar Linux çalıştırıyorsa ve ona SSH ile oturum açabiliyorsanız SSH ile eklemek daha az adım gerektirir. Diğer durumlarda bağlantıyla ekleyin.

### Bağlantıyla ekleme

1. Panelin kenar çubuğunda **Ajanlar** sayfasını açın. Sağ üstteki **Bağlantıyla ekle** düğmesine tıklayın.

   ![Ajanlar sayfası, Bağlantıyla ekle düğmesi işaretli](/guide/en/hub_add_machine_01_agents.webp)

1. **Ad** alanına o bilgisayar için bir ad girin, örneğin `lab-gpu`. Boş bırakırsanız bilgisayarın ana bilgisayar adı kullanılır. **Bağlantı oluştur** düğmesine tıklayın.

   Bağlantıyı gösteren iletişim kutusunda **Kopyala** düğmesine tıklayın. Bağlantı 30 dakika geçerlidir ve yeni bir bağlantı oluşturmak öncekini geçersiz kılar.

   ![Adı girilmiş iletişim kutusu, Bağlantı oluştur düğmesi işaretli](/guide/en/hub_add_machine_02_link_dialog.webp "Ad girin ve Bağlantı oluştur düğmesine tıklayın")
   ![İletişim kutusundaki bağlantı ve Kopyala düğmesi](/guide/en/hub_add_machine_03_link.webp "Kopyala düğmesine tıklayın")

1. O bilgisayarda bir terminal açın, Windows'ta PowerShell açın. Çin anakarasındaysanız daha hızlı indiren Çin sürümünü seçin. Ajanı kurmak için şu komutu çalıştırın:

   ::: code-group

   ```bash [Linux, macOS]
   curl -fsSL https://github.com/iffiX/neutrino/releases/latest/download/install.sh | sh -s -- agent
   ```

   ```powershell [Windows]
   & ([scriptblock]::Create((irm https://github.com/iffiX/neutrino/releases/latest/download/install.ps1))) agent
   ```

   ```bash [Çin sürümü, Linux ve macOS]
   curl -fsSL https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.sh | sh -s -- agent
   ```

   ```powershell [Çin sürümü, Windows]
   & ([scriptblock]::Create((irm https://cnb.cool/iffi-X/neutrino/-/git/raw/main/packaging/install/install.ps1))) agent
   ```

   :::

1. Betik yönetici yetkisi için bir istem gösterdiğinde bir kez izin verin. Linux ve macOS'ta bu bilgisayarın oturum açma parolasını girin. Windows'ta izin iletişim kutusunda **Evet** düğmesine tıklayın.

   Betik yeni bir pencerede devam eder. Terminal en sonda `Installed` satırını ve bir hub'a katılma komutunu gösterdiğinde ajan kurulmuştur.

   ```text
   neutrino-agent_0.6.0_amd64.deb matches its SHA256SUMS line
   Installing neutrino-agent_0.6.0_amd64.deb
   ...
   Installed neutrino-agent_0.6.0_amd64.deb
   Next, join this machine to a hub: sudo nagent join '<enrollment link from the hub's Agents page>'
   ```

1. Şu komutu `<link>` yerine kopyaladığınız bağlantıyla çalıştırın. Komut başka bir hub'ın yerine geçmek için onay istemi gösterirse `y` girin. Windows'ta komutu betiğin açtığı yönetici penceresinde ve `sudo` olmadan çalıştırın.

   Terminal `joined` gösterdiğinde bilgisayar hub'a katılmıştır. Komut bağlantının geçersiz olduğunu bildirirse bağlantının süresi genellikle dolmuştur ya da bağlantı kullanılmıştır; bu durumda yeni bir bağlantı oluşturun.

   ```bash
   sudo nagent join '<link>'
   ```

   ```text
   joined tcp://192.168.1.20:8443 as 7a30fd786d7941d7b29d148ba0b5f034
   ```

1. Paneldeki **Ajanlar** sayfasına dönün. Kısa süre sonra o bilgisayarın satırı görünür. Adının yanında sarı bir nokta vardır ve **Son görülme** sütunu **tamamlanmadı** gösterir. Bunun nedeni makinede henüz hesap olmamasıdır. Adı kenar çubuğunun alt kısmında da görünür.

   ![Ajanlar sayfası, yeni satır işaretli, Son görülme sütununda tamamlanmadı yazıyor](/guide/en/hub_add_machine_11_incomplete.webp)

1. Makinenin sayfasını açmak için satırdaki **Yönet** düğmesine tıklayın. İlk hesabı ekleyin; bu hesap makinenin varsayılan hesabı olur.

   Adımlar için [İlk hesabı ekleme](/tr/deploy/on_a_machine#ilk-hesabı-ekleme) bölümüne bakın. Ardından **tamamlanmadı** kaybolur ve **Son görülme** sütunu **çevrimiçi** gösterir.

Bağlantıyı o bilgisayarda denetlemek için `sudo nagent status` komutunu çalıştırın. `service` satırı `running` ve `heartbeat` satırı `ok` gösteriyorsa bağlantı çalışıyordur.

```text
neutrino-agent 0.6.0
hub        tcp://192.168.1.20:8443
binding    7a30fd786d7941d7b29d148ba0b5f034
service    running
heartbeat  ok. The service holds its session to the hub
```

### SSH ile ekleme

SSH ile ekleme yalnızca Linux'ta çalışır. Başka bir sistemde kurulum durur ve bunun yerine katılma bağlantısı kullanmanızı söyleyen bir ileti gösterir. O bilgisayarın adresini bilmeniz ve ona anahtarla ya da parolayla SSH üzerinden oturum açabilmeniz gerekir.

1. Anahtarla oturum açmak için anahtarı hub'a kaydedin. Kenar çubuğunda **Kimlik bilgileri** sayfasını açın ve **Anahtar ekle** düğmesine tıklayın. **Ad** alanına bir ad girin ve özel anahtarın tamamını **Özel anahtar** alanına yapıştırın.

   Anahtarın parola ifadesi varsa **Anahtar parola ifadesi** alanını da doldurun. Özel anahtar genellikle `~/.ssh/` içindeki, `.pub` uzantısı olmayan dosyadır. Ardından **Anahtarı kaydet** düğmesine tıklayın.

   ![Kimlik bilgileri sayfası, Anahtar ekle düğmesi işaretli](/guide/en/hub_add_machine_05_credentials.webp "Anahtar ekle düğmesine tıklayın")
   ![Yeni anahtar formu, Anahtarı kaydet düğmesi işaretli](/guide/en/hub_add_machine_06_key_form.webp "Doldurun ve Anahtarı kaydet düğmesine tıklayın")

1. Parolayla oturum açmak için bunun yerine **Giriş bilgisi ekle** düğmesine tıklayın. **Ad**, **Kullanıcı adı** ve **Parola** alanlarını doldurun ve **Giriş bilgisini kaydet** düğmesine tıklayın. Hesabın sudo kullanmak için parolaya ihtiyacı varsa sudo parolasını da aynı formla kaydedin.

   ![Yeni giriş bilgisi formu, kaydet düğmesi işaretli](/guide/en/hub_add_machine_07_login_form.webp)

1. Kenar çubuğunda **Ajanlar** sayfasını açın ve **SSH ile ekle** düğmesine tıklayın. **Ana bilgisayar**, **Port** (varsayılan 22) ve **Kullanıcı adı** alanlarını doldurun.

   **Kimlik bilgisi** altında **SSH anahtarı** ya da **Parola** seçeneğini seçin, ardından kaydettiğiniz kaydı seçin. Hesap sudo'yu parolasız kullanabiliyorsa **Sudo parolası** alanını boş bırakın.

   ![Ajanlar sayfası, SSH ile ekle düğmesi işaretli](/guide/en/hub_add_machine_16_ssh_button.webp "SSH ile ekle düğmesine tıklayın")
   ![Doldurulmuş SSH ile ekle iletişim kutusu, Ajanı kur düğmesi işaretli](/guide/en/hub_add_machine_12_ssh_filled.webp "Doldurun ve Ajanı kur düğmesine tıklayın")

1. **Ajanı kur** düğmesine tıklayın. **Kurulum çıktısı** alanı ilerlemeyi gösterir ve sizin bir şey yapmanız gerekmez. Sağ üstteki yeşil **çıkış kodu 0** kurulumun bittiğini gösterir. Kurulum başarısız olursa sağ üstte kırmızı bir çıkış kodu görünür:

   | Çıkış kodu | Nedeni                                                                                                                       |
   | ---------- | ---------------------------------------------------------------------------------------------------------------------------- |
   | 1          | O bilgisayar kurulum dosyasının yüklenmesini reddetti                                                                        |
   | 255        | Hub o bilgisayara bağlanamıyor, bilgisayar oturum açmayı reddetti ya da ana bilgisayar anahtarı hub'ın kaydettiğinden farklı |
   | 95         | O bilgisayar Linux değil ya da hub'da ona uygun bir paket yok                                                                |
   | Diğer      | Başarısız olan adımın çıkış kodu                                                                                             |

   Sağ üstte gri **Görev sonuç vermeden sona erdi** görünürse kurulum yarıda durmuştur. Başarısız bir kurulumdan sonra **Kurulum çıktısı** içindeki hatayı okuyun ve [Sorun giderme](/tr/reference/troubleshooting) sayfasına bakın. Başarısız bir kurulum **Ajanlar** sayfasına satır eklemez. Nedeni giderin ve aynı iletişim kutusunda yeniden **Ajanı kur** düğmesine tıklayın.

   ![Kurulum sırasında kurulum çıktısı](/guide/en/hub_add_machine_13_ssh_output.webp "Yükleniyor")
   ![joined ile biten kurulum çıktısı, sağ üstte çıkış kodu 0](/guide/en/hub_add_machine_14_ssh_done.webp "çıkış kodu 0 görünür")

1. O bilgisayar hub'a otomatik olarak katılmıştır. **Kapat** düğmesine tıkladıktan sonra **Ajanlar** sayfasında yeni bir satır görünür ve **Son görülme** sütunu **tamamlanmadı** gösterir.

   ![Ajanlar sayfası, yeni satır işaretli, Son görülme sütununda tamamlanmadı yazıyor](/guide/en/hub_add_machine_15_incomplete_ssh.webp)

1. Makinenin sayfasını açmak için satırdaki **Yönet** düğmesine tıklayın ve ilk hesabı ekleyin. Adımlar için [İlk hesabı ekleme](/tr/deploy/on_a_machine#ilk-hesabı-ekleme) bölümüne bakın.

## Satırdaki düğmeler

Her makinede bir simge düğmesi ve altı düğme bulunur: **Yönet**, **Yeniden adlandır**, **Uyandır**, **Yeniden başlat**, **Kapat** ve **Unut**. Bu düğmeler tabloda satırın sağında, kartta kartın altında bulunur.

![Ajanlar sayfasında iki kart, her birinin altında altı düğme](/guide/en/hub_add_machine_08_row.webp)

### Simgeyi değiştirme

Satırın başındaki simgeye tıklayın. Açılan listeden bir simge seçin. Panel seçiminizi hemen kaydeder.

![Simge düğmesinin altında açılan simge listesi](/guide/en/hub_agents_02_icon.webp)

### Yönetme

Makinenin sayfasını açmak için **Yönet** düğmesine tıklayın. O sayfada [uygulama kurar](/tr/deploy/on_a_machine), hesap ekler ve izleme bilgilerini görürsünüz.

### Yeniden adlandırma

**Yeniden adlandır** düğmesine tıklayın. Ad bir giriş kutusuna dönüşür ve sağda yalnızca **Kaydet** ve **İptal** kalır. Adı değiştirin ve **Kaydet** düğmesine tıklayın.

![Satırın Yeniden adlandır düğmesi işaretli](/guide/en/hub_agents_03_rename_button.webp "Yeniden adlandır düğmesine tıklayın")
![Giriş kutusuna dönüşmüş ad, sağda Kaydet ve İptal](/guide/en/hub_agents_04_renaming.webp "Adı değiştirin ve Kaydet düğmesine tıklayın")

Yeniden adlandırma, panelin ve istemcilerin gösterdiği adı değiştirir; makinenin kendi ana bilgisayar adı değişmez. İstemcinin bu makinedeki uygulamaları açarken kullandığı yerel ad da değişir.

`<name>.nt` SSH ana bilgisayar adı da değişir. Burada `<name>` yerine makinenin adı gelir. Yerel portlar değişmez.

### Uyandırma

**Uyandır** düğmesine tıkladığınızda hub bilgisayara bir Wake-on-LAN sinyali gönderir. Düğme yalnızca bilgisayar hub ile aynı yerel ağdaysa çalışır. Bilgisayarın anakart ayarlarında ve işletim sisteminde Wake-on-LAN da açık olmalıdır. Hub'ın bilgisayarın MAC adresini kaydetmiş olması da gerekir, yani **MAC** sütunu boş olmamalıdır.

![Satırın Uyandır düğmesi işaretli](/guide/en/hub_add_machine_09_wake.webp)

### Yeniden başlatma ve kapatma

**Yeniden başlat** ya da **Kapat** düğmesine tıklayın ve iletişim kutusunda onaylayın. Bilgisayar komutu hemen uygular ve üzerinde açık olan tüm programlar kapanır. Kapatmadan sonra hub bilgisayarı yeniden başlatamaz. Yeniden açmak için **Uyandır** düğmesine tıklayın ya da bilgisayarı yanına gidip açın.

![Yeniden başlatma onay iletişim kutusu](/guide/en/hub_agents_05_reboot.webp "Yeniden başlat")
![Kapatma onay iletişim kutusu](/guide/en/hub_agents_06_shutdown.webp "Kapat")

### Makinenin hub'dan çıkarılması

**Unut** düğmesine tıklayın ve iletişim kutusunda onaylayın. Makine hub'dan ayrılır ve modülleri durur. Makinenin paylaşımları sona erer, AI araçları kendi ayarlarına döner ve masaüstü paylaşımı kapanır.

Ajan ve kurulu uygulamalar bilgisayarda kalır. Makinenin yeniden katılması için yeni bir bağlantı gerekir. Yeniden katıldıktan sonra ilk hesabı yeniden ekleyin; bu hesap makinenin yeni varsayılan hesabı olur.

Modüller listeye **durduruldu** durumunda döner ve **Başlat** düğmesi her birini yeniden kullanıma açar. Onları tamamen kaldırmak için [Kaldırma](/tr/hub/uninstall) sayfasına bakın.

![Unut onay iletişim kutusu](/guide/en/hub_add_machine_10_forget.webp)

## Ajan sürümleri

Hub yükseltildikten sonra her ajan hub'a bağlandığında otomatik olarak güncellenir. Bir makine güncellenmediyse satırında **Hub'ın sürümü değil; makine sayfasında güncelleyin.** yazar.

Bu durumda **Yönet** düğmesine tıklayın. Sayfanın altındaki **Ajanın kendisi** bölümüne inin ve **Ajanı güncelle** düğmesine tıklayın. Bu bölümdeki **Yeniden kur** SSH üzerinden çalışır ve yalnızca Linux'ta kullanılabilir.

**Ajanı güncelle** düğmesine tıkladıktan sonra durum noktasındaki yeşil **çıkış kodu 0** güncellemenin bittiğini gösterir. Güncellenen ajan hub'a hiç bildirim göndermezse durum noktası kırmızı **çıkış kodu 124** gösterir. Örneğin o bilgisayara işletim sistemi yeniden kurulduysa ana bilgisayar anahtarı hub'ın kaydettiğinden farklı olabilir. Bu durumda kurulum çıktısı makineyi silip yeniden eklemenizi söyler ve 255 çıkış koduyla biter.

![Ajanın kendisi bölümü, Ajanı güncelle düğmesi işaretli](/guide/en/hub_add_machine_11_agent_itself.webp)
