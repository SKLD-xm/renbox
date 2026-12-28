init python:
    from dataclasses import dataclass
    import math
    import pygame

    @dataclass
    class External:
        obj: renpy.Displayable
        pos: tuple[int ,int]
    
    class RenboxDisplayable(renpy.Displayable):
        def __init__(self, **kwargs):
            super(RenboxDisplayable, self).__init__(**kwargs)
            self.width: int = 1600
            self.height: int = 900
            
            self.exts: dict[str, External] = {
                "placeholder": External(
                    Text("Welcome!", size=14, color="#FFF"), 
                    (800, 400),
                )
            }

            self.workspace = bytearray(200*200)

        
        def render(self, width, height, st, at):
            r: renpy.Render = renpy.Render(self.width, self.height)

            for _ in self.exts.values():
                r_ext = renpy.render(_.obj, self.width, self.height, st, at)
                r.blit(r_ext, _.pos)

            return r

        def event(self, ev, x, y, st):
            return None

screen game:
    add RenboxDisplayable():
        align(0.5, 0.5)

label before_main_menu:
    call screen game