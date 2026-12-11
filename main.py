"""
botyarajump - Main Entry Point
Launch the game from here.
"""

import os
import signal
import sys

# Add project directory to path
project_dir = os.path.dirname(os.path.abspath(__file__))
if project_dir not in sys.path:
    sys.path.insert(0, project_dir)


def main():
    """Main entry point."""
    # Generate default story levels before the game starts
    from story_mode import generate_default_levels
    generate_default_levels()

    from game import Game

    game = Game()

    # Ctrl+C is a normal way to close the game: remember the request and let
    # the loop finish the current frame, so progress is saved and pygame is
    # shut down cleanly instead of dumping a KeyboardInterrupt traceback.
    def _on_interrupt(signum, frame):
        game.running = False

    previous_handler = None
    try:
        previous_handler = signal.signal(signal.SIGINT, _on_interrupt)
    except (ValueError, OSError):
        # Not running in the main thread (e.g. embedded) — ignore.
        previous_handler = None

    try:
        game.run()
    except KeyboardInterrupt:
        # Came in before the handler was installed (or a second Ctrl+C)
        pass
    finally:
        game.shutdown()
        if previous_handler is not None:
            try:
                signal.signal(signal.SIGINT, previous_handler)
            except (ValueError, OSError):
                pass


if __name__ == "__main__":
    main()
