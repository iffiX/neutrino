# German register

A German page of the site translates the English page at the same path, and its
writer reads the Chinese page beside it to check the meaning. The page reads as a
native technical writer's page: nothing in it keeps the English or the Chinese
clause order.

## Authorities

| Guide | What it settles here |
| --- | --- |
| Microsoft Sprach- und Stilrichtlinien für Deutsch (German Style Guide) | the voice with «Sie», the imperative step, interface verbs, capitalisation of titles and labels |
| Microsoft Terminology (Language Portal) | the German word for a general computing term the de catalog does not give |
| Duden, Die deutsche Rechtschreibung, and the Amtliches Regelwerk des Rats für deutsche Rechtschreibung | spelling, capitalisation, hyphens in compounds such as «AI-Gateway», commas |
| DIN 5008 | numbers, units, the space before a unit and before the percent sign, dates |
| Wolf Schneider, «Deutsch für Profis»; Duden, «Briefe und E-Mails gut und richtig schreiben», chapter on Nominalstil | verbal nouns, Amtsdeutsch, empty words and their plain replacements |
| `ui_text.md`, "The fixed names in every language", and the `de` catalogs | every product name and every interface label |

## Voice

| Rule | Reason |
| --- | --- |
| The reader is «Sie», always capitalised, with «Ihr» and «Ihnen»; the writer is absent: no «wir», «uns», «unser», «lassen Sie uns». | A manual page is not a letter, and the writer is not beside the reader. |
| Present tense. «wird» plus infinitive only for an event at a stated later moment; no promise of a feature. | The page describes what exists now. |
| A step is one imperative sentence with «Sie»: «Öffnen Sie», «Klicken Sie auf», «Wählen Sie», «Geben Sie … ein», «Führen Sie … aus». Never the bare infinitive («Panel öffnen») in a step and never «Sie müssen das Panel öffnen». | The Sie imperative is the German instruction; a bare infinitive reads as a label. |
| Interface verbs: «klicken Sie auf» for a button, a row, a card or a tab on a computer; «tippen Sie auf» on a phone; «wählen Sie» for an entry in a list or menu; «haken Sie … an» and «entfernen Sie den Haken bei …» for a checkbox; «schalten Sie … ein» or «aus» for a switch; «geben Sie … ein» for a field; «führen Sie … aus» for a command. English `select` is translated by what is selected. | One English verb covers several German ones; the reader expects the verb that fits the control. |
| A condition or a place comes first, and the verb follows in second position: «Klicken Sie auf dem Tab **ZCode** auf **Installieren**.», «Hat der Rechner nur einen Port, überspringen Sie diesen Schritt.» | The reader finds the place before the action. |
| «können» states an option only; a requirement says «müssen» or states the consequence. «sollten» does not appear. | «sollten» leaves the reader asking what happens if not. |
| Active voice with the acting component named: «Der Agent lädt die Datei herunter», not «Die Datei wird heruntergeladen», when the actor matters. | A passive hides which component acts. |
| A program does what it performs: startet, schreibt, gibt zurück, lehnt mit einem Code ab. It never will, wartet, entscheidet, fragt or weigert sich in prose. | Volition handed to a program hides the mechanism. |
| A sentence holds at most 20 words and two clauses; a paragraph at most four sentences. A sentence whose verb lands at the end of a long subordinate clause is split. | German puts the verb last in a subordinate clause; a long clause hides it. |
| A result sentence follows a step only when the screen does not show it: «Zeigt der Tab **bereit**, ist die Installation abgeschlossen.» | A result the reader already sees repeats the step. |

## Words

### Banned words

| Do not write | Reason | Write |
| --- | --- | --- |
| einfach, ganz einfach, lediglich, natürlich, offensichtlich | tells a stuck reader they are slow | delete |
| bitte | a step is not a request | delete |
| Beachten Sie, dass; Es ist wichtig zu beachten; Hinweis: inside a sentence | announces instead of stating | the fact alone |
| derzeit, momentan, aktuell, zurzeit | dates the page | delete |
| mittels, seitens, bezüglich, hinsichtlich, im Rahmen von | Amtsdeutsch | mit, von, zu, bei |
| erfolgen, durchführen, vornehmen plus a verbal noun («die Installation erfolgt») | Nominalstil hides the actor | the verb with its subject: «der Agent installiert» |
| ermöglicht, erlaubt Ihnen | frames a feature in the passive | what the reader does |
| leistungsstark, nahtlos, robust, umfassend, intuitiv, einzigartig | unmeasured praise | the number, the list, or delete |
| oben, unten, obige, untenstehende (for parts of the page) | breaks when content moves | «folgende», «vorige», or a link |
| usw., etc., u. a., bzw. | abbreviations read badly | list the items, «oder», «und» |
| downloaden, einloggen, updaten, User, Device, Feature, klicken auf den Button | Denglisch | herunterladen, anmelden, aktualisieren, Benutzer, Gerät, Funktion, klicken Sie auf **…** |

### Calques

| Source shape | Wrong in German | Write |
| --- | --- | --- |
| `you can X` as a step | «Sie können das Panel öffnen.» | the imperative: «Öffnen Sie das Panel.» |
| `X lets you Y`, `X allows Y` | «X ermöglicht es Ihnen, …» | the action with its actor: «Mit X …», or the program's own verb |
| `X is the feature that…` | «X ist die Funktion, die …» as a long relative chain | the generic noun first: «Die Funktion X …», then a verb |
| `make sure that` | «Stellen Sie sicher, dass …» | «Prüfen Sie, ob …» |
| possessive chains (`the hub's agent's account`) | «das Konto des Agents des Hubs» | at most two genitives; split the phrase |
| 把 X 变成 Y, `turns X into Y` | «verwandelt einen Ordner in ein Laufwerk» | the verb of the mechanism: «bindet einen Ordner als Laufwerk ein» |
| 一键, `one-click` | «Ein-Klick-», «per Knopfdruck» | «mit einem Klick» |
| 打开 a switch, `turn on` a row | «öffnen Sie die Zeile» | «schalten Sie … ein» |
| 系统, `system` (a computer joined to the hub) | «System» | «Rechner» |
| `classmate`, `friend` (同学) on a guide page | «Klassenkamerad», «Freund» | «Besucher», «andere Person»; «Kommilitone» only on the home page |
| `not X but Y` (不是……而是……) | «nicht X, sondern Y» | state Y alone |
| a count before a list (`two kinds`) | «Es gibt zwei Arten:» | name the kinds in the lead-in line, then one bullet each |

### Terms fixed beyond ui_text.md

| Thing | German |
| --- | --- |
| one-click deploy; an app page's title | mit einem Klick bereitstellen; «<App> mit einem Klick bereitstellen» |
| the two editions | China-Ausgabe, internationale Ausgabe |
| a module's tab, a dialog, a card, a checkbox | Tab, Dialog, Karte, Kästchen |
| the sidebar | linke Seitenleiste |
| AI agents, AI harnesses (categories) | AI-Agenten, AI-Harnesses, as the catalog shows them |
| Apple silicon | Apple Silicon |
| an obsolete app | veraltet |
| the column of the first version | Erste Version von Neutrino Hub |
| app page headings | Unterstützte Systeme, Mehrere Konten, Installieren, Verwenden, Freigeben, Hinweise, Einstellungen, Deinstallieren |
| a physical computer, a phone | Computer, Smartphone; a computer joined to the hub is a Rechner |
| a system's page in the panel | Rechnerseite, never «Seite des Rechners» |
| the agent | der Agent, des Agenten, dem Agenten, den Agenten, plural die Agenten; the page name **Agents** and the label **Alle Agents** stay as the catalog has them |
| an AI tool | AI-Tool, Tool; never «Werkzeug» |
| a conversation with a model; a session | Unterhaltung; Sitzung; a chat page is a Chatseite |
| an account's home folder | Benutzerordner |
| exit code in prose | Exit-Code; a bold panel label keeps the catalog's «Exitcode» |
| the page share.neutrinohub.net serves | Freigabeseite |
| ComfyUI custom nodes | Custom Nodes |
| identity checks of the frp services | Identitätsprüfung (SakuraFrp), Personenprüfung (OpenFrp), Klarnamenprüfung (ChmlFrp) |
| "that system", "that program" | dieser Rechner, dieses Programm; never «jener» |

### Fixed sentences

| Source | German |
| --- | --- |
| Join your phone or computer to the hub first; see Join a hub. | Lassen Sie Ihr Smartphone oder Ihren Computer zuerst dem Hub beitreten, wie [Dem Hub beitreten](/de/access/join) beschreibt. |
| …; see [page]. | …, wie [Seite](…) beschreibt. A sentence «Siehe [Seite].» does not stand alone. |
| Select Uninstall to confirm. | Klicken Sie zum Bestätigen auf **Deinstallieren**. |
| Select Done to close the dialog. | Klicken Sie dann auf **Fertig**, um den Dialog zu schließen. |
| Expires defaults to 7 days. | **Gültigkeit** ist standardmäßig auf 7 Tage eingestellt. |
| It asks [y/N] first; --yes skips it. | Er zeigt zuerst die Abfrage `[y/N]`, und `--yes` überspringt sie. |
| Try again. | Versuchen Sie es erneut. «Klicken Sie erneut» only with the button named. |
| the message shows why | Die Meldung nennt den Grund. |
| Select <app> (a card of the Add module dialog), as a picture title | «Auf <App> klicken» |

A Latin name never joins a German noun in one compound and never takes an ending: a
noun beside it carries the case, «der Tab **Claude Code**», «das Konto `lab`», «die
Seite von NetBird». A placeholder follows the same rule (`ui_text.md`). A status in
bold is the catalog's text, often lowercase: **bereit**, **läuft**.

## Punctuation and spacing

| Rule | Reason |
| --- | --- |
| Quotes are „…“, inside them ‚…‘. A label inside a picture title or alt text, where bold is impossible, stands in its catalog form without marks. | German typography; the alt text is read aloud. |
| A bold label stands in its own form and is not inflected: «klicken Sie auf **Installieren**», «unter **Verfügbare Konten**». | The reader matches the bold text against the screen letter for letter. |
| No em dash (—) and no spaced en dash (–) as a Gedankenstrich anywhere in prose; a comma, a period, a colon or parentheses do the work. A range is written with «bis». | The dash is the strongest machine tell. |
| After a colon, a full sentence starts with a capital; a word or a list does not. | The Duden rule; it keeps a colon from hiding a second sentence. |
| A number and its unit take one space: 10 MB, 30 Minuten, 6,7 Mbit/s; the percent sign also takes one: 50 %. Prices keep the source's form: $99, ¥1500. | DIN 5008, without changing figures the source quotes. |
| Prose numbers use a decimal comma and a space between thousands from five digits: 6,7; 10 000. Code, versions, addresses and dates keep the source's form. | German number format, without changing anything the reader types. |
| A compound of a Latin word or an abbreviation and a German word takes a hyphen: AI-Gateway, SSH-Schlüssel, Git-Repository, Exit-Knoten. A compound of German words is written as one word: Rechnerseite, Standardkonto. | The Duden rules for compounds. |

## What stays as is

| Item | Rule |
| --- | --- |
| Code blocks and inline code | byte-identical to the English page: commands, paths, keys, values |
| Placeholders | English kebab-case inside code, as the English page has them (`<hub>`, `<file>`); the sentence before the first use says in German what replaces it |
| Program output | what the program prints; `nhub`, `nagent` and `nclient` print English, so their output blocks and quoted messages are English |
| A third-party screen with an English interface | its English label, bold, as the screen shows it |
| A third-party screen that exists only in Chinese | its Chinese label, bold, with the German meaning in brackets after it: **隧道管理** (Tunnelverwaltung) |
| A system dialog of Android, iOS, Windows or macOS | its label as that system shows it in German |
| A list of interface languages | each language under its own name, as the interface shows it: English, 简体中文, 繁體中文, 日本語, 한국어, Türkçe, Русский, Deutsch |
| Product, vendor and program names | their own Latin spelling |

## Headings and anchors

| Rule | Reason |
| --- | --- |
| A heading is a noun phrase or a nominalised infinitive: «Mehrere Konten», «Version wechseln», «Installieren». The first word and every noun are capitalised, as German spelling requires; no end punctuation, no bold inside. | Headings are scanned in the sidebar and the outline. |
| A heading has the same level and position as in the English page. | The checker and the reader compare pages heading by heading. |
| The anchor of a heading is what VitePress builds from it: lowercase, spaces and punctuation to one hyphen, umlaut dots dropped, so «ä» becomes «a», «ö» «o» and «ü» «u», while «ß» stays. «Weitere Konten hinzufügen» is `#weitere-konten-hinzufugen`; a second heading with the same text gets `-1`. | A link that guesses the anchor lands at the top of the page. |
| A link to a heading on another page uses the anchor of that page's German heading, never the English anchor, and a renamed heading changes every link to it in the same commit. | The reader stays on the target section in their own language. |
