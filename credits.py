"""Data behind the in-game Credits screen.

Everything the game ships — engine, icon set, key prompts, sounds and fonts —
is listed here with its licence and a link to the original, so players can
find the sources without digging through the repository.

Names, roles and licences are language independent; the ``role`` and ``title``
entries are localization keys (see ``localization.py``).
"""

__version__ = "1.1.0"
VERSION = __version__
VERSION_TAG = f"v{__version__}"


CREDIT_SECTIONS = [
    {
        "title": "credits_section_engine",
        "items": [
            {
                "icon": "gamepad-2",
                "name": "pygame-ce",
                "role": "credits_role_framework",
                "licence": "LGPL-2.1",
                "url": "https://pyga.me",
            },
            {
                "icon": "code",
                "name": "Python",
                "role": "credits_role_language",
                "licence": "PSF-2.0",
                "url": "https://www.python.org",
            },
            {
                "icon": "clipboard",
                "name": "pyperclip",
                "role": "credits_role_clipboard",
                "licence": "BSD-3-Clause",
                "url": "https://github.com/asweigart/pyperclip",
            },
        ],
    },
    {
        "title": "credits_section_assets",
        "items": [
            {
                "icon": "shapes",
                "name": "Lucide",
                "role": "credits_role_icons",
                "licence": "ISC",
                "url": "https://lucide.dev",
            },
            {
                "icon": "keyboard",
                "name": "Kenney Input Prompts",
                "role": "credits_role_keys",
                "licence": "CC0 1.0",
                "url": "https://kenney.nl/assets/input-prompts",
            },
            {
                "icon": "volume-2",
                "name": "Kenney Digital Audio",
                "role": "credits_role_sound",
                "licence": "CC0 1.0",
                "url": "https://kenney.nl/assets/digital-audio",
            },
        ],
    },
    {
        "title": "credits_section_fonts",
        "items": [
            {
                "icon": "type",
                "name": "Nunito",
                "role": "credits_role_font",
                "licence": "OFL 1.1",
                "url": "https://fonts.google.com/specimen/Nunito",
            },
            {
                "icon": "type",
                "name": "Comfortaa",
                "role": "credits_role_font",
                "licence": "OFL 1.1",
                "url": "https://fonts.google.com/specimen/Comfortaa",
            },
            {
                "icon": "type",
                "name": "JetBrains Mono",
                "role": "credits_role_font",
                "licence": "OFL 1.1",
                "url": "https://www.jetbrains.com/lp/mono",
            },
            {
                "icon": "type",
                "name": "Noto Emoji",
                "role": "credits_role_font",
                "licence": "OFL 1.1",
                "url": "https://fonts.google.com/noto/specimen/Noto+Emoji",
            },
        ],
    },
]


def iter_rows():
    """Yield ``(section_title_key, item)`` pairs in display order."""
    for section in CREDIT_SECTIONS:
        for item in section["items"]:
            yield section["title"], item
