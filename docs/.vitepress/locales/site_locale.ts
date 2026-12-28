/** The words of one translated language of the site, outside its pages. */
export interface SiteLocale {
  /** The folder under docs/ and the start of every address, such as "ja". */
  key: string;
  /** The page language, such as "ja" or "zh-TW". */
  lang: string;
  /** The language's own name in the language menu. */
  label: string;
  siteName: string;
  description: string;
  homeTitle: string;
  homeDescription: string;
  /** Every nav and sidebar entry, by its Chinese words. */
  labels: Record<string, string>;
  theme: {
    outlineLabel: string;
    prev: string;
    next: string;
    sidebarMenuLabel: string;
    returnToTopLabel: string;
    langMenuLabel: string;
    darkModeSwitchLabel: string;
    lightModeSwitchTitle: string;
    darkModeSwitchTitle: string;
    skipToContentLabel: string;
    notFoundTitle: string;
    notFoundQuote: string;
    notFoundLink: string;
    /** The footer: {mit} and {agpl} become the licence links. */
    footerMessage: string;
    /** The copyright line: {author} becomes the author's link. */
    footerCopyright: string;
  };
  search: {
    buttonText: string;
    displayDetails: string;
    resetButtonTitle: string;
    backButtonTitle: string;
    noResultsText: string;
    selectText: string;
    navigateText: string;
    closeText: string;
  };
  /** The labels of the facts row on an app page, and the two editions' chips. */
  facts: {
    systems: string;
    editions: string;
    since: string;
    international?: string;
    china?: string;
  };
}
