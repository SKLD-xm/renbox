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

        def _generate(self, x: int, y: int):
            self.workspace[x + 600*y] = 0xFF
            
        def __init__(self, w: int, h: int, **kwargs):
            super(RenboxDisplayable, self).__init__(**kwargs)
            self.width: int = w
            self.height: int = h
            
            self.exts: dict[str, External] = {
                'info': External(
                    Text('renˈbox {color=#AAA}for taiyaki!{/color}', size=14, color='#FFF'), 
                    (w/2 + 300, h/2 + 315), 
                    True,
                    True
                ), 
                'cursor': External(
                    Text('...', size=14, color='#FFF'), 
                    (w/2 - 300, h/2 + 315), 
                    False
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

            self.workspace: bytearray = bytearray(600*600)
            self.workspace_surface: pygame.Surface = pygame.Surface((600, 600), 0, 8)
            b = self.workspace_surface.convert(depth=8, flags=0)
            print(self.workspace_surface.get_pitch())
            self.workspace_surface_buffer: pygame.BufferProxy = self.workspace_surface.get_buffer()

        def render(self, width, height, st, at):
            r: renpy.Render = renpy.Render(self.width, self.height)


            # self.workspace_surface_buffer[:] = self.workspace
            # self.workspace_surface_buffer.release()
            # r.blit(self.workspace_surface, (0, 0))

            for _ in self.exts_dynamic.values():
                r_ext = renpy.render(_.obj, self.width, self.height, st, at)
                r.blit(r_ext, ((_.pos[0] - r_ext.get_size()[0], _.pos[1]) if _.isRightAligned else _.pos))

            r.blit(self.cache_ext, (0, 0))
            return r

        def event(self, ev, x, y, st):
            x, y = int(x), int(y)
            bx, by = x - (self.width//2 - 300), y - (self.height//2 - 300)
            in_bound: bool = bx in range(600) and by in range (600)  
            if not in_bound:
                return None
            match ev.type:
                case pygame.MOUSEBUTTONDOWN | pygame.MOUSEMOTION:
                    if ev.type == pygame.MOUSEBUTTONDOWN:
                        self._generate(bx, by)
                    self.exts_dynamic['cursor'].obj.set_text(
                        '{color=#FFF}'
                        f'at ({bx}, {by})'
                        f'\nself.workspace[{bx + 600*by}]: {self.workspace[bx + 600*by]}'
                        '{/color}'
                    )    
            return None

screen game:
    add RenboxDisplayable(
        w=1920,
        h=1080
    ):
        align(0.5, 0.5)

label before_main_menu:
    call screen game