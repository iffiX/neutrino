---
description: "Neutrino Hub handles the keys, so ssh, sftp and VS Code Remote-SSH connect straight to every system at home, from anywhere."
---

# SSH connections

You connect to each system directly with ssh, sftp and VS Code remote development, without setting up keys yourself.

The feature exists only in the desktop client; on a phone, use the **Terminals** page. This computer must have the **SSH** permission. After connecting, you can do anything the account can do.

## Turn on SSH connections

Turn on the SSH server on the system you connect to, then turn on the client's switch on your computer:

1. In the lower part of the panel's left sidebar, select the system to connect to, then select the **SSH server** tab. The default account is already enabled and shows **running**. To connect as another account, check it under **Enabled accounts**, select **Apply SSH server**, and wait until that account shows **running** too.

   ![Module list with the SSH server tab marked in red](/guide/en/access_ssh_05_tab.webp "Select SSH server")
   ![The lab row showing running and the host key](/guide/en/deploy_ssh_02_default_row.webp "The default account shows running")

1. On your computer, open the client and select **SSH**, the entry before **Settings** in the sidebar. In the **Machines** card, turn on **SSH programs reach the machines**; the switch takes effect immediately, with no **Save**. Under it, each system with SSH has a row with one address per account, such as `lab@my-computer.nt · 127.0.0.1:31407`.

   ![SSH page with the switch SSH programs reach the machines marked in red](/guide/en/access_ssh_08_machines.webp)

In place of the switch, you can run the following command, which has the same effect. To remove the setting later, run `nclient ssh config uninstall`.

```bash
nclient ssh config install
```

```text
added Include ~/.ssh/neutrino_config to ~/.ssh/config
```

The switch and the command each add one `Include` line at the top of `~/.ssh/config` and change nothing else.

## Connect to a system

The host name is the system's name in the panel plus `.nt`. To choose the account, put the account name and the system name in `ssh <account>@<system>.nt`. Without an account, ssh uses the system's default account.

```bash
ssh my-computer.nt
```

With a command after the host name, ssh returns when the command finishes. The first connection works without setting a password or a key.

```bash
ssh my-computer.nt uname -sr
```

```text
Linux 5.15.0-198-generic
```

`scp`, `sftp`, `rsync` and `git` work the same way, and `rsync` must be installed on both ends.

For VS Code and JetBrains remote development, enter `<system>.nt` as the host name.

FileZilla and similar programs do not read the SSH config. For them, enter the local address and port the **SSH** page lists, which `nclient ssh list` also prints.

```text
my-computer  lab 127.0.0.1:31407
```

## Jump hosts

A jump host is an SSH host outside the hub, such as a university server. Your computer reaches it through one of your systems with SSH. After you add it, ssh, scp and VS Code connect to it by the name you give it.

Before you start, check the following:

- The system it goes through runs agent 0.7.2 or later, on Linux, Windows or macOS.
- That system reaches the host, and you have an account of your own on the host. You sign in to the host with your own password or key for it; the keys the hub generates sign in to the system in between alone.
- **SSH programs reach the machines** is on, or you ran `nclient ssh config install`, as [Turn on SSH connections](#turn-on-ssh-connections) describes. Without it, ssh does not find the jump host's name.

The **Add a jump host** dialog has these fields:

| Field                   | What to enter                                                                                                |
| ----------------------- | ------------------------------------------------------------------------------------------------------------ |
| **Name**                | The name ssh connects by, such as `server1`: letters, digits, dots, dashes and underscores                   |
| **Host**                | The host's domain name or IP address, such as `server1.example.org`                                          |
| **Port**                | The host's SSH port, 22 by default                                                                           |
| **Via**                 | The system the connection goes through, picked from a list; the client signs in to it as its default account |
| **Account (optional)**  | Your account on the host. Left empty, ssh uses the account in the command, or your local user name           |
| **Key file (optional)** | The path of a private key on this computer. Left empty, ssh uses your usual keys                             |

1. On the **SSH** page, select **Add** at the upper right of the **Jump hosts** card. While no system offers SSH, the button is grey.

   ![SSH page with the Add button of the Jump hosts card marked in red](/guide/en/access_ssh_09_jump_add.webp)

1. In the **Add a jump host** dialog, fill in the fields as the table gives them, then select **Save**. The line over the buttons names a field whose value the dialog does not accept.

   ![Add a jump host dialog with the Save button marked in red](/guide/en/access_ssh_10_jump_dialog.webp)

1. The **Jump hosts** card gains a row with the name, the host and the port, and **via my-computer.nt** with the hub's name under them. Connect to the host by its name in a terminal:

   ![New row in the Jump hosts card](/guide/en/access_ssh_11_jump_row.webp)

   ```bash
   ssh server1
   ```

Each jump host is one block of `~/.ssh/neutrino_config`, which the client writes. Run `nclient ssh config show` to see it.

```text
Host server1
    HostName server1.example.org
    Port 22
    User alice
    ProxyJump my-computer.nt
```

Select **Edit** on the row to change a jump host, or select **Delete** twice to remove it. When no connected hub lists the system it goes through, the row shows **The machine it went through is gone**. The client then writes no block for it, and `ssh server1` fails. [nclient commands](/en/reference/nclient) lists the command-line forms.

## Notes

Connections work only while the client runs, and with the client closed, ssh reports that the client is not running. If two hubs have systems with the same name, the host name becomes `<system>.<hub>.nt`. Through a system that runs agent 0.7.2 or later, `ssh -L` and `ProxyJump` reach any host and port that system reaches.

## Keys

The keys are in `~/.ssh/neutrino/`, one for each account on each system. The hub generates them, and the client fetches them automatically. When you leave the last hub, the client deletes these keys.

To change the keys, select **Rotate** under **SSH keys** on the panel's **Credentials** page. Old keys saved in other places stop working immediately.
