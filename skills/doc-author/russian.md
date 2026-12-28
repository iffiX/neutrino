# Russian register

A Russian page of the site translates the English page at the same path, and its
writer reads the Chinese page beside it to check the meaning. The page reads as a
native technical writer's page: nothing in it keeps the English or the Chinese
clause order.

## Authorities

| Guide | What it settles here |
| --- | --- |
| Microsoft Russian Style Guide | the voice with «вы», the imperative step, interface verbs, capitalisation of titles and labels |
| Microsoft Terminology (Language Portal) | the Russian word for a general computing term the ru catalog does not give |
| Правила русской орфографии и пунктуации (полный академический справочник под ред. В. В. Лопатина) | spelling, «ё», hyphens in compounds such as «AI-шлюз», commas and colons |
| Д. Э. Розенталь, «Справочник по правописанию и литературной правке» | punctuation that is not plain, quotes inside quotes, agreement with Latin names |
| ГОСТ 8.417 | unit symbols and the space between a number and its unit |
| Нора Галь, «Слово живое и мёртвое»; М. Ильяхов, Л. Сарычева, «Пиши, сокращай» | канцелярит, verbal nouns, calques, empty words and their plain replacements |
| `ui_text.md`, "The fixed names in every language", and the `ru` catalogs | every product name and every interface label |

## Voice

| Rule | Reason |
| --- | --- |
| The reader is «вы», always lowercase; the writer is absent: no «мы», «давайте», «наш». | A manual page is not a letter, and the writer is not beside the reader. |
| Present tense. «Будет» only for an event at a stated later moment; no promise of a feature. | The page describes what exists now. |
| A step is one imperative sentence: «Откройте», «Нажмите», «Выберите», «Введите», «Выполните». Never the infinitive («Открыть панель») and never «Вам нужно открыть». | The imperative is the Russian instruction; an infinitive reads as a heading. |
| Interface verbs: «Нажмите» for a button, «Выберите» for a row, a card, a tab or a menu item, «Отметьте» for a checkbox, «Включите» for a switch, «Введите» for a field, «Выполните» for a command, «Откройте» for a page or a file. English `select` is translated by what is selected. | One English verb covers several Russian ones; the reader expects the verb that fits the control. |
| A condition or a place comes first: «На вкладке **ZCode** нажмите **Установить**.», «Если у машины один порт, пропустите этот шаг.» | The reader finds the place before the action. |
| «Можно» states an option only; a requirement says «нужно» or states the consequence. «Следует» does not appear. | «Следует» leaves the reader asking what happens if not. |
| Active voice with the acting component named: «Агент загружает файл», not «Файл загружается» when the actor matters. | A reflexive passive hides which component acts. |
| A program does what it performs: запускает, записывает, возвращает, отклоняет с кодом. It never хочет, ждёт, решает, спрашивает or отказывается in prose. | Volition handed to a program hides the mechanism. |
| A sentence holds at most 20 words and two clauses; a paragraph at most four sentences. An English sentence that grows past this in Russian is split. | Russian inflection makes long sentences hard to parse; the verb gets lost. |
| A result sentence follows a step only when the screen does not show it: «Когда вкладка покажет **доступно**, установка завершена.» | A result the reader already sees repeats the step. |

## Words

### Banned words

| Do not write | Reason | Write |
| --- | --- | --- |
| просто, легко, всего лишь, очевидно | tells a stuck reader they are slow | delete |
| пожалуйста | a step is not a request | delete |
| обратите внимание, стоит отметить, важно понимать | announces instead of stating | the fact alone |
| в данный момент, на данный момент, пока что | dates the page | delete |
| для того чтобы, в случае если, в связи с тем что | канцелярит | чтобы, если, потому что |
| данный | канцелярит | этот |
| осуществлять, производить, выполнять + verbal noun («производится установка») | a verbal noun hides the actor | the verb with its subject: «агент устанавливает» |
| позволяет, даёт возможность | frames a feature in the passive | what the reader does |
| мощный, удобный, бесшовный, надёжный, уникальный, комплексный | unmeasured praise | the number, the list, or delete |
| выше, ниже (for parts of the page) | breaks when content moves | «следующий», «предыдущий», or a link |
| и т. д., т. е., напр. | abbreviations read badly | list the items, «то есть», «например» |
| кликнуть, тапнуть, юзер, девайс, залогиниться, дефолтный | slang | нажать, пользователь, устройство, войти, по умолчанию |
| следует (in any sense: "should", "follows a row") | ambiguous, and a program follows nothing | «определяет», «совпадает с», or state the requirement |
| является, представляет собой | канцелярит | the generic noun first, or a plain verb |
| запрашивает, просит, спрашивает (of a program or device) | volition | «показывает запрос», «показывает вопрос» |
| X создаёт ссылку через общий доступ к приложению | the person creates the link | «Для X можно создать ссылку через общий доступ к приложению» |

### Calques

| Source shape | Wrong in Russian | Write |
| --- | --- | --- |
| `you can X` as a step | «Вы можете открыть панель.» | the imperative: «Откройте панель.» |
| `X lets you Y`, `X allows Y` | «X позволяет вам…» | the action with its actor: «В X вы…», or the program's own verb |
| `X is the feature that…` | «X является функцией, которая…» | the generic noun first: «Функция X…», then a verb |
| `make sure that` | «Убедитесь в том, что…» | «Проверьте, что…» |
| possessive chains (`the hub's agent's account`) | «учётная запись агента хаба» stacked three deep | at most two genitives; split the phrase |
| 把 X 变成 Y, `turns X into Y` | «превращает папку в диск» | the verb of the mechanism: «подключает папку как диск» |
| 一键, `one-click` | «одной клавишей» | «в один клик» |
| 打开 a switch, `turn on` a row | «откройте строку» | «включите» |
| 系统, `system` (a computer joined to the hub) | «система» | «машина» |
| `classmate`, `friend` (同学) on a guide page | «одноклассник», «друг» | «посетитель», «другой человек»; «одногруппник» only on the home page |
| `not X but Y` (不是……而是……) | «не X, а Y» | state Y alone |
| a count before a list (`two kinds`) | «Есть два вида:» | name the kinds in the lead-in line, then one bullet each |

### Terms fixed beyond ui_text.md

| Thing | Russian |
| --- | --- |
| one-click deploy; an app page's title | развёртывание в один клик; «Развёртывание <App> в один клик» |
| the two editions | версия для Китая, международная версия |
| a module's tab, a dialog, a card | вкладка, диалоговое окно, карточка |
| the sidebar | боковая панель слева |
| the router mode and a router | роутер, as the Network page shows it |
| AI agents, AI harnesses (categories) | AI-агенты, AI-оболочки |
| Apple silicon | Apple Silicon |
| an obsolete app | устарел |
| the column of the first version | Первая версия Хаба Neutrino |
| app page headings | Поддерживаемые системы, Установка, Использование, Общий доступ, Важно, Настройки, Удаление |
| a visitor of an App share | посетитель, never «гость» |
| an AI provider; a DNS, frp, hosting or proxy-node provider | провайдер; поставщик |
| a system service (systemd, Windows) | служба; «Сервисы» names only the panel page |
| the desktop client | настольный клиент |
| an app's entry (web or port) | точка входа |
| the yellow notice under a field or on a bar | жёлтое предупреждение |
| a chip on a tab (source, kind, Obsolete) | метка |
| the transport's first message | первое сообщение |
| round trip time | время приёма-передачи |
| a red frame in a picture | выделена красным |
| the picture title "Confirm" | Подтвердите |
| "Optional:" at the start of a step | Необязательно. |
| the sidebar, with its preposition | на боковой панели слева |
| the account list of a module tab | список **Включённые учётные записи** |
| an operating system as a place | в Linux, в Windows, в macOS |

The hub's full name declines on «Хаб» only: «Хаба Neutrino», «Хабом Neutrino». A
Latin name never takes a case ending; a noun beside it carries the case: «в программе
NetBird», «модуль ZCode», «учётной записи `lab`». A status in bold is the catalog's
text in its own case, often lowercase: **доступно**, **работает**.

## Punctuation and spacing

| Rule | Reason |
| --- | --- |
| Quotes are «ёлочки»; inside them „лапки“. A label inside a picture title, where bold is impossible, is in «ёлочки». | Russian typography; the reader still sees which words are the label. |
| A bold label stands in its own form and is not inflected: «нажмите **Установить**», «в разделе **Модели**». After a preposition or in an object slot, a noun carries the case: «в поле **Пароль**», «в окне **Настроить**», «после переключателя **Автообновление**». | The reader matches the bold text against the screen letter for letter. |
| A link to a whole page is «на странице [Title]»; a link to a heading is «в разделе [Heading]». Link text is the target's title. | The reader knows whether the link leaves the page. |
| No em dash (—) and no en dash used as a dash anywhere in prose. A definition does not use «X — это Y» and does not replace the dash with a colon or a bare «это»: put the generic noun first («Настольный агент ZCode от Z.ai…») or use a verb («ZCode работает как…», «…называется ZCode»). | The dash is the strongest machine tell; a colon or a bare «это» in its place breaks Russian punctuation. |
| An English colon that introduces an explanation becomes a full sentence or a comma clause in Russian. A colon stays before a list, a value or a code. | A Russian colon reads as «because» or «namely» and stacks badly. |
| A number and its unit take one space: 10 МБ, 4 ГиБ, 62 МиБ, 30 мин, 6,7 Мбит/с; the percent sign takes none: 50%. Units in Russian symbols, after ГОСТ 8.417. | The national standard for units. |
| Prose numbers use a decimal comma and a space between thousands: 6,7; 10 000. Code, versions, addresses and dates keep the source's form. | Russian number format, without changing anything the reader types. |
| Latin words and numbers stand in the Russian sentence with ordinary spaces; a compound of a Latin word and a Russian word takes a hyphen: AI-шлюз, SSH-ключ, Git-репозиторий. | The academic rules for compounds. |
| «ё» is written wherever the word has it: учётная, удалённый, всё. | It separates words such as «все» and «всё». |

## What stays as is

| Item | Rule |
| --- | --- |
| Code blocks and inline code | byte-identical to the English page: commands, paths, keys, values; a `::: code-group` tab title is translated |
| Placeholders | English kebab-case inside code, as the English page has them (`<hub>`, `<file>`); the sentence before the first use says in Russian what replaces it |
| Program output | what the program prints; `nhub`, `nagent` and `nclient` print English, so their output blocks are English |
| A third-party screen with an English interface | its English label, bold, as the screen shows it |
| A third-party screen that exists only in Chinese | its Chinese label, bold, with the Russian meaning in brackets after it: **隧道管理** (управление туннелями) |
| A system dialog of Android, iOS, Windows or macOS | its label as that system shows it in Russian |
| A list of interface languages | each language under its own name, as the interface shows it: English, 简体中文, 繁體中文, 日本語, 한국어, Türkçe, Русский, Deutsch |
| Product, vendor and program names | their own Latin spelling, never transliterated |

## Headings and anchors

| Rule | Reason |
| --- | --- |
| A heading is a noun phrase in sentence case: «Смена версии», «Добавление учётной записи». No infinitive, no imperative, no end punctuation. An English imperative heading (`Install`) becomes a noun («Установка»). | Headings are scanned in the sidebar and the outline. |
| A heading has the same level and position as in the English page. | The checker and the reader compare pages heading by heading. |
| The anchor of a heading is what VitePress builds from it: lowercase, spaces and punctuation to one hyphen, diacritics dropped, so «й» becomes «и» and «ё» becomes «е». «Смена версии» is `#смена-версии`, «Настройки» is `#настроики`; a second heading with the same text gets `-1`. | A link that guesses the anchor lands at the top of the page. |
| A link to a heading on another page uses the anchor of that page's Russian heading, never the English anchor, and a renamed heading changes every link to it in the same commit. | The reader stays on the target section in their own language. |
