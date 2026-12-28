---
description: "Neutrino Hub; kurulum, dışarıdan eve erişim, uygulamalar, AI ağ geçidi ve paylaşım hakkındaki sık sorulan soruları konularına göre yanıtlar."
---

# Sık sorulan sorular

Sorular konularına göre gruplanmıştır. Her yanıt, ayrıntıları veren sayfaya bağlantı içerir.

## Diğer araçlardan farkı

### Claude'un kendi uzaktan erişiminden ve ajan toplayıcı araçlardan farkı

Claude'un kendi uzaktan erişimi yalnızca Claude'u kapsar. Neutrino Hub; Claude Code, Codex ve OpenCode'u, ayrıca CloudCLI ve Codeg gibi harness'leri kendi bilgisayarınıza kurar. Anahtarları tek bir AI ağ geçidi yönetir ve telefonunuz hepsini açar. Claude'un kendi uzaktan erişimi Anthropic'in bir özelliğidir; Neutrino Hub onu kurmaz ve yönetmez.

### 1Panel ve BT Panel'den farkı

1Panel ve BT Panel, Linux sunucularındaki web sitelerini ve veritabanlarını yönetir. Neutrino Hub ise Windows, macOS ve Linux bilgisayarlarınızdaki iş yazılımlarını yönetir. 11 dış erişim yolu da sunar: NetBird, EasyTier, Tailscale, kendi frp sunucunuz, SakuraFrp, OpenFrp, ChmlFrp, SSH rölesi, Doğrudan, DDNS ve Cloudflare Tunnel. Ayrıntılı karşılaştırma için [Diğer araçlarla karşılaştırma](/tr/compare) sayfasına bakın.

## AI araçları

### AI ağ geçidinin kullanımı ve gerekenler

API anahtarınızı veya abonelik hesabınızı hub'a bir kez eklersiniz. Her bilgisayardaki AI araçları onu kullanabilir. Bilgisayarlarınızdaki yerel Ollama modelleri de kullanılabilir. Adımlar için [AI ağ geçidi](/tr/hub/ai_gateway) sayfasına bakın.

### Yeni AI araçlarının eklenme süresi

[GitHub Issues](https://github.com/iffiX/neutrino/issues) üzerinden bir istek açın. Yeni araç genellikle 3 ile 5 gün içinde eklenir.

## Hazırlık

### Çin anakarasında yavaş indirme

Çin sürümünü kurun. Komut için [Hub'ı kurma](/tr/hub/install) sayfasına bakın. Her uygulamanın birden çok indirme kaynağı vardır ve hub en hızlısını seçer.

### Sunucu ve alan adı ihtiyacı

Sunucu veya alan adı satın almanız gerekmez, çünkü hub zaten sahip olduğunuz bir bilgisayara kurulur. Aynı yerel ağdaysanız başka bir hazırlık gerekmez. Aynı yerel ağda değilseniz bir dış erişim yolu açmanız gerekir; bunların bazıları ücretsizdir. Ayrıntılar için [Dış erişim yolu seçme](/tr/access/ways_in) sayfasına bakın.

### Bilgisayarın açık kalması

Hub'ın çalıştığı bilgisayar sürekli açık kalmalıdır. Kapalıyken telefonlar ve paylaşım bağlantıları bağlanamaz. Aynı yerel ağdaki diğer makineleri panelden uyandırabilirsiniz. Ayrıntılar için [Ajanlar](/tr/hub/agents) sayfasına bakın.

### Desteklenen telefon sistemleri

Telefon uygulaması Android 8.0 ve üzerini, iOS 16 ve üzerini destekler. iPhone'da uygulamayı kendiniz imzalayıp kurarsınız. Adımlar için [iOS uygulaması](/tr/access/ios) sayfasına bakın.

### Ziyaretçilerin kurması gerekenler

Ziyaretçilerin hiçbir yazılım kurması gerekmez. Paylaşım bağlantısını tarayıcıda açarak uygulamayı kullanırlar. Ayrıntılar için [Uygulama paylaşımı](/tr/share/web_share) sayfasına bakın.

## Güvenlik ve açık kaynak

### Güvenlik ve kayıt

Neutrino Hub kayıt gerektirmez. Katılma ve paylaşım bağlantılarını siz panelde oluşturursunuz ve yalnızca bu bağlantılardan birine sahip olan kişiler erişebilir. Tüm bağlantılar hub'ın tek bir portuna gelir ve cihazlarla hub arasındaki içerik şifrelidir. Ayrıntılar için [Güvenlik modeli](/tr/share/security) sayfasına bakın.

### Neutrino Hub'ın verilerinizi görmesi

Neutrino Hub herkese açık bir sunucu işletmez. Cihazlar ve ziyaretçiler yalnızca sizin hub'ınıza bağlanır. Paylaşım sitesi share.neutrinohub.net yalnızca statik sayfalar sunar. Hub'ın hangi dış adreslere bağlandığını görmek için [Veriler ve dış bağlantılar](/tr/hub/what_it_holds) sayfasına bakın.

### Ücret ve lisans

Neutrino Hub açık kaynaklı ve ücretsizdir. Hub, ajan ve masaüstü istemcisi MIT lisansını, Android ve iOS uygulamaları AGPL-3.0 lisansını kullanır. Üçüncü taraf yolların ücretini her sağlayıcı kendisi belirler.
