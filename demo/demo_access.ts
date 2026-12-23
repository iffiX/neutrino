import {
  DEMO_CLOUDFLARE,
  DEMO_CLOUDFLARE_ZONES,
  DEMO_CHMLFRP,
  DEMO_EASYTIER,
  DEMO_SAKURAFRP,
  DEMO_CHMLFRP_TUNNELS,
  DEMO_DDNS,
  DEMO_DDNS_ZONES,
  DEMO_FRPS,
  DEMO_TAILSCALE,
} from "./demo_fixtures";
import { DemoRefusal } from "./demo_proxy";
import type {
  CloudflareView,
  DdnsProvider,
  EasyTierView,
  DdnsView,
  FrpLoginVendorView,
  FrpTunnelListView,
  FrpView,
  FrpsView,
  TailscaleView,
} from "../hub/frontend/src/api_types";

/**
 * The Access page's Tailscale, ChmlFrp, own frp server and DDNS sections over
 * the fake hub: each view, and the writes that move it from one state to
 * another. A save lands in its state a moment later, as a connect or an
 * update does on a hub, and the inputs a hub would have refused end in that
 * refusal's state.
 */

type DemoBody = Record<string, unknown>;
type DemoAccessRoute = (query: URLSearchParams, body: DemoBody) => unknown;

// How long a save takes to reach its state.
const SETTLE_MS = 1800;

const TAILSCALE_TAG_PREFIX = "tag:";

// The ChmlFrp tunnel whose remote port the node has given to another tunnel.
const CHMLFRP_REFUSED_TUNNEL = "chml_abroad";
const CHMLFRP_TITLE = "ChmlFrp";
// The sample page a ChmlFrp login is confirmed at.
const CHMLFRP_LOGIN_URL =
  "https://account.example.net/device?user_code=DEMO-0000";
const CHMLFRP_TUNNEL_ADDRESSES: Record<string, string> = {
  chml_home: DEMO_CHMLFRP.url,
  chml_spare: "tcp://cd-chmlfrp-node.example.net:45679",
  chml_abroad: "tcp://hk-chmlfrp-node.example.net:45680",
};

// The ports the sample frps lets a client open, its allowPorts.
const FRPS_ALLOWED_PORT_MIN = 8000;
const FRPS_ALLOWED_PORT_MAX = 8999;
const PORT_MIN = 1;
const PORT_MAX = 65535;

// The addresses an update writes.
const DDNS_IPV4 = "203.0.113.7";
const DDNS_IPV6 = "2001:db8::7";

// The sample Cloudflare account: the token it refuses, the name its zone
// already holds, and what Cloudflare answers to each.
const CLOUDFLARE_BAD_TOKEN = "bad";
const CLOUDFLARE_TAKEN_NAME = "www";
const CLOUDFLARE_TUNNEL = "neutrino-hub";
const CLOUDFLARE_TOKEN_ERROR = "Cloudflare API 401: Invalid API Token (1000)";
const CLOUDFLARE_TAKEN_ERROR =
  "Cloudflare API 400: An A, AAAA, or CNAME record with that host already exists. (81053)";

/** The providers whose credential carries a key ID beside the secret. */
const DDNS_KEY_ID_PROVIDERS: DdnsProvider[] = ["aliyun", "dnspod"];

/** The providers given the full hostname, which list no domains. */
const DDNS_HOSTNAME_PROVIDERS: DdnsProvider[] = ["he"];

// One host name label, as the hub checks a hostname's labels.
const DDNS_LABEL = /^(?!-)[A-Za-z0-9_-]{1,63}(?<!-)$/;

// Hurricane Electric's key it refuses and the name with no dynamic record,
// and what it answers to each.
const HE_BAD_KEY = "bad";
const HE_NO_HOST = "nohost.example.com";
const HE_BADAUTH_ERROR =
  "badauth: Hurricane Electric refused the DDNS key of {name} (A)";
const HE_NOHOST_ERROR = "nohost: {name} holds no A record with dynamic DNS on";

// The secret typed for a credential refused the domain list, and the
// subdomain whose record write the provider refuses.
const DDNS_NO_LIST_SECRET = "nolist";
const DDNS_FAILING_NAME = "fail";

/** What each provider answers to a record write the credential may not do. */
const DDNS_WRITE_ERRORS: Record<DdnsProvider, string> = {
  cloudflare: "Cloudflare API 403: Authentication error (10000)",
  aliyun:
    "Forbidden.RAM: User not authorized to operate on the specified resource. (AddDomainRecord)",
  dnspod:
    "AuthFailure.UnauthorizedOperation: The request is not authorized. (CreateRecord)",
  he: HE_BADAUTH_ERROR,
};

function text(body: DemoBody, name: string): string {
  const value = body[name];
  return typeof value === "string" ? value.trim() : "";
}

function port(body: DemoBody, name: string): number {
  const value = body[name];
  const number = typeof value === "number" ? value : Number.NaN;
  if (!Number.isInteger(number) || number < PORT_MIN || number > PORT_MAX) {
    throw new DemoRefusal("port_out_of_range", {
      minimum: String(PORT_MIN),
      maximum: String(PORT_MAX),
      value: String(value),
    });
  }
  return number;
}

export class DemoAccess {
  private tailscale: TailscaleView = structuredClone(DEMO_TAILSCALE);
  private chmlfrp: FrpLoginVendorView = structuredClone(DEMO_CHMLFRP);
  private sakurafrp: FrpView = structuredClone(DEMO_SAKURAFRP);
  private easytier: EasyTierView = structuredClone(DEMO_EASYTIER);
  private frps: FrpsView = structuredClone(DEMO_FRPS);
  private ddns: DdnsView = structuredClone(DEMO_DDNS);
  // Whether the stored Hurricane Electric key is the one it refuses.
  private isHeKeyBad = false;
  private cloudflare: CloudflareView = structuredClone(DEMO_CLOUDFLARE);

  /**
   * Args:
   *   onChange: Called with a way in's file under `config/` once its view
   *     moved on its own.
   */
  constructor(private readonly onChange: (file: string) => void) {}

  /** The reads of the four sections. */
  reads(): Record<string, DemoAccessRoute> {
    return {
      "/hub/overlay/tailscale": () => this.tailscale,
      "/hub/overlay/sakurafrp": () => this.sakurafrp,
      "/hub/overlay/easytier": () => this.easytier,
      "/hub/overlay/chmlfrp": () => this.chmlfrp,
      "/hub/overlay/chmlfrp/tunnel": () => this.chmlfrpTunnels(),
      "/hub/overlay/frps": () => this.frps,
      "/hub/overlay/ddns": () => this.ddns,
      "/hub/overlay/cloudflare": () => this.cloudflare,
    };
  }

  /** The writes of the four sections. */
  writes(): Record<string, DemoAccessRoute> {
    return {
      "/hub/overlay/tailscale/oauth/set": (_query, body) =>
        this.setTailscale(body),
      "/hub/overlay/tailscale/client_secret/set": (_query, body) =>
        this.setTailscaleSecret(body),
      "/hub/overlay/tailscale/leave": () => this.leaveTailscale(),
      "/hub/overlay/chmlfrp/login/start": () => this.startChmlfrpLogin(),
      "/hub/overlay/chmlfrp/logout": () => this.logOutChmlfrp(),
      "/hub/overlay/chmlfrp/tunnel/set": (_query, body) =>
        this.setChmlfrpTunnel(body),
      "/hub/overlay/frps/set": (_query, body) => this.setFrps(body),
      "/hub/overlay/frps/token/set": (_query, body) => this.setFrpsToken(body),
      "/hub/overlay/ddns/set": (_query, body) => this.setDdns(body),
      "/hub/overlay/ddns/secret/set": (_query, body) =>
        this.setDdnsSecret(body),
      "/hub/overlay/sakurafrp/access_key/set": (_query, body) =>
        this.setSakurafrpKey(body),
      "/hub/overlay/easytier/secret/set": (_query, body) =>
        this.setEasyTierSecret(body),
      "/hub/overlay/easytier/set": (_query, body) => this.setEasyTier(body),
      "/hub/overlay/cloudflare/set": (_query, body) => this.setCloudflare(body),
      "/hub/overlay/cloudflare/token/set": (_query, body) =>
        this.setCloudflareToken(body),
      "/hub/overlay/easytier/config_server/set": (_query, body) =>
        this.setEasyTierConfigServer(body),
    };
  }

  /**
   * Whether a way in of these four runs as it should, which its card's
   * active badge shows; null for any other way in.
   */
  isActive(key: string): boolean | null {
    switch (key) {
      case "tailscale":
        return this.tailscale.state === "connected";
      case "chmlfrp":
        return this.chmlfrp.state === "connected";
      case "frps":
        return this.frps.state === "connected";
      case "ddns":
        return this.ddns.state === "updated";
      case "cloudflare":
        return this.cloudflare.state === "connected";
      default:
        return null;
    }
  }

  private settle(file: string, land: () => void): void {
    window.setTimeout(() => {
      land();
      this.onChange(`overlay/${file}.json`);
    }, SETTLE_MS);
  }

  /** Takes the hub off the tailnet and forgets the OAuth client. */
  private leaveTailscale(): TailscaleView {
    this.tailscale = {
      ...this.tailscale,
      state: "not_configured",
      client_id: "",
      has_client_secret: false,
      tag: "",
      fqdn: "",
      address: "",
      last_error: "",
      peers: [],
    };
    return this.tailscale;
  }

  /** Stores the client secret, or with an empty one forgets it; the hub
   * stays on the tailnet. */
  private setTailscaleSecret(body: DemoBody): TailscaleView {
    this.tailscale = {
      ...this.tailscale,
      has_client_secret: text(body, "client_secret") !== "",
    };
    return this.tailscale;
  }

  /** Saves the OAuth client and joins. */
  private setTailscale(body: DemoBody): TailscaleView {
    const clientId = text(body, "client_id");
    const tag = text(body, "tag");
    this.tailscale = {
      ...this.tailscale,
      state: "connecting",
      client_id: clientId,
      has_client_secret:
        this.tailscale.has_client_secret || text(body, "client_secret") !== "",
      tag,
      last_error: "",
    };
    this.settle("tailscale", () => {
      this.tailscale = tag.startsWith(TAILSCALE_TAG_PREFIX)
        ? {
            ...this.tailscale,
            state: "connected",
            fqdn: DEMO_TAILSCALE.fqdn,
            address: DEMO_TAILSCALE.address,
            peers: structuredClone(DEMO_TAILSCALE.peers),
          }
        : {
            ...this.tailscale,
            state: "tag_refused",
            fqdn: "",
            address: "",
            peers: [],
            last_error: `requested tags [${tag}] are invalid or not permitted`,
          };
    });
    return this.tailscale;
  }

  /** Stores SakuraFrp's access key, or with an empty one forgets it and the
   * picked tunnel. */
  private setSakurafrpKey(body: DemoBody): FrpView {
    this.sakurafrp =
      text(body, "access_key") === ""
        ? {
            ...this.sakurafrp,
            is_signed_in: false,
            tunnel_id: "",
            node_name: "",
            url: "",
            state: "not_signed_in",
            last_error: "",
          }
        : {
            ...this.sakurafrp,
            is_signed_in: true,
            state:
              this.sakurafrp.tunnel_id === ""
                ? "no_tunnel"
                : this.sakurafrp.state,
          };
    return this.sakurafrp;
  }

  /** Stores EasyTier's network secret, or with an empty one forgets it,
   * which stops EasyTier. */
  private setEasyTierSecret(body: DemoBody): EasyTierView {
    const isKept = text(body, "network_secret") !== "";
    this.easytier = isKept
      ? { ...this.easytier, is_secret_set: true }
      : {
          ...this.easytier,
          is_secret_set: false,
          is_active: false,
          node: null,
          live_peers: [],
        };
    return this.easytier;
  }

  /** Stores the token and the hostname, then creates the tunnel and its
   * record and connects: a token typed as `bad` is refused, and the name
   * `www` is a record the sample zone already holds. */
  private setCloudflare(body: DemoBody): CloudflareView {
    const token = text(body, "token");
    const zone = text(body, "zone");
    const subdomain = text(body, "subdomain");
    const isRefused =
      token === CLOUDFLARE_BAD_TOKEN ||
      (token === "" && this.cloudflare.state === "token_refused");
    const hasToken = token !== "" || this.cloudflare.has_token;
    const zones = hasToken && !isRefused ? DEMO_CLOUDFLARE_ZONES : [];
    const isConfigured = zones.includes(zone) && subdomain !== "";
    const isTaken = isConfigured && subdomain === CLOUDFLARE_TAKEN_NAME;
    const state = isRefused
      ? "token_refused"
      : isTaken
        ? "hostname_taken"
        : isConfigured
          ? "connecting"
          : "not_configured";
    this.cloudflare = {
      ...this.cloudflare,
      has_token: hasToken,
      zones,
      zone: zones.includes(zone) ? zone : "",
      subdomain,
      tunnel_name: isConfigured
        ? this.cloudflare.tunnel_name || CLOUDFLARE_TUNNEL
        : "",
      connections: [],
      url: "",
      state,
      last_error: isRefused
        ? CLOUDFLARE_TOKEN_ERROR
        : isTaken
          ? CLOUDFLARE_TAKEN_ERROR
          : "",
    };
    if (state === "connecting") {
      this.settle("cloudflare", () => {
        this.cloudflare = {
          ...this.cloudflare,
          tunnel_name: CLOUDFLARE_TUNNEL,
          connections: DEMO_CLOUDFLARE.connections,
          url: `cf://${subdomain}.${zone}`,
          state: "connected",
        };
      });
    }
    return this.cloudflare;
  }

  /** Replaces the token, or with an empty one forgets it, removing the
   * tunnel and its record. */
  private setCloudflareToken(body: DemoBody): CloudflareView {
    if (text(body, "token") !== "") {
      return this.setCloudflare({
        token: text(body, "token"),
        zone: this.cloudflare.zone,
        subdomain: this.cloudflare.subdomain,
      });
    }
    this.cloudflare = {
      ...this.cloudflare,
      has_token: false,
      zones: [],
      zone: "",
      tunnel_name: "",
      connections: [],
      url: "",
      state: "not_configured",
      last_error: "",
    };
    return this.cloudflare;
  }

  /** Stores every EasyTier setting; console mode runs while a console
   * address is kept, manual mode while a name, a secret and a peer are. */
  private setEasyTier(body: DemoBody): EasyTierView {
    const mode = body.mode === "console" ? "console" : "manual";
    const hasConfigServer =
      text(body, "config_server") !== "" || this.easytier.has_config_server;
    const isSecretSet =
      text(body, "network_secret") !== "" || this.easytier.is_secret_set;
    const peers = Array.isArray(body.peers)
      ? body.peers.filter((peer): peer is string => typeof peer === "string")
      : [];
    const exportedNetworks = Array.isArray(body.exported_networks)
      ? body.exported_networks.filter(
          (cidr): cidr is string => typeof cidr === "string",
        )
      : [];
    const networkName = text(body, "network_name");
    const isActive =
      mode === "console"
        ? hasConfigServer
        : networkName !== "" && isSecretSet && peers.length > 0;
    this.easytier = {
      ...this.easytier,
      mode,
      has_config_server: hasConfigServer,
      is_secure_mode: body.is_secure_mode === true,
      network_name: networkName,
      is_secret_set: isSecretSet,
      address: text(body, "address"),
      peers,
      exported_networks: exportedNetworks,
      is_active: isActive,
      node: isActive ? this.easytier.node : null,
      live_peers: isActive ? this.easytier.live_peers : [],
    };
    return this.easytier;
  }

  /** Replaces the console address, or with an empty one forgets it, which
   * stops EasyTier in console mode. */
  private setEasyTierConfigServer(body: DemoBody): EasyTierView {
    const isKept = text(body, "config_server") !== "";
    const isStopped = !isKept && this.easytier.mode === "console";
    this.easytier = {
      ...this.easytier,
      has_config_server: isKept,
      is_active: isStopped ? false : this.easytier.is_active,
      instances: isStopped ? [] : this.easytier.instances,
      node: isStopped ? null : this.easytier.node,
      live_peers: isStopped ? [] : this.easytier.live_peers,
    };
    return this.easytier;
  }

  /** Forgets the own frp server's token; frpc logs in again without one,
   * which the sample server refuses. */
  private setFrpsToken(body: DemoBody): FrpsView {
    const hasToken = text(body, "token") !== "";
    this.frps = { ...this.frps, has_token: hasToken, state: "connecting" };
    this.settle("frps", () => {
      this.frps = hasToken
        ? { ...this.frps, state: "connected", last_error: "" }
        : {
            ...this.frps,
            state: "login_failed",
            last_error:
              "login to the server failed: token in login doesn't match token from configuration",
          };
    });
    return this.frps;
  }

  /** Replaces the provider's secret, or with an empty one forgets the
   * whole credential, after which DDNS stops and reads not configured. */
  private setDdnsSecret(body: DemoBody): DdnsView {
    if (text(body, "secret") !== "") {
      this.isHeKeyBad = text(body, "secret") === HE_BAD_KEY;
      this.ddns = { ...this.ddns, has_secret: true };
      return this.ddns;
    }
    this.ddns = {
      ...this.ddns,
      key_id: "",
      has_secret: false,
      zones: [],
      is_zone_list_refused: false,
      zone: "",
      state: "not_configured",
      url: "",
      ipv4: "",
      ipv6: "",
      updated_at: "",
      last_error: "",
    };
    return this.ddns;
  }

  /** Waits for the person at the sample login page, then signs in a
   * moment later as a confirmed login does. */
  private startChmlfrpLogin(): FrpLoginVendorView {
    this.chmlfrp = {
      ...this.chmlfrp,
      login: { state: "waiting", authorization_url: CHMLFRP_LOGIN_URL },
    };
    this.settle("chmlfrp", () => {
      this.chmlfrp = {
        ...this.chmlfrp,
        is_signed_in: true,
        is_login_expired: false,
        login: { state: "idle", authorization_url: "" },
        state: this.chmlfrp.tunnel_id === "" ? "no_tunnel" : this.chmlfrp.state,
      };
    });
    return this.chmlfrp;
  }

  /** Forgets the sign-in and the picked tunnel. */
  private logOutChmlfrp(): FrpLoginVendorView {
    this.chmlfrp = {
      ...this.chmlfrp,
      is_signed_in: false,
      is_login_expired: false,
      login: { state: "idle", authorization_url: "" },
      tunnel_id: "",
      node_name: "",
      url: "",
      state: "not_signed_in",
      last_error: "",
    };
    return this.chmlfrp;
  }

  private chmlfrpTunnels(): FrpTunnelListView {
    if (!this.chmlfrp.is_signed_in) {
      throw new DemoRefusal("frp_not_signed_in", { title: CHMLFRP_TITLE });
    }
    return {
      tunnels: DEMO_CHMLFRP_TUNNELS.tunnels.map((tunnel) => ({
        ...tunnel,
        is_picked: tunnel.tunnel_id === this.chmlfrp.tunnel_id,
      })),
    };
  }

  /** Runs frpc for the picked tunnel. */
  private setChmlfrpTunnel(body: DemoBody): FrpLoginVendorView {
    const tunnelId = text(body, "tunnel_id");
    const tunnel = DEMO_CHMLFRP_TUNNELS.tunnels.find(
      (row) => row.tunnel_id === tunnelId,
    );
    if (tunnel === undefined) {
      throw new DemoRefusal("frp_tunnel_unknown", {
        title: CHMLFRP_TITLE,
        tunnel_id: tunnelId,
      });
    }
    this.chmlfrp = {
      ...this.chmlfrp,
      tunnel_id: tunnelId,
      node_name: tunnel.node_name,
      url: CHMLFRP_TUNNEL_ADDRESSES[tunnelId] ?? "",
      state: "connecting",
      last_error: "",
    };
    this.settle("chmlfrp", () => {
      this.chmlfrp =
        tunnelId === CHMLFRP_REFUSED_TUNNEL
          ? {
              ...this.chmlfrp,
              state: "proxy_refused",
              last_error: `[${tunnelId}] start error: port already used`,
            }
          : { ...this.chmlfrp, state: "connected" };
    });
    return this.chmlfrp;
  }

  /** Stores the server and connects to it, a port outside the sample
   * server's allowPorts ending in its refusal. */
  private setFrps(body: DemoBody): FrpsView {
    const host = text(body, "host");
    const serverPort = port(body, "server_port");
    const publicPort = port(body, "public_port");
    const hasToken = this.frps.has_token || text(body, "token") !== "";
    const isConfigured = host !== "" && hasToken;
    this.frps = {
      ...this.frps,
      host,
      server_port: serverPort,
      has_token: hasToken,
      public_port: publicPort,
      is_tls_enabled: body.is_tls_enabled === true,
      url: isConfigured ? `tcp://${host}:${publicPort}` : "",
      state: isConfigured ? "connecting" : "not_configured",
      last_error: "",
    };
    if (isConfigured) {
      this.settle("frps", () => {
        const isAllowed =
          publicPort >= FRPS_ALLOWED_PORT_MIN &&
          publicPort <= FRPS_ALLOWED_PORT_MAX;
        this.frps = isAllowed
          ? { ...this.frps, state: "connected" }
          : {
              ...this.frps,
              state: "proxy_refused",
              last_error: "[neutrino] start error: port not allowed",
            };
      });
    }
    return this.frps;
  }

  /** Stores the settings and updates the records: a secret typed as
   * `nolist` is refused the domain list, and the subdomain `fail` ends in
   * the provider's refusal to write the record. At Hurricane Electric the
   * key `bad` ends in `badauth` and the hostname `nohost.example.com` in
   * `nohost`. */
  private setDdns(body: DemoBody): DdnsView {
    const provider = text(body, "provider") as DdnsProvider;
    if (DDNS_HOSTNAME_PROVIDERS.includes(provider)) {
      return this.setDdnsHostname(body, provider);
    }
    const isSameProvider = provider === this.ddns.provider;
    const keyId = DDNS_KEY_ID_PROVIDERS.includes(provider)
      ? text(body, "key_id")
      : "";
    const secret = text(body, "secret");
    const hasSecret = secret !== "" || (isSameProvider && this.ddns.has_secret);
    const isListRefused =
      secret !== ""
        ? secret === DDNS_NO_LIST_SECRET
        : isSameProvider && this.ddns.is_zone_list_refused;
    const hasCredential =
      hasSecret && (keyId !== "" || !DDNS_KEY_ID_PROVIDERS.includes(provider));
    const zones =
      hasCredential && !isListRefused ? DEMO_DDNS_ZONES[provider] : [];
    const zone = zones.includes(text(body, "zone")) ? text(body, "zone") : "";
    const subdomain = text(body, "subdomain");
    const hostname =
      zone === "" || subdomain === ""
        ? ""
        : subdomain === "@"
          ? zone
          : `${subdomain}.${zone}`;
    const publicPort = port(body, "public_port");
    const isIpv4Enabled = body.is_ipv4_enabled === true;
    const isIpv6Enabled = body.is_ipv6_enabled === true;
    const isConfigured = hostname !== "" && (isIpv4Enabled || isIpv6Enabled);
    this.ddns = {
      ...this.ddns,
      provider,
      zones,
      is_zone_list_refused: hasCredential && isListRefused,
      zone,
      subdomain,
      public_port: publicPort,
      is_ipv4_enabled: isIpv4Enabled,
      is_ipv6_enabled: isIpv6Enabled,
      key_id: keyId,
      has_secret: hasSecret,
      url: isConfigured ? `tcp://${hostname}:${publicPort}` : "",
      state: isConfigured ? "updating" : "not_configured",
      ipv4: isConfigured ? this.ddns.ipv4 : "",
      ipv6: isConfigured ? this.ddns.ipv6 : "",
      updated_at: isConfigured ? this.ddns.updated_at : "",
      last_error: "",
    };
    if (isConfigured) {
      this.settle("ddns", () => {
        this.ddns =
          subdomain !== DDNS_FAILING_NAME
            ? {
                ...this.ddns,
                state: "updated",
                ipv4: isIpv4Enabled ? DDNS_IPV4 : "",
                ipv6: isIpv6Enabled ? DDNS_IPV6 : "",
                updated_at: new Date().toISOString(),
              }
            : {
                ...this.ddns,
                state: "update_failed",
                last_error: DDNS_WRITE_ERRORS[provider],
              };
      });
    }
    return this.ddns;
  }
  /** Stores Hurricane Electric's hostname and key, and sends the addresses. */
  private setDdnsHostname(body: DemoBody, provider: DdnsProvider): DdnsView {
    const hostname = text(body, "hostname").toLowerCase();
    const labels = hostname.split(".");
    if (
      hostname !== "" &&
      (labels.length < 2 || !labels.every((label) => DDNS_LABEL.test(label)))
    ) {
      throw new DemoRefusal("ddns_hostname_invalid", { hostname });
    }
    const isSameProvider = provider === this.ddns.provider;
    const secret = text(body, "secret");
    if (secret !== "") {
      this.isHeKeyBad = secret === HE_BAD_KEY;
    } else if (!isSameProvider) {
      this.isHeKeyBad = false;
    }
    const hasSecret = secret !== "" || (isSameProvider && this.ddns.has_secret);
    const publicPort = port(body, "public_port");
    const isIpv4Enabled = body.is_ipv4_enabled === true;
    const isIpv6Enabled = body.is_ipv6_enabled === true;
    const isConfigured =
      hasSecret && hostname !== "" && (isIpv4Enabled || isIpv6Enabled);
    this.ddns = {
      ...this.ddns,
      provider,
      zones: [],
      is_zone_list_refused: false,
      zone: "",
      subdomain: "",
      hostname,
      public_port: publicPort,
      is_ipv4_enabled: isIpv4Enabled,
      is_ipv6_enabled: isIpv6Enabled,
      key_id: "",
      has_secret: hasSecret,
      url: isConfigured ? `tcp://${hostname}:${publicPort}` : "",
      state: isConfigured ? "updating" : "not_configured",
      ipv4: "",
      ipv6: "",
      updated_at: "",
      last_error: "",
    };
    if (isConfigured) {
      const refusal = this.isHeKeyBad
        ? HE_BADAUTH_ERROR
        : hostname === HE_NO_HOST
          ? HE_NOHOST_ERROR
          : "";
      this.settle("ddns", () => {
        this.ddns =
          refusal === ""
            ? {
                ...this.ddns,
                state: "updated",
                ipv4: isIpv4Enabled ? DDNS_IPV4 : "",
                ipv6: isIpv6Enabled ? DDNS_IPV6 : "",
                updated_at: new Date().toISOString(),
              }
            : {
                ...this.ddns,
                state: "update_failed",
                last_error: refusal.replace("{name}", hostname),
              };
      });
    }
    return this.ddns;
  }
}
