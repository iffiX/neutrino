import { DemoClientCore } from "./demo_client_core";
import { DEMO_LANGUAGE, sample } from "./demo_fixtures";
import { DemoHub } from "./demo_hub";
import type { DemoWindow } from "./demo_window";

import "./desktop.css";

/**
 * The desktop client's window alone, as large as the browser's: the client
 * page without the phone's scripts, over a fake hub of its own. Any language
 * but Chinese opens it as the international edition.
 */

const CLIENT_DESKTOP_PAGE = "client/desktop.html";
const CLIENT_SETTINGS_PATH = "/api/settings/set";
const NOTICE_MS = 3600;

const hub = new DemoHub();
const client = new DemoClientCore(hub, {
  os: "linux",
  arch: "amd64",
  name: sample("我的电脑", "My computer"),
});
// No panel stands beside this window to switch the panel on for its client.
hub.allowPanel(hub.firstClientId());
const demoWindow = window as unknown as DemoWindow;
demoWindow.neutrinoDemoHub = hub;
demoWindow.neutrinoDemoClient = client;
demoWindow.neutrinoDemoViewerFrame = () => undefined;

function element<T extends HTMLElement>(id: string): T {
  const found = document.getElementById(id);
  if (found === null) {
    throw new Error(`desktop.html is missing #${id}`);
  }
  return found as T;
}

const notice = element<HTMLDivElement>("desktop_notice");
let noticeTimer = 0;
hub.onNotice((text) => {
  notice.textContent = text;
  notice.hidden = false;
  window.clearTimeout(noticeTimer);
  noticeTimer = window.setTimeout(() => {
    notice.hidden = true;
  }, NOTICE_MS);
});

if (DEMO_LANGUAGE !== "zh-CN") {
  hub.setEdition("intl");
  hub.overwriteDisplay({ language: DEMO_LANGUAGE });
  client.request({
    path: CLIENT_SETTINGS_PATH,
    body: { language: DEMO_LANGUAGE },
  });
}
element<HTMLIFrameElement>("client_frame").src = CLIENT_DESKTOP_PAGE;
