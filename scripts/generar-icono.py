"""Genera assets/ajedrez.ico (caballo sobre fondo de tablero). Uso: python scripts/generar-icono.py"""

import io
import struct
from pathlib import Path

import pygame

LIGHT, DARK = (240, 217, 181), (181, 136, 99)
OUTLINE = (40, 28, 20)
SIZES = (256, 128, 64, 48, 32, 16)
BASE = 256


def dibujar() -> pygame.Surface:
    pygame.font.init()
    surf = pygame.Surface((BASE, BASE), pygame.SRCALPHA)
    pygame.draw.rect(surf, DARK, surf.get_rect(), border_radius=44)
    pygame.draw.rect(surf, LIGHT, surf.get_rect(), width=8, border_radius=44)
    font = pygame.font.SysFont("segoeuisymbol,dejavusans,arialunicodems,freesans", 200)
    for dx, dy in ((-4, 0), (4, 0), (0, -4), (0, 4), (-3, -3), (3, 3), (-3, 3), (3, -3)):
        img = font.render("♞", True, OUTLINE)
        surf.blit(img, img.get_rect(center=(BASE // 2 + dx, BASE // 2 + dy)))
    img = font.render("♞", True, LIGHT)
    surf.blit(img, img.get_rect(center=(BASE // 2, BASE // 2)))
    return surf


def a_png(surf: pygame.Surface) -> bytes:
    buf = io.BytesIO()
    pygame.image.save(surf, buf, "icono.png")
    return buf.getvalue()


def main() -> None:
    base = dibujar()
    pngs = [a_png(pygame.transform.smoothscale(base, (s, s))) for s in SIZES]
    header = struct.pack("<HHH", 0, 1, len(SIZES))
    offset = len(header) + 16 * len(SIZES)
    entries, data = b"", b""
    for size, png in zip(SIZES, pngs, strict=True):
        dim = 0 if size >= 256 else size
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(png), offset)
        offset += len(png)
        data += png
    destino = Path(__file__).resolve().parent.parent / "assets" / "ajedrez.ico"
    destino.parent.mkdir(exist_ok=True)
    destino.write_bytes(header + entries + data)
    print(f"Icono generado: {destino}")


if __name__ == "__main__":
    main()
