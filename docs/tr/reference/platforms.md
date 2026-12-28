---
description: "Neutrino Hub'ın hub'ı, ajanı ve istemcisi Linux, Windows ve macOS'a kurulabilir; telefonlar için Android ve iPhone istemcileri vardır. Bu sayfa her uygulamanın desteklediği sistemleri listeler."
---

# Desteklenen platformlar

Neutrino Hub'ın tüm paketleri 64 bittir; 32 bit derlemesi yoktur. Hub, ajan ve istemci Linux, Windows ve macOS'a kurulabilir. Telefonlarda yalnızca istemci vardır.

## Hub, ajan, istemci

İşletim sisteminizin satırını bulun. Son üç sütun indirmeniz gereken paket türünü gösterir.

| İşletim sistemi                                                 | Mimari        | Hub            | Ajan           | İstemci                                                        |
| --------------------------------------------------------------- | ------------- | -------------- | -------------- | -------------------------------------------------------------- |
| Debian 12 ve üstü, Ubuntu 22.04 ve üstü, Raspberry Pi OS 64 bit | x86-64, ARM64 | `.deb`         | `.deb`         | `.deb`                                                         |
| RHEL 9 ailesi (AlmaLinux, Rocky), Fedora                        | x86-64, ARM64 | `.rpm`         | `.rpm`         | `.rpm`                                                         |
| Arch, EndeavourOS, Manjaro                                      | x86-64        | `.pkg.tar.zst` | `.pkg.tar.zst` | `.pkg.tar.zst`                                                 |
| Windows 10 1809 ve üstü, Windows 11                             | x86-64        | `.msi`         | `.msi`         | `.msi`                                                         |
| macOS 13 ve üstü, Apple çipi                                    | ARM64         | `.pkg`         | `.pkg`         | `.pkg`                                                         |
| macOS 13 ve üstü, Intel                                         | x86-64        | `.pkg`         | `.pkg`         | `.pkg`                                                         |
| Android 8.0 ve üstü                                             | arm64-v8a     | Yok            | Yok            | `.apk`                                                         |
| iOS 16 ve üstü                                                  | arm64         | Yok            | Yok            | `.ipa`; imzasızdır, kurmadan önce kendiniz imzalamanız gerekir |

Linux paketleri en az glibc 2.34 gerektirir. RHEL 9 ailesinde önce EPEL'in etkinleştirilmesi gerekir; kurulum betiği bunu otomatik olarak yapar, Fedora'da bu adım yoktur. İstemcinin Linux'ta çalışması için bir masaüstü oturumu gerekir.

Windows sürümü yalnızca x86-64 içindir, çünkü RustDesk'in Windows için ARM64 sürümü yoktur.

Hub kurulumu tamamlandığında aynı makineye bir ajan da kurulur. Arch'ta da durum aynıdır.

Tablodaki dosyalar ve `SHA256SUMS` aynı sürüm etiketi altında yayımlanır.

## Programların çalıştığı hesaplar

Hub ve ajan yönetici olarak, istemci sizin kendi hesabınızla çalışır.

| Program   | Linux           | macOS              | Windows         |
| --------- | --------------- | ------------------ | --------------- |
| Hub, ajan | root            | root, LaunchDaemon | SYSTEM          |
| İstemci   | Kendi hesabınız | Kendi hesabınız    | Kendi hesabınız |

Ajanın penceresi yoktur. Telefonlarda istemci, uygulamanın kendisidir.

## Sürüm uyumluluğu

0.7 hub'ı 0.6 ve 0.7 sürümündeki ajanları ve istemcileri kabul eder. 0.7 istemcisi bir 0.6 hub'ına da bağlanır; bu durumda performans testi yalnızca kullanılan yolu ölçer. 0.6 hub'ı bir 0.7 ajanını reddeder, bu yüzden önce hub'ı yükseltin.

0.5 ya da daha eski bir ajan veya istemci bir 0.7 hub'ına bağlandığında hiçbir yanıt alamaz. Onu yeniden kurun ve yeni bir bağlantıyla katılın. Ayrıntılar [0.5 sürümünden yükseltme](/tr/hub/upgrade) sayfasındadır.

## Ağ modları

Sunucu modu üç işletim sisteminde de vardır. Yönlendirici ve yan ağ geçidi yalnızca Linux'ta vardır.

| Mod                                         | Linux | Windows | macOS |
| ------------------------------------------- | ----- | ------- | ----- |
| Sunucu                                      | Var   | Var     | Var   |
| Yönlendirici (tek kollu yönlendirici dâhil) | Var   | Yok     | Yok   |
| Yan ağ geçidi                               | Var   | Yok     | Yok   |

Her modun desteklediği sürümler [Ağ modları: sunucu, yönlendirici, yan ağ geçidi](/tr/hub/network) sayfasındadır.

## Uygulamalar

Bir makinede çalışamayan uygulamalar **Modül ekle** iletişim kutusunda gri görünür.

| Uygulama            | Linux                                         | Windows                      | macOS                    | Diğer gereksinimler                                                                                                         |
| ------------------- | --------------------------------------------- | ---------------------------- | ------------------------ | --------------------------------------------------------------------------------------------------------------------------- |
| Uzak masaüstü       | Var                                           | Var                          | Var                      | Ajanla birlikte gelir                                                                                                       |
| Dosya paylaşımı     | Debian, RHEL ve Arch aileleri                 | İşletim sistemiyle gelir     | İşletim sistemiyle gelir | Linux'ta sistemin Samba 4.15 veya üstü                                                                                      |
| Terminal            | Var                                           | Var                          | Var                      | Ajanla birlikte gelir                                                                                                       |
| SSH sunucusu        | amd64, arm64                                  | amd64                        | Apple çipi, Intel        | Ajanla birlikte gelir                                                                                                       |
| VS Code             | amd64, arm64                                  | amd64                        | Apple çipi, Intel        | Önce Microsoft'un koşullarını kabul etmeniz gerekir; masaüstü sürümü bir masaüstü gerektirir                                |
| VSCodium            | amd64, arm64                                  | amd64                        | Apple çipi, Intel        | Masaüstü sürümü bir masaüstü gerektirir                                                                                     |
| code-server         | amd64, arm64                                  | Yok                          | Apple çipi, Intel        | 0.7.8 sürümünden itibaren desteklenmiyor, yeni kurulamaz                                                                    |
| Grok Build Masaüstü | amd64, arm64                                  | amd64, arm64                 | Apple çipi, Intel        | Sıradan program, bir masaüstü gerektirir; macOS 12 ve üstü                                                                  |
| ZCode               | amd64, arm64                                  | amd64, arm64                 | Apple çipi, Intel        | Sıradan program, bir masaüstü gerektirir; macOS 13 ve üstü                                                                  |
| OpenIDEA            | amd64, arm64                                  | amd64, arm64                 | Apple çipi, Intel        | Masaüstü sürümü bir masaüstü gerektirir; Windows'ta OpenIDEA 0.1.63 ve sonrası                                              |
| Gitea               | amd64, arm64                                  | amd64                        | Apple çipi, Intel        | Windows ve macOS'ta git 2.0 veya üstünü kendiniz kurmanız gerekir                                                           |
| CloudCLI            | amd64, arm64                                  | amd64                        | Apple çipi, Intel        | Claude Code ile birlikte gelir; **AI araçları hub'ın ağ geçidini kullanır** bölümünde Claude Code satırını açmanız önerilir |
| Codeg               | amd64, arm64                                  | amd64                        | Apple çipi, Intel        |                                                                                                                             |
| DeepSeek Harness    | amd64, arm64                                  | amd64, arm64                 | Apple çipi, Intel        | macOS 13.5 ve üstü                                                                                                          |
| CodeBuddy Code      | amd64, arm64                                  | amd64, arm64                 | Apple çipi, Intel        | macOS 13.5 ve üstü                                                                                                          |
| Kimi Code           | amd64, arm64                                  | amd64, arm64                 | Apple çipi, Intel        |                                                                                                                             |
| Hermes WebUI        | **Konteynerler** çalıştırabilen tüm sistemler | amd64                        | Apple çipi, Intel        | **Konteynerler** gerekir; önerilen bellek 1 GiB                                                                             |
| Ayakaleaf           | **Konteynerler** çalıştırabilen tüm sistemler | amd64                        | Apple çipi, Intel        | **Konteynerler** gerekir; önerilen bellek 3 GiB                                                                             |
| AstrBot             | **Konteynerler** çalıştırabilen tüm sistemler | amd64                        | Apple çipi, Intel        | **Konteynerler** gerekir; önerilen bellek 1 GiB                                                                             |
| SiYuan              | amd64, arm64                                  | amd64                        | Apple çipi, Intel        |                                                                                                                             |
| Claude Code         | amd64, arm64                                  | amd64, arm64                 | Apple çipi, Intel        | Sıradan program, terminalde çalışır                                                                                         |
| Codex               | amd64, arm64                                  | amd64, arm64                 | Apple çipi, Intel        | Sıradan program, terminalde çalışır                                                                                         |
| OpenCode            | amd64, arm64                                  | amd64, arm64                 | Apple çipi, Intel        | Sıradan program, terminalde çalışır                                                                                         |
| Grok Build          | amd64, arm64                                  | amd64, arm64                 | Apple çipi, Intel        | Sıradan program, terminalde çalışır; macOS 13.5 ve üstü                                                                     |
| MiniMax Code        | amd64, arm64                                  | amd64, arm64                 | Apple çipi, Intel        | Sıradan program, terminalde çalışır; macOS 13.5 ve üstü                                                                     |
| Qoder CLI           | amd64, arm64                                  | amd64, arm64                 | Apple çipi, Intel        | Sıradan program, terminalde çalışır; macOS 13.5 ve üstü                                                                     |
| Copilot CLI         | amd64, arm64                                  | amd64, arm64                 | Apple çipi, Intel        | Sıradan program, terminalde çalışır                                                                                         |
| Gemini CLI          | amd64, arm64                                  | amd64, arm64                 | Apple çipi, Intel        | Sıradan program, terminalde çalışır; macOS 13.5 ve üstü                                                                     |
| pi                  | amd64, arm64                                  | amd64, arm64                 | Apple çipi, Intel        | Sıradan program, terminalde çalışır                                                                                         |
| Antigravity CLI     | amd64, arm64                                  | amd64, arm64                 | Apple çipi, Intel        | Sıradan program, terminalde çalışır                                                                                         |
| Ollama              | amd64, arm64                                  | amd64                        | Apple çipi, Intel        | Linux'ta sistemin zstd paketi otomatik olarak kurulur; macOS 14 ve üstü                                                     |
| ComfyUI             | amd64, arm64                                  | amd64                        | Apple çipi               | macOS 14 ve üstü                                                                                                            |
| Konteynerler        | Debian, RHEL ve Arch aileleri                 | amd64, derleme 19041 ve üstü | 13 ve üstü               | Linux'ta sistemin Podman 3.4 veya üstü                                                                                      |

Bu üç aileden olmayan Linux dağıtımlarında (örneğin Alpine) konteyner yoktur. Bu yüzden bu dağıtımlarda Hermes WebUI, Ayakaleaf ve AstrBot da çalışmaz.

Windows'taki konteynerler yalnızca 26100 derlemesinde denenmiştir. 19041, kurulum paketinin kabul ettiği en düşük derlemedir.

**AI araçları hub'ın ağ geçidini kullanır** ayarı cc-switch ile çalışır. cc-switch, Linux ve Windows'ta amd64 ile arm64'ü, macOS'ta Apple çipi ile Intel'i destekler.
