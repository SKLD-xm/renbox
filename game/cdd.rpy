init python:
    from dataclasses import dataclass
    from enum import IntEnum
    import math
    import pygame

    config.gl_resize = False
    config.nearest_neighbor = True

    renpy.register_shader('renbox.super', glsl=300, variables='''
        uniform sampler2D tex0;
        uniform vec2 lod;
        in vec2 a_tex_coord;
        out vec2 v_tex_coord;
    ''', vertex_300=''' 
        v_tex_coord = a_tex_coord;
    ''', fragment_300='''
        ivec2 P = ivec2(v_tex_coord * lod);
        uvec4 unpacked = uvec4(round(texelFetch(tex0, P, 0) * 255));
        vec4 color = vec4(0.0);  
        switch (unpacked.r) {
            case 0xFFu:
                color = vec4(1.0, 0.0, 0.0, 1.0);
                break;
        }
        fragment_color = color;
    ''') 

    @dataclass
    class External:
        obj: renpy.Displayable
        pos: tuple[int, int]
        static: bool
        isRightAligned: bool = False

    class Powder(IntEnum):
        POWDER = 0xFF0000FF

    class RenboxDisplayable(renpy.Displayable):

        def _generate(self, x: int, y: int) -> None:
            self.workspace[x + 600*y] = Powder.POWDER
            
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

            self.workbuffer = bytearray(600*600*4)
            self.workspace = memoryview(self.workbuffer).cast('I')

        def render(self, width, height, st, at):
            r: renpy.Render = renpy.Render(self.width, self.height)

            workspace_tx: Any = renpy.load_rgba(self.workbuffer, (600, 600))

            pseudo: renpy.Render = renpy.Render(600, 600)
            pseudo.blit(workspace_tx, (0,0))
            pseudo.mesh = True
            pseudo.add_shader('renbox.super')
            pseudo.add_uniform('lod', (600.0, 600.0))
            
            r.blit(pseudo, (self.width/2 - 300, self.height/2 - 300))

            for _ in self.exts_dynamic.values():
                r_ext = renpy.render(_.obj, self.width, self.height, st, at)
                r.blit(r_ext, ((_.pos[0] - r_ext.get_size()[0], _.pos[1]) if _.isRightAligned else _.pos))

            r.blit(self.cache_ext, (0, 0))
            return r

        def event(self, ev, x, y, st):
            x, y = int(x), int(y)
            bx, by = x - (self.width//2 - 300), y - (self.height//2 - 300)
            in_bound: bool = 0 <= bx < 600 and 0 <= by < 600
            if not in_bound:
                return None
            match ev.type:
                case pygame.MOUSEBUTTONDOWN | pygame.MOUSEMOTION:
                    if ev.type == pygame.MOUSEBUTTONDOWN:
                        self._generate(bx, by)
                    self.exts_dynamic['cursor'].obj.set_text(
                        '{color=#FFF}'
                        f'at ({bx}, {by})'
                        f'\nself.workspace[{bx + 600*by}]: {self.workspace[bx + 600*by]:x}'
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