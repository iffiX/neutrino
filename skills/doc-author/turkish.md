# Turkish register

A Turkish page here translates the English page at the same path, with the
Chinese page read beside it for meaning. It reads as the page of a native
Turkish technical writer. Nothing in it keeps the English or the Chinese clause
order.

## Authorities

| Guide | What it settles here |
| --- | --- |
| Microsoft Türkçe stil kılavuzu | the address form, the step shape, the imperative, sentence-case headings, the register of interface text |
| Microsoft terminoloji araması (Language Portal) | the Turkish word for a computing term that neither ui_text.md nor the interface fixes |
| TDK Yazım Kılavuzu | spelling, the apostrophe before a suffix on a name, capital letters, punctuation, numbers and units |
| TDK Güncel Türkçe Sözlük | the spelling and meaning of every everyday word |
| `english.md` | the banned shapes and the manual anti-patterns, which hold in Turkish as well |

## Voice

| Rule | Reason |
| --- | --- |
| The reader is `siz`, on every page; a step uses the polite imperative in `-in`, `-ın`, `-un`, `-ün` (`seçin`, `açın`), never `-iniz` (`seçiniz`). | Microsoft's guide uses this form; `-iniz` reads as an official letter. |
| The writer is absent: no `biz`, no `-elim`. | The writer is not beside the reader. |
| Standing behaviour is in the aorist (`hub yeniden başlatır`); `-ecek` appears only for an event at a stated later moment. | The page describes the product as it is, and a future promise ages. |
| `-mektedir` and `-maktadır` do not appear; the aorist or the plain present says the same. | The ending is bureaucratic padding and doubles the length of the verb. |
| The component that acts is the subject (`hub isteği reddeder`). The passive appears only when the actor is the reader or no component acts. | A passive hides which component acts. |
| A program performs: `döndürür`, `yazar`, `başlatır`, `durdurur`, `koduyla reddeder`. It never `bekler`, `ister`, `karar verir` or `cevap verir`. | Volition handed to a program reads as machine prose and hides the mechanism. |
| `-ebilirsiniz` states an option only; a requirement is `gerekir` or `-meniz gerekir`. | Turkish `yapabilirsiniz` read as advice leaves the reader unsure whether the step is required. |
| A sentence holds at most 20 words and two clauses; a paragraph at most four sentences. | Turkish packs a clause into one long word, so a long sentence pushes the verb far from its subject. |
| An `-arak`, `-ip` or `-ken` chain holds one link at most; a second action is its own sentence. | Chained converbs are the Turkish form of the trailing participle tell. |

## The step shape

| Inside one step | Rule |
| --- | --- |
| Order | place or condition first, then the object, then the verb at the end: `**Ağ** sayfasında **Uygula** düğmesine tıklayın.` |
| One action | one verb per step; a second action is the next step |
| Verb on a computer | a button or link: `tıklayın`; an item of a list or menu: `seçin`; a checkbox: `işaretleyin`; a field: `girin`; a switch: `açın` or `kapatın`; a page or tab: `açın`; a command: `çalıştırın` |
| Verb on a phone | `dokunun` for anything on the screen |
| Result | a second sentence in the same item, only when the control does not show it |
| Optional step | starts with `İsterseniz` |
| Menu path | `**A** > **B**` |

## Words

| Do not write | Write | Reason |
| --- | --- | --- |
| lütfen | delete | a step is not a request |
| sadece (as "just"), basitçe, kolayca, elbette, tabii ki | delete | tells a stuck reader they are slow |
| şu anda, şimdilik, artık (as "now") | delete | dates the page |
| unutmayın ki, belirtmek gerekir ki, dikkat edilmesi gereken nokta | delete the phrase, keep the fact | announces instead of stating |
| gerçekleştirmek, sağlamak, yapmak with a verbal noun (`kurulum gerçekleştirin`, `bağlantı sağlar`, `güncelleme yapın`) | the verb itself: `kurun`, `bağlanır`, `güncelleyin` | a support verb hides the action |
| olanak tanır, imkân verir | what the reader does: `... açabilirsiniz` | passive framing of a feature |
| vb., vs., örn. | `örneğin`, or the full list | abbreviations read badly |
| yukarıda, aşağıda | `önceki`, `sonraki`, or a link | breaks when content moves |
| ve/veya | `ya da`, or both cases written out | ambiguous |
| güçlü, sorunsuz, eşsiz, mükemmel, akıllı (of a component) | the number, the list, or delete | unmeasured praise |
| Ayrıca, Bunun yanı sıra, Öte yandan at a sentence start | delete; order the sentences | formal transition |
| Sonuç olarak, Özetle, Kısacası | delete the paragraph | conclusion marker |
| X değil, Y | state Y | contrastive pivot |
| üç yol, iki adım before a list | drop the count | counted lead-in |
| üzerinden geçer (a calque of 经过) for a program's path | `üzerinden bağlanır`, `üzerinden gider` with the component named | names a motion no component performs |
| arkadaş, sınıf arkadaşı (for the person who opens a share) | `ziyaretçi`, `diğer kişi` | the page names roles |

### Fixed terms beyond ui_text.md

| Thing | Turkish |
| --- | --- |
| to deploy, one-click deploy | dağıtmak, tek tıkla dağıtım; an app page's title is `Tek tıkla <App> dağıtımı` |
| to install, to uninstall (prose) | kurmak, kaldırmak; a bold label keeps the interface's word, such as **Yükle** |
| an operating system | işletim sistemi |
| a download source | kaynak |
| a share link | paylaşım bağlantısı |
| a visitor of an App share | ziyaretçi |
| the desktop client, the Android app, the iOS app | masaüstü istemcisi, Android uygulaması, iOS uygulaması |
| automatically | otomatik olarak |
| encrypted, a checksum | şifreli, sağlama toplamı |
| Apple silicon | Apple çipi |
| the China edition, the International edition | Çin sürümü, uluslararası sürüm |
| the mascot | küçük kurt |
| a provider (DNS, frp, tunnel, an AI provider) | sağlayıcı; `satıcı` only for the AI gateway's **Satıcı** field and the vendor it names |
| a dialog, a real window | iletişim kutusu; pencere |
| an on/off switch | düğme; `anahtar` stays the word for a key |
| a binding of a device to its hub | eşleştirme; `bağlama` is mounting a share |
| a guest account of a share | konuk hesabı |
| a declared app | bildirilen uygulama |
| an entry (web or port) | giriş |
| the transport | aktarım katmanı |
| a risks section | `Riskler ve sınırlar` |
| a table column of purpose, of place | `İşlevi`, `Yeri` |
| a date read from a vendor site | `Okuma tarihi`; the cell says which site is the authority |
| SSH with a suffix | `SSH'ı`, `SSH'a` |
| Apple ID | Apple Kimliği |
| dahil, hal | `dâhil`, `hâl`, `hâlde` |

### Verbs on the page

| Do not write | Write | Reason |
| --- | --- | --- |
| `bkz.`, `bkz. X` | `Ayrıntılar [X](…) sayfasındadır.` or `… bölümüne bakın.` as its own sentence | an abbreviation glued after a comma is the English shape |
| `**Ağ** öğesine tıklayın` for a sidebar page | `**Ağ** sayfasını açın`; a list row: `seçin`; a card: `kartını seçin` | the verb names what the reader opens |
| `sekme **kurulu** gösterir`, a bare state word as an object | `Sekmede **kurulu** görünür.` | a state word is not a noun |
| `Komut ... sorduğunda`, `yanıt vermezse` | `onay istemi gösterdiğinde`, `yanıt döndürmezse` | a program has no will |
| `X'i unutturmak` for the **Unut** action | `X'i **Unut** düğmesiyle silmek` | a strained causative |
| `kodun arkasında` for text after a code | `koddan sonra` | `arkasında` is a place |

## Punctuation and spacing

| Rule | Reason |
| --- | --- |
| A suffix on a name, an abbreviation or a number takes an apostrophe and follows the pronunciation: `Gitea'yı`, `VS Code'u`, `Codex'i`, `DNS'e`, `0.7.8'e`. | TDK. A suffix written to the spelling breaks vowel harmony. |
| A bold label, inline code and a placeholder take no suffix; a noun stands after them and carries it: `**Kaydet** düğmesine`, `**Ad** alanına`, `` `nhub apply` komutunu ``. | The suffix depends on the label's sound and breaks when the label changes. |
| Bold covers the label only, exactly as the interface shows it. | The reader matches the page against the screen. |
| Quotation marks are `"` and `"`; a quote inside a quote uses `'`. | TDK. |
| A colon ends the line that introduces a list; after a colon a full sentence starts with a capital letter. | TDK. |
| One space between a number and its unit (`10 MB`); the percent sign comes before the number (`%60`). | TDK. |
| A decimal fraction takes a comma (`6,7 Mbps`); a thousands group takes a period. Versions, addresses, ports and anything in code keep their own form. | TDK. A version or an address is a string, not a number. |
| A range is written in words (`5 ile 30 saniye`) or with a hyphen and no spaces (`5-30 saniye`). | No dash appears as punctuation. |
| No em dash and no en dash inside a sentence; a comma, a period or parentheses do the work. | The dash is the strongest machine tell, and TDK prefers the comma. |
| `İ`/`i` and `I`/`ı` are distinct letters; a capital at a sentence start keeps the dot (`İstemci`). | A dotless capital changes the word. |
| Product names keep their official spelling and case (GitHub, macOS, NetBird). | A brand is a fixed name. |

## What stays as is

| Item | Rule |
| --- | --- |
| Code | code blocks and inline code are byte for byte the source page's; placeholders there are English kebab-case |
| Program output | what the program prints; `nclient`, `nhub` and `nagent` print English |
| Interface label | bold, the text the Turkish interface shows, from the locale files |
| Third-party screen in English | its English label in bold, as the screen shows it |
| Third-party screen only in Chinese | its Chinese label in bold, then the Turkish meaning in parentheses: `**个人资料** (Profil)` |
| Third-party screen in Turkish | its Turkish label in bold, as the screen shows it |
| A list of interface languages | each language under its own name, as the language menu shows it: English, 简体中文, 繁體中文, 日本語, 한국어, Türkçe, Русский, Deutsch |
| Numbers, versions, prices, dates | the source page's values; only the decimal mark follows TDK |

## Headings and anchors

| Rule | Reason |
| --- | --- |
| A heading is in sentence case: a capital on the first word and on proper names only. | Microsoft's guide; title case reads as English. |
| A task heading is a verbal noun (`SSH bağlantılarını açma`); a concept heading is a noun phrase (`İzin türleri`). Never an imperative, never a question. A verbal noun that reads as a negative imperative (`Parolayı unutma`) becomes a noun phrase (`Unutulan parola`). | A heading names the section's content. |
| A heading has no end punctuation and no bold; inline code appears only where the source heading has it, such as an error code. | Headings are scanned in the sidebar and the outline, and a code stays searchable as it is. |
| A link to a heading uses the slug VitePress computes from the Turkish heading: lower case, `ç ş ğ ö ü â` lose their marks, `İ` becomes `i`, `ı` stays `ı`, and an apostrophe or a space becomes a hyphen (`Hub'a katılma` becomes `hub-a-katılma`). | A slug guessed by hand points nowhere. |
| A changed heading changes every anchor that reaches it, on every Turkish page, in the same commit. | A broken anchor fails silently. |
