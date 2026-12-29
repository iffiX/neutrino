# Security notices

How a weakness in a published version is announced: its number, the issue,
the GitHub advisory, the CVE and the release notes line. How a finding is
scored is in [../design/security/model.md](../design/security/model.md); the
reporter's side is in [SECURITY.md](../../../SECURITY.md).

## When a notice is made

| Rule | Reason |
| --- | --- |
| A weakness at 7.0 or higher in a published version gets the next `NSEC-<year>-<n>`: one more than the highest number among the repository's advisories, starting at 1 each year. | People who installed that version need to learn of it; a number that never repeats ties the issue, the advisory, the commits and the notes together. |
| A weakness found and fixed before any version holding it was published gets no number and no notice. | Nobody installed it. |
| Until the fix is published, the weakness appears in no tracked file, commit message, issue or CI log, and its fix commits stay local until the tag. | The repository is public. |

## The issue

| Rule | Reason |
| --- | --- |
| An outside report that holds gets its issue at once, titled `Security: NSEC-<year>-<n> (<severity>), fix planned for <version>`. A finding of Neutrino's own review gets its issue on the day the fix is published, titled `Security: NSEC-<year>-<n> (<severity>), fixed in <version>`. | A reporter's issue tells people a fix is coming; an own finding has nothing to announce before its fix. |
| `<severity>` is the CVSS rating word: Low, Medium, High or Critical. | It matches the advisory. |
| The body is one short paragraph in English, the same in Chinese, then the list: `ID / 编号`, `Severity / 严重程度` with the CVSS score, `Affected / 受影响` for a fixed one, `Expected fix / 预计修复` or `Fixed / 修复`, `Advisory / 安全公告` once published, and the line `Process / 流程` linking SECURITY.md. | Readers of both languages find the same facts in the same place. |
| Before the fix is published the body names no package detail, file, cause or way to use it. | The details wait for the fix. |
| The issue links the advisory and is closed on the day the advisory is published. | The advisory is the record from then on. |

## The advisory

| Field | Rule |
| --- | --- |
| Title | `NSEC-<year>-<n>: <what happens>`, one sentence naming the part and the harm, such as `NSEC-2026-001: Linux desktop client mount helper allows local privilege escalation through CIFS option injection`. |
| Package | The package name with hyphens, `neutrino-hub`, `neutrino-agent` or `neutrino-client`, with the system in parentheses when one system alone is affected: `neutrino-client (Windows)`. Ecosystem `Other`. One row per affected package. |
| Affected versions | `>= <first>, <= <last>`: the first published version holding the weakness, by the history of the code, and the last before the fix. |
| Patched versions | The version that fixes it. |
| Severity | The CVSS 3.1 vector, so the score and the word follow from it. |
| Weakness | The one CWE that names the cause. |
| Summary | Starts with `NSEC-<year>-<n>.`, then two or three sentences: what the part does, what was missing, what someone could do with it. |
| Details | The cause, one paragraph per point, each naming its file or function. Then one paragraph `Fix (<version>): ...` saying what the fixed version does and that the reader upgrades. A finding of Neutrino's own review ends with one paragraph `Found by ...`: which review (patch or full, see "Security design" in the README), the AI model the reviewer actually was, and the second reviewer. |
| Proof of concept | What was run, on which system and version, and what it showed before and after the fix. No ready-to-run exploit. |
| Impact | Starts with the kind of harm, then the affected versions and systems, who can do it and what they need. |
| Credits | An outside reporter is credited under the name and role they ask for. A finding of Neutrino's own review credits nobody; the `Found by` paragraph says how it was found. |

| Rule | Reason |
| --- | --- |
| The advisory is written in English. | GitHub's advisory database and CVE records are read in English. |
| A CVE is requested through GitHub before the advisory is published, and the advisory is published on the day the fix is. | People learn of the weakness the day they can upgrade past it. |
| The advisory is published after the release itself. | Its patched version must exist when people read it. |

## The release notes

The release that fixes it has one `security:` line per number, written as
what the version does now and naming the number:
`security: the Windows client uses a transport pipe only when its own transport serves it (NSEC-2026-002)`
([release.md](release.md), "Changelog entries").
