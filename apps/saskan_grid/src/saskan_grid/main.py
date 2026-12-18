"""Saskan Grid - Application entry point."""

from ursina import Text, Ursina, color, window


def main() -> None:
    """Initialize and run the Saskan Grid application."""
    app = Ursina()

    # Configure window
    window.title = "Saskan Grid"
    # Note: Default icon warning is harmless; setting icon=None crashes Ursina
    window.borderless = False
    window.fullscreen = False
    window.exit_button.visible = False
    window.fps_counter.enabled = True
    window.color = color.dark_gray

    # Placeholder message - grid rendering will be added in DD-006
    Text(
        text="Saskan Grid v0.1.0\nGrid rendering coming in DD-006",
        origin=(0, 0),
        scale=2,
    )

    app.run()


if __name__ == "__main__":
    main()
