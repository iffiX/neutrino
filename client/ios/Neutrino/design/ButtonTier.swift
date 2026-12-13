import Foundation

/// The four looks a button wears, the same on every client.
enum ButtonTier {
    /// Bordered: what shows or sets something, and a standalone action.
    case plain
    /// Accent: a verb that does something.
    case primary
    /// Borderless: a minor action beside a main one, such as Cancel.
    case ghost
    /// Red outline: what removes or ends.
    case danger
}
