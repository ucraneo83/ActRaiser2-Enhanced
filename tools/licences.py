#!/usr/bin/env python3
"""Copy every licence text a package needs into one folder: python3 licences.py PROJECT SDL_LICENCE OUT_DIR
Used by pack.py (Windows, Steam Deck) and build_android.sh, so that no package forgets one."""
import os, shutil, sys

DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs')
FILES = {                                        # name in the package: file in the project
    'LICENSE.txt': os.path.join(DOCS, '..', 'LICENSE'),          # ours, with its scope; the project folder holds the scaffold's
    'LICENSE-snesrecomp.txt': 'snesrecomp/LICENSE',
    'THIRD_PARTY_ATTRIBUTION.txt': 'snesrecomp/THIRD_PARTY_ATTRIBUTION.md',
    'LICENSE-recomp-ui.txt': 'recomp-ui/LICENSE',
    'LICENSE-Dear-ImGui.txt': 'recomp-ui/src/third_party/imgui/LICENSE.txt',
    'FONTS-NOTICE.txt': 'recomp-ui/assets/common/fonts/NOTICE.md',
    'IMAGES-NOTICE.txt': 'recomp-ui/assets/common/img/NOTICE.md',
    'Lato-OFL.txt': 'recomp-ui/licenses/Lato-OFL.txt',
    'NotoSansSymbols2-OFL.txt': 'recomp-ui/licenses/NotoSansSymbols2-OFL.txt',
    'NotoColorEmoji-OFL.txt': 'recomp-ui/licenses/NotoColorEmoji-OFL.txt',
}
NAMES = sorted([*FILES, 'LICENSE-SDL2.txt', 'CREDITS.txt'])


def copy(project, sdl_licence, out):
    os.makedirs(out, exist_ok=True)
    for name, source in FILES.items():
        shutil.copy(os.path.join(project, source), os.path.join(out, name))
    shutil.copy(sdl_licence, os.path.join(out, 'LICENSE-SDL2.txt'))
    shutil.copy(os.path.join(DOCS, 'CREDITS.md'), os.path.join(out, 'CREDITS.txt'))


if __name__ == '__main__':
    copy(*sys.argv[1:4])
