---
description: "Neutrino Hub, dizüstü bilgisayarınızın komut satırından ve betiklerinden evdeki her makinede terminal açar. Komutlar o bilgisayarda çalıştırılmış gibi aynı sonucu verir."
---

# Terminal komutları

Diğer makinelerinizde komut satırından ve betiklerden terminal açabilir ve komut çalıştırabilirsiniz. Sonuç, komutu o makinede çalıştırmakla aynıdır.

Bu komutlar yalnızca masaüstü istemcisinde bulunur. Başlamadan önce şu koşulları denetleyin:

- İstemci çalışıyor.
- Bu bilgisayarın **Terminaller** izni var.
- O makinenin varsayılan hesabı var ve kenar çubuğu o makine için **tamamlanmadı** göstermiyor.

Terminal komutları o makinenin varsayılan hesabıyla çalışır. Başka bir hesap kullanmak için o makinenin sayfasını açın. **Terminal** sekmesinde hesabı işaretleyin, ardından **Terminal ayarlarını uygula** düğmesine tıklayın.

## Tek bir komut çalıştırma

`nclient terminal exec` bir komutu çalıştırır ve komut bitince döner. `my-computer` yerine makinenizin paneldeki adını yazın. Çalıştırılacak komutu `--` işaretinden sonra yazın.

```bash
nclient terminal exec my-computer -- uname -sr
```

`exec` çıktıyı ve çıkış kodunu değiştirmeden döndürür. Böylece bir betik komutun başarılı olup olmadığını denetleyebilir.

```text
Linux 5.15.0-198-generic
```

Çıkış kodu 125, çalıştırmanın reddedildiğini gösterir, örneğin o makinenin henüz hesabı yoksa. Çıkış kodu 126, makinenin bulunamadığını gösterir. Bu durumda komut kullanılabilir makineleri listeler. Diğer tüm çıkış kodları çalıştırdığınız komuttan gelir.

`exec` hiçbir oturumun içinde çalışmaz. Bu yüzden diğer pencereler girdisini göremez.

## Terminal açma

Şu komut geçerli pencerenizde yeni bir terminal açar. Kabuktan çıktığınızda terminal kapanır.

```bash
nclient terminal open my-computer
```

Oturumları listelemek için şu komutu çalıştırın:

```bash
nclient terminal list my-computer
```

```text
SESSION   ACCOUNT  OPEN  PERSISTENT  SHARED  ATTACHED
91c99b07  lab      5s    no          no      1
```

Çalışan bir oturuma yeniden bağlanmak için şu komutu çalıştırın. `<session>` yerine listedeki oturumun ilk birkaç karakterini yazın. İki oturum eşleşirse komut adayları listeler. Ayrılmak için `Ctrl+]` tuşlarına basın. Oturum çalışmaya devam eder.

```bash
nclient terminal attach my-computer <session>
```

Pencereyi kapattıktan sonra bir oturumu korumak için şu komutu çalıştırın:

```bash
nclient terminal set my-computer <session> --persist on
```

## Diğer seçenekler

| Seçenek                                      | Etkisi                                                                                       |
| -------------------------------------------- | -------------------------------------------------------------------------------------------- |
| `--account <account>`                        | `open` ve `exec` için hesabı seçer; seçenek yoksa varsayılan hesap kullanılır                |
| `--tty`                                      | `exec` komutuna bir terminal verir; `top` ve `vim` gibi tam ekran programlar bunu gerektirir |
| `--hub <hub>`                                | İki hub'da aynı adlı makineler varsa birini seçer                                            |
| `terminal set <system> <session> --share on` | Oturumu izni olan her istemciye açar                                                         |
| `terminal stop <system> <session>`           | Oturumu ve içindeki programları sonlandırır                                                  |

Bir komut düzeyinin yardımını görmek için ona `-h` ekleyin. Tüm komutlar [nclient komutları](/tr/reference/nclient) sayfasında listelenir.
