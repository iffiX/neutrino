import type {
  OverlayRangeOverlapView,
  OverlayRouteOverlapView,
  OverlayRoutesView,
} from "../hub/frontend/src/api_types";

/**
 * The fake hub's arithmetic on IPv4 networks: whether two overlap, what a
 * virtual network's routes switch gives over the routes it offers, and a
 * new range for EasyTier's manual network.
 */

/** A network some interface or virtual network holds, named by its owner. */
export interface DemoHeldNetwork {
  network: string;
  /** The interface, or the virtual network's title. */
  name: string;
}

const IPV4_BITS = 32;
const OCTET_COUNT = 4;
const OCTET_BITS = 8;
const OCTET_MAX = 255;
const DEFAULT_PREFIX_LEN = 24;
const DEFAULT_ROUTE = "0.0.0.0/0";

// EasyTier's manual ranges are a /24 in 10.0.0.0/8, never in 10.0.0.x or
// 10.0.1.x.
const PICK_FIRST_OCTET = 10;
const PICK_AVOIDED_SECOND_OCTET = 0;
const PICK_AVOIDED_THIRD_OCTETS = [0, 1];
const PICK_ATTEMPTS = 64;
const PICK_HOST = 1;

/** An IPv4 network as its first address and its prefix length. */
interface Ipv4Network {
  start: number;
  prefixLen: number;
}

function addressOf(text: string): number {
  return text
    .split(".")
    .slice(0, OCTET_COUNT)
    .reduce((value, octet) => value * 2 ** OCTET_BITS + Number(octet), 0);
}

function textOf(address: number): string {
  const octets: number[] = [];
  let rest = address;
  for (let index = 0; index < OCTET_COUNT; index += 1) {
    octets.unshift(rest % 2 ** OCTET_BITS);
    rest = Math.floor(rest / 2 ** OCTET_BITS);
  }
  return octets.join(".");
}

function networkOf(text: string): Ipv4Network {
  const [address = "", prefix] = text.split("/");
  const prefixLen = prefix === undefined ? IPV4_BITS : Number(prefix);
  const size = 2 ** (IPV4_BITS - prefixLen);
  return {
    start: Math.floor(addressOf(address) / size) * size,
    prefixLen,
  };
}

/**
 * Returns the network of an address with a prefix, `10.144.0.1/24` as
 * `10.144.0.0/24`; an address with none takes a /24.
 */
export function rangeOf(address: string): string {
  const withPrefix = address.includes("/")
    ? address
    : `${address}/${DEFAULT_PREFIX_LEN}`;
  const network = networkOf(withPrefix);
  return `${textOf(network.start)}/${network.prefixLen}`;
}

/** Returns whether two networks share an address. */
export function isOverlapping(first: string, second: string): boolean {
  const one = networkOf(first);
  const other = networkOf(second);
  const shorter = Math.min(one.prefixLen, other.prefixLen);
  const size = 2 ** (IPV4_BITS - shorter);
  return Math.floor(one.start / size) === Math.floor(other.start / size);
}

/** Returns each held network a range overlaps. */
export function overlapsOf(
  ranges: string[],
  held: DemoHeldNetwork[],
): OverlayRangeOverlapView[] {
  return ranges.flatMap((range) =>
    held
      .filter((entry) => isOverlapping(range, entry.network))
      .map((entry) => ({ range, network: entry.network, name: entry.name })),
  );
}

/**
 * Returns what the routes switch gives: every offered route but the default
 * one while none overlaps a held network, and none while one does.
 */
export function routesView(
  isAccepted: boolean,
  offered: string[],
  held: DemoHeldNetwork[],
): OverlayRoutesView {
  if (!isAccepted) {
    return {
      is_routes_accepted: false,
      state: "off",
      accepted: [],
      overlaps: [],
    };
  }
  const routes = offered.filter((route) => route !== DEFAULT_ROUTE);
  const overlaps: OverlayRouteOverlapView[] = routes.flatMap((route) =>
    held
      .filter((entry) => isOverlapping(route, entry.network))
      .map((entry) => ({ route, network: entry.network, name: entry.name })),
  );
  return overlaps.length > 0
    ? { is_routes_accepted: true, state: "held", accepted: [], overlaps }
    : {
        is_routes_accepted: true,
        state: "accepted",
        accepted: routes,
        overlaps,
      };
}

/**
 * Returns a new address for the hub on EasyTier's manual network: the first
 * host of a random /24 in 10.0.0.0/8 that overlaps none of `taken`.
 */
export function pickRangeAddress(taken: string[]): string {
  for (let attempt = 0; attempt < PICK_ATTEMPTS; attempt += 1) {
    const second = Math.floor(Math.random() * (OCTET_MAX + 1));
    const third = Math.floor(Math.random() * (OCTET_MAX + 1));
    if (
      second === PICK_AVOIDED_SECOND_OCTET &&
      PICK_AVOIDED_THIRD_OCTETS.includes(third)
    ) {
      continue;
    }
    const range = `${PICK_FIRST_OCTET}.${second}.${third}.0/${DEFAULT_PREFIX_LEN}`;
    if (!taken.some((network) => isOverlapping(range, network))) {
      return `${PICK_FIRST_OCTET}.${second}.${third}.${PICK_HOST}`;
    }
  }
  return `${PICK_FIRST_OCTET}.${PICK_AVOIDED_SECOND_OCTET + 1}.0.${PICK_HOST}`;
}

/** Returns an address moved into the /24 of `hubAddress`, its host kept. */
export function movedAddress(address: string, hubAddress: string): string {
  const host = address.split(".")[OCTET_COUNT - 1] ?? String(PICK_HOST);
  const prefix = hubAddress
    .split(".")
    .slice(0, OCTET_COUNT - 1)
    .join(".");
  return `${prefix}.${host}`;
}
