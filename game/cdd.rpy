init python:
    from dataclasses import dataclass
    import math
    import pygame

    config.gl_resize = False
    config.nearest_neighbor = True

    @dataclass
    class External:
        obj: renpy.Displayable
        pos: tuple[int, int]
        static: bool
        isRightAligned: bool = False

    class RenboxDisplayable(renpy.Displayable):
        def __init__(self, w, h, **kwargs):
            super(RenboxDisplayable, self).__init__(**kwargs)
            self.width: int = w
            self.height: int = h
            
            self.exts: dict[str, External] = {
                'info': External(
                    Text('renˈbox {color=#AAA}version 1{/color}', size=14, color='#FFF'), 
                    (w / 2 + 300, h/2 + 315), 
                    True,
                    True
                )
            }

            self.cache_ext: renpy.Render = renpy.Render(w, h)
            self.cache_ext.canvas().rect('#FFF', pygame.Rect(w/2 - 300, h/2 - 300, 600, 600), 1)

            for _ in self.exts.values():
                if _.static:
                    r_ext = renpy.render(_.obj, w, h, 0, 0)
                    self.cache_ext.blit(r_ext, ((_.pos[0] - r_ext.get_size()[0], _.pos[1]) if _.isRightAligned else _.pos))

            self.exts_dynamic: dict[str, External] = {
                k: v for k, v in self.exts.items() if not v.static
            } 

            self.workspace = bytearray(600*600)

        
        def render(self, width, height, st, at):
            r: renpy.Render = renpy.Render(self.width, self.height)

            for _ in self.exts_dynamic.values():
                r_ext = renpy.render(_.obj, self.width, self.height, st, at)
                r.blit(r_ext, ((_.pos[0] - r_ext.get_size()[0], _.pos[1]) if _.isRightAligned else _.pos))


            r.blit(self.cache_ext, (0, 0))
            return r

        def event(self, ev, x, y, st):
            return None

screen game:
    add RenboxDisplayable(
        w=1920,
        h=1080
    ):
        align(0.5, 0.5)

label before_main_menu:
    call screen game