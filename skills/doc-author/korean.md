# Korean register

A Korean page here (`docs/ko/`) translates the Chinese page and reads as a native
Korean technical writer's page, with the English page read beside it for meaning.
No sentence keeps the Chinese clause order.

## Authorities

| Guide | What it settles here |
| --- | --- |
| Microsoft Korean Style Guide (Microsoft Localization Style Guide) | 합니다체, the step shape, UI terms such as 대화 상자 and 디렉터리, spacing beside Latin words, bold labels |
| 국립국어원 한글 맞춤법 and 표준어 규정 | spelling and word spacing (띄어쓰기), including counters after numbers |
| 국립국어원 문장 부호 | quotes, parentheses, the tilde for ranges |
| 국립국어원 외래어 표기법 | the Hangul spelling of a loanword, where the Microsoft spelling does not fix one |
| TTA 정보통신용어사전 | an IT term that neither guide fixes |
| [ui_text.md](../core-code-author/design/ui/ui_text.md), "The fixed names in every language", ko column | every product and feature name |
| `hub/frontend/src/locales/ko/`, `client/desktop/frontend/locales/ko.json`, the phone apps' `ko.json` | every bold interface label |

## Voice

| Rule | Reason |
| --- | --- |
| 합니다체 throughout: a statement ends in `-ㅂ니다` or `-습니다`. `-세요`, `-해요` and `-ㄴ다` do not appear outside a quoted interface label. | One level of politeness on every page, the level Korean manuals use. |
| A step is a statement in the present: **저장**을 누릅니다. The only imperative is a cross-reference: …을 참조하십시오. | A Korean manual states what the reader does; a page of commands reads as orders. |
| The reader is not named: no 당신, 여러분, 귀하. Where a possessive is needed, 내 컴퓨터, 내 허브. The writer is absent: no 우리, 저희. | Korean leaves the reader out; a pronoun reads as a translation. |
| Present tense. `-ㄹ 것입니다` only for an event at a stated later moment. | The page describes standing behaviour. |
| Active voice with the acting component as subject. `-에 의해`, `-되어지다` and `-게 되다` do not appear. | They are calques of 被 and of the English passive, and hide who acts. |
| A program does what it performs: 반환합니다, 표시합니다, 시작합니다, 중지합니다, 코드와 함께 거부합니다. It never 기다립니다, 원합니다, 묻습니다 or 결정합니다. | Volition handed to a program hides which component acts. |
| At most two clauses and about 60 characters per sentence; at most four sentences per paragraph. | A long Korean sentence puts its verb out of sight at the end. |
| One action per step, the condition or the place first: **네트워크** 패널에서 **적용**을 누릅니다. | The reader finds where before what. |
| Verbs: 누릅니다 for a button, 선택합니다 for a list item, option or check box, 입력합니다 for typed text, 실행합니다 for a command, 엽니다 for a page, file or app. 클릭합니다 and 탭합니다 do not appear. | One verb per kind of action, true on a mouse and a touch screen. |
| A list's lead line is a sentence ending in a period: 각 상태의 의미는 다음과 같습니다. | A Korean sentence does not end in a colon. |
| 能 and 可以 stay an ability: …할 수 있습니다. 不用 and 不需要 are …할 필요가 없습니다 or …지 않아도 됩니다, never …지 않습니다. | A plain statement turns an ability into a fact and "no need to" into an order. |

## Words

| Do not write | Write | Reason |
| --- | --- | --- |
| 설치를 진행합니다, …에 대해 …을 수행합니다 | 설치합니다 | calque of 进行 and 对…进行 |
| 해당 (for 该) | 이, 그, or the noun again | a pronoun with one referent only |
| …하는 것이 가능합니다 | …할 수 있습니다 | calque |
| 가지고 있습니다 (for 有) | 있습니다 | calque of "have" |
| …에 있어서, …을 통하여 (for 通过 or via) | …에서, …로 | Japanese and English calques |
| 실현합니다 (for 实现) | the concrete result | calque |
| a third 의 in one noun phrase | a second sentence | like the 的 chain, the reader loses the head noun |
| 또한, 게다가, 더불어, 그리고 at a sentence's start | delete; order the sentences | formal transition, a machine tell |
| 결론적으로, 요약하면, 정리하면 | delete the paragraph | the page has no summary |
| 참고로, …에 유의하십시오, …라는 점을 기억하십시오 | the fact alone | announces instead of stating |
| 현재, 지금 (outside a quoted label) | delete, or 사용 중인, 설치된 | dates the page |
| 간단히, 손쉽게, 그냥, 단순히, 물론 | delete | tells a stuck reader they are slow |
| 강력한, 완벽한, 원활한, 심리스, 원스톱, 혁신적 | the number, the list, or delete | marketing |
| 등등, … 등 at the end of a full list | the items | the list is complete |
| 친구, 동기 (for 同学) | 상대방, 게스트; 친구 only on the home page | a manual names a role |
| 기계 (for a joined computer) | 머신 | ui_text.md |
| 시스템 (for an operating system, in prose) | 운영 체제; the heading 支持的系统 is 지원 시스템 | 머신 and 운영 체제 stay apart |
| 에이전트 (for 智能体, an AI program) | AI 에이전트 | 에이전트 alone is Neutrino's agent |
| 에이전트 머신 | 이 머신 | not a term of the site |
| 한 벌 (for 一套, 一份) | 하나 | 벌 counts clothes |
| 한 번에, 클릭 한 번으로 (for 一键) | 원클릭으로 | one name for one thing |
| 이보다 새 버전 | 이보다 새로운 버전 | 새 takes no comparison |

Terms fixed beyond ui_text.md:

| Chinese | Korean |
| --- | --- |
| 国际版, 国内版, 中国大陆 | 국제판, 중국판, 중국 본토 |
| 一键部署 X (an app page title) | X 원클릭 배포 |
| 卸载 (an app or a package), 删除 (an entry) | 제거, 삭제 |
| 配置 (the noun), 设置 (a setting, the page) | 구성, 설정 |
| 密码 (in prose) | 비밀번호; a bold label keeps the interface's 암호 or 비밀번호 |
| 下载 | 다운로드합니다 |
| 弹窗, 侧栏, 勾选 | 대화 상자, 사이드바, 선택 |
| 文件夹, 目录 | 폴더, 디렉터리 |
| 访客 (of an App share) | 게스트 |
| 智能路由 | 스마트 라우팅 |
| 启用的账户 (in prose) | 사용 설정된 계정; the label is **사용하는 계정** |
| 发布方 (of an app) | 게시자 |
| 来源 (the chip) | 출처 |
| 第三方 | 타사 |
| 行 (a row on screen), 一节 or 栏 (a section on screen), 一节 (a section of the page) | 행, 섹션, 절 |
| 左侧栏 | 왼쪽 사이드바 |
| 卡片亮起 | 카드가 강조 표시되면 |
| 监听 | 수신 대기 |
| 重启 | 다시 시작 |
| 确认框 | 확인 대화 상자 |
| 声明 (a service) | 선언 |
| 端口转发, 设置转发; 转发 (a client's) | 포트 포워딩; 포워딩 |
| 读取日期, 官网 (a vendor table) | 확인 날짜, 공식 웹사이트 |
| 实人验证 | 본인 인증 |
| 开启, 关闭 (a state) | 켜짐, 꺼짐 |
| 服务的网络 | 담당하는 네트워크 |
| 移动网络 | 모바일 데이터 |
| 静默安装 | 사용자 입력 없이 설치 |
| 主目录, 其他 shell | 홈 디렉터리, 기타 셸 |
| 大模型, 隔离 | 대규모 언어 모델, 격리 |

## Punctuation and spacing

| Rule | Reason |
| --- | --- |
| Half-width punctuation throughout: `.` `,` `?` `!` `:`. | Korean uses the Latin marks. |
| A direct quotation or a typed value in prose uses " "; an inner quotation or an emphasized word uses ' '. An interface label is bold, never quoted. | 문장 부호; the reader matches bold text to the screen. |
| A particle attaches to the word before it, Latin or bold: VS Code를, **저장**을, `nhub`로. Its form follows how the last syllable is read: GitHub을, GitHub이, Gitea에서, `exec`을, `pkexec`이, XeLaTeX을, `deepseek`를. | 맞춤법, and a wrong form reads as a machine's. |
| Bold that ends in `.`, `…`, `?`, `!`, `:`, `+` or `)` is followed by a space and a noun: **연결할 수 없음.** 메시지. A particle written straight after such `**` breaks the bold. | CommonMark closes bold there only before a space or punctuation. |
| Words are spaced by 띄어쓰기; a Latin word stands as its own word with spaces around it. | 맞춤법. |
| A number and a unit take a space: 5 GB, 6.7 Mbps, 30 MB. A Korean counter attaches: 11가지, 20대, 5초, 3개. `%` and `°C` attach. | 맞춤법 and the Microsoft guide. |
| A range uses `~` without spaces: 5~30초. | 문장 부호. |
| Parentheses are half-width and attach to the word before: 원격 데스크톱(Remote Desktop). | 문장 부호. |
| No em dash and no `―` inside a sentence; a comma, a period or parentheses do the work. | `SKILL.md` bans it in every language, and it is the strongest machine tell. |

## What stays as is

| Item | Rule |
| --- | --- |
| Code | A code block and an inline code span are byte-identical to the Chinese page; a placeholder there is English kebab-case, such as `<file>`, and the sentence before its first use says in Korean what replaces it. |
| Program output | What the program prints. `nclient`, `nhub` and `nagent` print English, so their output stays English. |
| Interface label | Bold, as the Korean interface shows it. A third-party program with a Korean interface gives its Korean label; one without gives its English label. |
| Chinese-only third-party screen | The Chinese label in bold, its Korean meaning in parentheses after it: **设备接入方法**(기기 접속 방법). |
| A list of interface languages | Each language under its own name, as the interface shows it: 简体中文, 繁體中文, English, 日本語, 한국어, Türkçe, Русский, Deutsch. |
| Names | Products, vendors, protocols and programs keep their spelling: Gitea, NetBird, EasyTier, SSH, xray, cc-switch. 思源笔记 is SiYuan. |
| Pictures | The `/guide/en/` file of each Chinese picture, or the `/guide/zh/` one where no English file exists; alt text and title in Korean. |
| Structure | Frontmatter keys, headings, steps, tables, pictures, links and code blocks in the Chinese page's order and count. |

## Headings and anchors

| Rule | Reason |
| --- | --- |
| A heading is a noun phrase or a `-기` form: 허브 설치, 버전 바꾸기. Never a 합니다 sentence, a question, or a heading ending in punctuation. | Headings are scanned in a sidebar. |
| Latin names in a heading keep their official case; Korean has none to set. | Sentence case has no Korean equivalent. |
| A heading shared by many pages is one wording everywhere: 지원 시스템, 여러 계정 지원, 설치, 사용, 공유, 설정, 주의 사항, 제거. | The reader learns one sidebar. |
| A link reaches a translated heading by its VitePress anchor: Latin lowercased, spaces and punctuation turned into `-`, Hangul kept, as in `/ko/deploy/on_a_machine#계정-더-추가`. | The anchor is generated from the Korean heading text. |
| A heading change updates every link to it in the same commit, and every anchor resolves to a heading of its target page. | A dead anchor drops the reader at the top of the page. |
| Link text is the target page's title or heading: [허브 참가](/ko/access/join)를 참조하십시오. | The reader scans links out of context. |
