---
description: "Neutrino 허브는 컴퓨터의 Claude Code, Codex 같은 AI 도구가 별도 구성 없이 각 머신에서 바로 명령을 실행하게 합니다."
---

# 로컬 AI 도구로 머신 다루기

별도 구성 없이 컴퓨터의 Claude Code 같은 AI 도구가 명령을 실행해 각 머신을 다룰 수 있습니다.

AI 도구는 터미널에서 명령을 실행할 수 있으므로 [터미널 명령](/ko/access/terminal)과 [SSH 연결](/ko/access/ssh)을 바로 사용할 수 있습니다. 종료 코드가 그대로 반환되므로 AI 도구는 명령이 성공했는지 판단할 수 있습니다.

## 전제 조건

이 명령들은 모두 컴퓨터 클라이언트를 거치므로 클라이언트가 계속 실행 중이어야 합니다.

- `nclient terminal exec`에는 **터미널** 권한이 필요하며, 그 머신의 **터미널** 탭에서 계정을 사용하도록 설정해야 합니다.
- `ssh`, `rsync`에는 **SSH** 권한이 필요하며, [SSH 연결](/ko/access/ssh)에 나온 대로 스위치도 켜야 합니다. `rsync`는 양쪽에 모두 설치되어 있어야 합니다.

## AI 도구에 머신 알려 주기

`CLAUDE.md` 또는 `AGENTS.md`에 머신의 이름과 용도를 적습니다. 예를 들면 다음과 같습니다.

```markdown
- my-computer：写代码用的台式机
- lab-gpu：运行实验用的显卡电脑，用 `ssh lab-gpu.nt` 连接
```

## AI 도구가 쓸 수 있는 명령

```bash
# 在其他系统上运行命令，退出码原样返回
nclient terminal exec lab-gpu -- nvidia-smi
ssh lab-gpu.nt nvidia-smi
# 传输文件、查询系统、使用应用
rsync -a data/ lab-gpu.nt:data/
nclient ssh list
nclient app use <app>
```

`nclient app use`는 앱의 로컬 주소를 출력하며, AI 도구는 이 주소로 앱에 연결합니다.

종료 코드는 그대로 반환됩니다. 아래 명령은 원격에서 7로 종료되며, 로컬에서 읽는 값도 7입니다.

```bash
nclient terminal exec my-computer -- sh -c "exit 7"
echo $?
```

```text
7
```

## AI 도구의 권한 제한

AI 도구는 이 계정이 할 수 있는 모든 일을 할 수 있으므로 권한으로 제한해야 합니다.

패널의 **클라이언트** 페이지에서 이 컴퓨터의 권한을 따로 설정하고, 접근해야 하는 머신만 선택합니다. 터미널만 열고 파일은 열지 않거나, 그 반대로 할 수도 있습니다. 방법은 [클라이언트](/ko/hub/clients)를 참조하십시오.

다른 머신에서 AI 세션을 열려면 [CloudCLI](/ko/deploy/cloudcli)를 사용합니다.
