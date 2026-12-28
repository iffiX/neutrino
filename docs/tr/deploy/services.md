---
description: "Neutrino Hub, evde zaten çalışan hizmetleri (örneğin bir yönlendiricinin yönetim sayfasını) telefonunuzdan ve dizüstü bilgisayarınızdan açtığınız ya da bağlantıyla paylaştığınız uygulamalara dönüştürür."
---

# Mevcut hizmetleri ekleme

Mevcut hizmetler zaten çalışan hizmetlerdir, örneğin bir yönlendiricinin ya da bir NAS'ın yönetim sayfası. Onları uygulama olarak bildirdikten sonra istemciden açabilirsiniz.

Bir hizmeti bildirmek için hub'ın ona bağlanabilmesi yeterlidir. İstemci yalnızca hub'a bağlanır, hub da cihaza bağlanır. Bu yüzden hizmeti dış bir ağdan da açabilirsiniz.

## Uygulama bildirme

Sonraki adımlarda örnek olarak bir yönlendiricinin yönetim sayfası kullanılır:

1. Panelin sol kenar çubuğunda **Hizmetler** öğesini seçin. Ardından sağ üst köşedeki **Uygulama bildir** düğmesine tıklayın.

   ![Hizmetler sayfası, Uygulama bildir düğmesi kırmızıyla işaretli](/guide/en/deploy_services_01_page.webp)

1. İletişim kutusunda **Ad** alanına görünecek adı girin. **Ana bilgisayar** alanına cihazın IP adresini ya da ana bilgisayar adını girin, burada `192.168.122.1`. Hub'ın bu adrese bağlanabilmesi gerekir. `127.0.0.1` ya da `localhost` hub'ın kendisini gösterir. **Açıklama** isteğe bağlıdır.

   ![Uygulama bildir iletişim kutusu, Ana bilgisayar alanı kırmızıyla işaretli](/guide/en/deploy_services_02_name_host.webp "Adı ve ana bilgisayarı girin")

1. **Girişler** altında ilk **Tür** listesini açın ve girişin türünü seçin: **Web**, **Port** ya da **Dosya**. Burada **Web** türünü seçin.

   ![Tür listesi, Web satırı kırmızıyla işaretli](/guide/en/deploy_services_03_entry_type.webp "Web türünü seçin")

1. **Port** alanına hizmetin kullandığı portu girin. Bir web sayfası için bu genellikle 80 ya da 443'tür. **Şema** için http ya da https seçin. Hizmetin sayfası başka bir yolda değilse **Yol** alanını `/` olarak bırakın.

   ![Port alanında 80 görünüyor, kırmızıyla işaretli](/guide/en/deploy_services_04_entry_port.webp "Portu girin")

1. Cihazın kullanılacak başka portları varsa bir satır daha eklemek için **Giriş ekle** düğmesine tıklayın. Burada **Port** türünde ikinci bir giriş ekleyin ve **Protokol** için TCP seçin. Aynı giriş iki kez eklenemez.

   ![Port türündeki ikinci giriş, kırmızıyla işaretli](/guide/en/deploy_services_05_entry_second.webp "Bir giriş daha ekleyin")

1. Tüm alanları doldurduğunuzda **Bildir** düğmesine tıklayın.

   ![Bildir düğmesi kırmızıyla işaretli](/guide/en/deploy_services_06_save.webp)

1. **Uygulamalar** alanına yeni bir satır eklenir. Satır ana bilgisayarı, açıklamayı, her girişi ve **bildirilmiş** kaynağını gösterir.

   ![Hizmetler sayfası, yönlendirici satırı kırmızıyla işaretli](/guide/en/deploy_services_07_declared_row.webp)

Her girişin ardından **erişilebilir**, **erişilemiyor**, **denetleniyor…** ya da **denetlenmedi** görünür. Satırda **erişilemiyor** görünürse altında **Ana bilgisayar yanıt vermedi.** da görünür. Bu, hub'ın hizmete bağlanamadığı anlamına gelir. Bu durumda **Ana bilgisayar** ve **Port** alanlarındaki hataları denetleyin. Ardından hub'ın hemen yeniden denetlemesi için satırdaki **Sına** düğmesine tıklayın.

![Yönlendirici satırı, Sına düğmesi kırmızıyla işaretli](/guide/en/deploy_services_08_tested.webp)

Hub bağlanabildiğinde girişlerde **erişilebilir** görünür:

![Yazıcı satırı, girişlerinde erişilebilir görünüyor, kırmızıyla işaretli](/guide/en/deploy_services_10_reachable.webp)

## İstemciden açma

İstemcide **Uygulamalar** sayfasını açın. Bildirilen uygulama bu sayfada listelenir.

![İstemcinin Uygulamalar sayfası, yazıcı satırı kırmızıyla işaretli](/guide/en/deploy_services_11_client_row.webp)

Her giriş türü şöyle çalışır:

| **Tür**   | Ayrıca doldurulanlar                     | İstemcide kullanım                                                                                                                       |
| --------- | ---------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| **Web**   | **Şema** (http ya da https) ve **Yol**   | **Uygulamalar** sayfasında **Kullan** düğmesine, ardından **Aç** düğmesine tıklayın                                                      |
| **Port**  | **Protokol** (TCP ya da UDP)             | **Uygulamalar** sayfasında **Kullan** düğmesine tıklayın, ardından yerel adresi programınıza girin                                       |
| **Dosya** | **Paylaşım adı**; **Port** boş kalabilir | **Dosyalar** sayfasında kullanıcı adını ve parolayı girmek için **Yapılandır** düğmesine tıklayın, ardından **Bağla** düğmesine tıklayın |

Bir web girişi [Uygulama paylaşımı](/tr/share/web_share) ile bir bağlantı da alabilir. Bunun için satırındaki **Paylaş** düğmesine tıklayın. Ziyaretçi uygulamanın kendi sayfasını görür. Uygulamanın bir oturum açma sayfası varsa ziyaretçi orada oturum açar. Port ve dosya girişleri paylaşılamaz.

## Panelden açma

Paneli hub'ın kendi bilgisayarında ya da yerel ağda hub'ın adresinde açın. Bu durumda bir web uygulamasının satırında, sağda, **Paylaş** düğmesinden önce **Aç** düğmesi bulunur. **Aç** düğmesine tıklayın, tarayıcı uygulamayı yeni bir sekmede açar. Bunun için istemci gerekmez ve kurulu bir uygulama parola sormaz.

![Hizmetler sayfası, bir web uygulamasının Aç düğmesi kırmızıyla işaretli](/guide/en/deploy_services_20_open.webp)

- Hub, uygulama için 19000 ile 19099 arasındaki bir portta bir yönlendirme açar. Yeni sekmenin adresi, hub'ın adresi ve bu porttur.
- 30 dakika boyunca bağlantı olmazsa hub yönlendirmeyi kapatır. Yenisini açmak için **Aç** düğmesine yeniden tıklayın.
- Uygulamada **erişilemiyor** görünürken düğme gridir. Port ve dosya girişlerinde **Aç** düğmesi yoktur.
- Bir istemcinin açtığı panelde bu düğme yoktur. Orada istemcinin **Uygulamalar** sayfasını kullanın. Başka bilgisayarlardaki programlar da uygulamaya bir istemci üzerinden ulaşır.

## Otomatik olarak görünen uygulamalar

Bir makineye kurduğunuz uygulamalar çalıştıktan sonra otomatik olarak görünür. Bir konteynerin yayımladığı her port da otomatik olarak görünür. Giriş türü (web ya da port) algılanır ve kaynağında **bildirilmiş** ya da **elle** görünür. Yeni bir yazılım çalıştırmak için [Konteynerler](/tr/deploy/containers) özelliğini kullanabilirsiniz.

## Bildirilen bir uygulamayı silme

Bir uygulamaya artık ihtiyacınız yoksa satırındaki **Sil** düğmesine, ardından iletişim kutusundaki **Sil** düğmesine tıklayın. Bu işlem uygulamanın paylaşımlarını da sona erdirir. Yalnızca bildirilen uygulamalarda **Sına** ve **Sil** bulunur.

![Silme iletişim kutusu, Sil düğmesi kırmızıyla işaretli](/guide/en/deploy_services_09_delete_dialog.webp)

## Riskler ve sınırlar

Bir istemcinin bildirilen uygulamaları görmesi için **Web sayfaları**, **Portlar** ya da **Dosyalar** iznine ihtiyacı vardır. Ayrıntılar için [İstemciler](/tr/hub/clients) sayfasına bakın.

Adres, katılan makinelerin hiçbirinde değilse izni **Tüm ajanlar** dışında olan bir istemci uygulamayı göremez. Bu durumda izinde **Uygulama başına seç** seçeneğini açın, ardından bu satırı açın.

Hub UDP portlarını denetleyemez. Bu yüzden bu portlarda her zaman **denetlenmedi** görünür, istemciler onları yine de kullanabilir. UDP, diğer trafikle tek bir bağlantıyı paylaşır. Sorgular ve saat eşitleme gibi hafif trafiğe uygundur; ses, video ve hızlı tempolu oyunlara uygun değildir.

Bir girişe ulaşılamadığında istemcideki satırında **Şu anda erişilemiyor** görünür.

Hub, bildirilen bir dosya paylaşımı için parola tutmaz. Parolayı istemcide kendiniz girin.

Bildirilen girişlerin tek kullanımlık parola ifadesi yoktur. **Kullan** düğmesine tıkladıktan sonra bu istemci bilgisayarındaki her program o yerel adrese bağlanabilir.

macOS ve iOS'ta bildirilen uygulamalar, Gitea ve konteynerlerin web girişleri tek bir adreste, `[::1]` üzerinde açılır. İkisi aynı adla oturum kaydı tutarsa birinde oturum açmak diğerindeki oturumu kapatır.
