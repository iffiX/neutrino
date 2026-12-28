/**
 * The reader's language: a choice made in the language menu is kept in a
 * cookie, which the demo reads too; without one, the browser's language picks
 * the tree, and a language the site does not have opens the English pages.
 */

/** The cookie that holds the language chosen in the menu, such as "ja". */
export const LANGUAGE_COOKIE = "neutrino_lang";

/** Each page language and the folder its pages sit in; Chinese is the root. */
const FOLDERS: Record<string, string> = {
  "zh-CN": "",
  en: "en",
  "zh-TW": "zh-tw",
  ja: "ja",
  ko: "ko",
  tr: "tr",
  ru: "ru",
  de: "de",
};
const MENU_LINKS = ".VPNavBarTranslations a, .VPNavScreenTranslations a";
/** Pages that exist in Chinese alone. */
const CHINESE_ONLY = new Set(["app"]);
const ONE_YEAR = 365 * 24 * 3600;

function savedLanguage(): string | undefined {
  const match = document.cookie.match(
    new RegExp(`(?:^|; )${LANGUAGE_COOKIE}=([^;]+)`),
  );
  const language = match ? decodeURIComponent(match[1]) : undefined;
  return language !== undefined && language in FOLDERS ? language : undefined;
}

function browserLanguage(): string {
  for (const tag of navigator.languages ?? [navigator.language]) {
    const lower = tag.toLowerCase();
    if (/^zh-(tw|hk|mo|hant)/.test(lower)) {
      return "zh-TW";
    }
    if (lower.startsWith("zh")) {
      return "zh-CN";
    }
    const code = Object.keys(FOLDERS).find(
      (language) => language.length === 2 && lower.startsWith(language),
    );
    if (code !== undefined) {
      return code;
    }
  }
  return "en";
}

/** A path under the base split into its language and the rest, such as "ja", "deploy/vscode". */
function splitPath(path: string): { language: string; rest: string } {
  const [first, ...others] = path.split("/");
  const language = Object.keys(FOLDERS).find(
    (code) => FOLDERS[code] !== "" && FOLDERS[code] === first,
  );
  return language === undefined
    ? { language: "zh-CN", rest: path }
    : { language, rest: others.join("/") };
}

/**
 * Sends a first visit to the reader's language, and keeps a language picked
 * in the menu.
 *
 * Args:
 *   base: The site's base path, such as "/".
 */
export function followReaderLanguage(base: string): void {
  const path = window.location.pathname.slice(base.length);
  const { language, rest } = splitPath(path);
  const wanted = savedLanguage() ?? browserLanguage();
  if (wanted !== language && !CHINESE_ONLY.has(rest.replace(/\.html$/, ""))) {
    const folder = FOLDERS[wanted];
    const target = `${base}${folder ? `${folder}/` : ""}${rest}`;
    window.location.replace(
      `${target}${window.location.search}${window.location.hash}`,
    );
    return;
  }
  document.addEventListener("click", (event) => {
    const link = (event.target as HTMLElement).closest?.(MENU_LINKS);
    const href = link?.getAttribute("href");
    if (!href) {
      return;
    }
    const picked = splitPath(
      new URL(href, window.location.href).pathname.slice(base.length),
    ).language;
    document.cookie = `${LANGUAGE_COOKIE}=${picked}; path=/; max-age=${ONE_YEAR}; samesite=lax`;
  });
}
