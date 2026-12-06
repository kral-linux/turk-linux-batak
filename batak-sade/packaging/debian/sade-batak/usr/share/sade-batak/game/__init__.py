pygame.init()

WIDTH, HEIGHT = 1000, 720

# Gerçek ekran çözünürlüğü
display_info = pygame.display.Info()
DISPLAY_WIDTH = display_info.current_w
DISPLAY_HEIGHT = display_info.current_h

# Tam ekran
window = pygame.display.set_mode(
    (DISPLAY_WIDTH, DISPLAY_HEIGHT),
    pygame.FULLSCREEN
)

# Oyunun çizim alanı
screen = pygame.Surface((WIDTH, HEIGHT))

pygame.display.set_caption("Sade Batak")
