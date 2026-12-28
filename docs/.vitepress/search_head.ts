import { existsSync } from "node:fs";
import { join } from "node:path";
import type { HeadConfig, PageData } from "vitepress";
import { TRANSLATIONS } from "./locales/translations.ts";

/**
 * What search engines and link previews read of a page: its search title and
 * description from its frontmatter, the canonical address, the address of the
 * same page in every other language, and the preview card.
 */

const SITE = "https://neutrinohub.net";
const SOCIAL_IMAGE = `${SITE}/social_preview.png`;

/** The description of a page whose frontmatter names none, and of the site. */
export const DEFAULT_DESCRIPTION = {
  zh: "微子中枢把要用的软件一键部署到你自己的电脑上，手机和笔记本随时打开，发个链接就能分享。",
  en: "Neutrino Hub deploys apps on your own computer in one click and opens them from your phone and laptop anywhere.",
};

/** The home pages' search title and description, which replace the page's own. */
const HOMES: Record<string, { title: string; description: string }> = {
  ...Object.fromEntries(
    TRANSLATIONS.map((locale) => [
      `${locale.key}/index.md`,
      { title: locale.homeTitle, description: locale.homeDescription },
    ]),
  ),
  "index.md": {
    title: "微子中枢：一键部署应用，走到哪用到哪",
    description:
      "微子中枢装在你自己的电脑上，手机和笔记本在哪都能连回来。应用、终端、远程桌面和文件都在一个面板里，编辑器、Git 仓库和 AI 工具一键部署。",
  },
  "en/index.md": {
    title: "Neutrino Hub: deploy apps in one click, use them anywhere",
    description:
      "Neutrino Hub runs on your own computer, and your phone and laptop reach it from anywhere. Apps, terminals, remote desktops and files sit in one panel, and editors, Git repositories and AI tools deploy in one click.",
  },
};

/** Every language of the site: its folder, its hreflang, its name and its fallback description. */
const LANGUAGES = [
  {
    prefix: "",
    hreflang: "zh-CN",
    siteName: "微子中枢",
    description: DEFAULT_DESCRIPTION.zh,
  },
  {
    prefix: "en/",
    hreflang: "en",
    siteName: "Neutrino Hub",
    description: DEFAULT_DESCRIPTION.en,
  },
  ...TRANSLATIONS.map((locale) => ({
    prefix: `${locale.key}/`,
    hreflang: locale.lang,
    siteName: locale.siteName,
    description: locale.description,
  })),
];

/** A page file's address: "deploy/vscode.md" is /deploy/vscode, "en/index.md" is /en/. */
function pageUrl(relativePath: string): string {
  const path = relativePath.replace(/\.md$/, "");
  if (path === "index") {
    return `${SITE}/`;
  }
  if (path.endsWith("/index")) {
    return `${SITE}/${path.slice(0, -"index".length)}`;
  }
  return `${SITE}/${path}`;
}

/**
 * Sets the home pages' search title and description, a description for a
 * page that names none, and adds each page's canonical, language and preview
 * tags to its head.
 *
 * Args:
 *   pageData: The page, changed in place.
 *   srcDir: The folder the page files live in.
 *   forSearch: Turns shown words into the words a search reads.
 */
export function searchHead(
  pageData: PageData,
  srcDir: string,
  forSearch: (text: string) => string,
): void {
  const file = pageData.relativePath;
  const own =
    LANGUAGES.find(
      (language) => language.prefix !== "" && file.startsWith(language.prefix),
    ) ?? LANGUAGES[0];
  const home = HOMES[file];
  if (home !== undefined) {
    pageData.title = home.title;
    pageData.description = home.description;
  } else if (!pageData.description) {
    pageData.description = own.description;
  }
  pageData.title = forSearch(pageData.title);
  pageData.description = forSearch(pageData.description);

  const url = pageUrl(file);
  const chineseFile = file.slice(own.prefix.length);
  const languages: HeadConfig[] = LANGUAGES.filter((language) =>
    existsSync(join(srcDir, `${language.prefix}${chineseFile}`)),
  ).map((language) => [
    "link",
    {
      rel: "alternate",
      hreflang: language.hreflang,
      href: pageUrl(`${language.prefix}${chineseFile}`),
    },
  ]);
  if (languages.length > 1) {
    languages.push([
      "link",
      { rel: "alternate", hreflang: "x-default", href: pageUrl(chineseFile) },
    ]);
  }

  const siteName = own.siteName;
  const isTitleAlone = pageData.frontmatter.titleTemplate === false;
  const fullTitle = isTitleAlone
    ? pageData.title
    : `${siteName} | ${pageData.title}`;
  const preview: HeadConfig[] = [
    ["meta", { property: "og:type", content: "website" }],
    ["meta", { property: "og:site_name", content: siteName }],
    ["meta", { property: "og:title", content: fullTitle }],
    ["meta", { property: "og:url", content: url }],
    ["meta", { property: "og:image", content: SOCIAL_IMAGE }],
    ["meta", { name: "twitter:card", content: "summary_large_image" }],
    ["meta", { property: "og:description", content: pageData.description }],
  ];

  pageData.frontmatter.head = [
    ...(pageData.frontmatter.head ?? []),
    ["link", { rel: "canonical", href: url }],
    ...languages,
    ...preview,
  ];
}
