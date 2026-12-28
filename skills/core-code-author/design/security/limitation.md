# Known limitations

A known limitation is a risk that stays by design: it needs you to act
outside Neutrino's security model, or it comes from how a third-party program
works after Neutrino has narrowed it as far as the program allows
([model.md](model.md)). Each row says what you do about it and why it stays.

## Links and shares

| Limitation | What you do | Why it stays |
| --- | --- | --- |
| An App share link opens the shared app as if from your own machine. | Share an app only with people you know and trust. Do not open a share link from someone you do not trust, and do not send a share of an app that holds sensitive data to others. | The share page is one site for every hub so that the site knows nothing about any hub. |
| A client link carries the keys of the hub's virtual networks, and every member of a NetBird or EasyTier network shares one key. Removing a client does not change that key. | Give client links only to people you trust. After removing someone you do not trust, replace the NetBird setup key or change the EasyTier network secret on the **Access** page. | This is how NetBird and EasyTier admit members. |
| A join link, used or not, names the hub. Its holder can slow new joins while it keeps sending wrong attempts, and can hold some of the hub's memory while it keeps reconnecting. | Keep join links private, and do not post them where others can read them. | The hub's key is the identity every device already trusts; changing it makes every device join again. |
| Under a flood of connections that send nothing, a new connection can take longer to be admitted. | Open the agent port only to the networks that need it. | The hub admits by key, not by address, because addresses behind relays and NAT tell nothing. |

## The panel and backups

| Limitation | What you do | Why it stays |
| --- | --- | --- |
| The panel serves plain HTTP unless you turn on HTTPS. | Turn on HTTPS in the panel when other people use the same network. | HTTPS is a choice, so that a first setup works with no certificate. |
| During the first setup, the setup link is visible to other accounts signed in to the hub's machine. | Run the first setup while no account you do not trust is signed in to the hub's machine. | The browser opens the setup page by its address; the link stops working once setup ends. |

## Shared computers

| Limitation | What you do | Why it stays |
| --- | --- | --- |
| The desktop client's programs are not signed. A program of your own account can drive your own client, and does no more than the client already can for you. | Run only programs you trust in the account that runs the client. | The client daemon tells the client by its program file until the programs are signed. |
| On a computer shared with other accounts, the remote desktop viewer's password is visible to those accounts while a session is open. | Do not open remote desktops from a computer shared with accounts you do not trust. | RustDesk's viewer takes its connect password on its command line alone. |
| On a computer shared with other accounts, any account can reach the management port of EasyTier, and on Windows NetBird's commands. This holds for the client and for the hub's machine. On the hub's machine, any account can also change the proxy's routes. | Run the client and the hub on computers whose accounts you trust. | EasyTier has no setting to close its management port, NetBird on Windows admits every account, and the hub picks exits through xray's local API, which has no login. |
| When the account that holds the client daemon is not running its client, another account can take the daemon over, and the virtual networks it starts stay after it leaves. | On a computer shared with accounts you do not trust, leave each virtual network before signing out. | One daemon serves the whole computer. |
| The client daemon serves every request of its holder without a limit on how many at once. A program of the same account can replace a downloaded update before it is installed. | Run only programs you trust in the account that runs the client. | Both need a program of your own account, which can already act as you. |
| On Windows, Gitea runs as LocalSystem, as its own documentation sets it up. Its web page and SSH need a login. | On a Windows machine shared with accounts you do not trust, do not install Gitea. | Gitea runs as one service that serves every account of the machine; its hooks, Actions and local imports stay off. |
| The Windows install script checks the installer's digest, then starts it from your account's temporary folder. | Run the install script from an account whose programs you trust. | A program of the same account can already act as that account. |

## Outbound traffic

| Limitation | What you do | Why it stays |
| --- | --- | --- |
| The RustDesk that remote desktop runs looks up four public STUN servers when it starts, and on a machine with a public IPv6 address asks them for that address. | Nothing to do; turn remote desktop off on a machine where this matters. | RustDesk has no setting to turn it off. |
