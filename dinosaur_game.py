import pygame
import sys
from pygame import mixer
import os
import random
from button import Button

mixer.init()
pygame.init()

clock = pygame.time.Clock()
fps = 60

GRAVITY = 0.75
screen_width = 600
screen_height = 150

screen = pygame.display.set_mode((screen_width, screen_height))
pygame.display.set_caption("Google Dinosaur Game")


def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)


dinosaur_icon = pygame.image.load(resource_path("dino_files\\dino_images\\dino\\idle\\0.png"))
pygame.display.set_icon(dinosaur_icon)


font = pygame.font.Font(resource_path("fonts/PressStart2P-Regular.ttf"), 12)
font2 = pygame.font.SysFont("arial", 25)

dark_gray1 = (83, 83, 83)
dark_gray2 = (89, 89, 89)
white = (255, 255, 255)

start = False
game_over = False

clouds_spawned = False
cloud_scroll = 0
max_clouds_possible = 5

score_checkpoint = False
checkpoint_score = 0
score = 0
score_timer = 0
score_interval = 100
interval_decrement = 5
score_checkpoint_timer = 0
score_checkpoint_interval = 2000

text_shown = True
score_text_timer = 0
score_text_interval = score_checkpoint_interval / 8

ground_scroll = 0
scroll_speed = 5
speed_increment = 0.5

DINO_OFFSET = 11
SMALL_CACTUS_OFFSET = 12
BIG_CACTUS_OFFSET = 10

vel_y_normal = 7
vel_y_duck = 15

point_sound_played = False
death_sound_played = False

ground = pygame.image.load(resource_path("dino_files\\dino_images\\ground\\0.png"))
game_over_image = pygame.image.load(resource_path("dino_files\\dino_images\\game_over.png"))
restart_image = pygame.image.load(resource_path("dino_files\\dino_images\\restart.png"))

die_fx = pygame.mixer.Sound(resource_path("dino_files\\dino_sounds\\die.wav"))
die_fx.set_volume(1)
jump_fx = pygame.mixer.Sound(resource_path("dino_files\\dino_sounds\\jump.wav"))
jump_fx.set_volume(1)
point_fx = pygame.mixer.Sound(resource_path("dino_files\\dino_sounds\\point.wav"))
point_fx.set_volume(1)

ground_level = screen_height - ground.get_height()

min_gap_base = 150
current_gap_min = min_gap_base
max_gap_base = 350
current_gap_max = max_gap_base
gap_decrement = 10

cactus_group_counter = 1
cactus_group_max = 4

terrain_spawned = False
max_terrain_possible = 5

max_obstacles_possible = 10

dino_animation_cooldown = 100
pterodactyl_animation_cooldown = 150
group_frequency = 5


def get_highscore_path():
    appdata_path = os.path.join(os.getenv("APPDATA"), "DinoGame")
    os.makedirs(appdata_path, exist_ok=True)
    return os.path.join(appdata_path, "highscore.txt")


def load_high_score():
    try:
        with open(get_highscore_path(), "r") as file:
            return int(file.read().strip())
    except:
        return 0


high_score = load_high_score()


def save_high_score(new_high):
    with open(get_highscore_path(), "w") as file:
        file.write(str(new_high))


def draw_text(text, font, text_color, x, y):
    img = font.render(text, True, text_color)
    screen.blit(img, (x, y))


def game_difficulty():
    global scroll_speed, score_interval, current_gap_min, \
        current_gap_max, dino_animation_cooldown, pterodactyl_animation_cooldown, group_frequency, score
    scroll_speed = min(5 + (score // 200) * speed_increment, 13)
    score_interval = max(50, 100 - (score // 200) * interval_decrement)
    current_gap_min = min(300, min_gap_base + (score // 400) * gap_decrement)
    current_gap_max = min(screen_width, max_gap_base + (score // 400) * gap_decrement)
    dino_animation_cooldown = max(50, 100 - (score // 400) * 10)
    group_frequency = max(2, 5 - (score // 400))
    if score >= 500:
        pterodactyl_animation_cooldown = max(100, 150 - (score // 400) * 10)
    if score >= 99999:
        score = 0


def restart():
    global scroll_speed, score_interval, current_gap_min, \
        current_gap_max, dino_animation_cooldown, pterodactyl_animation_cooldown, \
        group_frequency, score, point_sound_played, death_sound_played, ground_scroll, \
        game_over, score_checkpoint, score_timer, score_checkpoint_timer, text_shown, score_text_timer, \
        terrain_spawned, cloud_scroll, dino, cactus_group, pterodactyl_group, terrain_group, start
    start = False
    game_over = False
    score_checkpoint = False
    scroll_speed = 5
    score_interval = 100
    score_timer = 0
    score_checkpoint_timer = 0
    text_shown = True
    score_text_timer = 0
    terrain_spawned = False
    current_gap_min = min_gap_base
    current_gap_max = max_gap_base
    dino_animation_cooldown = 100
    group_frequency = 5
    pterodactyl_animation_cooldown = 150
    score = 0
    cactus_group.empty()
    pterodactyl_group.empty()
    terrain_group.empty()
    point_sound_played = False
    death_sound_played = False
    ground_scroll = 0
    cloud_scroll = 0
    dino.vel_y = 0
    dino.rect.y = ground_level - dino.image.get_height() + DINO_OFFSET
    dino.in_air = False
    dino.update_action(1)
    dino.frame_index = 0


class Dino(pygame.sprite.Sprite):
    def __init__(self, scale):
        pygame.sprite.Sprite.__init__(self)
        self.frame_index = 0
        self.action = 1
        self.update_time = pygame.time.get_ticks()
        self.animation_list = []
        self.jump = False
        self.duck = False
        self.in_air = False
        self.vel_y = 0

        animation_types = ["idle", "run", "duck", "death"]
        for animation in animation_types:
            temp_list = []
            num_of_frames = len(
                os.listdir(resource_path(f"dino_files\\dino_images\\dino\\{animation}")))
            for i in range(num_of_frames):
                img = pygame.image.load(resource_path(
                    f"dino_files\\dino_images\\dino\\{animation}\\{i}.png")).convert_alpha()
                img = pygame.transform.scale(img, (int(img.get_width() * scale), int(img.get_height() * scale)))
                temp_list.append(img)
            self.animation_list.append(temp_list)

        self.image = self.animation_list[self.action][self.frame_index]
        self.rect = self.image.get_rect()
        self.mask = pygame.mask.from_surface(self.image)

        self.rect.x = 39
        self.rect.y = ground_level - self.image.get_height() + DINO_OFFSET

    def update(self):
        self.rect.x = 39
        self.update_animation()

    def update_animation(self):
        self.image = self.animation_list[self.action][self.frame_index]
        if pygame.time.get_ticks() - self.update_time > dino_animation_cooldown:
            self.update_time = pygame.time.get_ticks()
            if len(self.animation_list[self.action]) != 1:
                self.frame_index += 1
        if self.frame_index >= len(self.animation_list[self.action]):
            self.frame_index = 0

        old_center = self.rect.center
        self.rect = self.image.get_rect()
        self.rect.centerx = old_center[0]
        self.rect.centery = old_center[1]
        self.mask = pygame.mask.from_surface(self.image)

    def update_action(self, new_action):
        if new_action != self.action:
            self.action = new_action
            self.frame_index = 0
            self.update_time = pygame.time.get_ticks()

    def do_jump(self):
        dy = 0
        if self.jump and not self.in_air:
            jump_fx.play()
            self.vel_y = -12.5
            self.in_air = True

        if not self.jump and self.in_air and self.vel_y < 0:
            self.vel_y *= 0.8

        if self.duck and self.in_air:
            self.vel_y += GRAVITY * 3.5
        else:
            self.vel_y += GRAVITY

        if self.vel_y > (vel_y_duck if self.duck and self.in_air else vel_y_normal):
            self.vel_y = (vel_y_duck if self.duck and self.in_air else vel_y_normal)

        dy += self.vel_y

        if not game_over:
            self.rect.y += dy

            if self.rect.y > ground_level - self.image.get_height() + DINO_OFFSET:
                self.rect.y = ground_level - self.image.get_height() + DINO_OFFSET
                self.in_air = False
                if not self.jump and not self.duck:
                    self.update_action(1)
                self.vel_y = 0


class Cactus(pygame.sprite.Sprite):
    def __init__(self, x, type, scale):
        pygame.sprite.Sprite.__init__(self)
        self.image_list = []
        num_of_images = len(
            os.listdir(resource_path(f"dino_files\\dino_images\\cacti")))
        for i in range(num_of_images):
            img = pygame.image.load(resource_path(
                f"dino_files\\dino_images\\cacti\\{i}.png")).convert_alpha()
            img = pygame.transform.scale(img, (int(img.get_width() * scale), int(img.get_height() * scale)))
            self.image_list.append(img)

        self.type = type
        self.image = self.image_list[self.type]
        self.rect = self.image.get_rect()
        self.rect.x = x
        if 0 <= self.type <= 6:
            self.rect.y = ground_level - self.image.get_height() + SMALL_CACTUS_OFFSET
        else:
            self.rect.y = ground_level - self.image.get_height() + BIG_CACTUS_OFFSET

        self.mask = pygame.mask.from_surface(self.image)

    def update(self):
        self.rect.x -= scroll_speed
        if self.rect.right < 0:
            self.kill()


class Pterodactyl(pygame.sprite.Sprite):
    def __init__(self, x, y, scale):
        pygame.sprite.Sprite.__init__(self)
        self.frame_index = 0
        self.update_time = pygame.time.get_ticks()
        self.image_list = []
        num_of_images = len(
            os.listdir(resource_path(f"dino_files\\dino_images\\pterodactyl")))
        for i in range(num_of_images):
            img = pygame.image.load(resource_path(
                f"dino_files\\dino_images\\pterodactyl\\{i}.png")).convert_alpha()
            img = pygame.transform.scale(img, (int(img.get_width() * scale), int(img.get_height() * scale)))
            self.image_list.append(img)

        self.image = self.image_list[self.frame_index]
        self.rect = self.image.get_rect()
        self.rect.x = x
        self.rect.y = y
        self.mask = pygame.mask.from_surface(self.image)

    def update(self):
        self.update_animation()
        self.rect.x -= scroll_speed
        if self.rect.right < 0:
            self.kill()

    def update_animation(self):
        self.image = self.image_list[self.frame_index]
        if pygame.time.get_ticks() - self.update_time > pterodactyl_animation_cooldown:
            self.update_time = pygame.time.get_ticks()
            if len(self.image_list) != 1:
                self.frame_index += 1
        if self.frame_index >= len(self.image_list):
            self.frame_index = 0

        old_center = self.rect.center
        old_y = self.rect.y
        self.rect = self.image.get_rect()
        self.rect.centerx = old_center[0]
        self.rect.y = old_y

        self.mask = pygame.mask.from_surface(self.image)


class Terrain(pygame.sprite.Sprite):
    def __init__(self, x, y, type, scale):
        pygame.sprite.Sprite.__init__(self)
        self.image = pygame.image.load(resource_path(f"dino_files\\dino_images\\{type}\\0.png")).convert_alpha()
        self.image = pygame.transform.scale(self.image,
                                            (int(self.image.get_width() * scale), int(self.image.get_height() * scale)))
        self.rect = self.image.get_rect()
        self.mask = pygame.mask.from_surface(self.image)
        self.rect.x = x
        self.rect.y = y

    def update(self):
        self.rect.x -= scroll_speed
        if self.rect.right < 0:
            self.kill()


class Cloud(pygame.sprite.Sprite):
    def __init__(self, x, y, scale):
        pygame.sprite.Sprite.__init__(self)
        self.image = pygame.image.load(resource_path("dino_files\\dino_images\\cloud\\0.png")).convert_alpha()
        self.image = pygame.transform.scale(self.image,
                                            (int(self.image.get_width() * scale), int(self.image.get_height() * scale)))
        self.rect = self.image.get_rect()
        self.mask = pygame.mask.from_surface(self.image)
        self.rect.x = x
        self.rect.y = y

    def update(self):
        self.rect.x -= scroll_speed / 4
        if self.rect.right < 0:
            self.kill()


dino_group = pygame.sprite.Group()
cactus_group = pygame.sprite.Group()
pterodactyl_group = pygame.sprite.Group()
terrain_group = pygame.sprite.Group()
cloud_group = pygame.sprite.Group()

restart_button = Button(int(screen_width - restart_image.get_width()) / 2, 70, restart_image)

dino = Dino(1)
dino_group.add(dino)


def spawn_obstacle():
    all_obstacles = cactus_group.sprites() + pterodactyl_group.sprites()
    if all_obstacles:
        all_obstacles = sorted(all_obstacles, key=lambda ob: ob.rect.right)

    if len(all_obstacles) == 0:
        spawn_new_obstacle(2.4 * screen_width, all_obstacles)
    elif len(all_obstacles) < max_obstacles_possible:
        rightmost_x = max(ob.rect.right for ob in all_obstacles)
        spawn_new_obstacle(rightmost_x, all_obstacles)


def spawn_new_obstacle(rightmost_x, all_obstacles):
    global cactus_group_counter
    obstacle_type = random.randint(1, 5)
    if obstacle_type != 1 or (obstacle_type == 1 and score < 400):
        if score >= 400:
            if 400 <= score < 800:
                cactus_type = random.choices([0, 1], weights=[0.4, 0.6])[0]
            elif 800 <= score < 1600:
                cactus_type = random.choices([0, 1], weights=[0.3, 0.7])[0]
            elif score >= 1600:
                cactus_type = random.choices([0, 1], weights=[0.2, 0.8])[0]
                if cactus_type == 0:
                    cactus_type = random.randint(0, 6)
                else:
                    cactus_type = random.randint(7, 12)
        else:
            cactus_type = random.randint(0, 12)

        if random.randint(1, group_frequency) == 1 and cactus_group_counter < cactus_group_max and all_obstacles and isinstance(all_obstacles[-1], Cactus):
            gap = 3
            cactus_group_counter += 1
        else:
            gap = random.randint(current_gap_min, current_gap_max)
            cactus_group_counter = 1

        new_x = rightmost_x + gap
        new_cactus = Cactus(new_x, cactus_type, 0.5)
        cactus_group.add(new_cactus)
    elif obstacle_type == 1:
        gap = random.randint(current_gap_min, current_gap_max)
        new_x = rightmost_x + gap
        new_y = random.randint(50, ground_level - 20)
        new_pterodactyl = Pterodactyl(new_x, new_y, 1)
        pterodactyl_group.add(new_pterodactyl)


def collision():
    for cactus in cactus_group.sprites():
        if dino.rect.colliderect(cactus.rect):
            offset_x = cactus.rect.x - dino.rect.x
            offset_y = cactus.rect.y - dino.rect.y
            if dino.mask.overlap(cactus.mask, (offset_x, offset_y)):
                dino.duck = False
                dino.jump = False
                return True
    for pterodactyl in pterodactyl_group.sprites():
        if dino.rect.colliderect(pterodactyl.rect):
            offset_x = pterodactyl.rect.x - dino.rect.x
            offset_y = pterodactyl.rect.y - dino.rect.y
            if dino.mask.overlap(pterodactyl.mask, (offset_x, offset_y)):
                dino.duck = False
                dino.jump = False
                return True
    return False


def check_terrain_overlap(terrain):
    if any(terrain.mask.overlap(existing_terrain.mask,
                             (terrain.rect.x - existing_terrain.rect.x, terrain.rect.y -
                              existing_terrain.rect.y)) for existing_terrain in terrain_group.sprites()):
        return True
    return False


run = True
while run:

    clock.tick(fps)

    game_over = collision()

    game_difficulty()

    screen.fill(white)

    cloud_group.draw(screen)

    screen.blit(ground, (ground_scroll, ground_level))
    screen.blit(ground, (ground_scroll + screen_width, ground_level))

    if not start:
        draw_text("Press space to play", font2, dark_gray2, 200, 60)

    terrain_group.draw(screen)

    delta_time = clock.get_time()

    if score % 100 == 0 and score != 0 and not score_checkpoint:
        if not point_sound_played:
            point_fx.play()
        point_sound_played = True
        score_checkpoint = True
        checkpoint_score = score
        score_checkpoint_timer = 0
        score_text_timer = 0

    score_timer += delta_time
    if not game_over and start:
        if score_timer >= score_interval:
            score += 1
            score_timer = 0

        if score_checkpoint:
            score_checkpoint_timer += delta_time
            score_text_timer += delta_time

            if score_text_timer >= score_text_interval:
                text_shown = not text_shown
                score_text_timer = 0

            if score_checkpoint_timer >= score_checkpoint_interval:
                point_sound_played = False
                score_checkpoint = False

    if not game_over:
        if len(cloud_group) < max_clouds_possible and clouds_spawned is False:
            for i in range(0, max_clouds_possible):
                a = random.randint(1, 2)
                if a == 1:
                    cloud = Cloud(random.randint(screen_width, 2 * screen_width),
                                random.randint(0, ground_level - 20), 1)
                    if len(cloud_group) == 0 or not any(
                            cloud.mask.overlap(existing_cloud.mask,
                                                (cloud.rect.x - existing_cloud.rect.x,
                                                cloud.rect.y - existing_cloud.rect.y))
                            for existing_cloud in cloud_group.sprites()
                    ):
                        cloud_group.add(cloud)
            clouds_spawned = True

        if len(terrain_group) < max_terrain_possible and terrain_spawned is False:
            for i in range(0, max_terrain_possible):
                a = random.randint(1, 10)
                if a == 1:
                    terrain = Terrain(random.randint(screen_width, screen_width * 2), ground_level, "bump", 1)
                    if len(terrain_group) == 0 or not check_terrain_overlap(terrain):
                        terrain_group.add(terrain)
                elif a == 2:
                    terrain = Terrain(random.randint(screen_width, screen_width * 2), ground_level + 4, "pothole", 1)
                    if len(terrain_group) == 0 or not check_terrain_overlap(terrain):
                        terrain_group.add(terrain)
            terrain_spawned = True

        terrain_group.update()
        cloud_group.update()

    if start:
        cactus_group.draw(screen)
        pterodactyl_group.draw(screen)
    if not game_over:
        if start:
            spawn_obstacle()
        ground_scroll -= scroll_speed
        if abs(ground_scroll) > screen_width:
            ground_scroll = 0
            terrain_spawned = False
        if start:
            cactus_group.update()
            pterodactyl_group.update()
        cloud_scroll -= scroll_speed
        if abs(cloud_scroll) > scroll_speed * screen_width:
            cloud_scroll = 0
            clouds_spawned = False

    dino_group.draw(screen)
    dino_group.update()
    if start:
        dino.do_jump()
        if dino.duck and not dino.in_air:
            dino.update_action(2)

    if score_text_timer >= score_text_interval:
        text_shown = not text_shown

    if game_over:
        screen.blit(game_over_image, (int(screen_width - game_over_image.get_width()) / 2, 40))
        if not death_sound_played:
            die_fx.play()
            death_sound_played = True
        dino.update_action(3)
        if score > high_score:
            high_score = score
            save_high_score(high_score)
        draw_text(f"{score:05}", font, dark_gray1, 530, 15)
        if restart_button.draw(screen) is True:
            restart()

    if not game_over:
        if not score_checkpoint:
            draw_text(f"{score:05}", font, dark_gray1, 530, 15)
        elif score_checkpoint and text_shown:
            draw_text(f"{checkpoint_score:05}", font, dark_gray1, 530, 15)

    draw_text(f"HI {high_score:05}", font, dark_gray2, 420, 15)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            if score > high_score:
                save_high_score(score)
            run = False
            sys.exit()
        if not game_over:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    start = True
                if (event.key == pygame.K_UP or event.key == pygame.K_SPACE) and not dino.in_air and not dino.duck and start:
                    dino.jump = True
                    dino.update_action(0)
                if event.key == pygame.K_DOWN:
                    dino.duck = True
            if event.type == pygame.KEYUP:
                if event.key == pygame.K_UP or event.key == pygame.K_SPACE:
                    dino.jump = False
                if event.key == pygame.K_DOWN:
                    dino.duck = False
        else:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    restart()

    pygame.display.update()


pygame.quit()
