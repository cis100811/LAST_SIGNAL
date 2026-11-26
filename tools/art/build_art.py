"""v3.2 art pipeline in the right order (run from tools/art):  python build_art.py"""
import chars, monster, echo, props, pixel_tiles, drain_art, ui_art, faces_pro, cg, endings, scare_v4


def main():
    chars.main()            # ends with pixel_chars.main() (hand-drawn cast + ghosts)
    monster.main()          # static-head receiver sheets (+ glow / head masks)
    echo.main()
    props.main()
    pixel_tiles.main()      # terrain.main() -> pixel_walls -> wall details -> pixel floors
    drain_art.main()        # must follow props/terrain: merges its props/terrain into the json specs
    ui_art.main()
    faces_pro.main()
    cg.main()
    endings.main()
    scare_v4.main()
    print("all art ok")


if __name__ == "__main__":
    main()
