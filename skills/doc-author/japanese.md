# Japanese register

A Japanese page under `docs/ja/` translates the Chinese page at the same path,
and the English page beside it is read to check the meaning. It reads as a page
a Japanese technical writer wrote in です・ます, with no Chinese clause order
and no Chinese word left in it.

## Authorities

| Guide | What it settles here |
| --- | --- |
| JTF日本語標準スタイルガイド（翻訳用） | です・ます, full-width and half-width characters, punctuation, no space between Japanese and Latin text, numbers |
| Microsoft日本語スタイルガイド | step verbs (押します, クリックします, 入力します), the long vowel at the end of loanwords, UI labels in procedures |
| 文化庁「外来語の表記」「送り仮名の付け方」「公用文作成の考え方」 | loanword spelling, okurigana, kana for function words (こと, とき, できる, など) |
| textlint-rule-preset-ja-technical-writing | sentence length, commas per sentence, repeated particles, double negatives, redundant phrases, no exclamation marks |
| [ui_text.md](../core-code-author/design/ui/ui_text.md), "The fixed names in every language" | every product and feature name |
| `hub/frontend/src/locales/ja/`, `client/desktop/frontend/locales/ja.json` | every interface label, letter for letter |

## Voice

| Rule | Reason |
| --- | --- |
| Every sentence ends in です or ます; a table cell or a list item of nouns may end in a noun, and one list uses one form. | Mixing plain form and です・ます reads as two writers. |
| The reader is not named: the subject is left out when the reader acts. あなた appears only where the reader must be told apart from another person, such as a visitor. | Japanese omits the second person; repeated あなた reads as a translation. |
| The writer is absent: no 私たち, 弊社, 筆者. | The writer is not beside the reader. |
| Present form (ル形) for what the product does; no 予定, no 今後. | The page describes standing behaviour. |
| A step is a statement in ます form: **保存**を押します. In a step, ください appears only in 参照してください after a link and in ないでください for a prohibition. | A procedure states the action; ください turns it into a request. |
| A program performs: 返します, 書き込みます, 起動します, 停止します, コードを返して拒否します. It never 待つ, 判断する, 答える, 求める in prose. | Volition handed to a program hides which component acts. |
| A screen result is 表示されます; any other passive names the actor instead. | 表示されます is natural Japanese; other passives hide who acts. |
| A table cell is a noun phrase or ends in です or ます; one table uses one form, and a list item that is a sentence ends in 。. | A plain-form ending reads as a note, and mixed endings read as two writers. |
| A sentence holds at most 80 characters and three 読点; one over 100 is always split. | textlint's limits; a longer sentence loses its verb. |
| A paragraph holds at most four sentences. | The first sentence carries the point, and a long paragraph buries it. |

## The step shape

| Inside one step | Rule |
| --- | --- |
| Order | condition or location first (**ネットワーク**ページで、), then the action, then the result |
| Verbs | 押します for a button, クリックします for a row, link or menu item, タップします on a phone, チェックを入れます for a box, 入力します for a field, 実行します for a command, 開きます for a page or file |
| Result | in the same item, as 表示されます or 変わります, only when the control itself shows nothing |
| Prerequisite | one sentence before the list: 始める前に、…必要があります。 |
| Introducing line | ends in 。, such as 次の手順で設定します。 |

## Words

| Do not write | Write | Reason |
| --- | --- | --- |
| することができます | できます | redundant |
| 設定を行います, 確認を行います | 設定します, 確認します | 行う adds nothing |
| となります (for です) | です | translated register |
| において, に関して | で, について | stiff written register |
| 簡単に, ただ…だけ, ぜひ, お気軽に | delete | tells a stuck reader they are slow, or sells |
| すぐに | 直ちに, その場で, まもなく | casual, and vague about the timing |
| 後ろに…が表示されます (for 后面显示) | 続けて…が表示されます | calque of the Chinese position word |
| シームレス, 強力な, 包括的な, 最適な, 画期的な | the number, the list, or delete | unmeasured adjectives |
| 〜的な, という形で, ことになります | delete or name the thing | filler |
| 注意してください, なお, ちなみに | state the fact | announces instead of stating |
| まず, 次に, 最後に in front of steps | an ordered list | the list shows the order |
| ではなく…です | state the positive half | contrastive pivot |
| ！, ？ used for effect | 。 | exclamations and rhetorical questions |

These Chinese words look like Japanese and mean something else. None appears.

| Chinese | Japanese reading of the same kanji | Write |
| --- | --- | --- |
| 部署 | a department | デプロイ |
| 系统 (a computer) | a system in general | マシン |
| 运行 | a train timetable | 実行, 動作 |
| 支持 | political support | 対応 |
| 刷新 | reform | 更新 |
| 登录 | register | ログイン |
| 设置 | installation of equipment | 設定 |
| 默认 | (none) | 既定 |
| 启用 | appointment to a post | 有効にする |
| 质量 | mass | 品質 |
| 同学 | (none) | 相手, 訪問者 |

Terms fixed for the site beyond ui_text.md:

| Thing | Write |
| --- | --- |
| a computer in prose (电脑), a laptop (笔记本) | コンピューター, ノート型のコンピューター; never パソコン or PC |
| a phone | スマートフォン, never スマホ |
| the two editions | 国際版, 中国本土版 |
| an app page's search title | <App>をワンクリックでデプロイ |
| one-click deploy | ワンクリックデプロイ |
| a module's tab, a dialog (also the add dialog, never ウィンドウ), the left sidebar | タブ, ダイアログ, 左のサイドバー |
| a red frame in a picture's text (标红) | 赤枠 |
| Neutrino's agent | エージェント |
| an AI coding agent | AIエージェント or コーディングエージェント, never a bare エージェント |
| the publisher of a download (发布方, 发布者) | 公開元 |
| where an app comes from (来源) | 入手元 |
| a local address and port on the client (本机地址, 本机端口) | ローカルアドレス, ローカルポート |
| a public address (公网地址, 公网 IP) | グローバルアドレス |
| mobile data (移动网络) | モバイル回線 |
| the hub's connection port (连接端口) | 接続ポート |
| a jump host (跳板机) | 踏み台ホスト |
| the default route (默认路由) | 既定のルート |
| real-name or real-person verification (实名认证, 实人验证) | 本人確認 |
| the client's performance test (性能测试) | パフォーマンステスト |
| the steps a module tab lists while installing (每一步) | 各ステップ |
| the 模块配置 area of a machine page | **モジュールの設定**エリア |
| a catalog card lighting up (卡片亮起) | カードが明るくなる |
| a dialog's yellow note | 黄色の注意書き |
| brackets as a word (括号) | かっこ |
| the person a link is sent to (同学, 对方) | 相手 |
| a counted number | half-width digits: 1つ, 2つ, もう1つ |
| an action on a phone screen | タップします; a computer stays 押します or クリックします |
| a loanword ending in -er, -or | the long vowel: コンピューター, サーバー, ユーザー, ブラウザー, フォルダー, エディター, プロバイダー; メモリ as the interface writes it; a bold label keeps the interface's own spelling |

## Punctuation and spacing

| Rule | Reason |
| --- | --- |
| Japanese sentences use 、 and 。; never ，, ．, or half-width , and . in Japanese text. | JTF punctuation. |
| Parentheses and colons inside Japanese text are full-width: （）, ：. Text wholly in Latin letters keeps half-width ones. | JTF. |
| A quoted message or term in prose sits in 「」, nested quotes in 『』. A UI label is bold and takes no 「」. | Bold already marks the label; both marks double it. |
| Bold touches the Japanese next to it with no space: **保存**を押します. The site's renderer closes bold beside kana and kanji even when the label ends in punctuation, so no space is ever added for it. | A space between Japanese words shows on screen. |
| No space between Japanese and a Latin word, a number or inline code: Windowsでインストールします, 11種類, `nclient`を実行します. Latin words next to each other keep their space. | JTF spacing. |
| Numbers are half-width. A number takes a half-width space before a Latin unit symbol (30 MB, 6.7 Mbps) and none before a Japanese counter or %, ° (5秒, 100ミリ秒, 60%). | SI usage for symbols, Japanese usage for counters. |
| A range uses 〜 with the unit on both ends: 5秒〜30秒. | One sign for ranges across the site. |
| Parallel items use 、; ・ joins only a fixed pair (オン・オフ). | ・ inside a list blurs the item boundaries. |
| No dash inside a sentence: no —, ―, ——. Use 、, 。 or （）. | The dash is the strongest machine tell, and this repository bans it in every language. |

## What stays as it is

| Item | Rule |
| --- | --- |
| Code blocks and inline code | byte-identical to the Chinese page, placeholders included; placeholders there are English `<kebab-case>` |
| Program output | what the program prints; `nhub`, `nagent` and `nclient` print English |
| Frontmatter keys, `<Facts>` and other components | unchanged, attribute values included |
| A third-party screen shown only in Chinese | its Chinese label in bold, then the Japanese meaning in （）: **创建隧道**（トンネルを作成） |
| A third-party screen with a Japanese or English interface | its own label as that screen shows it |
| Product, vendor, protocol and program names | their own spelling: Gitea, NetBird, Cloudflare Tunnel, SSH |
| A list of interface languages | each language under its own name: 简体中文, 繁體中文, English, 日本語, 한국어, Türkçe, Русский, Deutsch |

## Headings and anchors

| Rule | Reason |
| --- | --- |
| A heading is a noun phrase or a plain-form verb phrase (インストール, ハブに参加する); one page uses one form for headings of one level. | です・ます in a heading reads as a sentence, and the sidebar is scanned. |
| Headings repeated across pages keep one wording: 対応OS (with the table header OS, アーキテクチャ, 対応を始めたNeutrinoハブのバージョン), 複数のアカウント, and 運用する on the access pages. | The reader meets the same section on thirty pages. |
| A heading ends without punctuation and keeps a Latin name's own capitals. | Japanese has no sentence case; names keep their spelling. |
| A link reaches a heading by writing the Japanese heading text after `#` (`/ja/hub/agents#起動`); VitePress turns the link and the heading into the same id. | The link stays readable and survives a reword of the Chinese page. |
| A link built in code, outside Markdown, takes the id VitePress writes, which splits kana such as デ into two characters: `heading.normalize("NFKD")`. | A link in code skips the renderer, and the composed form misses the id. |
| A heading that repeats on one page is reached with the suffix VitePress adds: `-1`, `-2`. | The second copy gets the suffix, not the bare id. |
