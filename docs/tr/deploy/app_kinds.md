---
description: "Neutrino Hub her uygulamayı kaynağı, türü ve özellikleriyle işaretler: onu kimin kurup güncellediğini, kaç kopyanın çalıştığını ve onu nerede kullandığınızı."
---

# Uygulama kaynakları ve türleri

Bir uygulamanın kaynağı, türü ve özellikleri, panelin her modül sekmesinde gösterdiği küçük etiketlerdir. Kaynak, yazılımı kimin kurduğunu, yükselttiğini ve kaldırdığını belirtir. Tür, kaç kopyanın hangi hesapla çalıştığını belirtir. Özellikler, uygulamayı nerede kullandığınızı belirtir.

<Facts systems="Linux,Windows,macOS" editions="国际版,国内版" since="0.6.0" />

Makine sayfasında **Modül yapılandırması** alanından bir modül seçin. Etiketler sekme başlığından sonra, çalışma durumundan önce görünür. Sonraki resimde **Terminal**, **Yerleşik** ve **Hesap hizmeti** etiketlerini gösterir. Terminal'in özellik etiketi yoktur.

![Makine sayfasının Modül yapılandırması alanı, Terminal sekmesinin başlığından sonra iki küçük etiket](/guide/en/deploy_app_kinds_00_page.webp "Modül yapılandırması")
![Terminal sekmesinin başlığı, Yerleşik kırmızıyla çerçeveli, ardından Hesap hizmeti ve çalışma durumu](/guide/en/deploy_app_kinds_01_chips.webp "Kaynak ve tür")

**Modül yapılandırması** alanındaki modüller şu sırayla görünür. İlk sırada Terminal, SSH sunucusu, Uzak masaüstü, Dosya paylaşımı, Gitea, Ollama ve ComfyUI gelir. Ardından düzenleyiciler gelir: VS Code, VSCodium, code-server, Grok Build Masaüstü, ZCode ve OpenIDEA.

Onları CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code ve Kimi Code izler. Sonra komut satırı programları gelir: Claude Code, Codex, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi ve Antigravity CLI. En sonda SiYuan, Konteynerler, Hermes WebUI, Ayakaleaf ve AstrBot bulunur.

## Kaynak

| Kaynak         | Anlamı                                                                                                                                 | Modüller                                                                                                                                                                                                                                                                                                              |
| -------------- | -------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Yerleşik**   | Ajanla birlikte kurulur ve onu ajan yönetir                                                                                            | Terminal, SSH sunucusu, Uzak masaüstü                                                                                                                                                                                                                                                                                 |
| **Sistem**     | İşletim sistemi yönetir: Paket yöneticisiyle kurulur ya da sistemin kendi hizmetidir. Önceden kendinizin kurduğu yazılım da buna girer | Dosya paylaşımı; Linux'ta Konteynerler                                                                                                                                                                                                                                                                                |
| **Dış kaynak** | Hub onu yayıncıdan indirir ve sürümünü belirler                                                                                        | Gitea, Ollama, ComfyUI, VS Code, VSCodium, code-server, Grok Build Masaüstü, ZCode, OpenIDEA, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, Claude Code, Codex, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi, Antigravity CLI, SiYuan; Windows ve macOS'ta Konteynerler |
| **Konteyner**  | Konteynerler modülündeki Podman'ın çektiği bir imaj                                                                                    | Hermes WebUI, Ayakaleaf, AstrBot                                                                                                                                                                                                                                                                                      |

Kaynağı **Sistem** olan yazılımı, Neutrino Hub kurmuş olsun ya da olmasın, sistemin paket yöneticisi yükseltir ve kaldırır.

Makinede kendi kurduğunuz aynı adlı bir yazılım zaten varsa Neutrino Hub onu devralır. Bu yazılımın ayrı bir kaynağı yoktur. Makine hub'a katıldığında ajan bu yazılımı yalnızca okur, dosyalarını ve hizmetlerini değiştirmez. Ajan onu, bu modülün bir düğmesine ilk kez tıkladığınızda yönetmeye başlar.

**Program** türündeki uygulamalar, CodeBuddy Code ve Kimi Code bunun dışındadır. Modül her zaman kendi kopyasını kurar ve komutunu etkin hesapların PATH'inin en önüne koyar. Kendi kopyanız olduğu gibi kalır. Ayrıntılar [Claude Code](/tr/deploy/claude_code) sayfasındadır.

Windows ya da macOS'ta kendiniz kurduğunuz resmî Ollama uygulaması da farklı işlenir. Ollama modülünü kurduktan sonra hub bu uygulamayı durdurur ve oturum açılışında başlamasını kapatır. Bu durum modülü kaldırana kadar sürer. Ayrıntılar [Ollama](/tr/deploy/ollama) sayfasındadır.

Windows'ta VSCodium'u, OpenIDEA'yı ya da Grok Build Masaüstü'nü bilgisayarın tümü için kendiniz kurduysanız bu kopya sizin kalır. Modül kendi kopyasını kurmaz ve sizinkini kullanır. Sürümü de sizin kurduğunuz sürüme kilitlenir: **Başka bir sürüm yükle…** yalnızca bu sürümü listeler ve otomatik güncelleme onu atlar. Modülü kaldırdığınızda kopyanız kurulu kalır.

## Tür

| Tür                | Anlamı                                                                                                                                                            | Modüller                                                                                                                                    |
| ------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| **Sistem hizmeti** | Tüm makine için tek bir kopya çalışır; modülün kendi hizmet hesabıyla, root ya da SYSTEM olarak veya konteynerlerde çalışır                                       | Uzak masaüstü, Dosya paylaşımı, Konteynerler, Ollama, ComfyUI, Gitea, Hermes WebUI, Ayakaleaf, AstrBot                                      |
| **Hesap hizmeti**  | Her etkin hesap için bir kopya o hesapla çalışır                                                                                                                  | Terminal, SSH sunucusu, VS Code, VSCodium, code-server, OpenIDEA, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, SiYuan      |
| **Program**        | Başlatma ve durdurma yoktur; yalnızca siz çalıştırdığınızda, sizin hesabınızla çalışır. Bir komut satırı programı, pencereli bir masaüstü programı ya da ikisidir | Claude Code, Codex, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi, Antigravity CLI, Grok Build Masaüstü, ZCode |

Terminal'i, SSH sunucusunu ve Uzak masaüstünü ajan çalıştırır. Bu yüzden sekmelerinde **Başlat** düğmesi yoktur, türlerini yine de gösterirler.

## Özellikler

Özellik etiketi, uygulamayı nerede kullandığınızı belirtir. Tek bir etiket, uygulamanın tüm özelliklerini her zaman şu sırayla listeler: **Komut satırı** · **Ağ uygulaması** · **Masaüstü**. Bunların hiçbiri olmayan bir uygulama özellik etiketi göstermez.

| Özellik           | Anlamı                                                                                                           | Modüller                                                                                                                                                                 |
| ----------------- | ---------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Komut satırı**  | Modül komutunu her etkin hesabın PATH'ine koyar; komutu bir terminale yazarak çalıştırırsınız                    | Claude Code, Codex, OpenCode, Grok Build, MiniMax Code, CodeBuddy Code, Qoder CLI, Copilot CLI, Gemini CLI, pi, Antigravity CLI, Kimi Code                               |
| **Ağ uygulaması** | Modül bir HTTP, HTTPS, TCP ya da UDP girişi yayımlar; istemci onu Neutrino Hub üzerinden açar ya da ona bağlanır | Gitea, Ollama, ComfyUI, VS Code, VSCodium, code-server, OpenIDEA, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, SiYuan, Hermes WebUI, Ayakaleaf, AstrBot |
| **Masaüstü**      | Modül pencereli bir program kurar ve sistemin uygulama menüsüne onun kısayolunu koyar                            | VS Code, VSCodium, OpenIDEA, Grok Build Masaüstü, ZCode                                                                                                                  |

Terminal, SSH sunucusu, Uzak masaüstü, Dosya paylaşımı ve Konteynerler'in özellik etiketi yoktur. Her birinin istemcide kendi sayfası vardır ve hiçbiri ağ uygulaması sayılmaz.

Masaüstü programı yalnızca masaüstü olan bir makineye kurulur. Masaüstü olmayan bir Linux sunucuda VS Code, VSCodium ve OpenIDEA yalnızca web bölümünü kurar. Grok Build Masaüstü ve ZCode kurulamaz.

## Bileşenler

VS Code, VSCodium ve OpenIDEA'nın her birinin iki bileşeni vardır: Biri **Web hizmeti**, diğeri masaüstü programıdır. VS Code ve VSCodium'da masaüstü programının adı **Masaüstü uygulaması**, OpenIDEA'da **OpenIDEA masaüstü** olur. Modül sekmesinde **Otomatik güncelleme** öğesinden sonra her bileşenin bir onay kutusu bulunur. İlk kurulum, makinenin kurabildiği her bileşeni işaretler.

- Bir bileşeni işaretlediğinizde ajan onu kurar ve diğer bileşene dokunmaz.
- Bir bileşenin işaretini kaldırdığınızda ajan onu kaldırır. Diğer bileşen çalışmaya devam eder. En az bir bileşen işaretli kalır.
- Makinenin kuramadığı bir bileşenin onay kutusu gridir.
- **Web hizmeti** işareti kaldırılınca **Etkin hesaplar** altındaki her hesap griye döner ve işaretlenemez. Hesaplara verilecek bir web sayfası kalmamıştır.

## Sağlama toplamı yok

Sekmedeki **Sağlama toplamı yok** etiketi, yayıncının kurulum dosyası için sağlama toplamı vermediğini gösterir. Bu yüzden ajan, indirilen dosyanın yayıncının dosyası olduğunu denetleyemez. Bu etiketi taşıyan tek modül Grok Build Masaüstü'dür.

## Desteği sona erdi

**Desteği sona erdi**, Neutrino Hub'ın bakımını bıraktığı bir modüldeki sarı işarettir. Bu durumdaki tek modül code-server'dır: 0.7.8 sürümünden itibaren onun yerini VSCodium alır. İşaret üç yerde görünür:

- Modül ekleme penceresinde, modül kartının sağ üstünde, çalışma durumunun solunda.
- **Modül yapılandırması** listesinde, çalışma durumu noktasının solunda bir uyarı simgesi olarak.
- Modül sekmesinde, çalışma durumunun solunda.

Önceden kurulmuş bir kopya çalışmaya devam eder. Onu başlatabilir, durdurabilir ve kaldırabilirsiniz. Neutrino Hub onu hiçbir zaman kendisi kaldırmaz. Hub yeni kurulumu, sürüm değişikliğini, otomatik güncellemeyi, bileşen değişikliğini ve yeni etkinleştirilen hesabı reddeder.

## Yalnızca yükseltme

Gitea, Ayakaleaf, AstrBot, Codeg, CloudCLI, OpenCode ve DeepSeek Harness sekmeleri üçüncü bir etiket gösterir: **Yalnızca yükseltme**. Yükseltmeden sonra bu uygulamaların verileri eski bir sürüme dönemez. Bu yüzden **Başka bir sürüm yükle…** listesinde kurulu sürümden eski sürümler gridir ve seçilemez.

## Kurulum dosyası türleri

Ajan yazılımı kurulum dosyasının türüne göre yerleştirir. Panel bu türleri göstermez.

| Tür                    | Dosya biçimi                                    | Ajanın yaptığı                                                                                                                                           | Modüller                                                                                                                                                                                                                                             |
| ---------------------- | ----------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Arşiv                  | `tar_gz`, `zip`; Linux'ta Ollama için `tar_zst` | Modülün program klasörüne açar ve salt okunur yapar; Linux'ta Ollama'nın `tar_zst` dosyasını sistemin zstd'si açar                                       | VS Code, VSCodium, code-server, OpenIDEA'nın web hizmeti, Codeg sunucusu, Linux'ta SiYuan, Ollama, Claude Code, Codex, OpenCode, Kimi Code, Copilot CLI, Gemini CLI, pi, Antigravity CLI ve Node.js üzerine kurulu her uygulamanın getirdiği Node.js |
| Kurulum paketi         | Windows'ta `msi` ve `inno`, macOS'ta `pkg`      | Modülün program klasörüne koyar, ardından pencere açmadan çalışan sistem yükleyicisine verir; kaldırma, paketin getirdiği kaldırıcıyı çalıştırır         | Windows'ta VSCodium, OpenIDEA ve Grok Build Masaüstü'nün masaüstü programları; Windows ve macOS'ta Konteynerler                                                                                                                                      |
| Disk görüntüsü         | macOS'ta `dmg`, Windows'ta `nsis`               | Programı çıkarır, modülün program klasörüne kopyalar ve salt okunur yapar; görüntünün içindeki program çalışmaz                                          | macOS'ta OpenIDEA'nın masaüstü programı, Grok Build Masaüstü ve ZCode; Windows'ta ZCode; Windows ve macOS'ta SiYuan                                                                                                                                  |
| Sanal makine görüntüsü | `tar_zst`, `raw_zst`                            | Hub indirir ve değiştirmeden modülün program klasörüne koyar; Podman sanal makineyi buradan oluşturur                                                    | Windows ve macOS'ta Konteynerler                                                                                                                                                                                                                     |
| Konteyner imajı        | `image`                                         | Makinedeki Podman bir kayıt defterinden çeker                                                                                                            | Hermes WebUI, Ayakaleaf, AstrBot                                                                                                                                                                                                                     |
| Tek program dosyası    | `binary`; Linux'ta `appimage`                   | Yayıncının özgün dosyasını korur ve çalıştırma izni ekler. AppImage başlarken kendini geçici bir klasöre açar, bu yüzden sistemin FUSE'a ihtiyacı yoktur | Gitea; Linux'ta OpenIDEA'nın masaüstü programı, Grok Build Masaüstü ve ZCode                                                                                                                                                                         |
| npm paketi             | `npm`                                           | Hesabın kimliğiyle npm ile hesabın veri klasörüne kurulur                                                                                                | CloudCLI, DeepSeek Harness, CodeBuddy Code, Grok Build, MiniMax Code, Qoder CLI                                                                                                                                                                      |

OpenIDEA'nın web hizmetini hub kendisi hazırlar. Hub, OpenIDEA'nın sürüm dosyalarından sunucuyu ve web ön yüzünü çıkarır ve ajan için bir arşive paketler. Hub bunu her sürüm için bir kez yapar. Bu yüzden ilk kurulum on saniye kadar daha uzun sürer.

## Kurulum konumları

Modülün program klasörü ve hesabın veri klasörü her sistemde şu konumlardadır. `<module>` modülün adıdır:

| Klasör               | Linux                                     | macOS                                                         | Windows                                        |
| -------------------- | ----------------------------------------- | ------------------------------------------------------------- | ---------------------------------------------- |
| Program klasörü      | `/var/lib/neutrino/agent/<module>/`       | `/Library/Application Support/Neutrino/agent/state/<module>/` | `%ProgramData%\Neutrino\agent\state\<module>\` |
| Hesabın veri klasörü | `~/.local/share/neutrino/agent/<module>/` | `~/Library/Application Support/Neutrino/agent/<module>/`      | `%LOCALAPPDATA%\Neutrino\agent\<module>\`      |

Bazı türler başka konumlar kullanır:

- **Tek program dosyası:** Gitea Linux'ta `/usr/local/bin/` klasöründe, macOS ve Windows'ta modülün program klasöründedir. AppImage modülün program klasöründedir. Yeni bir sürüm eski dosyanın tamamının yerini alır.
- **Konteyner imajı:** Podman'ın kendi deposunda, modülün program klasörünün dışındadır. Linux'ta bu root'un deposudur. Windows ve macOS'ta Podman sanal makinesinin içindeki depodur.
- **Program:** Modülün program klasöründedir. npm ise Grok Build, MiniMax Code ve Qoder CLI'ı her hesabın veri klasörüne kurar. Ajan programın klasörünü her etkin hesabın PATH'inin en önüne koyar. Ayrıntılar [Claude Code](/tr/deploy/claude_code) sayfasının "Ayarlar" bölümündedir.
- **Kurulum paketi:** Sistemin yükleyicisi programı kendi seçtiği konuma koyar. Podman Windows'ta `C:\Program Files\Podman\`, macOS'ta `/opt/podman/` konumundadır. Windows'ta VSCodium `C:\Program Files\VSCodium\`, OpenIDEA `C:\Program Files\OpenIDEA\`, Grok Build Masaüstü `C:\Program Files\cursor\` konumundadır.
- **Masaüstü programının kısayolu:** Linux'ta sistemin uygulama menüsünde, macOS'ta "Uygulamalar" klasöründe, Windows'ta her hesabın gördüğü Başlat menüsünde bulunur. Kısayol, modülün program klasöründeki programı açar.

Bir makineye uygulama kurmanın adımları [Bir makineye uygulama kurma](/tr/deploy/on_a_machine) sayfasındadır.
