"""Hex Inspector - Application entry point."""

from ursina import Ursina, window, color


def main():
    """Initialize and run the Hex Inspector application."""
    app = Ursina()

    # Configure window
    window.title = "Hex Inspector"
    # Note: Default icon warning is harmless; setting icon=None crashes Ursina
    window.borderless = False
    window.fullscreen = False
    window.exit_button.visible = False
    window.fps_counter.enabled = True
    window.color = color.dark_gray

    # Placeholder message - grid rendering will be added in PR-004
    from ursina import Text

    Text(
        text="Hex Inspector v0.1.0\nGrid rendering coming in PR-004",
        origin=(0, 0),
        scale=2,
    )

    app.run()


if __name__ == "__main__":
    main()
