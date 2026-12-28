---
description: "Neutrino Hub'a API anahtarlarınızı ve aboneliklerinizi bir kez eklersiniz. Her bilgisayardaki Claude Code, Codex ve OpenCode bunları kullanır, kullanımı ve maliyeti tek bir yerde görürsünüz."
---

# AI ağ geçidi

AI ağ geçidi, tüm AI araçlarının ortak kullandığı tek bir uç noktadır. API anahtarlarınızı ve AI aboneliklerinizi hub'a bir kez eklersiniz. Her bilgisayardaki AI araçları bunları kullanabilir. Kullanımı ve maliyeti de tek bir yerde görürsünüz.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.1.0" />

AI ağ geçidi hub ile birlikte kurulur ve hemen çalışır. Bir anahtar veya abonelik ekleyip araçları ağ geçidine bağladıktan sonra araçlar kendi anahtarlarını saklamaz. AI ağ geçidi yalnızca model kaynağını değiştirir, araç kurmaz; Claude Code gibi araçları kendiniz kurarsınız.

Hermes WebUI, Ayakaleaf, AstrBot ve SiYuan'ın da hesap formunda birer açma/kapama düğmesi vardır. Ayrıntılar için [Hub'a katılmış makineler](#hub-a-katılmıs-makineler) bölümüne bakın.

## API anahtarı ekleme

Anahtarı **Kimlik bilgileri** sayfasına kaydedersiniz. Ardından **AI** sayfasında bir sağlayıcı oluşturup bu anahtarı seçersiniz.

1. Panelin kenar çubuğunda **Kimlik bilgileri** sayfasını açın. **Token'lar** bölümünde **Token ekle** düğmesine tıklayın. **Ad** alanına bir ad girin, **Değer** alanına sağlayıcınızın verdiği anahtarı yapıştırın ve **Token'ı kaydet** düğmesine tıklayın. Kaydettikten sonra anahtar bir daha gösterilmez.

   ![Kimlik bilgileri sayfası, Token ekle düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_01_credentials.webp "Token ekle düğmesine tıklayın")
   ![Yeni token formu, Token'ı kaydet düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_02_token_form.webp "Doldurun ve Token'ı kaydet düğmesine tıklayın")

1. Kenar çubuğunda **AI** sayfasını açın. **Sağlayıcılar** bölümünde **Sağlayıcı ekle** düğmesine tıklayın.

   ![AI sayfası, Sağlayıcı ekle düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_03_page.webp)

1. Formun en üstünde **Satıcı** alanı bulunur. Listeden satıcınızı seçin, örneğin **DeepSeek**. Form **Ad**, **Base URL** ve **Model takma adları** alanlarını otomatik olarak doldurur.

   ![Satıcı listesi açık, DeepSeek satırı kırmızıyla işaretli](/guide/en/hub_ai_gateway_20_provider_vendor.webp "Satıcıyı seçin")

1. **API token'ı** alanında az önce kaydettiğiniz token'ı seçin ve **Sağlayıcıyı kaydet** düğmesine tıklayın.

   ![API token'ı seçim kutusu açık, az önce kaydedilen token kırmızıyla işaretli](/guide/en/hub_ai_gateway_04_provider_token.webp "Az önce kaydettiğiniz token'ı seçin")
   ![Doldurulmuş sağlayıcı formu, Sağlayıcıyı kaydet düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_05_provider_form.webp "Sağlayıcıyı kaydet düğmesine tıklayın")

1. Listeye yeni bir satır eklenir. Alttaki sarı uyarı, ağ geçidinin yeniden başlayacağını ve sürmekte olan isteklerin başarısız olacağını belirtir. Değişikliğin geçerli olması için **Sağlayıcıları uygula** düğmesine tıklayın.

   Birkaç saniye sonra sayfayı yenileyin. Sayfanın en üstündeki **Etkinlik** bölümü **çalışıyor** ve **yanıt veriyor** gösterir. Altındaki satırda, örneğin **11 model sunuluyor** satırında, **deepseek 2** göründüğünde anahtar eklenmiştir; toplam sayıya sahip olduğunuz diğer modeller de dâhildir.

   ![Sağlayıcı listesi ve sarı uyarı, Sağlayıcıları uygula düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_06_provider_list.webp "Sağlayıcıları uygula düğmesine tıklayın")
   ![Etkinlik bölümünde sunulan modeller satırı, deepseek 2 kırmızıyla işaretli](/guide/en/hub_ai_gateway_09_page_serving.webp "Model sayısından sonra deepseek 2")

**Satıcı** listesinde DeepSeek, Kimi, Zhipu GLM, Qwen, Doubao, MiniMax, OpenRouter, SiliconFlow, Mistral ve xAI bulunur. Bazı satıcıların Çin anakarası ve uluslararası olmak üzere iki adresi ya da ayrı bir Coding Plan'ı vardır.

Bu durumda formda **Plan ve bölge** alanı da görünür. Satın aldığınız seçeneği seçin; adres ve model adları buna göre değişir.

![Plan ve bölge listesi açık, API (Çin anakarası) satırı kırmızıyla işaretli](/guide/en/hub_ai_gateway_21_provider_endpoint.webp)

Satıcıların model adları hub sürümüyle birlikte güncellenir. Satıcı yeni bir model çıkardığında **Model takma adları** alanına kendiniz bir satır ekleyebilirsiniz. Listede olmayan bir satıcı için **Özel** seçeneğini seçin ve şu alanları kendiniz doldurun:

- **Tür**: Sağlayıcının sunduğu API. **Anthropic**, **OpenAI**, **Gemini** ya da **OpenAI uyumlu** seçeneklerinden biridir.
- **Base URL**: Sağlayıcının adresi. Resmi adres için boş bırakın.
- **Model takma adları**: Her satıra bir model adı yazın, en az bir tane. Boş bırakılırsa ağ geçidi hiçbir model sunmaz.

## Abonelik ekleme

Bir AI aboneliğiniz varsa hesabınızla bir kez oturum açarak kullanabilirsiniz. Anahtar gerekmez.

1. **AI** sayfasındaki **Hesaplar** bölümünde **Oturum aç** düğmesine tıklayın. Açılan iletişim kutusunda bir sağlayıcı seçin.

   ![AI sayfası, Hesaplar bölümündeki Oturum aç düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_18_accounts.webp "Oturum aç düğmesine tıklayın")
   ![Sağlayıcıları listeleyen abonelik oturum açma iletişim kutusu](/guide/en/hub_ai_gateway_08_sign_in.webp "Sağlayıcıyı seçin")

1. İletişim kutusunda bir adres görünür. **Kopyala** düğmesine tıklayın, adresi tarayıcıda açın, oturum açın ve onaylayın. İletişim kutusunda bir doğrulama kodu görünüyorsa kodu bu adreste girin.

1. Oturum açtıktan sonra tarayıcı sayfanın açılamadığını gösterebilir. Bu beklenen bir durumdur. Adres çubuğunun içeriğini kopyalayın, **Adres çubuğu veya kod** alanına yapıştırın ve **Oturum açmayı tamamla** düğmesine tıklayın. **Hesaplar** bölümünde yeni bir satır göründüğünde abonelik eklenmiştir.

   ![Claude ile oturum açma iletişim kutusu, adres ve giriş kutusu görünüyor](/guide/en/hub_ai_gateway_17_sign_in_step.webp)

## Hesap kotası

**Hesaplar** bölümünde pencere yeterince genişse her hesap bir satırdır, pencere dar olduğunda her hesap bir karttır. Her kota penceresi bir halka olarak çizilir. Halkanın ortasında kullanılan yüzde, altında pencere ve sıfırlanma zamanı yazar.

Satıcı bu hesap için kaç pencere listeliyorsa o kadar halka görünür. En yaygın olanlar **5 sa** ve **7 gün** pencereleridir; Kimi'nin ayrıca **Bu ay** penceresi vardır. Claude hesaplarında bir modelin kendi haftalık kotası da olabilir, örneğin **Fable 7 gün**. 5 saatlik sınırı olmayan planlarda **5 sa** halkası yoktur.

Pencerede henüz istek yoksa veya sıfırlanma zamanı geçtiyse halka 0 gösterir ve altında **başlamadı** yazar. Kullanım %80'e ulaştığında halka sarıya, kota dolduğunda kırmızıya döner. ChatGPT hesaplarında ayrıca plan ve bitiş tarihi görünür.

![Hesaplar bölümünde üç hesap ve kota halkaları, ilk hesabın Yenile düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_23_account_quota.webp)

Claude ve ChatGPT hesaplarının halkaları, hesabın kendi isteklerine göre güncellenir. Sağdaki **güncellendi:** sayıların ne kadar önceye ait olduğunu gösterir. **Yenile** düğmesine tıkladığınızda hub kotayı satıcıdan hemen okur. Kimi ve Antigravity hesaplarında halkalar yalnızca **Yenile** düğmesine tıkladıktan sonra görünür. xAI hesaplarında **Yenile** düğmesi ve halka yoktur.

Bir hesabın kotası dolduğunda durumunda **sınırlı, bitiş:** ve bir zaman görünür. Bu süre boyunca ağ geçidi diğer hesapları ve sağlayıcıları kullanır. Ayrıntılar için [Hizmet sırası](#hizmet-sırası) bölümüne bakın.

Bir hesabı bir süre kullanmak istemiyorsanız **Duraklat** düğmesine tıklayın. Ağ geçidi onu hemen kullanmayı bırakır ve durumunda **duraklatıldı** görünür. **Sürdür** düğmesine tıklayarak yeniden oturum açmadan kullanmaya devam edersiniz. **Sil** düğmesine tıkladıktan sonra bu hesabı yeniden kullanmak için yeniden oturum açmanız gerekir.

![Duraklatılmış bir hesap, Sürdür düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_24_account_paused.webp)

## Hizmet sırası

Bir araç bir model istediğinde ağ geçidi önce bu modeli sunan hesapları ve makinelerdeki Ollama'yı sırayla kullanır. Bunların tümü sınırlıysa ya da hiçbirinde bu model yoksa ağ geçidi **Sağlayıcılar** listesindeki API anahtarlarını yukarıdan aşağıya kullanır. Bir sağlayıcı çok fazla istek, zaman aşımı, ret ya da sunucu hatası döndürürse ağ geçidi aynı isteği bir sonrakine gönderir. Bunu en fazla 3 kez daha yineler.

![Sağlayıcı listesi, üstteki ipucu önce hesapların kullanıldığını belirtiyor, satır başındaki sürükleme tutamacı kırmızıyla işaretli](/guide/en/hub_ai_gateway_22_providers_order.webp)

Sağlayıcıların sırasını değiştirmek için satırı başından sürükleyin. Her satırdaki düğmeyle bir sağlayıcıyı geçici olarak devre dışı bırakabilirsiniz. Her değişiklikten sonra **Sağlayıcıları uygula** düğmesine tıklayın.

Ağ geçidi başarısız olan bir hesabı ya da sağlayıcıyı yeniden kullanmadan önce bir süre bekletir:

| Satıcının yanıtı                                | Bekletme süresi                                                                                                                                     |
| ----------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| Çok fazla istek (429)                           | Yanıtta bir bekleme süresi yazıyorsa o süre, en az 10 saniye. Yazmıyorsa 1 saniye, art arda her başarısızlıkta iki katına çıkar, en fazla 30 dakika |
| Claude veya ChatGPT hesabının kotası doldu      | O kota penceresi sıfırlanana kadar                                                                                                                  |
| Sunucu hatası (5xx) veya zaman aşımı            | 1 dakika                                                                                                                                            |
| Geçersiz anahtar, yetersiz bakiye, erişim reddi | 30 dakika                                                                                                                                           |
| Böyle bir model yok (404)                       | 12 saat                                                                                                                                             |

## Makinelerdeki Ollama

[Ollama](/tr/deploy/ollama) kurulu bir makine çevrimiçiyse hub o makinenin Ollama'sını AI ağ geçidine otomatik olarak ekler. Bunun için Ollama'nın çalışması ve en az bir modeli olması gerekir; anahtar eklemeniz gerekmez.

Bu durumda **AI** sayfasındaki sağlayıcı listesinde **Ollama, makine: my-computer** adlı bir satır görünür. Bu satır yalnızca görüntülenebilir. Bu satırdaki **Yönet** düğmesine tıkladığınızda o makinedeki Ollama'nın model listesi açılır.

![AI sayfasının sağlayıcı listesi, Ollama, makine: my-computer satırı kırmızıyla işaretli](/guide/en/hub_ai_gateway_30_ollama_row.webp)

Bu modellerin ağ geçidindeki adları Ollama'daki adlarıyla aynıdır, önlerine makine adı eklenmez. İki makinede aynı adlı bir model varsa ağ geçidi bu iki makineyi sırayla kullanır. Hub, yalnızca vektör üretebilen ve sohbet edemeyen gömme (embedding) modellerini ağ geçidine eklemez. Makine çevrimdışıyken, Ollama durdurulmuş ya da kaldırılmışken ve Ollama'da hiç model yokken bu satır kaybolur. Ağ geçidi o sırada bu modelleri sunmaz.

## Araçları AI ağ geçidine bağlama

Ayar yöntemi, bu bilgisayarda kurulu programlara bağlıdır.

### Yalnızca istemcinin kurulu olduğu bilgisayarlar

Bu tür bir bilgisayarda düğmeyi istemci penceresinde açarsınız.

1. İstemcide **AI** sayfasını açın ve **AI araçları bu ağ geçidini kullanır** düğmesini açın. Düğme yeşile döner ve satırda **Araçlar hub'ı gösteriyor** yazar.

   Bundan sonra **Yapılandır** içinde açık olan araçlar ağ geçidine bağlanır. Başlangıçta açık olanlar Claude Code, Codex, Gemini CLI ve OpenCode'dur.

   Araçların ağ geçidine bağlanabilmesi için istemcinin çalışır durumda kalması gerekir. Düğmeyi kapattığınızda araçlar kendi ayarlarına döner.

   ![İstemcinin AI sayfası, AI araçları bu ağ geçidini kullanır kırmızıyla işaretli](/guide/en/access_desktop_05_ai.webp "AI araçları bu ağ geçidini kullanır düğmesini açın")
   ![Düğme açık, Yapılandır düğmesi kırmızıyla işaretli](/guide/en/access_desktop_06_ai_on.webp "Düğme yeşile döner")

1. İsterseniz başka araçlar kullanmak veya modelleri seçmek için **Yapılandır** düğmesine tıklayın. İletişim kutusunda her araç bir satırdır. Bir satırın düğmesini açtığınızda o araç ağ geçidini kullanır. Ardından onun için bir model seçin ve **Kaydet** düğmesine tıklayın.

   ![AI araçları yapılandırma iletişim kutusu](/guide/en/access_desktop_07_ai_config.webp)

Telefon uygulamalarında **AI** sayfası yoktur.

### Hub'a katılmış makineler

Bu tür bir makinede her hesabı makinenin sayfasında ayrı ayarlarsınız. Her aracın kendi açma/kapama düğmesi vardır.

1. Panelin kenar çubuğunun alt kısmında makinenin adını seçin. **Kullanılabilir hesaplar** listesinde hesabın satırındaki **Düzenle** düğmesine tıklayın.

   ![Makine sayfası, hesap satırındaki Düzenle düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_19_account_edit.webp)

1. Formdaki **AI araçları hub'ın ağ geçidini kullanır** bölümünde, ağ geçidini kullanmasını istediğiniz aracın satırındaki düğmeyi açın. İsterseniz bu satırdaki seçim kutusundan bir model seçin. Seçim kutusu **Ağ geçidi varsayılanı** olarak kalırsa araç [varsayılan modeli](#varsayılan-model) kullanır.

   ![Hesap formu, AI araçları hub'ın ağ geçidini kullanır anahtarı kırmızıyla işaretli](/guide/en/hub_ai_gateway_13_account_switch.webp "Anahtarı açın")
   ![Model seçim kutusu açık, bir model kırmızıyla işaretli](/guide/en/hub_ai_gateway_14_account_model.webp "Model seçin")

1. **Kaydet** düğmesine tıklayın. Hesabın satırında **Hub'ın AI ağ geçidini kullanıyor** göründüğünde ayar geçerli olmuştur.

**AI araçları hub'ın ağ geçidini kullanır** bölümünün iki sekmesi vardır. **Kodlama ajanı** sekmesi Claude Code, Codex, Gemini CLI ve OpenCode gibi kodlama araçlarını listeler. **Diğer uygulamalar** sekmesi bu hesabın SiYuan'ını ve varsayılan hesapta kuruluysa Hermes WebUI, Ayakaleaf ve AstrBot'u listeler.

**Tümü açık** ve **Tümü kapalı** açık sekmedeki tüm satırları tek seferde değiştirir.

CloudCLI ve Codeg içindeki Claude Code ve Codex, formdaki Claude Code ve Codex satırlarını izler. VS Code, VSCodium ve code-server terminallerinde açılan araçlar da kendi satırlarını izler. OpenIDEA içinde çalışan Claude Code ve Codex de Claude Code ve Codex satırlarını izler.

Hermes WebUI, Ayakaleaf ve AstrBot'un her makinede yalnızca bir kopyası vardır. Her biri varsayılan hesabın **Diğer uygulamalar** sekmesindeki kendi satırını izler. Ağ geçidinde henüz kullanılabilir model yoksa kapalı düğmeler açılamaz. Bir satırı kapattığınızda, hesabı kaldırdığınızda veya makine hub'dan ayrıldığında araçlar kendi ayarlarına döner.

Bu bilgisayar hub'a da katıldıysa istemcideki düğme gri görünür. Bu durumda araçları paneldeki bu hesabın formunda ayarlayın.

## Varsayılan model

Varsayılan model, model seçilmediğinde kullanılan modeldir. AI araçları, Ayakaleaf, Hermes WebUI, AstrBot ve SiYuan bu modeli kullanır. **AI** sayfasındaki **Erişim** bölümünde **Varsayılan model** listesinden bir model seçin ve **Erişim ayarlarını uygula** düğmesine tıklayın. Model seçilmezse hub, ağ geçidinin sunduğu modellerden adına göre ilk sıradakini kullanır.

## Modeller

**AI** sayfasındaki **Modeller** bölümü ağ geçidinin sunduğu her modeli listeler: önce bulut modelleri, sonra Ollama modelleri. Her modelde **Kaynak**, **Bağlam** ve **Etkinlik** bölümünde seçilen zaman aralığına ait **İstekler**, **Token**, **Gerçek maliyet** ve **Eşdeğer maliyet** görünür. Kaynak, bu modeli sunan hesaplar ve sağlayıcılardır. İki maliyetin nasıl hesaplandığı için [Kullanımı ve maliyeti görme](#kullanımı-ve-maliyeti-gorme) bölümüne bakın.

Pencere yeterince genişse her model bir satırdır, pencere dar olduğunda her model bir karttır. Her modelin **Yapılandır** ve **Ayrıntılar** düğmeleri vardır; Ollama modellerinde yalnızca **Ayrıntılar** bulunur.

![AI sayfasının Modeller bölümü, ilk modelin Yapılandır düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_40_models.webp)

### Bağlam uzunluğu

Bağlam uzunluğu, bir modelin tek bir istekte işleyebileceği en fazla token sayısıdır; istem, konuşma ve yanıt buna dâhildir. Hub, ağ geçidinin sunduğu her model için bir uzunluk hesaplar. Bu uzunluğu OpenCode, Codex ve Claude Code'a, ayrıca Hermes WebUI, SiYuan ve AstrBot'a yazar.

Bu araçlar, konuşma bu uzunluğu aşmadan önce konuşmayı sıkıştırır. Claude Code'un kullandığı modelin adı `claude-` ile başlıyorsa hub uzunluk yazmaz. Ayakaleaf uzunluk kullanmaz.

Bulut modellerinin uzunluğu varsayılan olarak hub'ın kendi model tablosundan, tabloda yoksa ağ geçidinin model kataloğundan alınır. İkisinde de yoksa 200000 olur. Uzunluk plana göre değişebilir; tabloda en küçük planın uzunluğu yazar.

Ollama modellerinin uzunluğu, **ayar** ile **model üst sınırı** değerlerinden küçük olanıdır. Aynı model birkaç makinede varsa en küçüğü alınır, çevrimdışı makineler de hesaba katılır. Bu değeri o makinenin Ollama sekmesinde değiştirirsiniz. Ayrıntılar için [Ollama](/tr/deploy/ollama#ayarlar) sayfasına bakın.

Hermes WebUI, bağlam uzunluğu 64000'den küçük modelleri kullanamaz. Böyle bir model seçtiğinizde Hermes mesajın gönderilmediğini bildirir.

### Fiyatlar

Fiyat, bir milyon token başına maliyettir ve giriş ile çıkış için ayrıdır. Hub fiyatları models.dev'den alır, her gün bir kez okur ve yerel olarak saklar. Kurulum paketinde de bir kopyası bulunur, bu yüzden ağ bağlantısı olmadan da fiyatlar vardır.

Fiyatlar, sağlayıcının Base URL'sine göre satıcıyla eşleştirilir. Bu yüzden **Özel** sağlayıcıların fiyatı yoktur ve **fiyat yok** gösterilir. Fiyatı **Yapılandır** içinde kendiniz girebilirsiniz. Ollama modelleri ücretsizdir ve fiyatları yoktur.

models.dev'deki tüm fiyatlar ABD dolarıdır. models.dev, Çin anakarasındaki satıcıların yuan fiyatlarını kendi kuruyla dolara çevirir. Yuan ile ödüyorsanız **Yapılandır** içinde **Para birimi** alanını **CNY** olarak değiştirin ve satıcının sayfasındaki fiyatı girin.

### Bir modeli değiştirme

1. Modelin satırında **Yapılandır** düğmesine tıklayın.
1. İletişim kutusunda **Bağlam uzunluğu (token)** değerini 4096 ile 10000000 arasında değiştirebilirsiniz. Altında **Giriş fiyatı**, **Çıkış fiyatı** ve **Para birimi** bulunur; fiyat birimi milyon token başınadır.

   Bağlam uzunluğunu değiştirdiğinizde yanında **Sıfırla:** ve varsayılan uzunluk görünür. Fiyatları değiştirdiğinizde altlarında **Sıfırla:** ve varsayılan iki fiyatın yazdığı bir satır görünür. **Sıfırla:** düğmesine tıklamak varsayılan değeri geri getirir.

1. **Kaydet** düğmesine tıklayın. Yeni fiyat bir sonraki istekten itibaren uygulanır, daha önce hesaplanmış maliyetler değişmez. Makinelerdeki AI araçları yeni uzunluğu bir sonraki açılışta kullanır. Çalışmakta olan araçlar önceki uzunluğu kullanmaya devam eder.

   ![Yapılandırma iletişim kutusu, bağlam uzunluğu ve iki fiyat, Kaydet düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_41_model_configure.webp)

### Bir modelin ayrıntıları

Bir modelin **Ayrıntılar** düğmesine tıklayın. İletişim kutusunun üstünde büyük yazıyla bu modelin **İstekler**, **Token**, **Gerçek maliyet** ve **Eşdeğer maliyet** değerleri görünür. Bu değerler **Etkinlik** bölümünde seçilen zaman aralığına aittir. Altında her kaynak için kendi dört değerini gösteren küçük bir kutu bulunur; bulut kaynakları ayrıca giriş ve çıkış fiyatlarını gösterir.

Ollama modellerinin ayrıntılarında her makine için küçük bir kutu bulunur ve **ayar** ile **model üst sınırı** değerlerini gösterir. Model uzunluğuna eşit olan değer parlak görünür. Makine adına tıkladığınızda o makinenin Ollama sekmesi açılır.

![Bir modelin ayrıntılar iletişim kutusu, üstte toplam kullanım, altta her kaynak](/guide/en/hub_ai_gateway_43_model_details.webp)

## Diğer araçlar için anahtar oluşturma

Bazı araçlarda adresi ve anahtarı elle girmeniz gerekir. Bunlar için ayrı bir anahtar oluşturabilirsiniz. Bu anahtar, hub'ın çalıştığı bilgisayardaki araçlar veya bu bilgisayara SSH port yönlendirmesiyle bağlanan araçlar içindir.

Ağ geçidi yerel ağa açık değildir, bu yüzden adres `http://127.0.0.1:<port>` olur. `<port>` yerine **Ağ geçidi portu** bölümündeki numara gelir.

1. **AI** sayfasındaki **Erişim** bölümünde **Anahtar oluştur** düğmesine tıklayın. **Uç nokta**, araca girilecek adrestir.

   ![Erişim bölümü, Anahtar oluştur düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_10_access.webp)

1. Bir ad girin ve **Oluştur** düğmesine tıklayın. Ardından **Anahtarı kopyala** düğmesine tıklayın ve anahtarı **Uç nokta** ile birlikte araca girin. Bu ekran kapandıktan sonra tam anahtar bir daha gösterilmez.

   ![Ad girilmiş, Oluştur düğmesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_11_key_name.webp "Ad girin ve Oluştur düğmesine tıklayın")
   ![Yeni oluşturulan anahtar](/guide/en/hub_ai_gateway_12_key_once.webp "Anahtarı kopyala düğmesine tıklayın")

Bu anahtarı artık kullanmıyorsanız satırındaki çöp kutusu simgesine tıklayın ve açılan iletişim kutusunda **İptal et** düğmesine tıklayın. Bu anahtarı kullanan araçların ağ geçidiyle bağlantısı hemen kesilir.

![Anahtarın satırı, iptal simgesi kırmızıyla işaretli](/guide/en/hub_ai_gateway_15_key_row.webp "Çöp kutusu simgesine tıklayın")
![İptal onay iletişim kutusu](/guide/en/hub_ai_gateway_16_revoke.webp "İptal et düğmesine tıklayın")

Bir istemcinin ağ geçidini kullanmasını istemiyorsanız **İstemciler** sayfasında onun **AI ağ geçidi** iznini kapatın. Adımlar için [İstemciler](/tr/hub/clients) sayfasına bakın.

## Kullanımı ve maliyeti görme

**AI** sayfasının en üstündeki **Etkinlik** bölümü **bugünkü istekler**, **bugünkü token**, **bugünkü gerçek maliyet** ve **bugünkü eşdeğer maliyet** değerlerini gösterir. **Günlük** düğmesine tıklayarak ağ geçidinin günlüğünü görebilirsiniz.

![Etkinlik bölümü, bugünkü iki maliyet ve altındaki kullanım tablosu](/guide/en/hub_ai_gateway_07_activity.webp)

Alttaki kullanım tablosunda zaman aralığını **Gün**, **Hafta**, **Ay** ve **Yıl** ile, görünümü de **Sağlayıcılar**, **Anahtarlar** ya da **Modeller** ile değiştirebilirsiniz. Her görünümün son iki sütunu **Gerçek maliyet** ve **Eşdeğer maliyet** sütunlarıdır.

![Kullanım tablosu Modeller görünümünde, Gerçek maliyet ve Eşdeğer maliyet sütunları kırmızıyla işaretli](/guide/en/hub_ai_gateway_45_usage_models.webp)

Maliyet, her isteğin gerçekte kullandığı token'lara ve o anki fiyata göre hesaplanır; önbellek okuma ve yazma da kendi fiyatlarıyla hesaplanır. **Gerçek maliyet**, API anahtarlarınızın harcadığı paradır. **Eşdeğer maliyet**, tüm istekler API fiyatıyla hesaplansaydı harcanacak paradır. Maliyetler şöyle gösterilir:

- Abonelik hesapları ve Coding Plan'ların ücreti zaten ödenmiştir. Bunların istekleri yalnızca eşdeğer maliyete eklenir, gerçek maliyet 0 olarak kaydedilir, örneğin **$0**.
- Yuan ve dolar ayrı gösterilir ve birbirine çevrilmez, örneğin **$3.10 + ¥12.40**.
- Fiyatı bulunamayan istekler **fiyat yok** gösterir, 0 sayılmaz.
- Makinelerdeki Ollama ücretsizdir ve maliyeti yoktur.

[Pano](/tr/hub/dashboard) sayfasındaki **AI kullanımı** bölümü de istekleri ve token'ları gösterir. Orada tek bir anahtarı ayrıca görebilirsiniz.
