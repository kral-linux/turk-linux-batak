import random
import sys
import pygame

# Sade Batak - Tam ekran / pencere geçişli sürüm
# Lisans: MIT

pygame.init()
pygame.font.init()

WIDTH, HEIGHT = 1000, 720
is_fullscreen = True


def create_display(fullscreen):
    global window, DISPLAY_WIDTH, DISPLAY_HEIGHT, is_fullscreen

    info = pygame.display.Info()
    disp_w = info.current_w if info.current_w > 0 else WIDTH
    disp_h = info.current_h if info.current_h > 0 else HEIGHT

    if fullscreen:
        try:
            window = pygame.display.set_mode((disp_w, disp_h), pygame.FULLSCREEN)
            DISPLAY_WIDTH, DISPLAY_HEIGHT = window.get_size()
            is_fullscreen = True
            return
        except pygame.error:
            pass

    window = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
    DISPLAY_WIDTH, DISPLAY_HEIGHT = window.get_size()
    is_fullscreen = False


create_display(True)
screen = pygame.Surface((WIDTH, HEIGHT))
pygame.display.set_caption("Sade Batak")
clock = pygame.time.Clock()


def get_font(size, bold=False):
    for name in ("arial", "dejavusans", "liberation sans", None):
        try:
            font = pygame.font.SysFont(name, size, bold=bold)
            if font is not None:
                return font
        except Exception:
            continue
    return pygame.font.Font(None, size)


FONT = get_font(21)
SMALL = get_font(16)
BIG = get_font(30, bold=True)

GREEN = (27, 105, 67)
DARK_GREEN = (18, 75, 49)
LIGHT_GREEN = (38, 130, 84)
WHITE = (255, 255, 255)
BLACK = (25, 25, 25)
RED = (190, 35, 35)
GOLD = (245, 205, 95)
GRAY = (175, 175, 175)

SUITS = ["♠", "♥", "♦", "♣"]
SUIT_NAMES = {
    "♠": "Maça",
    "♥": "Kupa",
    "♦": "Karo",
    "♣": "Sinek",
}
SUIT_COLORS = {
    "♠": BLACK,
    "♣": BLACK,
    "♥": RED,
    "♦": RED,
}

RANKS = list(range(2, 15))
RANK_NAMES = {
    11: "J",
    12: "Q",
    13: "K",
    14: "A",
}

CARD_W = 54
CARD_H = 78
TRICK_PAUSE_MS = 2000

scores = [0, 0, 0, 0]
hands = [[], [], [], []]
trick = []
tricks_won = [0, 0, 0, 0]

bidder = None
current_bid = 4
auction_turn = 0
trump = None
current_player = 0

state = "auction"
message = ""
last_ai_action = 0

trick_pause_until = 0
pending_trick_winner = None


def card_sort(card):
    suit, rank = card
    return SUITS.index(suit), rank


def new_deck():
    deck = [(suit, rank) for suit in SUITS for rank in RANKS]
    random.shuffle(deck)
    return deck


def start_round():
    global hands, trick, tricks_won
    global bidder, current_bid, auction_turn
    global trump, current_player, state, message, last_ai_action
    global trick_pause_until, pending_trick_winner

    deck = new_deck()
    hands = [
        sorted(deck[i * 13:(i + 1) * 13], key=card_sort)
        for i in range(4)
    ]

    trick = []
    tricks_won = [0, 0, 0, 0]

    bidder = None
    current_bid = 4
    auction_turn = 0
    trump = None
    current_player = 0
    state = "auction"
    trick_pause_until = 0
    pending_trick_winner = None
    last_ai_action = pygame.time.get_ticks()
    message = "İhale başladı. Teklif verin veya pas geçin. (ESC: Pencere/Tam Ekran)"


def ai_bid(player):
    """Basit el gücü tahminiyle teklif oluşturur."""
    hand = hands[player]
    points = 0

    for _, rank in hand:
        if rank == 14:
            points += 4
        elif rank == 13:
            points += 3
        elif rank == 12:
            points += 2
        elif rank == 11:
            points += 1

    suit_lengths = [
        sum(1 for s, _ in hand if s == suit)
        for suit in SUITS
    ]
    points += max(suit_lengths) // 2

    estimate = 5 + (points - 14) // 4
    estimate = max(5, min(10, estimate))

    if estimate > current_bid:
        return estimate
    return None


def ai_choose_trump(player):
    """En güçlü renk dağılımını seçer."""
    hand = hands[player]
    best_suit = SUITS[0]
    best_score = -1

    for suit in SUITS:
        ranks_in_suit = [rank for s, rank in hand if s == suit]
        score = len(ranks_in_suit) * 3

        for rank in ranks_in_suit:
            if rank == 14:
                score += 5
            elif rank == 13:
                score += 3
            elif rank == 12:
                score += 1

        if score > best_score:
            best_score = score
            best_suit = suit

    return best_suit


def advance_auction():
    global auction_turn, state, bidder, message, trump

    auction_turn += 1

    if auction_turn < 4:
        return

    if bidder is None:
        message = "Herkes pas geçti. Yeni dağıtım yapılıyor."
        start_round()
        return

    if bidder == 0:
        state = "trump"
        message = "İhaleyi aldınız! Koz rengini seçin."
    else:
        trump = ai_choose_trump(bidder)
        start_play()


def submit_bid(value):
    global bidder, current_bid, message

    if value is not None:
        if value <= current_bid:
            return
        bidder = 0
        current_bid = value
        message = f"Teklifiniz: {value}"
    else:
        message = "Pas geçtiniz."

    advance_auction()


def start_play():
    global state, current_player, message, last_ai_action
    global trick_pause_until, pending_trick_winner

    state = "play"
    current_player = bidder
    trick_pause_until = 0
    pending_trick_winner = None
    last_ai_action = pygame.time.get_ticks()

    owner_label = "Sen" if bidder == 0 else f"Bilgisayar {bidder}"
    message = f"{owner_label} ihaleyi aldı. Koz: {SUIT_NAMES[trump]}"


def legal_cards(player):
    hand = hands[player]
    if not trick:
        return hand[:]

    lead_suit = trick[0][1][0]
    same_suit = [card for card in hand if card[0] == lead_suit]
    if same_suit:
        return same_suit

    return hand[:]


def play_card(player, card):
    global current_player, trick, state, message
    global trick_pause_until, pending_trick_winner

    allowed = legal_cards(player)
    if card not in allowed or card not in hands[player]:
        return

    hands[player].remove(card)
    trick.append((player, card))

    if len(trick) < 4:
        current_player = (player + 1) % 4
        return

    lead_suit = trick[0][1][0]

    def power(item):
        suit, rank = item[1]
        if suit == trump:
            return 100 + rank
        if suit == lead_suit:
            return rank
        return -1

    winner = max(trick, key=power)[0]
    pending_trick_winner = winner
    trick_pause_until = pygame.time.get_ticks() + TRICK_PAUSE_MS

    winner_name = "Sen" if winner == 0 else f"Bilgisayar {winner}"
    message = f"Eli {winner_name} aldı."


def ai_play(player):
    allowed = legal_cards(player)
    if not allowed:
        return

    if not trick:
        card = min(allowed, key=lambda c: c[1])
    else:
        lead_suit = trick[0][1][0]
        same_suit = [c for c in allowed if c[0] == lead_suit]
        if same_suit:
            card = min(same_suit, key=lambda c: c[1])
        else:
            trumps = [c for c in allowed if c[0] == trump]
            if trumps:
                card = min(trumps, key=lambda c: c[1])
            else:
                card = min(allowed, key=lambda c: c[1])

    play_card(player, card)


def finish_round():
    global state, message

    contract = tricks_won[bidder]
    if contract >= current_bid:
        scores[bidder] += current_bid * 10
        result = "İhale başarılı!"
    else:
        scores[bidder] -= current_bid * 10
        result = "İhale başarısız!"

    for player in range(4):
        if player != bidder:
            scores[player] += tricks_won[player] * 10

    state = "round_end"
    message = f"{result} İhale: {current_bid} | Alınan el: {contract}"


def draw_text(text, x, y, font=FONT, color=WHITE):
    surface = font.render(str(text), True, color)
    screen.blit(surface, (x, y))


def draw_button(rect, text, enabled=True):
    color = LIGHT_GREEN if enabled else GRAY
    pygame.draw.rect(screen, color, rect, border_radius=6)
    pygame.draw.rect(screen, WHITE, rect, 1, border_radius=6)

    label = SMALL.render(text, True, WHITE if enabled else BLACK)
    screen.blit(label, label.get_rect(center=rect.center))


def draw_card(card, x, y, face_up=True):
    rect = pygame.Rect(x, y, CARD_W, CARD_H)
    pygame.draw.rect(
        screen,
        WHITE if face_up else DARK_GREEN,
        rect,
        border_radius=5,
    )
    pygame.draw.rect(screen, BLACK, rect, 1, border_radius=5)

    if face_up and card is not None:
        suit, rank = card
        name = RANK_NAMES.get(rank, str(rank))
        color = SUIT_COLORS[suit]
        draw_text(name, x + 5, y + 4, SMALL, color)
        draw_text(suit, x + 6, y + 28, FONT, color)


def get_hand_layout():
    hand = hands[0]
    count = len(hand)
    if count == 0:
        return 0, 0
    spacing = min(65, max(35, (WIDTH - 120 - CARD_W) // max(1, count - 1)))
    total_width = (count - 1) * spacing + CARD_W
    start_x = (WIDTH - total_width) // 2
    return start_x, spacing


def draw_hand():
    hand = hands[0]
    start_x, spacing = get_hand_layout()
    y = 625
    for i, card in enumerate(hand):
        x = start_x + i * spacing
        draw_card(card, x, y)


def draw_table():
    screen.fill(GREEN)
    pygame.draw.rect(
        screen,
        DARK_GREEN,
        (10, 10, WIDTH - 20, HEIGHT - 20),
        3,
        border_radius=25,
    )

    draw_text("SADE BATAK", 20, 20, BIG, GOLD)

    positions = [
        (430, 95),
        (60, 315),
        (830, 315),
    ]

    for index, player in enumerate([2, 1, 3]):
        x, y = positions[index]
        draw_text(
            f"Bilgisayar {player}: {len(hands[player])} kart | El: {tricks_won[player]}",
            x, y, SMALL,
        )
        if player == bidder:
            draw_text("İHALE SAHİBİ", x, y + 20, SMALL, GOLD)

    draw_text(
        f"Sen: {len(hands[0])} kart | El: {tricks_won[0]}",
        20, 565, SMALL,
    )

    draw_text(
        "Skor: " + " | ".join(
            f"{'Sen' if i == 0 else f'PC {i}'}: {scores[i]}"
            for i in range(4)
        ),
        20, 55, SMALL, GOLD,
    )

    if bidder is not None:
        owner = "Sen" if bidder == 0 else f"Bilgisayar {bidder}"
        draw_text(
            f"En yüksek ihale: {current_bid} ({owner})",
            20, 80, SMALL,
        )

    if trump:
        draw_text(
            f"Koz: {SUIT_NAMES[trump]} {trump}",
            780, 25, FONT, GOLD,
        )

    trick_positions = {
        0: (473, 420),
        1: (355, 310),
        2: (473, 200),
        3: (590, 310),
    }

    for player, card in trick:
        x, y = trick_positions[player]
        draw_card(card, x, y)

    draw_text(message, 20, 525, SMALL, GOLD)

    if state == "auction" and auction_turn == 0:
        draw_text("İHALE TEKLİFİNİZ", 405, 555, FONT, GOLD)
        buttons = ["PAS"] + [str(i) for i in range(5, 14)]
        for i, label in enumerate(buttons):
            rect = pygame.Rect(210 + i * 58, 583, 52, 34)
            enabled = True if label == "PAS" else int(label) > current_bid
            draw_button(rect, label, enabled)

    elif state == "trump":
        draw_text("KOZ SEÇİN", 435, 555, FONT, GOLD)
        for i, suit in enumerate(SUITS):
            rect = pygame.Rect(330 + i * 90, 583, 80, 34)
            draw_button(rect, SUIT_NAMES[suit])

    elif state == "round_end":
        draw_text("EL TAMAMLANDI", 415, 555, FONT, GOLD)
        draw_button(pygame.Rect(420, 583, 160, 34), "YENİ EL")

    draw_hand()


def handle_click(pos):
    global message, trump

    x, y = pos

    if state == "auction" and auction_turn == 0:
        if 583 <= y <= 617:
            for i in range(10):
                rect = pygame.Rect(210 + i * 58, 583, 52, 34)
                if rect.collidepoint(pos):
                    if i == 0:
                        submit_bid(None)
                    elif (i + 4) > current_bid:
                        submit_bid(i + 4)
                    return

    elif state == "trump":
        if 583 <= y <= 617:
            for i, suit in enumerate(SUITS):
                rect = pygame.Rect(330 + i * 90, 583, 80, 34)
                if rect.collidepoint(pos):
                    trump = suit
                    start_play()
                    return

    elif state == "play" and current_player == 0 and trick_pause_until == 0:
        if 625 <= y <= 625 + CARD_H and hands[0]:
            start_x, spacing = get_hand_layout()
            for i in range(len(hands[0]) - 1, -1, -1):
                card = hands[0][i]
                rect = pygame.Rect(start_x + i * spacing, 625, CARD_W, CARD_H)
                if rect.collidepoint(pos):
                    if card in legal_cards(0):
                        play_card(0, card)
                    else:
                        message = "Önce yerdeki renkten oynamalısınız."
                    return

    elif state == "round_end":
        rect = pygame.Rect(420, 583, 160, 34)
        if rect.collidepoint(pos):
            start_round()


def main():
    global last_ai_action, message, bidder, current_bid
    global trick_pause_until, pending_trick_winner, current_player, trick
    global DISPLAY_WIDTH, DISPLAY_HEIGHT

    start_round()
    running = True

    while running:
        now = pygame.time.get_ticks()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.VIDEORESIZE and not is_fullscreen:
                DISPLAY_WIDTH = max(400, event.w)
                DISPLAY_HEIGHT = max(300, event.h)
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_F11):
                    create_display(not is_fullscreen)
                    message = (
                        "Tam ekran moduna geçildi."
                        if is_fullscreen
                        else "Pencere moduna geçildi."
                    )
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if DISPLAY_WIDTH > 0 and DISPLAY_HEIGHT > 0:
                    mouse_x = event.pos[0] * WIDTH / DISPLAY_WIDTH
                    mouse_y = event.pos[1] * HEIGHT / DISPLAY_HEIGHT
                    handle_click((int(mouse_x), int(mouse_y)))

        if state == "play" and trick_pause_until > 0:
            if now >= trick_pause_until:
                if pending_trick_winner is not None:
                    tricks_won[pending_trick_winner] += 1
                    current_player = pending_trick_winner
                trick = []
                pending_trick_winner = None
                trick_pause_until = 0
                last_ai_action = now

                if sum(tricks_won) == 13:
                    finish_round()

        elif state == "auction" and auction_turn < 4 and auction_turn != 0:
            if now - last_ai_action >= 900:
                player = auction_turn
                bid = ai_bid(player)
                if bid is not None:
                    bidder = player
                    current_bid = bid
                    message = f"Bilgisayar {player}, {bid} teklif verdi."
                else:
                    message = f"Bilgisayar {player} pas geçti."
                advance_auction()
                last_ai_action = pygame.time.get_ticks()

        elif state == "play" and current_player != 0 and trick_pause_until == 0:
            if now - last_ai_action >= 700:
                ai_play(current_player)
                last_ai_action = pygame.time.get_ticks()

        draw_table()

        if (DISPLAY_WIDTH, DISPLAY_HEIGHT) == (WIDTH, HEIGHT):
            window.blit(screen, (0, 0))
        else:
            scaled = pygame.transform.scale(screen, (DISPLAY_WIDTH, DISPLAY_HEIGHT))
            window.blit(scaled, (0, 0))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()