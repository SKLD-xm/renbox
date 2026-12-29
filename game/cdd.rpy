init -1 python:
    config.gl_resize = False
    config.nearest_neighbor = True

init python:
    from dataclasses import dataclass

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
                    (w / 2 + 300, h / 2 + 315),
                    True,
                    True
                )
            }

            self.exts_dynamic: dict[str, External] = {
                k: v for k, v in self.exts.items() if not v.static
            }

            self.workspace = bytearray(600 * 600)
            self.cache_ext: renpy.Render | None = None
            self._child_offsets: dict[str, tuple[float, float]] = {}

        def _build_static_cache(self, st, at):
            cache = renpy.Render(self.width, self.height)
            cache.canvas().rect('#FFF', (self.width / 2 - 300, self.height / 2 - 300, 600, 600), 1)

            for ext in self.exts.values():
                if ext.static:
                    r_ext = renpy.render(ext.obj, self.width, self.height, st, at)
                    draw_pos = (
                        (ext.pos[0] - r_ext.get_size()[0], ext.pos[1])
                        if ext.isRightAligned
                        else ext.pos
                    )
                    cache.blit(r_ext, draw_pos)

            self.cache_ext = cache

        def render(self, width, height, st, at):
            if self.cache_ext is None:
                self._build_static_cache(st, at)

            r: renpy.Render = renpy.Render(self.width, self.height)
            r.blit(self.cache_ext, (0, 0))

            self._child_offsets.clear()
            for key, ext in self.exts_dynamic.items():
                r_ext = renpy.render(ext.obj, self.width, self.height, st, at)
                draw_pos = (
                    (ext.pos[0] - r_ext.get_size()[0], ext.pos[1])
                    if ext.isRightAligned
                    else ext.pos
                )
                self._child_offsets[key] = draw_pos
                r.blit(r_ext, draw_pos)

            return r

        def event(self, ev, x, y, st):
            for key, ext in self.exts_dynamic.items():
                ox, oy = self._child_offsets.get(key, ext.pos)
                rv = ext.obj.event(ev, x - ox, y - oy, st)
                if rv is not None:
                    return rv
            return None

        def visit(self):
            return [ext.obj for ext in self.exts.values()]

        def __getstate__(self):
            state = self.__dict__.copy()
            # renpy.Render objects are Cython/GL buffers and cannot be pickled on save/rollback
            state['cache_ext'] = None
            state['_child_offsets'] = {}
            return state

        def __setstate__(self, state):
            self.__dict__.update(state)

screen game:
    add RenboxDisplayable(
        w=1920,
        h=1080
    ):
        align (0.5, 0.5)

label before_main_menu:
    call screen game
