import type { SiteLocale } from "./site_locale";
import { LOCALE as ZH_TW } from "./zh_tw";
import { LOCALE as JA } from "./ja";
import { LOCALE as KO } from "./ko";
import { LOCALE as TR } from "./tr";
import { LOCALE as RU } from "./ru";
import { LOCALE as DE } from "./de";

/** The six translated languages, in the language menu's order. */
export const TRANSLATIONS: SiteLocale[] = [ZH_TW, JA, KO, TR, RU, DE];

/** The translated language a page's lang names, if any. */
export function translationOf(lang: string): SiteLocale | undefined {
  return TRANSLATIONS.find((locale) => locale.lang === lang);
}
