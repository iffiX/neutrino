---
description: "Neutrino Hub, panelin her menüsünü ve ona karşılık gelen kılavuz sayfasını bu tabloda listeler."
---

# Panel menüsü haritası

Panel menüsü haritası, paneldeki her menü adını ilgili kılavuz sayfasıyla eşleştiren tablodur.

Panelin solundaki kenar çubuğu iki gruptan oluşur. **Hub** grubunda sabit sayfalar, **Ajanlar** grubunda hub'a katılmış her makine bulunur.

## Hub grubu

Her resimde menünün kenar çubuğundaki yeri kırmızı bir çerçeveyle işaretlidir.

| Menü                 | İngilizce arayüz | İçerik                                                                                                                 | Kılavuz sayfası                                                          | Resim                                                                                                                                 |
| -------------------- | ---------------- | ---------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------- |
| **Pano**             | Dashboard        | Anlık aktarım hızı ve ajan sayıları                                                                                    | [Pano](/tr/hub/dashboard)                                                | ![Pano sayfası, kenar çubuğunda Pano kırmızıyla işaretli](/guide/en/reference_panel_menu_01_dashboard.webp)                           |
| **Ağ**               | Network          | Mod, erişim kapsamı, panel portu ve bağlantı portu                                                                     | [Ağ modları: sunucu, yönlendirici, yan ağ geçidi](/tr/hub/network)       | ![Ağ sayfası, kenar çubuğunda Ağ kırmızıyla işaretli](/guide/en/reference_panel_menu_02_network.webp)                                 |
| **Dış erişim**       | Access           | 11 yol; **Dış erişim ekle** ile eklenir, her biri bir kart olur                                                        | [Dış erişim yolu seçme](/tr/access/ways_in)                              | ![Dış erişim sayfası, kenar çubuğunda Dış erişim kırmızıyla işaretli](/guide/en/reference_panel_menu_03_overlay.webp)                 |
| **Proxy**            | Proxy            | Çıkışlar, ayrık yönlendirme ve DNS                                                                                     | [Proxy](/tr/hub/proxy)                                                   | ![Proxy sayfası, kenar çubuğunda Proxy kırmızıyla işaretli](/guide/en/reference_panel_menu_04_proxy.webp)                             |
| **AI**               | AI               | Tüm AI araçlarının ortak kullandığı uç nokta, sağlayıcılar ve kullanım                                                 | [AI ağ geçidi](/tr/hub/ai_gateway)                                       | ![AI sayfası, kenar çubuğunda AI kırmızıyla işaretli](/guide/en/reference_panel_menu_05_ai.webp)                                      |
| **Ajanlar**          | Agents           | Her satırda bir makine; sağ üstte **Bağlantıyla ekle** ve **SSH ile ekle**                                             | [Ajanlar](/tr/hub/agents)                                                | ![Ajanlar sayfası, kenar çubuğunda Ajanlar kırmızıyla işaretli](/guide/en/reference_panel_menu_06_agents.webp)                        |
| **İstemciler**       | Clients          | Üstte **İstemciler** paneli, altta **Uygulama paylaşımları** paneli                                                    | [İstemciler](/tr/hub/clients), [Uygulama paylaşımı](/tr/share/web_share) | ![İstemciler sayfası, kenar çubuğunda İstemciler kırmızıyla işaretli](/guide/en/reference_panel_menu_07_clients.webp)                 |
| **Hizmetler**        | Services         | Beş bölüm: **Uygulamalar**, **AI**, **Dosyalar**, **Terminaller**, **Uzak masaüstleri**; sağ üstte **Uygulama bildir** | [Mevcut hizmetleri ekleme](/tr/deploy/services)                          | ![Hizmetler sayfası, kenar çubuğunda Hizmetler kırmızıyla işaretli](/guide/en/reference_panel_menu_08_services.webp)                  |
| **Kimlik bilgileri** | Credentials      | **SSH anahtarları**, **Giriş bilgileri**, **Token'lar** ve **Hub tarafından oluşturulanlar**                           | [Veriler ve dış bağlantılar](/tr/hub/what_it_holds)                      | ![Kimlik bilgileri sayfası, kenar çubuğunda Kimlik bilgileri kırmızıyla işaretli](/guide/en/reference_panel_menu_09_credentials.webp) |
| **Ayarlar**          | Settings         | Parola, yedek ve sürümler                                                                                              | [Ayarlar: yedek, güncelleme, parola](/tr/hub/settings)                   | ![Ayarlar sayfası, kenar çubuğunda Ayarlar kırmızıyla işaretli](/guide/en/reference_panel_menu_10_settings.webp)                      |

## Ajanlar grubu

Hub'a katılmış her makine bu grupta adıyla bir öğe olarak görünür. Bir öğeye tıklayınca o makinenin sayfası açılır. Uygulamaları bu sayfadan kurarsınız. Adımlar [Bir makineye uygulama kurma](/tr/deploy/on_a_machine) sayfasındadır.

![Bir makinenin sayfası, kenar çubuğunda my-computer kırmızıyla işaretli](/guide/en/reference_panel_menu_11_machine.webp)

Bu sayfada yukarıdan aşağıya şu bölümler bulunur: **İzleme**, **Modüller** ve **Ajanın kendisi**.

| Bölüm              | İçerik                                                                       |
| ------------------ | ---------------------------------------------------------------------------- |
| **İzleme**         | Çalışma süresi, yük, disk, sıcaklık, CPU ve bellek grafikleri, işlem tablosu |
| **Modüller**       | **Kullanılabilir hesaplar**, **Modül yapılandırması**                        |
| **Ajanın kendisi** | Sürüm, **Ajanı güncelle**, **Yeniden kur**                                   |

## Modül yapılandırmasındaki sekmeler

**Modül yapılandırması** bölümünün solundaki her satır bir uygulamadır; bir satıra tıklayınca o uygulamanın sekmesi açılır. Sekme başlığından sonraki iki küçük etiket kaynağı ve türü gösterir; anlamları [Uygulama kaynakları ve türleri](/tr/deploy/app_kinds) sayfasındadır. Sekmeler ve ilgili kılavuz sayfaları sonraki tablonun sırasıyla dizilir:

| Sekme                   | Kılavuz sayfası                                      |
| ----------------------- | ---------------------------------------------------- |
| **Terminal**            | [Terminal](/tr/deploy/terminal)                      |
| **SSH sunucusu**        | [SSH](/tr/deploy/ssh)                                |
| **Uzak masaüstü**       | [Uzak masaüstü](/tr/deploy/remote_desktop)           |
| **Dosya paylaşımı**     | [Dosya paylaşımı](/tr/deploy/file_share)             |
| **Gitea**               | [Gitea](/tr/deploy/gitea)                            |
| **Ollama**              | [Ollama](/tr/deploy/ollama)                          |
| **ComfyUI**             | [ComfyUI](/tr/deploy/comfyui)                        |
| **VS Code**             | [VS Code](/tr/deploy/vscode)                         |
| **VSCodium**            | [VSCodium](/tr/deploy/vs_codium)                     |
| **Grok Build Masaüstü** | [Grok Build Masaüstü](/tr/deploy/grok_build_desktop) |
| **ZCode**               | [ZCode](/tr/deploy/zcode)                            |
| **OpenIDEA**            | [OpenIDEA](/tr/deploy/openidea)                      |
| **CloudCLI**            | [CloudCLI](/tr/deploy/cloudcli)                      |
| **Codeg**               | [Codeg](/tr/deploy/codeg)                            |
| **DeepSeek Harness**    | [DeepSeek Harness](/tr/deploy/dsh)                   |
| **CodeBuddy Code**      | [CodeBuddy Code](/tr/deploy/codebuddy_code)          |
| **Kimi Code**           | [Kimi Code](/tr/deploy/kimi_code)                    |
| **Claude Code**         | [Claude Code](/tr/deploy/claude_code)                |
| **Codex**               | [Codex](/tr/deploy/codex)                            |
| **OpenCode**            | [OpenCode](/tr/deploy/opencode)                      |
| **Grok Build**          | [Grok Build](/tr/deploy/grok_build)                  |
| **MiniMax Code**        | [MiniMax Code](/tr/deploy/minimax_code)              |
| **Qoder CLI**           | [Qoder CLI](/tr/deploy/qoder_cli)                    |
| **Copilot CLI**         | [Copilot CLI](/tr/deploy/copilot_cli)                |
| **Gemini CLI**          | [Gemini CLI](/tr/deploy/gemini_cli)                  |
| **pi**                  | [pi](/tr/deploy/pi)                                  |
| **Antigravity CLI**     | [Antigravity CLI](/tr/deploy/agy)                    |
| **SiYuan**              | [SiYuan](/tr/deploy/siyuan)                          |
| **Konteynerler**        | [Konteynerler](/tr/deploy/containers)                |
| **Hermes WebUI**        | [Hermes WebUI](/tr/deploy/hermes_webui)              |
| **Ayakaleaf**           | [Ayakaleaf](/tr/deploy/ayakaleaf)                    |
| **AstrBot**             | [AstrBot](/tr/deploy/astrbot)                        |

## Dış erişim kartları

**Dış erişim** sayfasındaki kartların kılavuz sayfaları şunlardır:

| Kart                   | Kılavuz sayfası                            |
| ---------------------- | ------------------------------------------ |
| **NetBird**            | [NetBird](/tr/access/netbird)              |
| **EasyTier**           | [EasyTier](/tr/access/easytier)            |
| **Tailscale**          | [Tailscale](/tr/access/tailscale)          |
| **Kendi frp sunucusu** | [Kendi frp sunucusu](/tr/access/frps)      |
| **SakuraFrp**          | [SakuraFrp](/tr/access/sakurafrp)          |
| **OpenFrp**            | [OpenFrp](/tr/access/openfrp)              |
| **ChmlFrp**            | [ChmlFrp](/tr/access/chmlfrp)              |
| **SSH rölesi**         | [SSH rölesi](/tr/access/vps)               |
| **Doğrudan**           | [Doğrudan](/tr/access/direct)              |
| **DDNS**               | [DDNS](/tr/access/ddns)                    |
| **Cloudflare Tunnel**  | [Cloudflare Tunnel](/tr/access/cloudflare) |

## Dar ekranlar ve eski adlar

Telefon tarayıcısı gibi dar ve dikey ekranlarda kenar çubuğu, alt kısımda bir sıra simgeye dönüşür. Bu sırada yalnızca **Hub** grubunun sayfaları bulunur. Bir makinenin sayfasını açmak için önce **Ajanlar** simgesine dokunun.

![Telefon genişliğindeki panel, alttaki simge sırası kırmızıyla işaretli](/guide/en/reference_panel_menu_12_phone.webp)

0.5 sürümünü kullandıysanız: **Cihazlar** sayfasının yeni adı **Ajanlar**. **Terminaller**, **Dosyalar** ve **Modüller** sayfaları kaldırıldı. İçerikleri her makinenin sayfasındadır.

Kenar çubuğunun altındaki **Oturumu kapat** düğmesi oturumunuzu kapatır ve hiçbir sayfa açmaz.
