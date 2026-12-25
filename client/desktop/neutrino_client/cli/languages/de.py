"""The words of ``nclient`` in German."""

# What each typed refusal or failure code says.
CODE_WORDS = {
    "client_not_running": "Der Client läuft nicht; mit nclient gui starten.",
    "resident_not_running": "Der Client läuft nicht; mit nclient gui starten.",
    "busy": "der Client bearbeitet noch die letzte Anfrage",
    "crashed": "die letzte Anfrage ist auf diesem Computer fehlgeschlagen",
    "root_refused": "nclient läuft als eigener Benutzer, nie als root",
    "bundle_missing": "diese Installation enthält kein {binary}; Client neu installieren",
    "unknown_terminal": "der Hub bietet kein Terminal auf {device_id}",
    "permission_denied": "der Hub gibt diesem Client keine Berechtigung für {kind}",
    "agent_offline": "{device} ist offline",
    "connect_failed": "der Hub konnte diesen Dienst nicht erreichen ({reason})",
    "connect_limit": "dieser Client hat zu viele Verbindungen über den Hub offen ({limit})",
    "port_not_published": "dieser Rechner veröffentlicht Port {port} derzeit nicht",
    "admission_paused": "der Hub nimmt derzeit keine neuen Beitritte an; dieser Client versucht es in {retry_after_s} s erneut",
    "control_unavailable": "Der Hub ist ausgelastet und hat nicht geantwortet; erneut versuchen.",
    "shell_unknown": "der Hub hat dieses Terminal nicht mehr offen",
    "terminal_input_failed": "der Client hat dieses Terminal beendet: seine Tastatureingaben konnten nicht gelesen werden ({detail})",
    "terminal_account_missing": "Für das Terminal dieses Rechners ist kein Konto aktiviert; eines auf seiner Rechnerseite aktivieren.",
    "account_not_enabled": "{account} ist für das Terminal dieses Rechners nicht aktiviert.",
    "key_missing": "Der SSH-Server von {account} hat keinen Schlüssel vom Hub; das Modul erneut anwenden.",
    "op_unknown": "Dieser Agent kann {op} nicht auf Dateien ausführen.",
    "session_not_owned": "diese Sitzung gehört jemand anderem und ist nicht freigegeben",
    "session_unknown": "der Rechner hält diese Sitzung nicht mehr",
    "account_unknown": "dieser Rechner hat kein Konto {account}",
    "shell_program_unusable": "dieser Rechner kann {path} nicht ausführen",
    "kind_unknown": "der Hub ist zu alt, um dies zu öffnen; zuerst den Hub aktualisieren",
    "overlay_daemon_down": "der Dienst des virtuellen Netzwerks läuft auf diesem Computer nicht; Client neu installieren",
    "overlay_not_authorized": "der Beitritt zum virtuellen Netzwerk wurde auf diesem Computer nicht autorisiert",
    "overlay_other_network": "dieser Computer ist in einem anderen virtuellen Netzwerk; es zuerst verlassen, um dem Netzwerk {network} beizutreten",
    "overlay_join_failed": "Beitritt zum virtuellen Netzwerk fehlgeschlagen: {detail}",
    "overlay_leave_failed": "Verlassen des virtuellen Netzwerks fehlgeschlagen: {detail}",
    "overlay_routes_failed": "Anwenden der Subnetzrouten fehlgeschlagen: {detail}",
    "overlay_key_failed": "der Hub hat keinen Schlüssel für den Beitritt zu {provider} geliefert; den Hub auf anderem Weg verbinden und erneut versuchen",
    "overlay_key_refused": "Tailscale hat den Schlüssel abgelehnt: {detail}",
    "overlay_unknown": "auf diesem Hub läuft kein {provider}, das Schlüssel erzeugt",
    "tailscale_oauth_refused": "Tailscale hat den OAuth-Client des Hubs abgelehnt: {detail}",
    "tailscale_tag_refused": "der OAuth-Client des Hubs darf sein Tag nicht vergeben: {detail}",
    "tailscale_unreachable": "der Hub konnte Tailscale nicht erreichen: {detail}",
    "tailscale_not_configured": "auf dem Hub ist kein Tailscale-OAuth-Client gespeichert",
    "overlay_network_invalid": "ungültiger Netzwerkname: der Hub nennt ein virtuelles Netzwerk, das dieser Client nicht verwenden kann",
    "overlay_peer_invalid": "ungültiger Bootstrap-Peer: der Hub nennt eine Adresse, die dieser Client nicht erreichen kann",
    "overlay_secret_missing": "der Schlüssel des virtuellen Netzwerks ist nicht angekommen; erneut versuchen",  # scan: allow
    "overlay_restart_failed": "der Dienst des virtuellen Netzwerks konnte nicht neu gestartet werden",
    "overlay_console_invalid": "ungültige Konsolenadresse: der Hub nennt eine EasyTier-Konsole, die dieser Client nicht verwenden kann",
    "overlay_request_invalid": "ungültige Anfrage: der Dienst des virtuellen Netzwerks versteht die Anfrage nicht; Client aktualisieren",
    "overlay_missing": "dieser Hub veröffentlicht kein virtuelles Netzwerk",
    "overlay_no_address": "das virtuelle Netzwerk hat diesem Computer nicht rechtzeitig eine Adresse zugewiesen",
    "overlay_hub_unreachable": "der Hub hat über das virtuelle Netzwerk nicht rechtzeitig geantwortet",
    "overlay_engine_stopped": "das virtuelle Netzwerk wurde beendet",
    "overlay_withdrawn": "der Hub bietet {network} nicht mehr an",
    "overlay_auto_connect_other": "{hub} verwendet sein virtuelles Netzwerk bereits beim Start",
    "overlay_running_here": "{engine} läuft bereits auf diesem Computer",
    "bench_busy": "der Hub führt bereits einen Test aus; nach dessen Ende erneut versuchen",
    "path_last": "mindestens ein Pfad bleibt eingeschaltet",
    "test_missing": "dieser Hub hat noch keinen abgeschlossenen Test",
    "export_failed": "der Bericht konnte nicht gespeichert werden: {detail}",
    "config_unwritable": "die Einstellungen des Clients konnten nicht geschrieben werden: {detail}",
    "clipboard_unreadable": "die Zwischenablage konnte nicht gelesen werden: {detail}",
    "clipboard_unwritable": "in die Zwischenablage konnte nicht geschrieben werden: {detail}",
    "web_token_missing": "der Hub hat kein Token für diese Seite gesendet; erneut versuchen",
    "port_taken": "der lokale Port {port} ist belegt; diesem Eintrag mit nclient app set einen anderen geben",
    "local_port_invalid": "einen Port von 1024 bis 65535 angeben, nicht {port}",
    "app_in_use": "die App zuerst beenden: nclient app stop",
    "app_not_in_use": "die App zuerst verwenden: nclient app use",
    "app_no_page": "diese App hat keine Webseite zum Öffnen",
    "unknown_app": "dieser Client hat keine solche App",
    "setting_value_unknown": "{name} akzeptiert den Wert {value} nicht; siehe nclient settings show",
    "ticket_spent": "der Hub hat diesen Link abgelehnt: er wurde bereits verwendet oder ist abgelaufen; diesen Hub verlassen und mit einem neuen Link erneut beitreten",
    "mount_not_authorized": "das Einbinden wurde auf diesem Computer nicht autorisiert",
    "mount_timed_out": "das System hat das Einbinden nicht innerhalb von zehn Minuten abgeschlossen; erneut einbinden",
    "mount_tooling_missing": "auf diesem Computer fehlen die Werkzeuge zum Einbinden",
    "mount_request_invalid": "ungültige Einbindungsanfrage: {field} ist nicht verwendbar",
    "control_peer_refused": "der laufende Client gehört zu einem anderen Konto",
    "control_quit_only": "der laufende Client gehört zu einem anderen Konto; ein Administrator eines anderen Kontos kann ihn nur zum Beenden auffordern",
    "control_socket_unavailable": "der Client kann in dieser Sitzung nicht starten",
    "control_channel_closed": "der Client antwortet nicht mehr; erneut öffnen",
    "client_internal": "unerwarteter Fehler im Client; das Protokoll des Clients prüfen",
    "client_disabled": "der Hub hat diesen Client deaktiviert",
    "link_missing": "den Link von der Seite „Clients“ des Hubs einfügen",
    "link_unreadable": "das ist kein Beitrittslink; die ganze Zeile aus dem Hub kopieren",
    "link_incomplete": "dieser Link enthält keine Hub-Adresse und kein Token",
    "link_not_for_client": "dieser Link gehört zu einem Agent, nicht zu einem Client",
    "enroll_refused": "der Hub hat diesen Link abgelehnt; er ist vielleicht abgelaufen, daher einen neuen erzeugen",
    "enroll_no_token": "der Hub hat kein Token zurückgegeben",
    "hub_refused": "der Hub hat das Token dieses Clients abgelehnt",
    "hub_untrusted": "Der Schlüssel des Hubs stimmt nicht überein; wurde der Hub zurückgesetzt, erneut beitreten.",
    "hub_key_missing": "Diese Bindung stammt aus 0.5 und wird vom Hub nicht mehr übernommen; dem Hub mit einem neuen Link erneut beitreten.",
    "binding_unknown": "dieser Hub kennt diesen Client nicht mehr; mit einem neuen Link erneut beitreten",
    "role_mismatch": "laut Hub ist dies keine Bindung eines Clients",
    "hello_invalid": "ungültiger Handshake: der Hub kann diesen Client nicht lesen; Client aktualisieren",
    "unknown_hub": "dieser Client ist diesem Hub nicht beigetreten",
    "ambiguous_hub": "dieser Client ist mehreren Hubs beigetreten; einen mit --hub angeben: {hubs}",
    "no_exit_hub": "die AI-Tools können nur auf einen verbundenen Hub zeigen",
    "hub_unreachable": "der Hub ist nicht erreichbar",
    "hub_reply_unreadable": "der Hub hat eine Antwort gesendet, die dieser Client nicht lesen kann",
    "protocol_too_old": "dieser Client spricht Protokoll {peer}, der Hub akzeptiert ab {min}; Client aktualisieren",
    "protocol_too_new": "dieser Client spricht Protokoll {peer}, der Hub spricht {hub}; zuerst den Hub aktualisieren",
    "no_endpoint": "der Hub hat diesem Client noch keinen Schlüssel ausgegeben",
    "ai_tools_managed": "Dies ist ein verwalteter Rechner: Seine AI-Tools werden im Panel des Hubs auf seiner Rechnerseite eingestellt.",
    "mountpoint_not_empty": "dieser Ordner ist nicht leer",
    "share_login_rejected": "Benutzername oder Passwort ist falsch; erneut einbinden und erneut eingeben",
    "share_hub_login_rejected": "die vom Hub übergebene Anmeldung wurde abgelehnt; die Dateifreigabe dieses Rechners im Panel prüfen",
    "share_access_denied": "die Anmeldung wurde abgelehnt: das Passwort ist falsch, oder dieses Konto darf die Freigabe nicht verwenden",
    "share_not_found": "der Host hat keine Freigabe mit diesem Namen",
    "share_unreachable": "der Host ist nicht erreichbar; das Einbinden wird gleich erneut versucht",
    "share_session_conflict": "Windows ist mit diesem Server bereits unter einer anderen Anmeldung verbunden; diese Verbindung zuerst trennen",
    "mountpoint_in_use": "eine andere Freigabe wird bereits unter {path} eingebunden",
    "credentials_missing": "die gespeicherte Anmeldung ist verloren; die Freigabe erneut einbinden und die Anmeldung eingeben",
    "fs_refused": "dieses Konto darf diesen Ordner nicht verwenden",
    "client_held": "auf diesem Computer läuft der Client von {account}; auf einem Computer läuft jeweils nur der Client einer Person",
    "client_binary_invalid": "ungültiges Programm: es ist nicht der installierte Client, daher bedient der Systemdienst des Clients es nicht",
    "client_not_holder": "der Systemdienst des Clients hat diesen Client nicht angenommen; Client beenden und erneut öffnen",
    "files_adapter_unavailable": "der Dateiadapter konnte nicht starten: {detail}; den Dienst NeutrinoClientDaemon prüfen",
    "folder_open_failed": "der Dateimanager konnte {path} nicht öffnen",
    "share_not_mounted": "die Freigabe zuerst einbinden: nclient file mount",
    "mountpoint_invalid": "ungültiger Einbindungspfad: einen Ordner im Home-Verzeichnis angeben, z. B. ~/remote/share",
    "mountpoint_not_drive_letter": "einen freien Laufwerksbuchstaben angeben, z. B. N:",
    "service_unknown": "der Hub veröffentlicht diesen Dienst nicht mehr",
    "rdp_not_shared": "dieser Desktop wird nicht mehr freigegeben",
    "vault_locked": "der Tresor des Hubs ist gesperrt, daher kann er den Schlüssel dieses Clients nicht öffnen",
    "rdp_no_desktop": "diese Sitzung hat keinen Bildschirm, auf dem ein Viewer öffnen kann",
    "rdp_launch_failed": "der RustDesk-Viewer konnte nicht gestartet werden: {detail}",
    "rdp_no_address": "dieser Rechner hat keine Adresse zum Verbinden veröffentlicht",
    "rdp_viewer_open": "auf diesem Desktop ist bereits ein Viewer geöffnet; ihn zuerst schließen",
    "unsupported_platform": "dieser Computer unterstützt das nicht",
    "update_not_packaged": "dieser Client wurde nicht als Release-Paket gebaut und aktualisiert sich daher nicht selbst",
    "update_no_package": "das neueste Release hat kein Client-Paket für {os} {arch}",
    "update_declined": "die Zustimmung des Administrators wurde nicht erteilt; nichts wurde installiert",
    "update_install_failed": "das Installationsprogramm des Systems wurde mit Fehler {exit_code} beendet",
    "update_pkexec_missing": "dieser Computer hat kein pkexec, über das ein Update läuft; pkexec installieren oder den neuen Client manuell installieren",
    "download_failed": "keine Release-Seite hat {file} geliefert; später erneut versuchen",
    "gui_webkitgtk_missing": "das Fenster benötigt WebKitGTK; installieren mit: sudo apt install {packages}",
    "gui_webview2_missing": "das Fenster benötigt {runtime}; installieren und erneut versuchen",
    "gui_wkwebview_missing": "das Fenster benötigt pyobjc; installieren mit: pip install {packages}",
    "ssh_entry_unknown": "{machine} bietet kein SSH für {account}",
    "ssh_jump_invalid": "ungültiger Jump-Host: {field} ist nicht gültig",
    "ssh_jump_name_taken": "ein anderer Jump-Host heißt bereits {name}",
    "ssh_jump_unknown": "kein Jump-Host heißt {name}",
    "ssh_jump_via_unknown": "kein verbundener Hub führt diesen Rechner mit SSH",
    "ssh_key_unwritable": "der SSH-Schlüssel für {machine} konnte nicht geschrieben werden: {detail}",
    "transport_missing": "diese Installation enthält kein neutrino_transport; Client neu installieren",
    "transport_unavailable": "der Transport des Clients läuft nicht; Client beenden und erneut starten",
    "rdp_nobody_seated": "niemand sitzt am Bildschirm dieses Rechners",
    "rdp_screen_not_allowed": "dieser Rechner erlaubt noch keine Freigabe seines Bildschirms",
    "unknown_request": "der Client kennt diese Anfrage nicht",
}

# The state tokens a row reports.
STATE_WORDS = {
    "installed": "bereit",
    "absent": "nicht installiert",
    "failed": "fehlgeschlagen",
    "unknown": "wartet auf den Client",
    "replaced": "durch einen anderen Client ersetzt",
    "on": "beigetreten",
    "joining": "tritt bei",
    "leaving": "tritt aus",
}

# Where a mount record stands.
MOUNT_STATE_WORDS = {
    "queued": "wartet auf den Client",
    "mounting": "wird eingebunden",
    "pending": "wartet auf Einbindung",
    "mounted": "eingebunden",
    "unmounting": "wird ausgehängt",
    "detached": "nicht eingebunden",
    "failed": "fehlgeschlagen",
}

# Every other line a command prints.
LINES = {
    "not_joined": "dieser Client ist noch keinem Hub beigetreten",
    "quit_asked": "der Client wurde zum Beenden aufgefordert",
    "nothing_changed": "nichts geändert",
    "no_terminal": "Fehler: kein Terminal für die Rückfrage; mit --yes erneut ausführen, um ohne Rückfrage fortzufahren",
    "exec_command_missing": "den Befehl nach -- angeben, z. B.: nclient terminal exec <Rechner> -- uptime",
    "session_ambiguous": "mehrere Sitzungen auf {machine} beginnen mit {prefix}; mehr von der ID angeben:",
    "joined": "{url} beigetreten; Verbindung wird hergestellt",
    "link_prompt": "Beitrittslink einfügen: ",
    "leave_question": "{hub} verlassen? Seine Weiterleitungen, Einbindungen und Viewer werden beendet [y/N] ",
    "left": "{hub} verlassen",
    "panel_opening": "Panel von {hub} wird geöffnet",
    "unknown_name": "{what}: {name} nicht gefunden; vorhanden: {names}",
    "unknown_name_none": "{what}: {name} nicht gefunden; keine vorhanden",
    "ambiguous_name": "{what}: {name} ist nicht eindeutig; einen angeben: {names}",
    "what_machine": "Rechner",
    "what_hub": "Hub",
    "what_app": "App",
    "what_share": "Freigabe",
    "what_entry": "Eintrag",
    "what_account": "Konto",
    "what_setting": "Einstellung",
    "opening": "{address} wird geöffnet",
    "forwarding": "{address} wird weitergeleitet",
    "stopped": "{app} beendet",
    "port_value_invalid": "--port als <Eintrag>=<Port> angeben, nicht {value}",
    "port_missing": "mindestens ein --port <Eintrag>=<Port> angeben",
    "in_use": "in Verwendung",
    "not_in_use": "nicht in Verwendung",
    "yes": "ja",
    "no": "nein",
    "none": "-",
    "source_module": "Modul",
    "source_declared": "deklariert",
    "source_manual": "manuell",
    "kind_web": "Web",
    "kind_port": "Port",
    "kind_ssh": "ssh",
    "kind_file": "Datei",
    "unhealthy": "derzeit nicht erreichbar",
    "ask_user": "Benutzername für {share}: ",
    "ask_password": "Passwort für {share}: ",  # scan: allow
    "user_missing": "eine deklarierte Freigabe braucht einen Benutzernamen",
    "ai_hub": "des Hubs",
    "ai_own": "eigenes",
    "ai_switching": "Tools werden umgestellt",
    "ai_none": "kein Hub veröffentlicht diesem Client ein AI-Gateway",
    "ai_set": "die Tools zeigen auf {address}",
    "rdp_open": "Viewer geöffnet",
    "rdp_opening": "Viewer für {machine} wird geöffnet",
    "rdp_nobody": "niemand am Bildschirm",
    "on": "on",
    "off": "off",
    "ssh_config_absent": "{path} ist noch nicht geschrieben",
    "ssh_jump_via_gone": "sein Rechner ist nicht mehr vorhanden",
    "ssh_jump_saved": "{name} gespeichert",
    "ssh_jump_removed": "{name} entfernt",
    "ssh_jump_unchanged": "mindestens eines von --name, --host, --port, --via, --account, --key angeben",
    "ssh_installed": "Include ~/.ssh/neutrino_config zu ~/.ssh/config hinzugefügt",
    "ssh_uninstalled": "Include ~/.ssh/neutrino_config aus ~/.ssh/config entfernt",
    "session_flags_missing": "--persist on|off, --share on|off oder beides angeben",
    "terminal_none": "{machine} hält keine Sitzung",
    "terminal_session": "SITZUNG",
    "terminal_account": "KONTO",
    "terminal_open_for": "OFFEN",
    "terminal_persistent": "DAUERHAFT",
    "terminal_shared": "FREIGEGEBEN",
    "terminal_attached": "VERBUNDEN",
    "see_help": "siehe {command} -h",
    "update_newer": "dieser Client ist {current}; {version} ist erschienen",
    "update_on_newest": "dieser Client ist {current}, die neueste Version",
    "update_question": "diesen Client von {current} auf {version} aktualisieren? Das Installationsprogramm schließt ihn und startet den neuen [y/N] ",
    "update_downloading": "{version} wird heruntergeladen",
    "update_handed_over": "das Installationsprogramm des Systems hat {version} übernommen; der Client startet nach der Installation neu",
    "hub_flags_missing": "--path <Pfad>=on|off, --auto-connect on|off oder beides angeben",
    "path_value_invalid": "--path als <Pfad>=on|off angeben, nicht {value}",
    "what_path": "Pfad",
    "hub_saved": "Schalter von {hub} gespeichert",
    "test_exported": "Bericht nach {path} geschrieben",
}

# What -h prints at every level, by the words of the command.
HELP = {
    "": """Verwendung: nclient <Befehl> [Argumente]

Die Befehlszeile des Neutrino Clients. Jede Schaltfläche des Fensters ist hier ein Befehl.

Das Programm selbst
  gui          den Client und sein Fenster ausführen
  quit         den laufenden Client beenden

Standard
  ssh          mit ssh an einem Rechner anmelden, dazu Konfiguration und Proxy für andere Programme

Seiten
  hub          Hubs: beitreten, verlassen, Panel öffnen
  app          Apps: weiterleiten und öffnen
  ai           AI: das Gateway, auf das die Tools dieses Computers zeigen (nicht auf einem Telefon)
  file         Dateien: Freigaben eines Rechners einbinden
  terminal     Terminals: Sitzungen auf einem Rechner
  rdp          Desktops: Remotedesktop
  settings     Einstellungen: die eigenen Einstellungen des Clients
  update       Update: nach einem neueren Client suchen und ihn installieren

Optionen
  -h, --help     diese Hilfe ausgeben
  --version      die Version des Clients
  --hub <Hub>    auf welchen Hub ein Befehl wirkt, wenn mehrere beigetreten sind; bei
                 einem nicht nötig, bei mehreren listet ein Befehl, der ihn braucht, ihre Namen

-h nach einem Befehl zeigt seine Argumente, z. B. nclient app open -h.""",
    "gui": """Verwendung: nclient gui

Den Client und sein Fenster ausführen. Läuft er bereits, wird sein Fenster nach vorne geholt.""",
    "quit": """Verwendung: nclient quit

Den laufenden Client beenden: das Fenster schließen und jede Weiterleitung und Einbindung beenden.""",
    "ssh": """Verwendung: nclient ssh <Befehl> [Argumente]

Mit ssh an einem Rechner anmelden. Der Agent bringt einen eigenen SSH-Server mit, der
nur den vom Hub erzeugten Schlüssel annimmt und kein Passwort.

  list         die Rechner mit ssh, die Konten, die jeder aktiviert, und ihre lokalen Adressen
  open         an einem Rechner anmelden
  config       die ssh-Konfiguration für andere Programme
  proxy        für ProxyCommand; wird nicht von Hand eingegeben
  jump         Hosts außerhalb der Hubs, über einen Rechner erreicht

Beispiel: nclient ssh open lab-gpu""",
    "ssh list": """Verwendung: nclient ssh list

Die Rechner mit ssh auflisten: eine Zeile pro Rechner, danach seine aktivierten Konten,
das erste davon das Standardkonto, jedes gefolgt von seiner lokalen Adresse für ein
Programm, das nur einen Host und einen Port annimmt, etwa FileZilla. Der Client leitet
sie weiter, solange er läuft.

Beispiel: nclient ssh list
  lab-gpu     iffi 127.0.0.1:26017  lab 127.0.0.1:29443
  iffi-mac    iffi 127.0.0.1:24802""",
    "ssh open": """Verwendung: nclient ssh open [<Konto>@]<Rechner> [-- <Befehl>]

An einem Rechner anmelden. Ohne Konto wird das erste aktivierte verwendet; mit --
läuft nur der Befehl, und mit ihm endet die Sitzung.

  Rechner      der Name des Rechners, wie das Fenster ihn nennt
  Konto        das zu verwendende Konto, ein aktiviertes
  -- Befehl    nur diesen Befehl ausführen, mit seiner Eingabe, Ausgabe und seinem Exit-Code

Beispiel: nclient ssh open lab-gpu
          nclient ssh open lab@lab-gpu -- nvidia-smi""",
    "ssh config": """Verwendung: nclient ssh config <Befehl>

Der Client schreibt eine ssh-Konfiguration für jeden Rechner (~/.ssh/neutrino_config)
und schreibt sie neu, sobald sich die Rechner ändern. Diese Befehle zeigen sie an und
legen fest, ob ~/.ssh/config sie einbezieht.

  show         diese Konfiguration ausgeben
  install      eine Include-Zeile zu ~/.ssh/config hinzufügen, damit ssh, scp und VS Code <Rechner>.nt kennen
  uninstall    diese Include-Zeile entfernen

Beispiel: nclient ssh config install""",
    "ssh config show": """Verwendung: nclient ssh config show

Pfad und Text von ~/.ssh/neutrino_config ausgeben.""",
    "ssh config install": """Verwendung: nclient ssh config install

Die Zeile Include ~/.ssh/neutrino_config einmal oben in ~/.ssh/config einfügen.
Danach funktionieren ssh lab-gpu.nt, scp, sftp, rsync und VS Code Remote-SSH direkt.""",
    "ssh config uninstall": """Verwendung: nclient ssh config uninstall

Die Include-Zeile aus ~/.ssh/config entfernen. Die eigene Datei von Neutrino bleibt.""",
    "ssh proxy": """Verwendung: nclient ssh proxy [<Konto>@]<Rechner>[.nt]

Für den ProxyCommand von ssh: Standardeingabe und -ausgabe mit dem SSH-Server des Kontos
auf diesem Rechner verbinden. Die Konfiguration schreibt ProxyCommand nclient ssh proxy %r@%h,
daher erhält er "Konto@Rechner.nt": das .nt wird entfernt; ohne Konto wird das erste
aktivierte verwendet. Der Client muss laufen. Selten von Hand eingegeben.

  Rechner      der Name des Rechners, mit oder ohne .nt
  Konto        ein aktiviertes Konto""",
    "ssh jump": """Verwendung: nclient ssh jump <Befehl>

Jump-Hosts: Hosts außerhalb der Hubs, etwa die Server einer Universität, die ssh über
einen der eigenen Rechner erreicht. Jeder ist ein Host-Block in ~/.ssh/neutrino_config,
dessen ProxyJump <Rechner>.nt ist, sodass ssh <Name> funktioniert, sobald
~/.ssh/config diese Datei einbezieht.

  list         jeder Jump-Host, wohin er führt und über welchen Rechner
  add          einen Jump-Host hinzufügen
  edit         einen Jump-Host ändern
  remove       einen Jump-Host entfernen

Beispiel: nclient ssh jump add gpu1 gpu1.example.edu --via lab-server --account alice""",
    "ssh jump list": """Verwendung: nclient ssh jump list

Eine Zeile pro Jump-Host: sein Name, [Konto@]Host:Port, der Rechner, über den er
führt, als <Rechner>.nt, und seine Schlüsseldatei.""",
    "ssh jump add": """Verwendung: nclient ssh jump add <Name> <Host> --via <Rechner> [--port <Port>] [--account <Konto>] [--key <Datei>]

Einen Jump-Host hinzufügen. Der Rechner, über den er führt, wird mit seinem Standardkonto erreicht.

  Name         der Name, unter dem ssh ihn erreicht; Buchstaben, Ziffern, . - _, endet nicht auf .nt
  Host         sein Name oder seine Adresse
  --via        der Rechner mit ssh, über den er führt, mit oder ohne .nt
  --port       sein ssh-Port, ohne Angabe 22
  --account    das Konto, mit dem er sich anmeldet; ohne Angabe nimmt ssh das eingegebene oder den eigenen Benutzernamen
  --key        seine Schlüsseldatei; ohne Angabe nimmt ssh die üblichen Schlüssel

Beispiel: nclient ssh jump add gpu1 gpu1.example.edu --via lab-server --account alice""",
    "ssh jump edit": """Verwendung: nclient ssh jump edit <Name> [--name <Name>] [--host <Host>] [--port <Port>] [--via <Rechner>] [--account <Konto>] [--key <Datei>]

Einen Jump-Host ändern; was nicht angegeben ist, bleibt. Ein leeres --account oder --key entfernt den Wert.

Beispiel: nclient ssh jump edit gpu1 --port 2222""",
    "ssh jump remove": """Verwendung: nclient ssh jump remove <Name>

Einen Jump-Host und seinen Block entfernen.

Beispiel: nclient ssh jump remove gpu1""",
    "hub": """Verwendung: nclient hub <Befehl> [Argumente]

Die beigetretenen Hubs.

  list         die Verbindung jedes Hubs und der Weg, über den er erreicht wird
  join         einem Hub mit einem Link beitreten
  leave        einen Hub verlassen
  open         das Panel des Hubs über eine Weiterleitung im Browser öffnen
  show         die Details des Hubs: Sitzung, Nutzung heute, Pfade, letzter Test
  set          die Pfade des Hubs und „Beim Start verwenden“ schalten
  test         jeden Pfad des Hubs messen

Beispiel: nclient hub join "neutrino://…\"""",
    "hub list": """Verwendung: nclient hub list

Eine Zeile pro Hub: sein Name, seine Verbindung, der Weg, über den er erreicht wird (LAN,
NetBird, EasyTier, SSH-Relay, eigener frp-Server, Direkt, SakuraFrp, OpenFrp, ChmlFrp,
Cloudflare), und die Umlaufzeit.""",
    "hub join": """Verwendung: nclient hub join <Link>

Einem Hub mit einem Link beitreten, den das Panel erzeugt hat. Ein Link gilt einmal, 30 Minuten lang.

  Link         die Zeile, die „Neuer Client-Link“ im Panel liefert""",
    "hub leave": """Verwendung: nclient hub leave <Hub> [--yes]

Einen Hub verlassen: seine Weiterleitungen und Einbindungen beenden, sein virtuelles
Netzwerk verlassen und die Bindung löschen.

  Hub          der Name des Hubs oder seine Nummer in nclient hub list
  --yes        nicht nachfragen""",
    "hub open": """Verwendung: nclient hub open <Hub>

Das Panel dieses Hubs über die Weiterleitung des Clients im Browser öffnen. Dieser Client
braucht die Berechtigung für das Panel.

  Hub          der Name des Hubs oder seine Nummer""",
    "hub show": """Verwendung: nclient hub show <Hub>

Die Details des Hubs ausgeben: seine Verbindung, Pfad, Umlaufzeit, Dauer und Datenmenge
der laufenden Sitzung, die heutige Nutzung nach Funktion, Adresse und Ergebnis jedes
Pfads in der letzten Runde und die Zusammenfassung des letzten Tests.

  Hub          der Name des Hubs oder seine Nummer""",
    "hub set": """Verwendung: nclient hub set <Hub> [--path <Pfad>=on|off] [--auto-connect on|off]

Die Schalter unter „Konfigurieren“ des Hubs ändern: die Pfade, die eine Runde wählt, und
„Beim Start verwenden“, das beim Start des Clients das virtuelle Netzwerk des Hubs verwendet.
Ein Pfad bleibt eingeschaltet, und nur ein Hub zur Zeit hat „Beim Start verwenden“ eingeschaltet.

  Hub             der Name des Hubs oder seine Nummer
  --path          ein Pfad und on oder off; für weitere Pfade wiederholen
  --auto-connect  on oder off

Beispiel: nclient hub set home --path ssh_relay=off""",
    "hub test": """Verwendung: nclient hub test <Hub> [--traffic 1|10|100] [--export <Datei>]

Jeden Pfad des Hubs nacheinander messen und am Ende des Tests die Übersichtstabelle
ausgeben. Bei einem nicht verbundenen Hub prüft der Test nur, ob jeder Pfad eine Verbindung herstellt.

  Hub          der Name des Hubs oder seine Nummer
  --traffic    etwa wie viele MB jeder Pfad überträgt: 1, 10 (Standard) oder 100
  --export     den Bericht, der keine Adresse nennt, in diese Datei schreiben

Beispiel: nclient hub test home --export report.json""",
    "app": """Verwendung: nclient app <Befehl> [Argumente]

Die auf den Rechnern veröffentlichten Apps. Eine App hat einen oder mehrere Einträge (Web, Port).

  list         die Apps, Einträge und lokalen Adressen jedes Rechners
  use          eine App verwenden: jeden ihrer Einträge weiterleiten
  open         den Browser auf ihrer Webseite öffnen, sobald sie in Verwendung ist
  stop         ihre Weiterleitungen beenden
  set          den lokalen Port eines Eintrags festlegen

Beispiel: nclient app use gitea""",
    "app list": """Verwendung: nclient app list

Die Apps nach Rechner auflisten: Name, Quelle, Art und lokale Adresse jedes Eintrags
und ob sie in Verwendung ist.""",
    "app use": """Verwendung: nclient app use <App>

Eine App verwenden: jeden ihrer Einträge weiterleiten und die lokalen Adressen ausgeben.
Die lokale Adresse eines Web-Eintrags ist <App>.<Rechner>.localhost:<Port>, die eines
Port-Eintrags 127.0.0.1:<Port>, und der Port ändert sich nach der ersten Vergabe nicht mehr.

  App          der Name der App; <Rechner>/<App>, wenn zwei Rechner denselben Namen haben""",
    "app open": """Verwendung: nclient app open <App>

Den Browser auf dem ersten http- oder https-Eintrag der App öffnen. Die App muss in
Verwendung sein: zuerst nclient app use.

  App          der Name der App; <Rechner>/<App>, wenn zwei Rechner denselben Namen haben""",
    "app stop": """Verwendung: nclient app stop <App>

Die Weiterleitungen dieser App beenden.

  App          der Name der App; <Rechner>/<App>, wenn zwei Rechner denselben Namen haben""",
    "app set": """Verwendung: nclient app set <App> --port <Eintrag>=<Port>

Den lokalen Port eines Eintrags festlegen. Die Namen der Einträge stehen in nclient app list.

  App                    der Name der App
  --port Eintrag=Port    einer pro Angabe, wiederholbar; ein leerer Port kehrt zu dem des Hubs zurück""",
    "ai": """Verwendung: nclient ai <Befehl>

Auf welches Gateway die AI-Tools dieses Computers (claude, codex, gemini, opencode)
zeigen. Ein Telefon hat keine solche Seite.

  show         wohin sie jetzt zeigen
  set          das Gateway des Hubs in die Konfiguration dieser Tools schreiben""",
    "ai show": """Verwendung: nclient ai show

Eine Zeile pro Tool: die Gateway-Adresse, auf die es zeigt, und ob es die des Hubs ist.""",
    "ai set": """Verwendung: nclient ai set

Das AI-Gateway des Hubs in die Tools dieses Computers schreiben. Ein erneuter Aufruf aktualisiert sie.""",
    "file": """Verwendung: nclient file <Befehl> [Argumente]

Die Dateifreigaben der Rechner. Kein Passwort: Der Client erhält es vom Hub.

  list         die Freigaben jedes Rechners und ob sie hier eingebunden sind
  mount        eine Freigabe einbinden
  unmount      sie aushängen
  open         sie im Dateimanager öffnen, sobald sie eingebunden ist

Beispiel: nclient file mount lab-gpu""",
    "file list": """Verwendung: nclient file list

Die Freigaben nach Rechner auflisten: der Name der Freigabe, bei einer Ordnerfreigabe mit
ihrem Konto, wo sie hier eingebunden wird und ob sie eingebunden ist.""",
    "file mount": """Verwendung: nclient file mount <Rechner>[/<Freigabe>] [--account <Konto>] [--path <Pfad> | --drive <Buchstabe>]

Eine Freigabe einbinden. Ohne weitere Angabe kommt sie an den Standardort:
~/remote/<Rechner>-<Freigabe> unter Linux und macOS, bei einer Ordnerfreigabe gefolgt
von -<Konto>, und der erste freie Laufwerksbuchstabe unter Windows.

  Rechner/Freigabe   der Name des Rechners; die Freigabe kann entfallen, wenn der Rechner nur eine hat
  --account          das Konto, als das eine Ordnerfreigabe eingebunden wird; kann entfallen, wenn nur ein Konto sie verwenden kann
  --path             in diesen Ordner einbinden (Linux, macOS)
  --drive            als diesen Laufwerksbuchstaben einbinden (Windows), z. B. Z:""",
    "file unmount": """Verwendung: nclient file unmount <Rechner>[/<Freigabe>] [--account <Konto>]

Die Freigabe aushängen. Das Konto mit --account angeben, wenn eine Ordnerfreigabe unter mehreren
Konten eingebunden ist.""",
    "file open": """Verwendung: nclient file open <Rechner>[/<Freigabe>] [--account <Konto>]

Eine eingebundene Freigabe im Dateimanager öffnen. Die Freigabe muss eingebunden sein:
zuerst nclient file mount.

  Rechner/Freigabe   der Name des Rechners; die Freigabe kann entfallen, wenn der Rechner nur eine hat
  --account          das Konto, als das eine Ordnerfreigabe eingebunden ist; kann entfallen, wenn nur ein Konto sie verwenden kann""",
    "terminal": """Verwendung: nclient terminal <Befehl> <Rechner> [Argumente]

Terminalsitzungen auf einem Rechner, ausgeführt als aktiviertes Konto, ohne Passwort.

  list         die Sitzungen des Rechners
  open         eine neue Shell öffnen
  attach       sich mit einer Sitzung verbinden
  exec         einen Befehl ausführen
  set          ändern, ob eine Sitzung dauerhaft und freigegeben ist
  stop         eine Sitzung beenden

Beispiel: nclient terminal open lab-gpu""",
    "terminal list": """Verwendung: nclient terminal list <Rechner>

Die Sitzungen des Rechners: die ersten Zeichen der ID, das Konto, wie lange sie offen ist,
ob sie dauerhaft ist, ob sie freigegeben ist und wie viele verbunden sind.""",
    "terminal open": """Verwendung: nclient terminal open <Rechner> [--account <Konto>]

Eine neue Shell in diesem Terminal öffnen. Das Beenden der Shell beendet es.

  --account    welches aktivierte Konto; standardmäßig das erste""",
    "terminal attach": """Verwendung: nclient terminal attach <Rechner> <Sitzung>

Sich mit einer noch gehaltenen Sitzung verbinden. Strg+] trennt und lässt sie weiterlaufen.

  Sitzung      die ID der Sitzung oder ihre ersten Zeichen, wie nclient terminal list sie ausgibt""",
    "terminal exec": """Verwendung: nclient terminal exec <Rechner> [--account <Konto>] [--tty] -- <Befehl>

Einen Befehl ausführen; seine Eingabe, seine Ausgabe und sein Exit-Code kommen unverändert zurück.
Für Skripte und Agents.

  --account    welches aktivierte Konto; standardmäßig das erste
  --tty        dem Befehl ein Terminal geben, für interaktive Programme (htop, vim,
               Fortschrittsbalken); ohne läuft der Befehl über Pipes, für Skripte

Beispiel: nclient terminal exec lab-gpu -- nvidia-smi
          nclient terminal exec lab-gpu --tty -- htop""",
    "terminal set": """Verwendung: nclient terminal set <Rechner> <Sitzung> [--persist on|off] [--share on|off]

Eine Sitzung ändern: --persist legt fest, ob sie bleibt, nachdem ihr letztes Fenster
getrennt wurde, --share, ob andere Clients sich verbinden können.""",
    "terminal stop": """Verwendung: nclient terminal stop <Rechner> <Sitzung>

Eine Sitzung und jedes Programm darin beenden.""",
    "rdp": """Verwendung: nclient rdp <Befehl> [Argumente]

Remotedesktop.

  list         die Rechner, die ihren Desktop freigeben
  connect      den Viewer öffnen

Beispiel: nclient rdp connect iffi-mac""",
    "rdp list": """Verwendung: nclient rdp list

Eine Zeile pro Rechner, der seinen Desktop freigibt: wer am Bildschirm ist und ob hier
ein Viewer geöffnet ist.""",
    "rdp connect": """Verwendung: nclient rdp connect <Rechner>

Den Viewer für den Desktop dieses Rechners öffnen. Der Client holt das Sitzungspasswort
selbst; nichts wird eingegeben.""",
    "settings": """Verwendung: nclient settings <Befehl> [Argumente]

Die eigenen Einstellungen des Clients, dieselben wie auf der Seite „Einstellungen“.

  show         jede Einstellung und ihr Wert
  set          eine ändern

Beispiel: nclient settings set language zh-CN""",
    "settings show": """Verwendung: nclient settings show

Eine Zeile pro Einstellung: ihr Name, ihr Wert und die Werte, die sie annimmt.""",
    "settings set": """Verwendung: nclient settings set <Name> <Wert>

Eine Einstellung ändern. Die Namen und ihre möglichen Werte stehen in nclient settings show.""",
    "update": """Verwendung: nclient update <Befehl> [Argumente]

Ein neuerer Client, wie die Karte „Update“ auf der Seite „Einstellungen“.

  check        auf der Release-Seite nach einem neueren Client suchen
  install      den neueren Client herunterladen und installieren

Beispiel: nclient update install""",
    "update check": """Verwendung: nclient update check

Auf der Release-Seite nach einem neueren Client suchen. Gibt die Version dieses Clients aus
und die neuere, wenn es eine gibt.""",
    "update install": """Verwendung: nclient update install [--yes]

Den neueren Client herunterladen, mit den SHA256SUMS des Releases prüfen und dem
Installationsprogramm des Systems übergeben, das die Zustimmung des Administrators
einholt. Das Installationsprogramm schließt diesen Client und startet den neuen.

  --yes        ohne vorherige Rückfrage installieren

Beispiel: nclient update install --yes""",
}
