init python:
    from dataclasses import dataclass
    from enum import IntEnum
    import math
    import pygame
    import array
    import struct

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
        vec4 raw = texelFetch(tex0, P, 0);
        uvec4 unpacked = uvec4(round(raw * 255.0));
        vec4 color = vec4(0.0);  
        switch (unpacked.r) {
            case 0x01u: // BOUNDING_BOX
                color = vec4(1.0, 1.0, 1.0, 1.0);
                break;
            case 0x11u: // POWDER
                color = vec4(1.0, 0.8 * raw.b, 0.4, 1.0);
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

    ## element groups ##
    # 1: Sandlike powders

    class Powder(IntEnum):
        NONE = 0x00
        BOUNDING_BOX = 0x01
        POWDER = 0x11

    class Utility():
        # Bresenham's line algorithm, adapted from C to Python (https://zingl.github.io/bresenham.html):    
        @staticmethod   
        def _bresenham_call(x0: int, y0: int, x1: int, y1: int, f) -> None: 
            dx, sx = abs(x1 - x0), 1 if x0 < x1 else -1
            dy, sy = -abs(y1 - y0), 1 if y0 < y1 else -1
            D = dy + dx
            while True:
                f(x0, y0)
                if x0 == x1 and y0 == y1: break
                D2 = D*2
                if D2 >= dy:
                    D += dy
                    x0 += sx
                if D2 <= dx:
                    D += dx
                    y0 += sy   

    class RenboxDisplayable(renpy.Displayable):
        def _generate(self, x: int, y: int) -> None:
            idx: int = x + 600*y
            if idx < 599*599 and self.particle_count < self.MAX_PARTICLES and self.workspace[idx] == Powder.NONE:
                self.field_vy[idx] = 0x0
                self.field_vx[idx] = 0x0
                self.workspace[idx] = (0xFF << 24) | (renpy.random.randint(200, 255) << 16) | (0x0 << 8) | Powder.POWDER
                self.real[self.particle_count] = idx
                self.particle_count += 1
        
        def _tick(self) -> None:
            ws = self.workspace
            field_vy = self.field_vy
            field_vx = self.field_vx
            real = self.real
            particle_count = self.particle_count
            MASS = self.MASS
            FRICTION = self.FRICTION
            GRAVITY = self.GRAVITY
            
            for _ in range(particle_count):
                idx = real[_]
                # 0x1X/sandlikes
                if (ws[idx] & 0xF0) == 0x10:
                    if idx < 358202 and field_vy[idx] == 0x0 and ws[idx+600] != 0x0: # 599*598
                        x = idx % 600 
                        if x > 0 and ws[idx-1] == 0x0 and ws[idx+599] == 0x0:
                            ws[idx-1] = ws[idx]
                            ws[idx] = 0x0
                            field_vy[idx-1] = 0
                            field_vy[idx] = -0x80
                            idx -= 1
                            real[_] = idx
                        elif x < 599 and ws[idx+1] == 0x0 and ws[idx+601] == 0x0:
                            ws[idx+1] = ws[idx]
                            ws[idx] = 0x0
                            field_vy[idx+1] = 0
                            field_vy[idx] = -0x80
                            idx += 1
                            real[_] = idx     
                    # how 2 responb 2 grabity 
                    vy = field_vy[idx] + GRAVITY
                    if vy > 127:
                        vy = 127
                    jump_y = vy >> MASS[ws[idx] & 0xFF]
                    vx = field_vx[idx]
                    if jump_y > 0:
                        idx_0 = idx
                        current_element = ws[idx]
                        for n in range(jump_y):
                            if idx >= 358801: # 599*599
                                if vy > 48:
                                    vx += round(0.35*vy*renpy.random.choice([-1, 1]))
                                vy = 0x0
                                break
                            new_idx = idx + 600
                            if ws[new_idx] == 0x0:
                                idx = new_idx
                            else:
                                vy_next = field_vy[new_idx]
                                if vy_next < 0:
                                    vy_next = 0
                                if vy > 24:
                                    dvy = vy - vy_next
                                    vx += round(0.25*dvy*renpy.random.choice([-1, 1]))
                                vy = vy_next
                                if vy < 0x0:
                                    vy = 0x0
                                break
                        if idx != idx_0:
                            ws[idx] = current_element
                            ws[idx_0] = 0x0
                            field_vy[idx_0] = -0x80
                            field_vx[idx_0] = 0
                            real[_] = idx
                    field_vx[idx] = vx
                    field_vy[idx] = vy
                    # friction
                    if vx == 0:
                        continue
                    sx = 1 if vx > 0 else -1
                    vx = abs(vx) - FRICTION[ws[idx+600] & 0xFF]
                    if vx < 0:
                        vx = 0
                    jump_x = abs(vx) >> 3
                    if jump_x > 0:
                        idx_0 = idx
                        current_element = ws[idx]
                        for n in range(jump_x):
                            x = idx % 600 
                            if (sx > 0 and x >= 599) or (sx < 0 and x <= 0): # 599*599
                                vx = 0
                                break
                            new_idx = idx + (1 * sx)
                            if ws[new_idx] == 0x0:
                                idx = new_idx
                            else:
                                vx //= 3
                                field_vx[new_idx] += vx // 2 
                                if vx < 0x0:
                                    vx = 0x0
                                break
                        push = idx-600+sx
                        if idx != idx_0:
                            ws[idx] = current_element
                            ws[idx_0] = 0x0
                            field_vx[idx_0] = 0
                            field_vy[idx] = field_vy[idx_0]
                            field_vy[idx_0] = -0x80
                            real[_] = idx
                        elif vx > 17 and ws[push] == 0x0:
                            idx = push
                            ws[idx] = current_element
                            ws[idx_0] = 0x0
                            field_vx[idx_0] = 0
                            field_vy[idx] = field_vy[idx_0]
                            field_vy[idx_0] = -0x80
                            real[_] = idx
                    field_vx[idx] = vx * sx

        def __init__(self, w: int, h: int, **kwargs):
            super(RenboxDisplayable, self).__init__(**kwargs)
            self.width: int = w
            self.height: int = h
            
            self.MAX_PARTICLES = 2**14
            self.particle_count = 0

            self.GRAVITY = 2

            # material properties #
            self.MASS = bytearray(256)
            self.MASS[Powder.POWDER & 0xFF] = 4
            self.FRICTION = bytearray(256)
            self.FRICTION[Powder.POWDER & 0xFF] = 2
            self.FRICTION[Powder.NONE & 0xFF] = 0
            self.FRICTION[Powder.BOUNDING_BOX & 0xFF] = 5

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

            for _ in self.exts.values():
                if _.static:
                    r_ext = renpy.render(_.obj, w, h, 0, 0)
                    self.cache_ext.blit(r_ext, ((_.pos[0] - r_ext.get_size()[0], _.pos[1]) if _.isRightAligned else _.pos))

            self.exts_dynamic: dict[str, External] = {
                k: v for k, v in self.exts.items() if not v.static
            } 
    
            self.workbuffer: bytearray = bytearray(600*600*4)
            self.workspace: memoryview = memoryview(self.workbuffer).cast('I')
            for _ in range(360000):
                if _ % 600 == 0 or _ % 600 == 599 or 0 < _ < 600 or 599*600 <= _ <= 600*600:
                    self.workspace[_] = (0xFF << 24) | 0x01

            self.real: memoryview = memoryview(bytearray(self.MAX_PARTICLES*4)).cast('I')
            self.field_vy = array.array('b', [-128] * 360_000)
            self.field_vx = array.array('b', [0] * 360_000)
            
            ## input variables
            self.mouse_held: bool = False
            self.mouse_df: tuple[int, int] = (0, 0)

        def render(self, width, height, st, at):
            self._tick()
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

            renpy.redraw(self, 0)
            return r

        def event(self, ev, x, y, st):
            x, y = int(x), int(y)
            x1, y1 = x - (self.width//2 - 300), y - (self.height//2 - 300)
            in_bound: bool = 0 <= x1 < 600 and 0 <= y1 < 600
            if not in_bound:
                self.mouse_held = False
                return None
            match ev.type:
                case pygame.MOUSEBUTTONDOWN:
                    self._generate(x1, y1)
                    self.mouse_held = True
                case pygame.MOUSEMOTION:
                    if self.mouse_held:
                        x0, y0 = self.mouse_df[0], self.mouse_df[1]
                        Utility._bresenham_call(x0, y0, x1, y1, self._generate)
                case pygame.MOUSEBUTTONUP:
                    self.mouse_held = False
            self.exts_dynamic['cursor'].obj.set_text(
                '{color=#FFF}'
                f'at ({x1}, {y1})'
                f'\nself.workspace[{x1 + 600*y1}]: {self.workspace[x1 + 600*y1]:x}'
                f'\nself.mouse_df={self.mouse_df}'
                f'\n{self.particle_count}/{self.MAX_PARTICLES} part.'
                '{/color}'
            )    
            self.mouse_df = (x1, y1)
            return None

screen game:
    add RenboxDisplayable(
        w=1920,
        h=1080
    ):
        zoom(2)
        align(0.5, 0.75)

label before_main_menu:
    call screen game