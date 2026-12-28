---
description: "Neutrino Hub, Ayarlar sayfasında yapılandırmasını yedekler ve geri yükler, tek tıkla güncellenir. Panel parolasını da bu sayfada değiştirirsiniz."
---

# Ayarlar: yedek, güncelleme, parola

**Ayarlar** sayfasında yapılandırmayı yedekleyebilir, hub'ı güncelleyebilir ve panel parolasını değiştirebilirsiniz.

Sayfayı açmak için panelin kenar çubuğunda **Ayarlar** sayfasını seçin. Sayfada yukarıdan aşağıya sırasıyla **Hakkında**, **Güncelleme**, **Hub adı**, **Dil**, **Görünüm**, **HTTPS**, **Panel parolası** ve **Yapılandırma arşivi** bölümleri bulunur.

![Ayarlar sayfası, kenar çubuğundaki Ayarlar kırmızıyla işaretli](/guide/en/hub_settings_01_page.webp)

## Yedek indirme

Yedek, tüm yapılandırmayı içeren bir `.tar.gz` dosyasıdır. İçindeki anahtarlar şifrelidir ve kasa parola ifadesi olmadan çözülemez. Diğer içerik düz metindir, bu yüzden bu dosyayı güvenli bir yerde saklayın.

Yedek şunları içermez: dosyalarınız, Gitea depoları, konteyner birimleri ve AI aboneliklerinin oturum bilgileri.

1. **Yapılandırma arşivi** bölümünde **Yedeği indir** düğmesine tıklayın. Tarayıcı dosyayı indirme klasörüne kaydeder.

   ![Yapılandırma arşivi bölümü, Yedeği indir düğmesi kırmızıyla işaretli](/guide/en/hub_settings_02_backup.webp)

1. Kasa parola ifadesini not edin. Geri yüklerken bu yedeğin şifrelendiği parola ifadesini girmeniz gerekir.

## Yedeği geri yükleme

Geri yükleme tüm yapılandırmayı değiştirir ve tüm uygulama paylaşımlarını sona erdirir. Ardından panel yeniden başlar.

1. **Yapılandırma arşivi** bölümünde **Dosyadan geri yükle** düğmesine tıklayın ve yedek dosyasını seçin. Bu aşamada henüz hiçbir şey geri yüklenmez.

   Açılan iletişim kutusunda **Kasa parola ifadesi** alanına bu yedeğin şifrelendiği parola ifadesini girin ve **Geri yükle** düğmesine tıklayın. Vazgeçmek için **İptal** düğmesine tıklayın.

   ![Yapılandırma arşivi bölümü, Dosyadan geri yükle düğmesi kırmızıyla işaretli](/guide/en/hub_settings_03_restore_button.webp "Dosyadan geri yükle düğmesine tıklayın")
   ![Geri yükleme onay iletişim kutusu](/guide/en/hub_settings_04_restore_dialog.webp "Parola ifadesini girin ve Geri yükle düğmesine tıklayın")

1. Panel yeniden başladıktan sonra geri yüklenen yapılandırmanın parolasıyla oturum açın.

Ajanlar ve istemciler, yedeği başka bir bilgisayara geri yüklediğinizde de otomatik olarak yeniden bağlanır. Bilgisayar değiştiyse AI abonelik hesaplarınızda yeniden oturum açmanız gerekir.

Yapılandırma uygulanamazsa iletişim kutusu nedenini gösterir. Nedeni giderdikten sonra bu bilgisayarda `sudo nhub apply` komutunu çalıştırın.

## Hub'ı güncelleme

1. **Güncelleme** bölümünde **Güncellemeleri denetle** düğmesine tıklayın. Burada yeni sürümün notları ve kaplayacağı alan listelenir.

   ![Güncelleme bölümü, Güncellemeleri denetle düğmesi kırmızıyla işaretli](/guide/en/hub_settings_05_update.webp)

1. Sürüm numarasını taşıyan **Yükle:** düğmesine tıklayın. Onay iletişim kutusunu okuyup onaylayın.

   ![Güncelleme bölümünde yeni sürüm 0.6.1 listeli, Yükle: 0.6.1 düğmesi kırmızıyla işaretli](/guide/en/hub_settings_16_update_found.webp)

1. Panel yeniden başlar. Oturum açma sayfasına döndükten sonra yeniden oturum açın. Bu bölüm hangi sürümden hangi sürüme güncellendiğini gösterir.

   ![Güncelleme bölümü 0.6.0 sürümünden 0.6.1 sürümüne güncellendiğini gösteriyor](/guide/en/hub_settings_17_updated.webp)

Yeni sürüm üç dakika içinde yanıt döndürmezse hub eski sürümü otomatik olarak geri yükler.

Bu bilgisayardaki ajan hub ile birlikte, diğer makinelerdeki ajanlar otomatik olarak güncellenir. Bir makine güncellenmediyse onun sayfasında **Ajanı güncelle** düğmesine tıklayın. Onay iletişim kutusu protokolü daha eski ajanlardan söz ediyorsa o makinenin sayfasında **Yeniden kur** düğmesine tıklayın. İstemcilerin yeni sürümünü kendiniz kurarsınız.

Yeni bir ana sürüm bu bölümden kurulamaz. [0.5 sürümünden yükseltme](/tr/hub/upgrade) sayfasındaki adımlarla elle yükseltin.

Komut satırından güncellemek için `sudo nhub update` komutunu çalıştırın. Komut önce `[y/N]` sorusunu gösterir; `--yes` eklerseniz soru gösterilmez. Kurulum paketini kendiniz indirdiyseniz `sudo nhub update --package <file>` komutunu çalıştırın. Burada `<file>` yerine paketin yolu gelir.

## Panel parolasını değiştirme

**Panel parolası** bölümünde **Geçerli parola**, **Yeni parola** ve **Yeni parolayı onaylayın** alanlarını doldurun ve **Parolayı değiştir** düğmesine tıklayın.

![Panel parolası bölümü, Parolayı değiştir düğmesi kırmızıyla işaretli](/guide/en/hub_settings_12_password.webp)

Parolayı unutursanız bu bilgisayarda `sudo nhub reset password` komutunu çalıştırın. Komut yeni bir parola belirler ve tüm oturumları kapatır. Oturum açma sayfası **Tekrarlanan hatalardan sonra kilitlendi.** gösterirse `sudo nhub unlock` komutunu çalıştırın. Windows'ta bu iki komutu yönetici PowerShell penceresinde ve `sudo` olmadan çalıştırın.

## HTTPS'yi açma

Panel varsayılan olarak HTTP kullanır. HTTPS açıldığında tüm HTTP adresleri HTTPS'ye yönlendirilir. Bu yüzden paneli açan her cihaza önce sertifikayı kurun. Aksi hâlde tarayıcı uyarı gösterir.

1. Paneli http adresiyle açın ve **HTTPS** bölümünü bulun. Sertifikayı indirmek için **Sertifikayı kur** düğmesine tıklayın. Sisteminize uygun sekmeyi seçin, örneğin **Windows**. Sekmedeki adımlarla sertifikayı kurun ve tarayıcıyı yeniden başlatın.

   ![HTTPS bölümü, Sertifikayı kur kırmızıyla işaretli](/guide/en/hub_settings_08_https.webp "Sertifikayı kur düğmesine tıklayın")
   ![Windows sekmesi seçildikten sonraki adımlar](/guide/en/hub_settings_09_https_windows.webp "Adımları izleyerek kurun")

1. Bu bölüme dönün. **Bu tarayıcı sertifikaya güveniyor.** göründükten sonra **HTTPS'yi aç** düğmesine tıklanabilir. Bu düğmenin onay iletişim kutusu yoktur, tıkladığınız anda geçerli olur.

   ![HTTPS'yi aç düğmesi kırmızıyla işaretli, sertifika kurulmamışken düğme gri](/guide/en/hub_settings_10_https_enable.webp)

Sertifika yalnızca özel adresler, sanal ağ adresleri ve yerel adlar için geçerlidir. Paneli genel bir adresle açtığınızda tarayıcı yine uyarı gösterir. İstemcideki **Panel** düğmesiyle açtığınızda bu durum yaşanmaz.

**Sertifikayı yeniden oluştur** işlemi için önce **HTTPS'yi kapat** düğmesine tıklayın. Açılan iletişim kutusunda onayladıktan sonra eski sertifikayı kurmuş tüm tarayıcılara yeni sertifikayı kurmanız gerekir.

![Sertifikayı yeniden oluşturma onay iletişim kutusu](/guide/en/hub_settings_11_regen_dialog.webp)

## Diğer ayarlar

**Hub adı**, katılmış istemcilerde görünen addır. Değiştirdikten sonra **Adı uygula** düğmesine tıkladığınızda geçerli olur.

![Hub adı bölümü, Adı uygula düğmesi kırmızıyla işaretli](/guide/en/hub_settings_07_name.webp)

**Dil** veya **Görünüm** ayarını değiştirdikten sonra o bölümün uygulama düğmesine tıklayın. Tüm sayfalar güncellenir. **Dil** sekiz dil sunar: English, 简体中文, 繁體中文, 日本語, 한국어, Türkçe, Русский ve Deutsch. Bir dilde eksik olan metinler İngilizce görünür.

![Dil bölümü](/guide/en/hub_settings_14_language.webp "Dil")
![Görünüm bölümü](/guide/en/hub_settings_15_theme.webp "Görünüm")

**Hakkında** bölümü sürümü ve kurulum paketindeki açık kaynaklı yazılımları gösterir.

![Hakkında bölümü](/guide/en/hub_settings_13_about.webp)
