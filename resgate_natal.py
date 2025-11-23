import math
import random

# Definição de tamanho e titulo do joogo
WIDTH = 1536
HEIGHT = 1024
TITLE = "SOCORRO! PERDEMOS O NATAL EM NARNIA"

# criação do menui
game_state = "MENU"   # "Menu", "Instruções", "start", "GAME_OVER", "VICTORY"
sound_enabled = True   # Se o som está ligado ou não
music_started = False  # Pra garantir que a música de fundo só começa uma vez

# Cores
white = (255, 255, 255)
black = (0, 0, 0)
dark_blue = (10, 20, 60)
gold = (255, 215, 0)
red = (200, 40, 40)

# Cores com um pouco mais de Nárnia
forest_green = (88, 140, 76)
tumnus_red = (180, 45, 40)

# Atores globais do jogo: herói, inimigos e itens
hero = None
witch = None
miraz = None
ring_actor = None
apple_actor = None
crown_actor = None

# Flags pra saber se cada item já foi coletado
ring_collected = False
apple_collected = False
crown_collected = False

# Posição e raio do portal (o "poço mágico" onde o Digory ativa o final)
PORTAL_POS = (1358, 418)
PORTAL_RADIUS = 70

# Lista de floquinhos de neve pra fazer o efeito de neve caindo
snowflakes = []


# ---------------------------------------------------------
# Snow helpers
# ---------------------------------------------------------
def create_snowflakes(count=120):
    """Create initial snowflakes."""
    # Varios floquinhos de neve com posição, velocidade e tamanho aleatórios
    global snowflakes
    snowflakes = []
    for _ in range(count):
        flake = {
            "x": random.uniform(0, WIDTH),
            "y": random.uniform(0, HEIGHT),
            "speed": random.uniform(40, 110),
            "radius": random.randint(1, 3),
        }
        snowflakes.append(flake)


def update_snow(dt):
    """Update snow positions."""
    # Atualizo a posição dos floquinhos fazendo eles caírem pra baixo
    for flake in snowflakes:
        flake["y"] += flake["speed"] * dt
        # Quando um floquinho passa do fim da tela, ele volta la pra cima
        if flake["y"] > HEIGHT:
            flake["y"] = -5
            flake["x"] = random.uniform(0, WIDTH)


def draw_snow():
    """Draw snow over the screen."""
    # Desenho todos os floquinhos de neve na tela
    snow_color = (235, 245, 255)
    for flake in snowflakes:
        screen.draw.filled_circle((flake["x"], flake["y"]), flake["radius"], snow_color)


# ---------------------------------------------------------
# Animação dos atores
# ---------------------------------------------------------
class AnimatedActor(Actor):
    # Essa classe é uma base para atores animados (herói e inimigos)
    # Ela cuida de trocar de frames (idle, walk, etc.)
    def __init__(self, idle_frames, walk_frames, pos, frame_duration=0.15):
        # Listas de imagens para animação parado e andando (Preciso melhorar a performance deles andando)
        self.idle_frames = idle_frames
        self.walk_frames = walk_frames
        self.current_frames = idle_frames
        self.frame_index = 0
        self.frame_time = 0.0
        self.frame_duration = frame_duration
        self.is_moving = False
        
        # Começo com o primeiro frame de idle
        image_name = self.current_frames[self.frame_index]
        super().__init__(image_name, pos)

    def set_idle(self):
        # Troco para a animação de parado
        self.current_frames = self.idle_frames
        self.is_moving = False

    def set_walking(self):
        # Troco para a animação de andando
        self.current_frames = self.walk_frames
        self.is_moving = True

    def update_animation(self, dt):
        # Atualiza qual frame da animação está sendo exibido com base no tempo
        if len(self.current_frames) <= 1:
            return

        self.frame_time += dt
        if self.frame_time >= self.frame_duration:
            self.frame_time -= self.frame_duration
            self.frame_index = (self.frame_index + 1) % len(self.current_frames)
            self.image = self.current_frames[self.frame_index]


# ---------------------------------------------------------
# Hero
# ---------------------------------------------------------
class Hero(AnimatedActor):
    # Classe do Digory, o herói principal do jogo
    def __init__(self, pos):
        # Defino quais imagens representam ele parado e andando
        idle = ["digory_idle"]
        walk = ["digory_walk1", "digory_walk2"]
        super().__init__(idle, walk, pos, frame_duration=0.12)

        # Velocidade do herói e flags dos itens
        self.speed = 240
        self.has_ring = False
        self.has_apple = False
        self.has_crown = False

    def update(self, dt):
        # Atualizo o movimento do herói com base nas setas do teclado
        dx = 0
        dy = 0

        if keyboard.left:
            dx -= 1
        if keyboard.right:
            dx += 1
        if keyboard.up:
            dy -= 1
        if keyboard.down:
            dy += 1

        # Se ele estiver se movendo em alguma direção
        if dx != 0 or dy != 0:
            # Normalizo o vetor pra evitar que na diagonal ele fique mais rápido
            length = math.hypot(dx, dy)
            dx /= length
            dy /= length
            # Atualizo posição
            self.x += dx * self.speed * dt
            self.y += dy * self.speed * dt
            self.set_walking()
        else:
            # Se não estiver pressionando nada, ele fica parado
            self.set_idle()

        # Limito o herói para não sair da tela
        self.x = max(self.width // 2, min(WIDTH - self.width // 2, self.x))
        self.y = max(self.height // 2, min(HEIGHT - self.height // 2, self.y))

        # Atualizo a animação dele (idle ou walk)
        self.update_animation(dt)


# ---------------------------------------------------------
# Feiticeira Branca
# ---------------------------------------------------------
class Witch(AnimatedActor):
    # Classe da Feiticeira Branca
    def __init__(self, pos, territory_rect):
        idle = ["enemy_whitewitch_idle"]
        walk = ["enemy_whitewitch_walk_1", "enemy_whitewitch_walk_2"]
        super().__init__(idle, walk, pos, frame_duration=0.18)

        self.speed = 200
        # A área em que ela pode andar
        self.territory_rect = territory_rect
        # Direção atual de movimento
        self.dir_x = 0
        self.dir_y = 0
        # Tempo até ela trocar novamente de direção
        self.change_dir_time = 0.0

    def choose_new_direction(self):
        # Escolho uma nova direção aleatória para a feiticeira andar
        angle = random.uniform(0, 2 * math.pi)
        self.dir_x = math.cos(angle)
        self.dir_y = math.sin(angle)
        self.change_dir_time = random.uniform(0.8, 2.0)
        self.set_walking()

    def update(self, dt):
        # Controla o tempo para mudar a direção de movimento
        self.change_dir_time -= dt
        if self.change_dir_time <= 0:
            self.choose_new_direction()

        # Move a feiticeira de acordo com a direção atual
        self.x += self.dir_x * self.speed * dt
        self.y += self.dir_y * self.speed * dt

        # Limites do território em que ela pode andar
        left = self.territory_rect.left + self.width // 2
        right = self.territory_rect.right - self.width // 2
        top = self.territory_rect.top + self.height // 2
        bottom = self.territory_rect.bottom - self.height // 2

        bounced = False

        # Se bater na lateral, inverte a direção X
        if self.x < left:
            self.x = left
            self.dir_x *= -1
            bounced = True
        elif self.x > right:
            self.x = right
            self.dir_x *= -1
            bounced = True

        # Se bater em cima ou embaixo, inverte a direção Y
        if self.y < top:
            self.y = top
            self.dir_y *= -1
            bounced = True
        elif self.y > bottom:
            self.y = bottom
            self.dir_y *= -1
            bounced = True

        # Se ela "bateu" em algum limite, eu já forço uma mudança de direção mais rápida
        if bounced:
            self.change_dir_time = random.uniform(0.4, 1.2)

        # Atualizo a animação dela
        self.update_animation(dt)


# ---------------------------------------------------------
# Miraz
# ---------------------------------------------------------
class Miraz(AnimatedActor):
    # Classe do Miraz, o outro inimigo que fica vagando também
    def __init__(self, pos, territory_rect):
        idle = ["miraz_idle"]
        walk = ["enemy_miraz_walk_1", "enemy_miraz_walk_2"]
        super().__init__(idle, walk, pos, frame_duration=0.18)

        self.speed = 190
        self.territory_rect = territory_rect
        self.dir_x = 0
        self.dir_y = 0
        self.change_dir_time = 0.0

    def choose_new_direction(self):
        # Escolho uma direção aleatória pro Miraz
        angle = random.uniform(0, 2 * math.pi)
        self.dir_x = math.cos(angle)
        self.dir_y = math.sin(angle)
        self.change_dir_time = random.uniform(0.8, 2.0)
        self.set_walking()

    def update(self, dt):
        # Atualizo temporizador de mudança de direção
        self.change_dir_time -= dt
        if self.change_dir_time <= 0:
            self.choose_new_direction()

        # Movimento
        self.x += self.dir_x * self.speed * dt
        self.y += self.dir_y * self.speed * dt

        # Mesma lógica de limites de território da feiticeira
        left = self.territory_rect.left + self.width // 2
        right = self.territory_rect.right - self.width // 2
        top = self.territory_rect.top + self.height // 2
        bottom = self.territory_rect.bottom - self.height // 2

        bounced = False

        if self.x < left:
            self.x = left
            self.dir_x *= -1
            bounced = True
        elif self.x > right:
            self.x = right
            self.dir_x *= -1
            bounced = True

        if self.y < top:
            self.y = top
            self.dir_y *= -1
            bounced = True
        elif self.y > bottom:
            self.y = bottom
            self.dir_y *= -1
            bounced = True

        if bounced:
            self.change_dir_time = random.uniform(0.4, 1.2)

        # Atualiza animação do Miraz
        self.update_animation(dt)


# ---------------------------------------------------------
# Itens
# ---------------------------------------------------------
def create_items():
    # Crio os três itens do jogo: anel, maçã e coroa, cada um com sua posição inicial
    global ring_actor, apple_actor, crown_actor
    global ring_collected, apple_collected, crown_collected

    ring_collected = False
    apple_collected = False
    crown_collected = False

    ring_actor = Actor("item_ring", (300, 700))
    apple_actor = Actor("item_apple", (950, 160))
    crown_actor = Actor("item_crown", (700, 800))


def create_characters():
    # Crio o herói e os inimigos com suas posições e territórios
    global hero, witch, miraz

    hero = Hero((300, 300))

    # Por enquanto dou o território como a tela inteira para ambos
    territory_rect = Rect((0, 0), (WIDTH, HEIGHT))
    witch = Witch((1000, 500), territory_rect)
    miraz = Miraz((500, 200), territory_rect)


def reset_game():
    # Quando eu quiser recomeçar o jogo recrio personagens e itens
    create_characters()
    create_items()


# ---------------------------------------------------------
# Portal
# ---------------------------------------------------------
def is_hero_in_portal():
    # Verifico se o Digory está dentro do raio do portal (poço mágico)
    distance = math.hypot(hero.x - PORTAL_POS[0], hero.y - PORTAL_POS[1])
    return distance <= PORTAL_RADIUS


# ---------------------------------------------------------
# Musica
# ---------------------------------------------------------
def start_music_if_needed():
    # Começo a tocar a música de fundo se ainda não tiver começado
    global music_started
    if music_started:
        return
    try:
        music.play("bg_music")
        music.set_volume(1.0 if sound_enabled else 0.0)
    except Exception as error:
        print("Background music error:", error)
    music_started = True


def update_music_volume():
    # Atualizo o volume da música de acordo com o estado de som ligado/desligado
    try:
        music.set_volume(1.0 if sound_enabled else 0.0)
    except Exception:
        pass


# ---------------------------------------------------------
# Efeito sonoro
# ---------------------------------------------------------
def play_pickup_sound():
    # Toca o som de coletar item, se o som estiver ativado
    if not sound_enabled:
        return
    try:
        sounds.pickup.play()
    except Exception:
        pass


def play_gameover_sound():
    # Toca o som de game over
    if not sound_enabled:
        return
    try:
        sounds.gameover.play()
    except Exception:
        pass


def play_victory_sound():
    # Toca o som de vitória
    if not sound_enabled:
        return
    try:
        sounds.victory.play()
    except Exception:
        pass


# ---------------------------------------------------------
# Botão arredondado (me forma de pilula)
# ---------------------------------------------------------
def draw_pill_button(rect, color):
    """Draw a pill-shaped button using rect + circles."""
    # Função que desenha um botão em formato de "pílula" (retângulo com bordas arredondadas)
    radius = rect.height // 2

    # Parte central retangular
    middle_rect = Rect(
        (rect.left + radius, rect.top),
        (rect.width - 2 * radius, rect.height),
    )
    screen.draw.filled_rect(middle_rect, color)

    # As duas "pontas" arredondadas do botão
    center_left = (rect.left + radius, rect.centery)
    center_right = (rect.right - radius, rect.centery)
    screen.draw.filled_circle(center_left, radius, color)
    screen.draw.filled_circle(center_right, radius, color)


# ---------------------------------------------------------
# Desenho das telas
# ---------------------------------------------------------
def draw_menu():
    # Desenho o fundo do menu
    screen.blit("bg_menu", (0, 0))
    # Nevinha por cima do fundo
    draw_snow()

    # Título principal do jogo
    screen.draw.text(
        "SOCORRO! PERDEMOS O NATAL EM NARNIA",
        center=(WIDTH // 2, 150),
        fontsize=48,
        color=tumnus_red,
        shadow=(2, 2),
        scolor=black,
    )

    # Retângulos que definem as áreas clicáveis dos botões
    new_game_rect = Rect((WIDTH // 2 - 220, 260), (440, 70))
    instructions_rect = Rect((WIDTH // 2 - 220, 360), (440, 70))
    sound_rect = Rect((WIDTH // 2 - 220, 460), (440, 70))
    exit_rect = Rect((WIDTH // 2 - 220, 560), (440, 70))

    # Desenho visual dos botões
    draw_pill_button(new_game_rect, forest_green)
    draw_pill_button(instructions_rect, forest_green)
    draw_pill_button(sound_rect, forest_green)
    draw_pill_button(exit_rect, forest_green)

    # Textos dos botões
    screen.draw.text("START", center=new_game_rect.center,
                     fontsize=40, color=white)

    screen.draw.text("INSTRUCOES", center=instructions_rect.center,
                     fontsize=36, color=white)

    # Texto dinâmico para o botão de som (ON/OFF)
    sound_label = "SOM: ON" if sound_enabled else "SOM: OFF"
    screen.draw.text(sound_label, center=sound_rect.center,
                     fontsize=40, color=white)

    screen.draw.text("FECHAR", center=exit_rect.center,
                     fontsize=40, color=white)


def draw_instructions():
    # Tela de instruções do jogo
    screen.blit("bg_menu", (0, 0))
    draw_snow()

    screen.draw.text(
        "INSTRUCOES",
        center=(WIDTH // 2, 120),
        fontsize=60,
        color=tumnus_red,
        shadow=(2, 2),
        scolor=black,
    )

    # Texto explicando a lore básica e os objetivos
    text = (
        "Meu nome e Digory. Descobri que meu tio e um mago e, por acidente, "
        "encontrei o caminho para Narnia.\n\n"
        "Para salvar o Natal em Narnia voce precisa:\n"
        "- Fugir da Feiticeira Branca e do Miraz;\n"
        "- Pegue o anel magico, a maca e a coroa;\n"
        "- Ir ate o poco magico e apertar ESPACO.\n\n"
        "Use as setas do teclado para se mover.\n\n"
        "Vem comigo salvar o Natal Narnianos!!!"
    )

    screen.draw.text(
        text,
        topleft=(200, 220),
        fontsize=32,
        color=white,
        width=WIDTH - 400,
    )

    # Botão de voltar ao menu
    back_rect = Rect((WIDTH // 2 - 200, HEIGHT - 180), (400, 70))
    draw_pill_button(back_rect, forest_green)
    screen.draw.text("VOLTAR", center=back_rect.center,
                     fontsize=40, color=white)


def draw_play():
    # Tela principal de jogo (fase do labirinto)
    screen.blit("bg_labyrinth", (0, 0))

    # Desenho o portal (poço mágico) como um círculo dourado
    screen.draw.circle(PORTAL_POS, PORTAL_RADIUS, gold)

    # Desenho os itens se ainda não foram coletados
    if not ring_collected:
        ring_actor.draw()
    if not apple_collected:
        apple_actor.draw()
    if not crown_collected:
        crown_actor.draw()

    # Desenho o herói e os inimigos
    hero.draw()
    witch.draw()
    miraz.draw()

    # HUD com informações dos itens e lembrete para evitar os inimigos
    hud_text = []
    hud_text.append("Ring: OK" if hero.has_ring else "Anel: missing")
    hud_text.append("Apple: OK" if hero.has_apple else "Maca: missing")
    hud_text.append("Crown: OK" if hero.has_crown else "Coroa: missing")
    hud_text.append("Corre, fuja da Feiticeira e do Miraz")

    hud_message = " | ".join(hud_text)
    screen.draw.text(
        hud_message,
        topleft=(20, 20),
        fontsize=30,
        color=white,
        shadow=(1, 1),
        scolor=black,
    )

    # Mensagem de instrução quando o jogador está com todos os itens e em cima do portal
    if hero.has_ring and hero.has_apple and hero.has_crown and is_hero_in_portal():
        screen.draw.text(
            "RAPIDO! Aperte o ESPACO para descer pelo poco magico!",
            center=(WIDTH // 2, HEIGHT - 40),
            fontsize=36,
            color=gold,
            shadow=(1, 1),
            scolor=black,
        )


def draw_game_over():
    # Tela de game over
    screen.blit("bg_game_over", (0, 0))
    draw_snow()

    screen.draw.text(
        "JA ERA! FOMOS CAPTURADOS!!!",
        center=(WIDTH // 2, 200),
        fontsize=48,
        color=white,
        shadow=(2, 2),
        scolor=black,
    )

    # Botões de tentar novamente ou voltar ao menu
    try_again_rect = Rect((WIDTH // 2 - 220, 340), (440, 70))
    menu_rect = Rect((WIDTH // 2 - 220, 440), (440, 70))

    draw_pill_button(try_again_rect, red)
    draw_pill_button(menu_rect, dark_blue)

    screen.draw.text("TENTE DE NOVO", center=try_again_rect.center,
                     fontsize=40, color=white)

    screen.draw.text("VOLTE AO MENU", center=menu_rect.center,
                     fontsize=40, color=white)


def draw_victory():
    # Tela de vitória
    screen.blit("bg_victory", (0, 0))
    draw_snow()

    screen.draw.text(
        "OBRIGADA PELA AJUDA! O ASLAM FICOU MUITO ORGULHOSO!",
        center=(WIDTH // 2, 200),
        fontsize=52,
        color=gold,
        shadow=(2, 2),
        scolor=black,
    )

    # Botão para voltar ao menu depois de vencer
    menu_rect = Rect((WIDTH // 2 - 220, 380), (440, 70))
    draw_pill_button(menu_rect, forest_green)

    screen.draw.text("VOLTE AO MENU", center=menu_rect.center,
                     fontsize=40, color=white)


def draw():
    # Função principal de desenho que escolhe qual tela mostrar com base no estado do jogo
    if game_state == "MENU":
        draw_menu()
    elif game_state == "INSTRUCTIONS":
        draw_instructions()
    elif game_state == "PLAY":
        draw_play()
    elif game_state == "GAME_OVER":
        draw_game_over()
    elif game_state == "VICTORY":
        draw_victory()


# ---------------------------------------------------------
# UPDATE
# ---------------------------------------------------------
def update(dt):
    # Função principal de update, chamada a cada frame
    # Aqui eu cuido da música, da neve e da lógica quando o jogo está em PLAY
    start_music_if_needed()
    update_snow(dt)

    if game_state == "PLAY":
        hero.update(dt)
        witch.update(dt)
        miraz.update(dt)
        handle_collisions()


def handle_collisions():
    # Aqui eu verifico todas as colisões importantes: itens e inimigos
    global game_state
    global ring_collected, apple_collected, crown_collected

    # Coleta do anel
    if not ring_collected and hero.colliderect(ring_actor):
        ring_collected = True
        hero.has_ring = True
        play_pickup_sound()

    # Coleta da maçã
    if not apple_collected and hero.colliderect(apple_actor):
        apple_collected = True
        hero.has_apple = True
        play_pickup_sound()

    # Coleta da coroa
    if not crown_collected and hero.colliderect(crown_actor):
        crown_collected = True
        hero.has_crown = True
        play_pickup_sound()

    # Se o Digory encostar em qualquer inimigo, é game over
    if hero.colliderect(witch) or hero.colliderect(miraz):
        game_state = "GAME_OVER"
        play_gameover_sound()


# ---------------------------------------------------------
# INPUT
# ---------------------------------------------------------
def on_key_down(key):
    # Lido com teclas pressionadas
    global game_state

    if game_state == "PLAY":
        # Só me importo com a tecla espaço quando o jogo está em PLAY
        if key == keys.SPACE:
            # Se o herói tiver todos os itens e estiver dentro do portal, ele vence o jogo
            if (
                hero.has_ring
                and hero.has_apple
                and hero.has_crown
                and is_hero_in_portal()
            ):
                game_state = "VICTORY"
                play_victory_sound()


def _point_in_rect(pos, rect):
    # Função auxiliar pra verificar se um ponto (clique do mouse) está dentro de um retângulo (botão)
    x, y = pos
    return rect.left <= x <= rect.right and rect.top <= y <= rect.bottom


def on_mouse_down(pos):
    # Aqui eu trato os cliques do mouse para navegar entre os menus e botões
    global game_state, sound_enabled

    if game_state == "MENU":
        # Defino novamente os retângulos dos botões do menu principal
        new_game_rect = Rect((WIDTH // 2 - 220, 260), (440, 70))
        instructions_rect = Rect((WIDTH // 2 - 220, 360), (440, 70))
        sound_rect = Rect((WIDTH // 2 - 220, 460), (440, 70))
        exit_rect = Rect((WIDTH // 2 - 220, 560), (440, 70))

        # Verifico qual botão foi clicado
        if _point_in_rect(pos, new_game_rect):
            reset_game()
            game_state = "PLAY"
        elif _point_in_rect(pos, instructions_rect):
            game_state = "INSTRUCTIONS"
        elif _point_in_rect(pos, sound_rect):
            # Alterno o som entre ligado e desligado
            sound_enabled = not sound_enabled
            update_music_volume()
        elif _point_in_rect(pos, exit_rect):
            # Sai do jogo
            exit()

    elif game_state == "GAME_OVER":
        # Botões da tela de game over
        try_again_rect = Rect((WIDTH // 2 - 220, 340), (440, 70))
        menu_rect = Rect((WIDTH // 2 - 220, 440), (440, 70))

        if _point_in_rect(pos, try_again_rect):
            reset_game()
            game_state = "PLAY"
        elif _point_in_rect(pos, menu_rect):
            game_state = "MENU"

    elif game_state == "VICTORY":
        # Botão na tela de vitória para voltar ao menu
        menu_rect = Rect((WIDTH // 2 - 220, 380), (440, 70))
        if _point_in_rect(pos, menu_rect):
            game_state = "MENU"

    elif game_state == "INSTRUCTIONS":
        # Botão de voltar na tela de instruções
        back_rect = Rect((WIDTH // 2 - 200, HEIGHT - 180), (400, 70))
        if _point_in_rect(pos, back_rect):
            game_state = "MENU"

# Aqui eu inicializo a neve e preparo o jogo pra uso
create_snowflakes()
reset_game()
