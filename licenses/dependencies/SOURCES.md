# Native dependency notices

These original upstream notice files accompany the native libraries distributed
with the pygame-ce 2.5.7 Windows wheel used by LAST SIGNAL. The installed wheel
did not contain standalone notices for these libraries, so the files were
downloaded without modification over HTTPS from the official upstream projects.
Collection date: 2026-09-23.

The versions below were read from the actual installed DLLs: SDL, SDL_image,
SDL_mixer and SDL_ttf through pygame's linked-version APIs; FreeType through
pygame.freetype; Opus through `opus_get_version_string`; and WebP through
`WebPGetDecoderVersion`. The libogg binary version was not established. Its
notice comes from the explicitly identified v1.3.5 upstream reference; this is
not a claim that the included libogg binary was built from that release.

| Included binary | Observed version | Notice file | Original upstream source |
| --- | --- | --- | --- |
| SDL2.dll | 2.32.10 | SDL2-LICENSE.txt | https://raw.githubusercontent.com/libsdl-org/SDL/release-2.32.10/LICENSE.txt |
| SDL2_image.dll | 2.8.8 | SDL2_image-LICENSE.txt | https://raw.githubusercontent.com/libsdl-org/SDL_image/release-2.8.8/LICENSE.txt |
| SDL2_mixer.dll | 2.8.1 | SDL2_mixer-LICENSE.txt | https://raw.githubusercontent.com/libsdl-org/SDL_mixer/release-2.8.1/LICENSE.txt |
| SDL2_ttf.dll | 2.24.0 | SDL2_ttf-LICENSE.txt | https://raw.githubusercontent.com/libsdl-org/SDL_ttf/release-2.24.0/LICENSE.txt |
| freetype.dll | 2.11.1 | FreeType-LICENSE.txt | https://raw.githubusercontent.com/freetype/freetype/VER-2-11-1/LICENSE.TXT |
| freetype.dll | 2.11.1 | FreeType-FTL.txt | https://raw.githubusercontent.com/freetype/freetype/VER-2-11-1/docs/FTL.TXT |
| libogg-0.dll | Not established | libogg-COPYING.txt | https://raw.githubusercontent.com/xiph/ogg/v1.3.5/COPYING |
| libopus-0.dll | 1.4 | libopus-COPYING.txt | https://raw.githubusercontent.com/xiph/opus/v1.4/COPYING |
| libwebp-7.dll | 1.0.3 | libwebp-COPYING.txt | https://raw.githubusercontent.com/webmproject/libwebp/v1.0.3/COPYING |
| libwebp-7.dll | 1.0.3 | libwebp-PATENTS.txt | https://raw.githubusercontent.com/webmproject/libwebp/v1.0.3/PATENTS |
| libwebp-7.dll | 1.0.3 | libwebp-AUTHORS.txt | https://raw.githubusercontent.com/webmproject/libwebp/v1.0.3/AUTHORS |

The pygame-ce build configuration identifies its SDL_image 2.8.8 binary package
as a pygame-community build. The SDL_image notice here is from the corresponding
official SDL_image release; matching version numbers do not establish identical
binary or source builds. Build configuration reference:
https://raw.githubusercontent.com/pygame-community/pygame-ce/2.5.7/buildconfig/download_win_prebuilt.py

## FreeType acknowledgement

LAST SIGNAL uses the FreeType library through pygame-ce and SDL_ttf. The
FreeType License (FTL) distribution option is used for this component.

Portions of this software are copyright (C) 1996-2021 The FreeType Project
(https://www.freetype.org). All rights reserved.

These dependencies retain their own licenses and copyrights. Their licenses do
not imply endorsement of LAST SIGNAL by the upstream authors.
