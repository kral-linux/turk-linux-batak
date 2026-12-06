def main():
    global last_ai_action, message
    global bidder, current_bid

import pygame
import random
import sys

# Sade Batak - İlk prototip
# Lisans: MIT

pygame.init()

WIDTH, HEIGHT = 1000, 720
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Sade Batak")

clock = pygame.time.Clock()

FONT = pygame.font.SysFont("arial", 21)
SMALL = pygame.font.SysFont("arial", 16)
BIG = pygame.font.SysFont("arial", 30)

GREEN = (27, 105, 67)
DARK_GREEN = (18, 75, 49)
WHITE = (255, 255, 255)
BLACK = (25, 25, 25)
RED = (190, 35, 35)
GOLD = (245, 205, 95)
GRAY = (190, 190, 190)

SUITS = ["♠", "♥", "♦", "♣"]
SUIT_NAMES = {
    "♠": "Maça",
    "♥": "Kupa",
    "♦": "Karo",
    "♣": "Sinek"
}
SUIT_COLORS = {
    "♠": BLACK,
    "♣": BLACK,
    "♥": RED,
    "♦": RED
}

RANKS = list(range(2, 15))
RANK_NAMES = {
    11: "J",
    12: "Q",
    13: "K",
    14: "A"
}

CARD_W = 54
CARD_H = 78

scores = [0, 0, 0, 0]

hands = []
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


def card_name(card):
    suit, rank = card
    return RANK_NAMES.get(rank, str(rank)) + suit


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
    global trump, current_player, state, message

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
    message = "İhale başladı. Teklifinizi verin veya pas geçin."


def ai_bid(player):
    """Basit el gücü tahminiyle teklif oluşturur."""

    hand = hands[player]

    points = 0

    for suit, rank in hand:
        if rank == 14:
            points += 4
        elif rank == 13:
            points += 3
        elif rank == 12:
            points += 2
        elif rank == 11:
            points += 1

    suit_lengths = [
        sum(1 for s, r in hand if s == suit)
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
        cards = [rank for s, rank in hand if s == suit]

        score = len(cards) * 3

        for rank in cards:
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
        message = "Koz rengini seçin."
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

    state = "play"
    current_player = bidder
    last_ai_action = 0

    message = (
        f"{bidder + 1}. oyuncu ihaleyi aldı. "
        f"Koz: {SUIT_NAMES[trump]}"
    )


def legal_cards(player):
    hand = hands[player]

    if not trick:
        return hand[:]

    lead_suit = trick[0][1][0]

    same_suit = [
        card for card in hand
        if card[0] == lead_suit
    ]

    if same_suit:
        return same_suit

    return hand[:]


def play_card(player, card):
    global current_player, trick, state, message

    allowed = legal_cards(player)

    if card not in allowed:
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

    tricks_won[winner] += 1

    trick = []
    current_player = winner

    if sum(tricks_won) == 13:
        finish_round()


def ai_play(player):
    allowed = legal_cards(player)

    if not trick:
        # İlk oynayan düşük kartla başlayabilir.
        card = min(allowed, key=lambda c: c[1])

    else:
        lead_suit = trick[0][1][0]

        same_suit = [
            c for c in allowed if c[0] == lead_suit
        ]

        if same_suit:
            card = min(same_suit, key=lambda c: c[1])

        else:
            trumps = [
                c for c in allowed if c[0] == trump
            ]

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

    message = (
        f"{result} İhale: {current_bid} | "
        f"Alınan el: {contract}"
    )


def draw_text(text, x, y, font=FONT, color=WHITE):
    surface = font.render(str(text), True, color)
    screen.blit(surface, (x, y))


def draw_button(rect, text, enabled=True):
    color = DARK_GREEN if enabled else GRAY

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
        border_radius=5
    )

    pygame.draw.rect(screen, BLACK, rect, 1, border_radius=5)

    if face_up:
        suit, rank = card

        name = RANK_NAMES.get(rank, str(rank))
        color = SUIT_COLORS[suit]

        draw_text(name, x + 5, y + 4, SMALL, color)
        draw_text(suit, x + 6, y + 28, FONT, color)


def draw_hand():
    hand = hands[0]

    spacing = 65
    total_width = (len(hand) - 1) * spacing + CARD_W
    start_x = (WIDTH - total_width) // 2

    for i, card in enumerate(hand):
        x = start_x + i * spacing
        y = 610

        draw_card(card, x, y)

    return start_x, spacing


def draw_table():
    screen.fill(GREEN)

    pygame.draw.rect(
        screen,
        DARK_GREEN,
        (10, 10, WIDTH - 20, HEIGHT - 20),
        3,
        border_radius=25
    )

    draw_text("SADE BATAK", 20, 20, BIG, GOLD)

    # Bilgisayar oyuncuları
    positions = [
        (430, 100),
        (70, 320),
        (850, 320)
    ]

    for index, player in enumerate([2, 1, 3]):
        x, y = positions[index]

        draw_text(
            f"Bilgisayar {player}: {len(hands[player])} kart",
            x, y, SMALL
        )

        if player == bidder:
            draw_text("İHALE SAHİBİ", x, y + 22, SMALL, GOLD)

    draw_text(
        f"Sen: {len(hands[0])} kart",
        20, 575, SMALL
    )

    # Skor tablosu
    draw_text(
        "Skor: " + " | ".join(
            f"{i + 1}. oyuncu: {scores[i]}"
            for i in range(4)
        ),
        20, 55, SMALL, GOLD
    )

    # İhale bilgisi
    if bidder is not None:
        draw_text(
            f"En yüksek ihale: {current_bid} - Oyuncu {bidder + 1}",
            20, 82, SMALL
        )

    if trump:
        draw_text(
            f"Koz: {SUIT_NAMES[trump]} {trump}",
            820, 25, FONT, GOLD
        )

    # Oynanan kartlar
    trick_positions = {
        0: (473, 425),
        1: (355, 315),
        2: (473, 205),
        3: (590, 315)
    }

    for player, card in trick:
        x, y = trick_positions[player]
        draw_card(card, x, y)

    # İnsan oyuncunun eli
    draw_hand()

    draw_text(message, 20, 535, SMALL, GOLD)

    if state == "auction" and auction_turn == 0:
        draw_text("İHALE TEKLİFİNİZ", 400, 575, FONT, GOLD)

        buttons = ["PAS"] + [str(i) for i in range(5, 14)]

        for i, label in enumerate(buttons):
            rect = pygame.Rect(210 + i * 58, 630, 52, 36)

            if label == "PAS":
                enabled = True
            else:
                enabled = int(label) > current_bid

            draw_button(rect, label, enabled)

    elif state == "trump":
        draw_text("KOZ SEÇİN", 420, 575, FONT, GOLD)

        for i, suit in enumerate(SUITS):
            rect = pygame.Rect(340 + i * 85, 630, 75, 40)
            draw_button(rect, SUIT_NAMES[suit])

    elif state == "round_end":
        draw_text("EL TAMAMLANDI", 410, 575, FONT, GOLD)
        draw_button(
            pygame.Rect(420, 630, 160, 40),
            "YENİ EL"
        )


def handle_click(pos):
    x, y = pos

    if state == "auction" and auction_turn == 0:
        if not (630 <= y <= 666):
            return

        for i in range(10):
            rect = pygame.Rect(210 + i * 58, 630, 52, 36)

            if rect.collidepoint(pos):
                if i == 0:
                    submit_bid(None)
                else:
                    submit_bid(i + 4)
                return

    elif state == "trump":
        if 630 <= y <= 670:
            for i, suit in enumerate(SUITS):
                rect = pygame.Rect(340 + i * 85, 630, 75, 40)

                if rect.collidepoint(pos):
                    global trump
                    trump = suit
                    start_play()
                    return

    elif state == "play" and current_player == 0:
        if y < 600:
            return

        start_x, spacing = draw_hand()

        for i, card in enumerate(hands[0]):
            rect = pygame.Rect(
                start_x + i * spacing,
                610,
                CARD_W,
                CARD_H
            )

            if rect.collidepoint(pos):
                if card in legal_cards(0):
                    play_card(0, card)
                else:
                    message = "Önce yerdeki renkten oynamalısınız."
                return

    elif state == "round_end":
        rect = pygame.Rect(420, 630, 160, 40)

        if rect.collidepoint(pos):
            start_round()


def main():
    global last_ai_action, message

    start_round()

    running = True

    while running:
        now = pygame.time.get_ticks()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    handle_click(event.pos)

        # Bilgisayarın ihale sırası
        if state == "auction" and auction_turn < 4:
            if auction_turn != 0:
                if now - last_ai_action > 500:
                    player = auction_turn

                    bid = ai_bid(player)

                    if bid is not None:
                        bidder = player
                        current_bid = bid
                        message = (
                            f"Bilgisayar {player + 1}, "
                            f"{bid} teklif verdi."
                        )
                    else:
                        message = (
                            f"Bilgisayar {player + 1} pas geçti."
                        )

                    advance_auction()
                    last_ai_action = now

        # Bilgisayarın kart oynama sırası
        elif state == "play" and current_player != 0:
            if now - last_ai_action > 500:
                ai_play(current_player)
                last_ai_action = now

        draw_table()

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()

