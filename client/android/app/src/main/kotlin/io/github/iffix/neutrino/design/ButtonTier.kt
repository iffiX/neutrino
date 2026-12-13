package io.github.iffix.neutrino.design

/** The four looks of a button, the same on every client. */
enum class ButtonTier {
    /** Bordered: what shows or sets something, and a standalone action: Details, Configure. */
    PLAIN,

    /** Accent: a verb that does something: Use, Open, Connect, Save. */
    PRIMARY,

    /** Borderless: a minor action beside a main one: Cancel. */
    GHOST,

    /** Red outline: what removes or ends: Leave, Stop, Forget password. */
    DANGER,
}
