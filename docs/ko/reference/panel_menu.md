---
description: "Neutrino 허브는 이 표에 패널의 모든 메뉴와 각 메뉴를 다루는 설명서 페이지를 나열합니다."
---

# 패널 메뉴 대조표

패널 메뉴 대조표는 패널의 각 메뉴 이름과 설명서 페이지의 대응 관계입니다.

패널 왼쪽 사이드바는 두 그룹으로 나뉩니다. **허브** 그룹은 고정된 페이지이고, **에이전트** 그룹은 허브에 참가한 각 머신입니다.

## 허브 그룹

아래 그림은 각 메뉴의 사이드바 위치를 빨간 상자로 표시합니다.

| 메뉴           | 영어 인터페이스 | 내용                                                                                              | 설명서 페이지                                                     | 그림                                                                                                              |
| -------------- | --------------- | ------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| **대시보드**   | Dashboard       | 실시간 처리량과 에이전트 수                                                                       | [대시보드](/ko/hub/dashboard)                                     | ![사이드바의 대시보드에 빨간 상자를 표시한 대시보드 페이지](/guide/en/reference_panel_menu_01_dashboard.webp)     |
| **네트워크**   | Network         | 모드, 공개 범위, 패널 포트, 연결 포트                                                             | [네트워크 형태: 서버, 라우터, 사이드 게이트웨이](/ko/hub/network) | ![사이드바의 네트워크에 빨간 상자를 표시한 네트워크 페이지](/guide/en/reference_panel_menu_02_network.webp)       |
| **외부 접속**  | Access          | 11가지 방식. **외부 접속 추가**에서 추가하며 방식마다 카드 하나                                   | [외부 접속: 방식 선택](/ko/access/ways_in)                        | ![사이드바의 외부 접속에 빨간 상자를 표시한 외부 접속 페이지](/guide/en/reference_panel_menu_03_overlay.webp)     |
| **프록시**     | Proxy           | 출구 노드, 라우팅, DNS                                                                            | [프록시](/ko/hub/proxy)                                           | ![사이드바의 프록시에 빨간 상자를 표시한 프록시 페이지](/guide/en/reference_panel_menu_04_proxy.webp)             |
| **AI**         | AI              | 모든 AI 도구가 함께 쓰는 엔드포인트, 제공자, 사용량                                               | [AI 게이트웨이](/ko/hub/ai_gateway)                               | ![사이드바의 AI에 빨간 상자를 표시한 AI 페이지](/guide/en/reference_panel_menu_05_ai.webp)                        |
| **에이전트**   | Agents          | 행마다 머신 하나. 오른쪽 위에 **링크로 추가**와 **SSH로 추가**가 있음                             | [에이전트](/ko/hub/agents)                                        | ![사이드바의 에이전트에 빨간 상자를 표시한 에이전트 페이지](/guide/en/reference_panel_menu_06_agents.webp)        |
| **클라이언트** | Clients         | 위에는 **클라이언트** 패널, 아래에는 **앱 공유** 패널                                             | [클라이언트](/ko/hub/clients), [앱 공유](/ko/share/web_share)     | ![사이드바의 클라이언트에 빨간 상자를 표시한 클라이언트 페이지](/guide/en/reference_panel_menu_07_clients.webp)   |
| **서비스**     | Services        | **앱**, **AI**, **파일**, **터미널**, **원격 데스크톱** 다섯 섹션. 오른쪽 위에 **앱 선언**이 있음 | [기존 서비스 추가](/ko/deploy/services)                           | ![사이드바의 서비스에 빨간 상자를 표시한 서비스 페이지](/guide/en/reference_panel_menu_08_services.webp)          |
| **자격 증명**  | Credentials     | **SSH 키**, **로그인 정보**, **토큰**, **허브에서 생성**                                          | [데이터와 외부 연결](/ko/hub/what_it_holds)                       | ![사이드바의 자격 증명에 빨간 상자를 표시한 자격 증명 페이지](/guide/en/reference_panel_menu_09_credentials.webp) |
| **설정**       | Settings        | 비밀번호, 백업, 버전                                                                              | [설정: 백업, 업데이트, 비밀번호](/ko/hub/settings)                | ![사이드바의 설정에 빨간 상자를 표시한 설정 페이지](/guide/en/reference_panel_menu_10_settings.webp)              |

## 에이전트 그룹

허브에 참가한 머신마다 항목이 하나 있고, 머신 이름이 표시됩니다. 항목을 누르면 그 머신의 페이지가 열립니다. 이 페이지에서 앱을 설치합니다. 단계는 [머신에 앱 설치](/ko/deploy/on_a_machine)를 참조하십시오.

![사이드바의 my-computer에 빨간 상자를 표시한 머신 페이지](/guide/en/reference_panel_menu_11_machine.webp)

이 페이지는 위에서 아래로 **모니터**, **모듈**, **에이전트** 세 부분으로 나뉩니다.

| 부분         | 내용                                                            |
| ------------ | --------------------------------------------------------------- |
| **모니터**   | 가동 시간, 부하, 디스크, 온도, CPU와 메모리 그래프, 프로세스 표 |
| **모듈**     | **사용 가능한 계정**, **모듈 구성**                             |
| **에이전트** | 버전, **에이전트 업데이트**, **다시 설치**                      |

## 모듈 구성의 탭

**모듈 구성** 왼쪽의 각 행은 앱 하나이며, 행을 누르면 그 앱의 탭이 열립니다. 탭 제목 뒤의 작은 태그 두 개는 출처와 종류입니다. 그 의미는 [앱 분류](/ko/deploy/app_kinds)를 참조하십시오. 탭의 순서와 각 탭의 설명서 페이지는 다음과 같습니다.

| 탭                      | 설명서 페이지                                        |
| ----------------------- | ---------------------------------------------------- |
| **터미널**              | [터미널](/ko/deploy/terminal)                        |
| **SSH 서버**            | [SSH](/ko/deploy/ssh)                                |
| **원격 데스크톱**       | [원격 데스크톱](/ko/deploy/remote_desktop)           |
| **파일 공유**           | [파일 공유](/ko/deploy/file_share)                   |
| **Gitea**               | [Gitea](/ko/deploy/gitea)                            |
| **Ollama**              | [Ollama](/ko/deploy/ollama)                          |
| **ComfyUI**             | [ComfyUI](/ko/deploy/comfyui)                        |
| **VS Code**             | [VS Code](/ko/deploy/vscode)                         |
| **VSCodium**            | [VSCodium](/ko/deploy/vs_codium)                     |
| **Grok Build 데스크톱** | [Grok Build 데스크톱](/ko/deploy/grok_build_desktop) |
| **ZCode**               | [ZCode](/ko/deploy/zcode)                            |
| **OpenIDEA**            | [OpenIDEA](/ko/deploy/openidea)                      |
| **CloudCLI**            | [CloudCLI](/ko/deploy/cloudcli)                      |
| **Codeg**               | [Codeg](/ko/deploy/codeg)                            |
| **DeepSeek Harness**    | [DeepSeek Harness](/ko/deploy/dsh)                   |
| **CodeBuddy Code**      | [CodeBuddy Code](/ko/deploy/codebuddy_code)          |
| **Kimi Code**           | [Kimi Code](/ko/deploy/kimi_code)                    |
| **Claude Code**         | [Claude Code](/ko/deploy/claude_code)                |
| **Codex**               | [Codex](/ko/deploy/codex)                            |
| **OpenCode**            | [OpenCode](/ko/deploy/opencode)                      |
| **Grok Build**          | [Grok Build](/ko/deploy/grok_build)                  |
| **MiniMax Code**        | [MiniMax Code](/ko/deploy/minimax_code)              |
| **Qoder CLI**           | [Qoder CLI](/ko/deploy/qoder_cli)                    |
| **Copilot CLI**         | [Copilot CLI](/ko/deploy/copilot_cli)                |
| **Gemini CLI**          | [Gemini CLI](/ko/deploy/gemini_cli)                  |
| **pi**                  | [pi](/ko/deploy/pi)                                  |
| **Antigravity CLI**     | [Antigravity CLI](/ko/deploy/agy)                    |
| **SiYuan**              | [SiYuan](/ko/deploy/siyuan)                          |
| **컨테이너**            | [컨테이너](/ko/deploy/containers)                    |
| **Hermes WebUI**        | [Hermes WebUI](/ko/deploy/hermes_webui)              |
| **Ayakaleaf**           | [Ayakaleaf](/ko/deploy/ayakaleaf)                    |
| **AstrBot**             | [AstrBot](/ko/deploy/astrbot)                        |

## 외부 접속 카드

**외부 접속** 페이지의 각 카드를 다루는 설명서 페이지는 다음과 같습니다.

| 카드                  | 설명서 페이지                              |
| --------------------- | ------------------------------------------ |
| **NetBird**           | [NetBird](/ko/access/netbird)              |
| **EasyTier**          | [EasyTier](/ko/access/easytier)            |
| **Tailscale**         | [Tailscale](/ko/access/tailscale)          |
| **자체 frp 서버**     | [자체 frp 서버](/ko/access/frps)           |
| **SakuraFrp**         | [SakuraFrp](/ko/access/sakurafrp)          |
| **OpenFrp**           | [OpenFrp](/ko/access/openfrp)              |
| **ChmlFrp**           | [ChmlFrp](/ko/access/chmlfrp)              |
| **SSH 릴레이**        | [SSH 릴레이](/ko/access/vps)               |
| **직접 연결**         | [직접 연결](/ko/access/direct)             |
| **DDNS**              | [DDNS](/ko/access/ddns)                    |
| **Cloudflare Tunnel** | [Cloudflare Tunnel](/ko/access/cloudflare) |

## 좁은 화면과 이전 이름

휴대폰 브라우저처럼 좁은 화면이나 세로 화면에서는 사이드바가 아래쪽의 아이콘 한 줄로 바뀌며, **허브** 그룹의 페이지만 표시됩니다. 머신 페이지로 가려면 먼저 **에이전트** 아이콘을 누릅니다.

![아래쪽 아이콘 줄에 빨간 상자를 표시한 휴대폰 너비의 패널](/guide/en/reference_panel_menu_12_phone.webp)

0.5의 **기기** 페이지는 이제 **에이전트** 페이지입니다. 0.5의 **터미널**, **파일**, **모듈** 세 페이지는 없어졌고, 그 내용은 모두 머신 페이지에 있습니다.

사이드바 아래쪽의 **로그아웃**은 페이지가 아니라 버튼입니다.
