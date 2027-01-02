/**
 * The catalogs, and the one function every screen words itself through.
 *
 * A catalog is a flat JSON object of whole sentences under `ui.<area>.<thing>`
 * keys, one file per page group, and the loader merges every file of a
 * language into one map. A key the current language has no sentence for falls
 * back to English, and a key English does not have either renders as itself,
 * so a missing translation is a visible key rather than a blank screen.
 *
 * The language is panel-wide and lives on the box: the page reads it from
 * `/api/hub/display` before its first render and `setLanguage` moves every
 * open screen at once.
 */

import { useSyncExternalStore } from "react";

/** The languages this panel ships. Anything else reads as the first. */
export const LANGUAGES = [
  "en",
  "zh-CN",
  "zh-TW",
  "ja",
  "ko",
  "tr",
  "ru",
  "de",
] as const;

export type Language = (typeof LANGUAGES)[number];

export const LANGUAGE_DEFAULT: Language = "en";

/** The parts of a Chinese locale tag that ask for Traditional characters. */
const TRADITIONAL_CHINESE_PARTS = ["tw", "hk", "mo", "hant"];

/** What each language calls itself; a picker never translates its own list. */
export const LANGUAGE_NAMES: Record<Language, string> = {
  en: "English",
  "zh-CN": "简体中文",
  "zh-TW": "繁體中文",
  ja: "日本語",
  ko: "한국어",
  tr: "Türkçe",
  ru: "Русский",
  de: "Deutsch",
};

/** One language's sentences, by key. */
type Catalog = Record<string, string>;

const CATALOGS: Record<Language, Catalog> = byLanguage(
  import.meta.glob<Catalog>("./locales/*/*.json", {
    eager: true,
    import: "default",
  }),
);

const listeners = new Set<() => void>();

let currentLanguage: Language = LANGUAGE_DEFAULT;

/**
 * The sentence this key names, with `{name}` filled in from `params`.
 *
 * A placeholder with nothing to fill it stays as it is written, which reads
 * as the mistake it is rather than as an empty space.
 */
export function t(
  key: string,
  params: Record<string, string | number> = {},
): string {
  const sentence =
    CATALOGS[currentLanguage][key] ?? CATALOGS[LANGUAGE_DEFAULT][key] ?? key;
  return sentence.replace(/\{(\w+)\}/g, (placeholder, name: string) => {
    const value = params[name];
    return value === undefined ? placeholder : String(value);
  });
}

/** The marks around a name inside a title, the Unicode isolates. */
const NAME_START = "\u2068";
const NAME_END = "\u2069";

/** Marks a text as a name inside a title. */
export function asName(text: string): string {
  return `${NAME_START}${text}${NAME_END}`;
}

/** The sentence this key names, as `t` returns it, with every value of
 * `params` marked as a name. A dialog's head draws a name in mono. */
export function titleText(key: string, params: Record<string, string>): string {
  return t(
    key,
    Object.fromEntries(
      Object.entries(params).map(([name, value]) => [name, asName(value)]),
    ),
  );
}

/** A title cut at its marks: words at the even indexes, names at the odd. */
export function splitTitle(title: string): string[] {
  return title.split(new RegExp(`[${NAME_START}${NAME_END}]`));
}

/** Whether a key is worded in the current language or in English. */
export function hasWord(key: string): boolean {
  return key in CATALOGS[getLanguage()] || key in CATALOGS[LANGUAGE_DEFAULT];
}

export function getLanguage(): Language {
  return currentLanguage;
}

/**
 * Draw every open screen in this language.
 *
 * A language this panel does not ship is English, so a stored value from
 * another build cannot leave the page wordless.
 */
export function setLanguage(language: string): void {
  const next = asLanguage(language);
  document.documentElement.lang = next;
  if (next === currentLanguage) {
    return;
  }
  currentLanguage = next;
  for (const listener of listeners) {
    listener();
  }
}

/** The browser's language as the panel ships it. */
export function browserLanguage(): Language {
  return languageForTag(navigator.language);
}

/**
 * The language a locale tag such as `zh-Hant-TW` or `de-AT` asks for:
 * Traditional Chinese for Taiwan, Hong Kong, Macau and `Hant`, Simplified
 * for any other `zh`, the language itself where the panel ships it, and
 * English for every other.
 */
export function languageForTag(tag: string): Language {
  const parts = tag.toLowerCase().replace(/_/g, "-").split("-");
  const primary = parts[0] ?? "";
  if (primary === "zh") {
    return parts.some((part) => TRADITIONAL_CHINESE_PARTS.includes(part))
      ? "zh-TW"
      : "zh-CN";
  }
  return asLanguage(primary);
}

/** The language this name is, or English where the panel ships no such one. */
export function asLanguage(language: string): Language {
  return (LANGUAGES as readonly string[]).includes(language)
    ? (language as Language)
    : LANGUAGE_DEFAULT;
}

/** The current language, re-rendering the component when it changes. */
export function useLanguage(): Language {
  return useSyncExternalStore(subscribe, getLanguage, getLanguage);
}

/** Every language's files merged into one catalog, by the directory each
 * file is in. */
function byLanguage(files: Record<string, Catalog>): Record<Language, Catalog> {
  const catalogs = Object.fromEntries(
    LANGUAGES.map((language) => [language, {}]),
  ) as Record<Language, Catalog>;
  for (const [path, file] of Object.entries(files)) {
    const directory = path.split("/")[2] ?? "";
    if ((LANGUAGES as readonly string[]).includes(directory)) {
      Object.assign(catalogs[directory as Language], file);
    }
  }
  return catalogs;
}

function subscribe(onChange: () => void): () => void {
  listeners.add(onChange);
  return () => {
    listeners.delete(onChange);
  };
}
