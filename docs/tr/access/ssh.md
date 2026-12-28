---
description: "Neutrino Hub anahtarları sizin yerinize yönetir. ssh, sftp ve VS Code Remote-SSH, evdeki her makineye her yerden doğrudan bağlanır."
---

# SSH bağlantıları

ssh, sftp ve VS Code uzaktan geliştirme ile her makineye doğrudan bağlanırsınız. Anahtarları kendiniz yapılandırmanız gerekmez.

Bu özellik yalnızca masaüstü istemcisinde bulunur. Telefonda **Terminaller** sayfasını kullanın. Bu bilgisayarın **SSH** izni açık olmalıdır. Bağlandıktan sonra bağlandığınız hesabın yapabildiği her şeyi yapabilirsiniz.

## SSH bağlantılarını açma

Bağlanacağınız makinede SSH sunucusunu açın, ardından kendi bilgisayarınızda istemcinin düğmesini açın:

1. Panelin sol kenar çubuğunun alt kısmında bağlanmak istediğiniz makineyi seçin, ardından **SSH sunucusu** sekmesini açın. Varsayılan hesap zaten etkindir ve yanında **çalışıyor** yazar. Başka bir hesapla bağlanmak isterseniz **Etkin hesaplar** altında o hesabı işaretleyin, **SSH sunucusunu uygula** düğmesine tıklayın ve bu hesabın da **çalışıyor** göstermesini bekleyin.

   ![Modül listesi, SSH sunucusu sekmesi kırmızıyla işaretli](/guide/en/access_ssh_05_tab.webp "SSH sunucusu sekmesini seçin")
   ![lab satırında çalışıyor durumu ve ana makine anahtarı görünüyor](/guide/en/deploy_ssh_02_default_row.webp "Varsayılan hesap çalışıyor gösterir")

1. Bilgisayarınızda istemciyi açın ve sol kenar çubuğunda **Ayarlar** öğesinin üstündeki **SSH** sayfasını seçin. **Makineler** kartında **SSH programları makinelere ulaşsın** düğmesini açın. Düğme hemen etkili olur, **Kaydet** düğmesine tıklamanız gerekmez. Düğmenin altında SSH'ı açık olan her makinenin bir satırı bulunur. Satırda her hesap için bir adres yer alır, örneğin `lab@my-computer.nt · 127.0.0.1:31407`.

   ![SSH sayfası, Makineler kartındaki SSH programları makinelere ulaşsın anahtarı kırmızıyla işaretli](/guide/en/access_ssh_08_machines.webp)

Düğme yerine şu komutu da çalıştırabilirsiniz. Etkisi aynıdır. Daha sonra kaldırmak için `nclient ssh config uninstall` komutunu çalıştırın.

```bash
nclient ssh config install
```

```text
added Include ~/.ssh/neutrino_config to ~/.ssh/config
```

Düğme ve komut, `~/.ssh/config` dosyasının en üstüne tek bir `Include` satırı ekler ve başka hiçbir şeyi değiştirmez.

## Makineye bağlanma

Ana makine adı, makinenin paneldeki adına `.nt` eklenerek oluşur. Hesabı seçmek için hesap adını ve makine adını `ssh <account>@<system>.nt` biçiminde yazın. Hesap yazılmazsa ssh makinenin varsayılan hesabını kullanır.

```bash
ssh my-computer.nt
```

Ana makine adından sonra bir komut yazarsanız ssh, komut bitince döner. İlk bağlantıda parola belirlemeniz veya anahtar yapılandırmanız gerekmez.

```bash
ssh my-computer.nt uname -sr
```

```text
Linux 5.15.0-198-generic
```

`scp`, `sftp`, `rsync` ve `git` de aynı şekilde kullanılabilir. `rsync` her iki uçta da kurulu olmalıdır.

VS Code ve JetBrains uzaktan geliştirmede ana makine adı olarak `<system>.nt` girin.

FileZilla gibi programlar SSH yapılandırmasını okumaz. Bu programlarda **SSH** sayfasında listelenen yerel adresi ve portu girin. Bunları `nclient ssh list` komutuyla da sorgulayabilirsiniz.

```text
my-computer  lab 127.0.0.1:31407
```

## Atlama sunucuları

Atlama sunucusu, hub dışındaki bir SSH sunucusudur, örneğin okulunuzun sunucusu. Bilgisayarınız ona SSH'ı açık olan makinelerinizden biri üzerinden bağlanır. Ekledikten sonra ssh, scp ve VS Code ona sizin verdiğiniz adla bağlanır.

Başlamadan önce şunları kontrol edin:

- Bağlantının üzerinden gittiği makinede 0.7.2 veya daha yeni sürümde bir ajan çalışmalıdır. Linux, Windows ve macOS desteklenir.
- Bu makine sunucuya ulaşabilmeli ve sizin bu sunucuda kendi hesabınız olmalıdır. Bu sunucuda oturum açarken bu sunucu için kullandığınız parolayı veya anahtarı kullanırsınız. Hub'ın oluşturduğu anahtarlar yalnızca aradaki makinede oturum açmak içindir.
- **SSH programları makinelere ulaşsın** anahtarını açmış ya da `nclient ssh config install` komutunu çalıştırmış olmalısınız ([SSH bağlantılarını açma](#ssh-baglantılarını-acma) bölümüne bakın). Aksi hâlde ssh atlama sunucusunun adını bulamaz.

**Atlama sunucusu ekle** iletişim kutusunda şu alanlar bulunur:

| Alan                               | Ne girilir                                                                                                          |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| **Ad**                             | ssh ile bağlanırken kullanılan ad, örneğin `server1`. Yalnızca harf, rakam, nokta, tire ve alt çizgi kullanılabilir |
| **Ana bilgisayar**                 | Bu sunucunun alan adı veya IP adresi, örneğin `server1.example.org`                                                 |
| **Port**                           | Bu sunucunun SSH portu, varsayılan değer 22                                                                         |
| **Üzerinden**                      | Bağlantının üzerinden gideceği makineyi listeden seçin. İstemci bu makinede onun varsayılan hesabıyla oturum açar   |
| **Hesap (isteğe bağlı)**           | Bu sunucudaki hesabınız. Boş bırakılırsa ssh komutta yazan hesabı veya yerel kullanıcı adınızı kullanır             |
| **Anahtar dosyası (isteğe bağlı)** | Bu bilgisayardaki özel anahtarın yolu. Boş bırakılırsa ssh her zamanki anahtarlarınızı kullanır                     |

1. **SSH** sayfasındaki **Atlama sunucuları** kartının sağ üst köşesinde **Ekle** düğmesine tıklayın. Henüz hiçbir makinede SSH açık değilse bu düğme gridir.

   ![SSH sayfası, Atlama sunucuları kartının Ekle düğmesi kırmızıyla işaretli](/guide/en/access_ssh_09_jump_add.webp)

1. **Atlama sunucusu ekle** iletişim kutusunda alanları tablodaki gibi doldurun ve **Kaydet** düğmesine tıklayın. İletişim kutusunun düğmelerinin üstündeki satır, yanlış doldurulan alanı belirtir.

   ![Atlama sunucusu ekle iletişim kutusu, Kaydet düğmesi kırmızıyla işaretli](/guide/en/access_ssh_10_jump_dialog.webp)

1. **Atlama sunucuları** kartına ad, ana bilgisayar ve port bilgilerini gösteren bir satır eklenir. Altında **my-computer.nt üzerinden** ve hub'ın adı yazar. Terminalde sunucuya bu adla bağlanın:

   ![Atlama sunucuları kartına eklenen satır](/guide/en/access_ssh_11_jump_row.webp)

   ```bash
   ssh server1
   ```

Her atlama sunucusu, `~/.ssh/neutrino_config` dosyasında istemcinin yazdığı bir yapılandırma bölümüdür. Görmek için `nclient ssh config show` komutunu çalıştırın.

```text
Host server1
    HostName server1.example.org
    Port 22
    User alice
    ProxyJump my-computer.nt
```

Değiştirmek için satırdaki **Düzenle** düğmesine tıklayın. Silmek için **Sil** düğmesine iki kez tıklayın. Bağlantının üzerinden gittiği makineyi hiçbir bağlı hub listelemiyorsa satırda **Üzerinden geçtiği makine artık yok** yazar.

Bu durumda istemci bu atlama sunucusunun yapılandırmasını yazmaz ve `ssh server1` komutu başarısız olur. Komut satırı biçimleri [nclient komutları](/tr/reference/nclient) sayfasındadır.

## Riskler ve sınırlar

Bağlantılar yalnızca istemci çalışırken kurulabilir. İstemci kapalıyken ssh, istemcinin çalışmadığını bildirir. İki hub'da aynı adlı makineler varsa ana makine adı `<system>.<hub>.nt` olur. 0.7.2 veya daha yeni sürümde ajan çalıştıran bir makine üzerinden `ssh -L` ve `ProxyJump`, o makinenin ulaşabildiği her sunucuya ve porta bağlanabilir.

## Anahtarlar

Anahtarlar `~/.ssh/neutrino/` klasöründe durur. Her makinedeki her hesap için bir anahtar bulunur. Anahtarları hub oluşturur, istemci de otomatik olarak alır. Son hub'dan ayrıldığınızda istemci bu anahtarları siler.

Anahtarları değiştirmek için panelin **Kimlik bilgileri** sayfasındaki **SSH anahtarları** bölümünde **Yenile** düğmesine tıklayın. Başka yerlerde saklanan eski anahtarlar hemen geçersiz olur.
