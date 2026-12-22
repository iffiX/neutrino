//! One running EasyTier instance as its core reports it, read from the core's
//! running info as JSON.

use serde_json::Value;

/// What the engine reads of one instance.
#[derive(Debug, Default, Clone, PartialEq)]
pub struct NetworkInfo {
    /// This phone's address on the network, empty until the network gives one.
    pub address: String,
    /// The network's prefix length.
    pub prefix: u32,
    /// The subnets other members route into the network, each once.
    pub proxy_cidrs: Vec<String>,
    /// The addresses of the other members the core has a route to, sorted.
    pub peers: Vec<String>,
}

impl NetworkInfo {
    /// Read one instance's running info.
    pub fn parse(info: &Value) -> NetworkInfo {
        let inet = &info["my_node_info"]["virtual_ipv4"];
        let routes = info["routes"].as_array().cloned().unwrap_or_default();
        let mut proxy_cidrs: Vec<String> = Vec::new();
        for route in &routes {
            for cidr in route["proxy_cidrs"].as_array().into_iter().flatten() {
                if let Some(text) = cidr.as_str() {
                    if !proxy_cidrs.iter().any(|known| known == text) {
                        proxy_cidrs.push(text.to_string());
                    }
                }
            }
        }
        let mut peers: Vec<String> = routes
            .iter()
            .map(|route| address_of(&route["ipv4_addr"]))
            .filter(|address| !address.is_empty())
            .collect();
        peers.sort();
        peers.dedup();
        NetworkInfo {
            address: address_of(inet),
            prefix: inet["network_length"].as_u64().unwrap_or(0) as u32,
            proxy_cidrs,
            peers,
        }
    }

    /// The routes the TUN device carries: the network itself, then the
    /// subnets the members route into it.
    pub fn routes(&self) -> Vec<String> {
        let mut routes = vec![subnet_of(&self.address, self.prefix)];
        routes.extend(self.proxy_cidrs.iter().cloned());
        routes
    }
}

fn address_of(inet: &Value) -> String {
    match inet["address"]["addr"].as_u64() {
        Some(raw) if raw != 0 => dotted(raw as u32),
        _ => String::new(),
    }
}

fn dotted(address: u32) -> String {
    std::net::Ipv4Addr::from(address).to_string()
}

/// The network `address/prefix` sits in, as `network/prefix`.
pub fn subnet_of(address: &str, prefix: u32) -> String {
    let value: u32 = address.parse::<std::net::Ipv4Addr>().map(u32::from).unwrap_or(0);
    let mask = if prefix == 0 { 0 } else { u32::MAX << (32 - prefix.min(32)) };
    format!("{}/{}", dotted(value & mask), prefix)
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn an_instance_with_an_address_and_routes() {
        let info = json!({
            "running": true,
            "my_node_info": {"virtual_ipv4": {"address": {"addr": 176_061_959u64}, "network_length": 24}},
            "routes": [
                {"ipv4_addr": {"address": {"addr": 176_061_953u64}}, "proxy_cidrs": ["192.168.1.0/24"]},
                {"ipv4_addr": {"address": {"addr": 176_061_954u64}}, "proxy_cidrs": ["192.168.1.0/24"]},
                {"proxy_cidrs": []}
            ]
        });
        let parsed = NetworkInfo::parse(&info);
        assert_eq!(parsed.address, "10.126.126.7");
        assert_eq!(parsed.prefix, 24);
        assert_eq!(parsed.proxy_cidrs, vec!["192.168.1.0/24"]);
        assert_eq!(parsed.peers, vec!["10.126.126.1", "10.126.126.2"]);
        assert_eq!(parsed.routes(), vec!["10.126.126.0/24", "192.168.1.0/24"]);
    }

    #[test]
    fn an_instance_before_its_address() {
        let parsed = NetworkInfo::parse(&json!({"running": true}));
        assert_eq!(parsed, NetworkInfo::default());
    }

    #[test]
    fn subnets_mask_the_host_bits() {
        assert_eq!(subnet_of("10.126.126.7", 24), "10.126.126.0/24");
        assert_eq!(subnet_of("10.1.2.3", 0), "0.0.0.0/0");
        assert_eq!(subnet_of("10.1.2.3", 32), "10.1.2.3/32");
    }
}
