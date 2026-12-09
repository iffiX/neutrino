//! cc-switch-headless: the desktop cc-switch's provider services without its
//! window. See `cc_switch_lib::headless`.

fn main() {
    let status = cc_switch_lib::headless::main_with_args(std::env::args().collect());
    std::process::exit(status);
}
