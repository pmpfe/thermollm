"""Superfície Skia headless: GPU via EGL (Mesa surfaceless) com fallback CPU.

O módulo é importável sem efeitos colaterais: a biblioteca EGL só é carregada e
o contexto criado quando se chama :func:`gpu_canvas` ou :class:`SkiaTarget`.
Isto permite importar o helper mesmo em máquinas sem EGL/OpenGL funcional.

Uso típico::

    from skia_gpu import gpu_canvas

    with gpu_canvas(1920, 1080) as alvo:
        t = alvo.canvas
        t.clear(skia.Color(244, 241, 234))
        ...
        rgb = alvo.snapshot()          # ndarray HxWx4 (RGBA, uint8)

Notas importantes
-----------------
* O contexto EGL ``MakeCurrent`` é *por thread*: cria e usa o alvo na mesma
  thread. Para paralelismo, cria um contexto por worker.
* A GPU é integrada (Intel UHD) e partilhada com o encode VAAPI. O readback
  ``makeImageSnapshot().toarray()`` é uma operação real e deve ser medido à
  parte do desenho nos benchmarks.
* Quando EGL falha (ou não há ``skia-python``), o alvo usa raster CPU e
  ``alvo.backend == "cpu"``. O chamador pode verificar este valor.
"""

from __future__ import annotations

import ctypes
import sys
from contextlib import contextmanager

try:
    import skia
except ImportError:  # skia é opcional na importação; o fallback também precisa dele
    skia = None

import numpy as np

# ── constantes EGL (valores fixos da especificação / extensão Mesa) ─────────
_EGL_PLATFORM_SURFACELESS_MESA = 0x31DD
_EGL_OPENGL_API = 0x30A2
_EGL_RENDERABLE_TYPE = 0x3040
_EGL_OPENGL_BIT = 0x0008
_EGL_SURFACE_TYPE = 0x3033
_EGL_PBUFFER_BIT = 0x0001
_EGL_NONE = 0x3038
_EGL_CONTEXT_MAJOR_VERSION = 0x3098
_EGL_CONTEXT_MINOR_VERSION = 0x30FB
_EGL_CONTEXT_OPENGL_PROFILE_MASK_KHR = 0x30FD
_EGL_CONTEXT_OPENGL_CORE_PROFILE_BIT_KHR = 0x00000001
_EGL_SUCCESS = 0x3000

_P = ctypes.c_void_p
_INT = ctypes.c_int


class EGLContext:
    """Contexto EGL surfaceless + ``GrDirectContext`` OpenGL do Skia.

    Levanta :class:`RuntimeError` se qualquer passo falhar; o chamador decide
    então se usa o fallback CPU. ``close()`` é idempotente.
    """

    def __init__(self) -> None:
        if skia is None:
            raise RuntimeError("skia-python não está instalado")
        self.egl = self._load_egl()
        self.display = None
        self.egl_context = None
        self.direct = None
        try:
            get_platform = ctypes.CFUNCTYPE(_P, ctypes.c_uint, _P, _P)(
                self.egl.eglGetProcAddress(b"eglGetPlatformDisplayEXT"))
            if not get_platform:
                raise RuntimeError("eglGetPlatformDisplayEXT indisponível")
            self.display = get_platform(_EGL_PLATFORM_SURFACELESS_MESA, None, None)
            if not self.display:
                raise RuntimeError("eglGetPlatformDisplayEXT falhou")

            major, minor = _INT(), _INT()
            if not self.egl.eglInitialize(self.display, ctypes.byref(major),
                                          ctypes.byref(minor)):
                raise RuntimeError("eglInitialize falhou")
            self.egl.eglBindAPI(_EGL_OPENGL_API)

            cfg_attribs = (_INT * 5)(_EGL_RENDERABLE_TYPE, _EGL_OPENGL_BIT,
                                     _EGL_SURFACE_TYPE, _EGL_PBUFFER_BIT,
                                     _EGL_NONE)
            cfg = _P()
            n_cfg = _INT()
            if not self.egl.eglChooseConfig(self.display,
                                            ctypes.cast(ctypes.byref(cfg_attribs), _P),
                                            ctypes.byref(cfg), 1,
                                            ctypes.byref(n_cfg)) or n_cfg.value < 1:
                raise RuntimeError("eglChooseConfig não encontrou configuração")

            ctx_attribs = (_INT * 7)(
                _EGL_CONTEXT_MAJOR_VERSION, 4,
                _EGL_CONTEXT_MINOR_VERSION, 6,
                _EGL_CONTEXT_OPENGL_PROFILE_MASK_KHR,
                _EGL_CONTEXT_OPENGL_CORE_PROFILE_BIT_KHR,
                _EGL_NONE)
            self.egl_context = self.egl.eglCreateContext(
                self.display, cfg, None,
                ctypes.cast(ctypes.byref(ctx_attribs), _P))
            if not self.egl_context:
                raise RuntimeError("eglCreateContext falhou")
            if not self.egl.eglMakeCurrent(self.display, None, None,
                                           self.egl_context):
                raise RuntimeError("eglMakeCurrent falhou")

            interface = skia.GrGLInterface.MakeEGL()
            if not interface:
                raise RuntimeError("GrGLInterface.MakeEGL falhou")
            self.direct = skia.GrDirectContext.MakeGL(interface)
            if not self.direct:
                raise RuntimeError("GrDirectContext.MakeGL falhou")
        except Exception:
            self.close()
            raise

    @staticmethod
    def _load_egl():
        """Carrega libEGL com argtypes/restype explícitos (apenas Linux Mesa)."""
        if not sys.platform.startswith("linux"):
            raise RuntimeError("EGL surfaceless apenas disponível em Linux")
        egl = ctypes.CDLL("libEGL.so.1")
        egl.eglGetProcAddress.restype = _P
        egl.eglGetProcAddress.argtypes = [ctypes.c_char_p]
        egl.eglInitialize.argtypes = [_P, ctypes.POINTER(_INT), ctypes.POINTER(_INT)]
        egl.eglInitialize.restype = _INT
        egl.eglBindAPI.argtypes = [_INT]
        egl.eglBindAPI.restype = _INT
        egl.eglChooseConfig.argtypes = [_P, _P, ctypes.POINTER(_P), _INT,
                                        ctypes.POINTER(_INT)]
        egl.eglChooseConfig.restype = _INT
        egl.eglCreateContext.argtypes = [_P, _P, _P, _P]
        egl.eglCreateContext.restype = _P
        egl.eglMakeCurrent.argtypes = [_P, _P, _P, _P]
        egl.eglMakeCurrent.restype = _INT
        egl.eglDestroyContext.argtypes = [_P, _P]
        egl.eglDestroyContext.restype = _INT
        egl.eglTerminate.argtypes = [_P]
        egl.eglTerminate.restype = _INT
        egl.eglGetError.restype = _INT
        return egl

    def last_error(self) -> int:
        """Último código de erro EGL (0x3000 == sucesso)."""
        return self.egl.eglGetError() if self.egl else -1

    def close(self) -> None:
        """Liberta recursos Skia e EGL; seguro chamar várias vezes."""
        if self.direct is not None:
            try:
                self.direct.releaseResourcesAndAbandonContext()
            except Exception:
                pass
            self.direct = None
        if self.egl is not None:
            try:
                if self.egl_context:
                    self.egl.eglMakeCurrent(self.display, None, None, None)
                    self.egl.eglDestroyContext(self.display, self.egl_context)
                if self.display:
                    self.egl.eglTerminate(self.display)
            except Exception:
                pass
        self.egl_context = None
        self.display = None
        self.egl = None

    def __enter__(self) -> "EGLContext":
        return self

    def __exit__(self, *exc) -> None:
        self.close()


def image_info(width: int, height: int):
    """``ImageInfo`` RGBA_8888 premultiplicado, espaço sRGB."""
    return skia.ImageInfo.Make(width, height, skia.kRGBA_8888_ColorType,
                               skia.kPremul_AlphaType, skia.ColorSpace.MakeSRGB())


class _HiddenNativeGLContext:
    """Contexto OpenGL offscreen via janela GLFW invisível (WGL no Windows / CGL no macOS)."""

    def __init__(self) -> None:
        if skia is None:
            raise RuntimeError("skia-python não está instalado")
        import glfw
        if not glfw.init():
            raise RuntimeError("glfw.init falhou")
        self._glfw = glfw
        self._win = None
        self.direct = None
        try:
            glfw.default_window_hints()
            glfw.window_hint(glfw.VISIBLE, glfw.FALSE)
            glfw.window_hint(glfw.STENCIL_BITS, 8)
            self._win = glfw.create_window(64, 64, "thermollm_offscreen", None, None)
            if not self._win:
                raise RuntimeError("glfw.create_window offscreen falhou")
            glfw.make_context_current(self._win)
            self.direct = skia.GrDirectContext.MakeGL()
            if not self.direct:
                raise RuntimeError("GrDirectContext.MakeGL falhou")
        except Exception:
            self.close()
            raise

    def close(self) -> None:
        if self.direct is not None:
            try:
                self.direct.releaseResourcesAndAbandonContext()
            except Exception:
                pass
            self.direct = None
        if self._win is not None:
            try:
                self._glfw.destroy_window(self._win)
            except Exception:
                pass
            self._win = None


class SkiaTarget:
    """Alvo de desenho Skia com ``backend`` ``"gpu-egl"``, ``"gpu-gl"`` ou ``"cpu"``."""

    def __init__(self, width: int, height: int, context: EGLContext | None = None,
                 prefer_gpu: bool = True) -> None:
        if skia is None:
            raise RuntimeError("skia-python não está instalado")
        self.width, self.height = int(width), int(height)
        self.context: EGLContext | _HiddenNativeGLContext | None = None
        self._owns_context = False
        self._surface = None
        info = image_info(self.width, self.height)

        if prefer_gpu:
            if context is not None:
                self.context = context
            else:
                try:
                    self.context = EGLContext() if sys.platform.startswith("linux") else _HiddenNativeGLContext()
                    self._owns_context = True
                except Exception:
                    self.context = None
        if self.context is not None and self.context.direct is not None:
            try:
                self._surface = skia.Surface.MakeRenderTarget(
                    self.context.direct, skia.Budgeted.kNo, info)
            except Exception:
                self._surface = None
            if self._surface is None and self._owns_context:
                self.context.close()
                self.context = None
        if self._surface is None:
            self._surface = skia.Surface.MakeRaster(info)
            if self._surface is None:
                raise RuntimeError("Não foi possível criar superfície Skia")

    @property
    def backend(self) -> str:
        """Identificador do backend em uso (``gpu-egl``, ``gpu-gl`` ou ``cpu``)."""
        if self.context is None:
            return "cpu"
        return "gpu-egl" if isinstance(self.context, EGLContext) else "gpu-gl"

    @property
    def canvas(self):
        """Canvas Skia associado à superfície."""
        return self._surface.getCanvas()

    def flush(self) -> None:
        """Submete o trabalho de desenho à GPU (no-op em raster CPU)."""
        if self.context is not None:
            self.context.direct.flush()

    def make_snapshot(self):
        """Devolve um ``skia.Image`` com o conteúdo atual (faz flush)."""
        self.flush()
        return self._surface.makeImageSnapshot()

    def to_ndarray(self, image) -> np.ndarray:
        """Faz readback de um ``skia.Image`` para ndarray HxWx4 uint8 (RGBA)."""
        return image.toarray()

    def snapshot(self) -> np.ndarray:
        """Atalho: flush + snapshot + readback para ndarray RGBA uint8."""
        return self.to_ndarray(self.make_snapshot())

    def close(self) -> None:
        """Liberta a superfície e, se criada internamente, o contexto EGL."""
        self._surface = None
        if self._owns_context and self.context is not None:
            self.context.close()
        self.context = None
        self._owns_context = False

    def __enter__(self) -> "SkiaTarget":
        return self

    def __exit__(self, *exc) -> None:
        self.close()


@contextmanager
def gpu_canvas(width: int, height: int, prefer_gpu: bool = True):
    """Context manager que entrega um :class:`SkiaTarget` e garante cleanup.

    ``prefer_gpu=False`` força o raster CPU (útil para comparações A/B).
    """
    alvo = SkiaTarget(width, height, prefer_gpu=prefer_gpu)
    try:
        yield alvo
    finally:
        alvo.close()
