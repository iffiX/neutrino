---
description: "Neutrino Hub, bilgisayarınızdaki Claude Code, Codex ve diğer AI araçlarının yönettiğiniz her makinede komut çalıştırmasına izin verir. Ek bir kurulum gerekmez."
---

# Yerel AI araçlarına makinelerinizi kullandırma

Bilgisayarınızdaki Claude Code gibi AI araçları, her makinenizi komut çalıştırarak yönetebilir. Ek bir kurulum gerekmez.

AI araçları komutları bir terminalde çalıştırır. Bu yüzden [terminal komutlarını](/tr/access/terminal) ve [SSH bağlantılarını](/tr/access/ssh) doğrudan kullanabilir. Çıkış kodları değişmeden döner. Böylece bir AI aracı komutun başarılı olup olmadığını anlar.

## Ön koşullar

Bu komutlar masaüstü istemcisi üzerinden gider. Bu yüzden istemcinin çalışmaya devam etmesi gerekir:

- `nclient terminal exec` için **Terminaller** izni gerekir. O makinenin **Terminal** sekmesinde bir hesabın etkin olması gerekir.
- `ssh` ve `rsync` için **SSH** izni ve [SSH bağlantıları](/tr/access/ssh) sayfasında açtığınız **SSH programları makinelere ulaşsın** ayarı gerekir. `rsync` her iki uçta da kurulu olmalıdır.

## AI aracına makinelerinizi tanıtma

`CLAUDE.md` veya `AGENTS.md` dosyasına her makinenin adını ve amacını yazın, örneğin:

```markdown
- my-computer: desktop for writing code
- lab-gpu: GPU computer for running experiments; connect with `ssh lab-gpu.nt`
```

## AI aracının kullanabileceği komutlar

```bash
# Run a command on another system; the exit code returns unchanged
nclient terminal exec lab-gpu -- nvidia-smi
ssh lab-gpu.nt nvidia-smi
# Transfer files, list systems, use an app by its name
rsync -a data/ lab-gpu.nt:data/
nclient ssh list
nclient app use <app>
```

`nclient app use` uygulamanın yerel adresini yazdırır. AI aracı uygulamaya bu adresten bağlanır.

Çıkış kodları değişmeden döner. Sonraki komut uzak makinede 7 koduyla çıkar. Yerel çıkış kodu da 7 olur.

```bash
nclient terminal exec my-computer -- sh -c "exit 7"
echo $?
```

```text
7
```

## AI aracının yapabileceklerini sınırlama

Bir AI aracı, hesabın yapabildiği her şeyi yapabilir. Bu yüzden onu izinlerle sınırlayın.

Panelin **İstemciler** sayfasında bu bilgisayara kendine ait izinler verin ve yalnızca gereken makineleri seçin. Terminalleri açıp dosyaları kapalı tutabilir ya da tersini yapabilirsiniz ([İstemciler](/tr/hub/clients) sayfasına bakın).

Başka makinelerde AI oturumu açmak için [CloudCLI](/tr/deploy/cloudcli) kullanın.
