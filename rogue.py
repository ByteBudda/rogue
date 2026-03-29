#!/usr/bin/env python3
"""
⚔️ Rogue — A terminal roguelike game
Procedural dungeons, combat, loot, permadeath.
"""

import curses
import random
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


# ==================== CONSTANTS ====================

MAP_W, MAP_H = 80, 24
MAX_ROOMS = 9
ROOM_MIN, ROOM_MAX = 5, 12
MAX_FLOORS = 20

TILES = {
    'wall': '#',
    'floor': '.',
    'door': '+',
    'stairs': '>',
    'player': '@',
    'empty': ' ',
}

COLORS = {
    'wall': curses.COLOR_WHITE,
    'floor': curses.COLOR_BLACK,
    'player': curses.COLOR_YELLOW,
    'stairs': curses.COLOR_CYAN,
    'goblin': curses.COLOR_GREEN,
    'orc': curses.COLOR_RED,
    'dragon': curses.COLOR_MAGENTA,
    'potion': curses.COLOR_RED,
    'scroll': curses.COLOR_YELLOW,
    'weapon': curses.COLOR_CYAN,
    'armor': curses.COLOR_WHITE,
    'gold': curses.COLOR_YELLOW,
    'message': curses.COLOR_GREEN,
    'status': curses.COLOR_CYAN,
    'hp_good': curses.COLOR_GREEN,
    'hp_mid': curses.COLOR_YELLOW,
    'hp_low': curses.COLOR_RED,
}


# ==================== DATA ====================

class ItemType(Enum):
    POTION = "potion"
    SCROLL = "scroll"
    WEAPON = "weapon"
    ARMOR = "armor"
    GOLD = "gold"


@dataclass
class Item:
    name: str
    type: ItemType
    value: int = 0  # damage for weapons, defense for armor, heal for potions
    glyph: str = "!"
    color: str = "potion"
    identified: bool = False


@dataclass
class Monster:
    name: str
    glyph: str
    color: str
    hp: int
    max_hp: int
    attack: int
    defense: int
    xp: int
    x: int = 0
    y: int = 0
    alive: bool = True


@dataclass
class Player:
    x: int = 0
    y: int = 0
    hp: int = 30
    max_hp: int = 30
    attack: int = 5
    defense: int = 2
    level: int = 1
    xp: int = 0
    xp_next: int = 20
    gold: int = 0
    weapon: Optional[Item] = None
    armor: Optional[Item] = None
    inventory: list = field(default_factory=list)


# ==================== GENERATION ====================

MONSTER_TEMPLATES = [
    ("Rat", "r", "goblin", 5, 2, 0, 3),
    ("Goblin", "g", "goblin", 10, 3, 1, 5),
    ("Orc", "o", "orc", 20, 5, 3, 10),
    ("Troll", "T", "orc", 35, 8, 5, 20),
    ("Dragon", "D", "dragon", 60, 12, 8, 50),
    ("Skeleton", "s", "goblin", 8, 3, 1, 4),
    ("Bat", "b", "goblin", 3, 2, 0, 2),
    ("Zombie", "Z", "orc", 25, 6, 2, 12),
    ("Demon", "&", "dragon", 45, 10, 6, 30),
]

ITEM_TEMPLATES = {
    ItemType.POTION: [
        ("Health Potion", 10),
        ("Greater Health Potion", 25),
        ("Potion of Healing", 50),
    ],
    ItemType.SCROLL: [
        ("Scroll of Fireball", 15),
        ("Scroll of Lightning", 20),
        ("Scroll of Teleport", 0),
        ("Scroll of Mapping", 0),
    ],
    ItemType.WEAPON: [
        ("Dagger", 3),
        ("Short Sword", 5),
        ("Long Sword", 8),
        ("Battle Axe", 10),
        ("Magic Sword", 15),
    ],
    ItemType.ARMOR: [
        ("Leather Armor", 2),
        ("Chain Mail", 4),
        ("Plate Armor", 6),
        ("Magic Armor", 10),
    ],
}

WEAPON_GLYPHS = {ItemType.WEAPON: "/", ItemType.ARMOR: "[", ItemType.POTION: "!", ItemType.SCROLL: "?", ItemType.GOLD: "$"}
WEAPON_COLORS = {ItemType.WEAPON: "weapon", ItemType.ARMOR: "armor", ItemType.POTION: "potion", ItemType.SCROLL: "scroll", ItemType.GOLD: "gold"}


def generate_dungeon(floor: int):
    """Generate a dungeon floor with rooms, corridors, monsters, items."""
    tiles = [['#' for _ in range(MAP_W)] for _ in range(MAP_H)]
    rooms = []
    monsters = []
    items = []

    for _ in range(MAX_ROOMS * 3):
        if len(rooms) >= MAX_ROOMS:
            break
        w = random.randint(ROOM_MIN, ROOM_MAX)
        h = random.randint(ROOM_MIN // 2, ROOM_MAX // 2)
        x = random.randint(1, MAP_W - w - 2)
        y = random.randint(1, MAP_H - h - 2)

        # Check overlap
        overlap = False
        for rx, ry, rw, rh in rooms:
            if x < rx + rw + 1 and x + w + 1 > rx and y < ry + rh + 1 and y + h + 1 > ry:
                overlap = True
                break
        if overlap:
            continue

        # Carve room
        for dy in range(h):
            for dx in range(w):
                tiles[y + dy][x + dx] = '.'
        rooms.append((x, y, w, h))

        # Connect to previous room
        if len(rooms) > 1:
            px, py, pw, ph = rooms[-2]
            cx1, cy1 = x + w // 2, y + h // 2
            cx2, cy2 = px + pw // 2, py + ph // 2

            if random.random() < 0.5:
                _carve_h(tiles, cx2, cx1, cy2)
                _carve_v(tiles, cy2, cy1, cx1)
            else:
                _carve_v(tiles, cy2, cy1, cx2)
                _carve_h(tiles, cx2, cx1, cy1)

    if not rooms:
        return tiles, [], [], (1, 1)

    # Player start in first room
    sx, sy, sw, sh = rooms[0]
    start = (sx + sw // 2, sy + sh // 2)

    # Stairs in last room
    lx, ly, lw, lh = rooms[-1]
    tiles[ly + lh // 2][lx + lw // 2] = '>'

    # Spawn monsters in rooms (not first or last)
    for room in rooms[1:-1]:
        rx, ry, rw, rh = room
        count = random.randint(0, 2 + floor // 3)
        for _ in range(count):
            mx = random.randint(rx + 1, rx + rw - 2)
            my = random.randint(ry + 1, ry + rh - 2)
            if tiles[my][mx] == '.':
                template = _pick_monster(floor)
                monsters.append(Monster(
                    name=template[0], glyph=template[1], color=template[2],
                    hp=template[3] + floor, max_hp=template[3] + floor,
                    attack=template[4] + floor // 2, defense=template[5] + floor // 3,
                    xp=template[6], x=mx, y=my
                ))

    # Spawn items
    for room in rooms:
        if random.random() < 0.5:
            rx, ry, rw, rh = room
            ix = random.randint(rx + 1, rx + rw - 2)
            iy = random.randint(ry + 1, ry + rh - 2)
            if tiles[iy][ix] == '.':
                items.append(_generate_item(floor, ix, iy))

    return tiles, monsters, items, start


def _carve_h(tiles, x1, x2, y):
    for x in range(min(x1, x2), max(x1, x2) + 1):
        if 0 < y < MAP_H - 1 and 0 < x < MAP_W - 1:
            if tiles[y][x] == '#':
                tiles[y][x] = '.'

def _carve_v(tiles, y1, y2, x):
    for y in range(min(y1, y2), max(y1, y2) + 1):
        if 0 < y < MAP_H - 1 and 0 < x < MAP_W - 1:
            if tiles[y][x] == '#':
                tiles[y][x] = '.'

def _pick_monster(floor):
    max_idx = min(len(MONSTER_TEMPLATES), 3 + floor // 2)
    return MONSTER_TEMPLATES[random.randint(0, max_idx - 1)]

def _generate_item(floor, x, y):
    itype = random.choice(list(ItemType))
    if itype == ItemType.GOLD:
        return Item(name=f"{random.randint(5, 20) * floor} Gold", type=ItemType.GOLD,
                    value=random.randint(5, 20) * floor, glyph="$", color="gold")
    templates = ITEM_TEMPLATES[itype]
    t = templates[random.randint(0, min(len(templates) - 1, floor // 3))]
    return Item(name=t[0], type=itype, value=t[1],
                glyph=WEAPON_GLYPHS[itype], color=WEAPON_COLORS[itype],
                x=x if 'x' in dir() else 0, y=y if 'y' in dir() else 0)


# ==================== GAME ====================

class Game:
    def __init__(self, stdscr):
        self.stdscr = stdscr
        self.player = Player()
        self.floor = 1
        self.tiles = []
        self.monsters = []
        self.items = []
        self.messages = []
        self.game_over = False
        self.turn = 0
        self.visible = set()
        self.explored = set()

        # Init colors
        curses.start_color()
        curses.use_default_colors()
        color_map = {}
        for i, (name, color) in enumerate(COLORS.items(), 1):
            if color not in color_map:
                try:
                    curses.init_pair(i, color, -1)
                    color_map[color] = i
                except:
                    pass
        self.color_ids = {name: i for i, (name, color) in enumerate(COLORS.items(), 1)}

        self._new_floor()

    def _msg(self, text):
        self.messages.append(text)
        if len(self.messages) > 50:
            self.messages.pop(0)

    def _new_floor(self):
        self.tiles, self.monsters, items_raw, start = generate_dungeon(self.floor)
        self.player.x, self.player.y = start
        self.items = []
        for item in items_raw:
            item.x = item.x if hasattr(item, 'x') else 0
            item.y = item.y if hasattr(item, 'y') else 0
            self.items.append(item)
        self.visible = set()
        self.explored = set()
        self._compute_fov()
        self._msg(f"--- Floor {self.floor} ---")

    def _compute_fov(self):
        """Simple raycasting FOV."""
        self.visible = set()
        cx, cy = self.player.x, self.player.y
        radius = 8
        for angle in range(360):
            rad = math.radians(angle)
            dx = math.cos(rad)
            dy = math.sin(rad)
            x, y = float(cx), float(cy)
            for _ in range(radius):
                x += dx
                y += dy
                ix, iy = int(x), int(y)
                if ix < 0 or ix >= MAP_W or iy < 0 or iy >= MAP_H:
                    break
                self.visible.add((ix, iy))
                self.explored.add((ix, iy))
                if self.tiles[iy][ix] == '#':
                    break

    def _get_total_attack(self):
        a = self.player.attack
        if self.player.weapon:
            a += self.player.weapon.value
        return a

    def _get_total_defense(self):
        d = self.player.defense
        if self.player.armor:
            d += self.player.armor.value
        return d

    def _move_player(self, dx, dy):
        nx, ny = self.player.x + dx, self.player.y + dy
        if nx < 0 or nx >= MAP_W or ny < 0 or ny >= MAP_H:
            return
        if self.tiles[ny][nx] == '#':
            return

        # Check monster
        for m in self.monsters:
            if m.alive and m.x == nx and m.y == ny:
                self._attack_monster(m)
                return

        self.player.x = nx
        self.player.y = ny
        self._compute_fov()

        # Check stairs
        if self.tiles[ny][nx] == '>':
            self.floor += 1
            if self.floor > MAX_FLOORS:
                self._msg("🏆 YOU WIN! You escaped the dungeon!")
                self.game_over = True
                return
            self._new_floor()
            return

        # Auto-pickup gold
        for item in list(self.items):
            if item.x == nx and item.y == ny and item.type == ItemType.GOLD:
                self.player.gold += item.value
                self._msg(f"Picked up {item.name}!")
                self.items.remove(item)

    def _attack_monster(self, m):
        dmg = max(1, self._get_total_attack() - m.defense + random.randint(-2, 2))
        m.hp -= dmg
        self._msg(f"You hit {m.name} for {dmg} damage!")
        if m.hp <= 0:
            m.alive = False
            self.player.xp += m.xp
            self._msg(f"{m.name} dies! (+{m.xp} XP)")
            self._check_levelup()
        else:
            # Monster attacks back
            mdmg = max(1, m.attack - self._get_total_defense() + random.randint(-1, 1))
            self.player.hp -= mdmg
            self._msg(f"{m.name} hits you for {mdmg}!")
            if self.player.hp <= 0:
                self.player.hp = 0
                self._msg("💀 YOU DIED!")
                self.game_over = True

    def _check_levelup(self):
        while self.player.xp >= self.player.xp_next:
            self.player.xp -= self.player.xp_next
            self.player.level += 1
            self.player.xp_next = int(self.player.xp_next * 1.5)
            self.player.max_hp += 5
            self.player.hp = min(self.player.hp + 10, self.player.max_hp)
            self.player.attack += 1
            self.player.defense += 1
            self._msg(f"⬆ Level up! You are now level {self.player.level}!")

    def _monster_turn(self):
        for m in self.monsters:
            if not m.alive:
                continue
            # Simple chase AI
            dx = self.player.x - m.x
            dy = self.player.y - m.y
            dist = abs(dx) + abs(dy)
            if dist > 10:
                continue
            if dist == 1:
                # Attack
                mdmg = max(1, m.attack - self._get_total_defense() + random.randint(-1, 1))
                self.player.hp -= mdmg
                self._msg(f"{m.name} hits you for {mdmg}!")
                if self.player.hp <= 0:
                    self.player.hp = 0
                    self._msg("💀 YOU DIED!")
                    self.game_over = True
            elif dist < 8:
                # Move towards player
                nx = m.x + (1 if dx > 0 else -1 if dx < 0 else 0)
                ny = m.y + (1 if dy > 0 else -1 if dy < 0 else 0)
                if 0 <= nx < MAP_W and 0 <= ny < MAP_H:
                    if self.tiles[ny][nx] != '#':
                        # Check not occupied by another monster
                        occupied = any(o.alive and o.x == nx and o.y == ny for o in self.monsters)
                        if not occupied and not (nx == self.player.x and ny == self.player.y):
                            m.x, m.y = nx, ny

    def _pickup(self):
        for item in list(self.items):
            if item.x == self.player.x and item.y == self.player.y:
                if item.type == ItemType.GOLD:
                    self.player.gold += item.value
                    self._msg(f"Picked up {item.name}!")
                else:
                    self.player.inventory.append(item)
                    self._msg(f"Picked up {item.name}!")
                self.items.remove(item)
                return
        self._msg("Nothing to pick up here.")

    def _use_item(self, item: Item):
        if item.type == ItemType.POTION:
            heal = item.value
            self.player.hp = min(self.player.hp + heal, self.player.max_hp)
            self._msg(f"You drink {item.name}. Healed {heal} HP!")
            self.player.inventory.remove(item)
        elif item.type == ItemType.SCROLL:
            if "Fireball" in item.name:
                dmg = item.value
                for m in self.monsters:
                    if m.alive and abs(m.x - self.player.x) + abs(m.y - self.player.y) <= 3:
                        m.hp -= dmg
                        self._msg(f"Fireball hits {m.name} for {dmg}!")
                        if m.hp <= 0:
                            m.alive = False
                            self.player.xp += m.xp
                            self._msg(f"{m.name} dies!")
            elif "Mapping" in item.name:
                for y in range(MAP_H):
                    for x in range(MAP_W):
                        self.explored.add((x, y))
                self._msg("The dungeon map is revealed!")
            elif "Teleport" in item.name:
                floor_tiles = [(x, y) for y in range(MAP_H) for x in range(MAP_W) if self.tiles[y][x] == '.']
                if floor_tiles:
                    tx, ty = random.choice(floor_tiles)
                    self.player.x, self.player.y = tx, ty
                    self._compute_fov()
                    self._msg("You teleport away!")
            self.player.inventory.remove(item)
        elif item.type == ItemType.WEAPON:
            if self.player.weapon:
                self.player.inventory.append(self.player.weapon)
            self.player.weapon = item
            self.player.inventory.remove(item)
            self._msg(f"Wielding {item.name} (+{item.value} attack)")
        elif item.type == ItemType.ARMOR:
            if self.player.armor:
                self.player.inventory.append(self.player.armor)
            self.player.armor = item
            self.player.inventory.remove(item)
            self._msg(f"Wearing {item.name} (+{item.value} defense)")

    # ==================== RENDER ====================

    def _color(self, name):
        cid = self.color_ids.get(name, 1)
        return curses.color_pair(cid)

    def render(self):
        self.stdscr.erase()

        # Draw map
        for y in range(MAP_H):
            for x in range(MAP_W):
                if (x, y) not in self.explored:
                    continue
                in_vis = (x, y) in self.visible
                ch = self.tiles[y][x]
                attr = 0

                if ch == '#':
                    attr = self._color('wall') | (curses.A_BOLD if in_vis else curses.A_DIM)
                elif ch == '>':
                    attr = self._color('stairs') | curses.A_BOLD

                if ch != ' ' and (in_vis or ch == '#'):
                    try:
                        self.stdscr.addch(y, x, ch, attr)
                    except:
                        pass

        # Draw items (visible only)
        for item in self.items:
            if (item.x, item.y) in self.visible:
                attr = self._color(item.color) | curses.A_BOLD
                try:
                    self.stdscr.addch(item.y, item.x, item.glyph, attr)
                except:
                    pass

        # Draw monsters (visible only)
        for m in self.monsters:
            if m.alive and (m.x, m.y) in self.visible:
                attr = self._color(m.color) | curses.A_BOLD
                try:
                    self.stdscr.addch(m.y, m.x, m.glyph, attr)
                except:
                    pass

        # Draw player
        attr = self._color('player') | curses.A_BOLD
        try:
            self.stdscr.addch(self.player.y, self.player.x, '@', attr)
        except:
            pass

        # Status bar
        p = self.player
        hp_color = 'hp_good' if p.hp > p.max_hp * 0.6 else 'hp_mid' if p.hp > p.max_hp * 0.3 else 'hp_low'
        status = (f" HP:{p.hp}/{p.max_hp} | ATK:{self._get_total_attack()} DEF:{self._get_total_defense()} "
                  f"| LVL:{p.level} XP:{p.xp}/{p.xp_next} | FL:{self.floor} "
                  f"| Gold:{p.gold} | Turn:{self.turn}")
        if p.weapon:
            status += f" | {p.weapon.name}"
        if p.armor:
            status += f" | {p.armor.name}"

        try:
            self.stdscr.addstr(MAP_H, 0, status[:MAP_W], self._color(hp_color) | curses.A_BOLD)
        except:
            pass

        # Messages (last 3)
        for i, msg in enumerate(self.messages[-3:]):
            try:
                self.stdscr.addstr(MAP_H + 1 + i, 0, f" {msg}"[:MAP_W], self._color('message'))
            except:
                pass

        # Minimap
        mm_x, mm_y = MAP_W + 2, 0
        for my in range(0, MAP_H, 3):
            for mx in range(0, MAP_W, 4):
                if (mx, my) in self.explored:
                    ch = self.tiles[my][mx]
                    if ch == '#':
                        try:
                            self.stdscr.addch(mm_y + my // 3, mm_x + mx // 4, '░', curses.A_DIM)
                        except:
                            pass
                    elif ch == '.':
                        try:
                            self.stdscr.addch(mm_y + my // 3, mm_x + mx // 4, ' ', 0)
                        except:
                            pass
                    elif ch == '>':
                        try:
                            self.stdscr.addch(mm_y + my // 3, mm_x + mx // 4, '>', self._color('stairs'))
                        except:
                            pass

        # Player on minimap
        pmm_x = mm_x + self.player.x // 4
        pmm_y = mm_y + self.player.y // 3
        try:
            self.stdscr.addch(pmm_y, pmm_x, '@', self._color('player') | curses.A_BOLD)
        except:
            pass

        self.stdscr.refresh()

    def render_inventory(self):
        """Show inventory overlay."""
        h = min(len(self.player.inventory) + 8, MAP_H)
        w = 50
        start_y = (MAP_H - h) // 2
        start_x = (MAP_W - w) // 2

        win = curses.newwin(h, w, start_y, start_x)
        win.border()
        win.addstr(1, 2, "=== INVENTORY ===", curses.A_BOLD)

        if not self.player.inventory:
            win.addstr(3, 2, "Empty!")
        else:
            for i, item in enumerate(self.player.inventory[:h - 6]):
                prefix = chr(ord('a') + i)
                desc = f"{prefix}) {item.glyph} {item.name}"
                if item.type == ItemType.WEAPON:
                    desc += f" (+{item.value} ATK)"
                elif item.type == ItemType.ARMOR:
                    desc += f" (+{item.value} DEF)"
                elif item.type == ItemType.POTION:
                    desc += f" (heals {item.value})"
                elif item.type == ItemType.SCROLL:
                    desc += f" ({item.value} dmg)"
                try:
                    win.addstr(3 + i, 2, desc[:w - 4])
                except:
                    pass

        win.addstr(h - 2, 2, "ESC to close | letter to use")
        win.refresh()

        # Wait for key
        while True:
            key = win.getch()
            if key == 27:  # Esc
                break
            elif ord('a') <= key <= ord('z'):
                idx = key - ord('a')
                if idx < len(self.player.inventory):
                    self._use_item(self.player.inventory[idx])
                    break

        del win

    # ==================== MAIN LOOP ====================

    def run(self):
        self.stdscr.nodelay(False)
        self.stdscr.keypad(True)
        curses.curs_set(0)

        self._msg("Welcome to the dungeon! Find the stairs (>) to descend.")
        self._msg("Use WASD to move, I for inventory, G to pick up.")

        while not self.game_over:
            self.render()
            key = self.stdscr.getch()

            moved = False
            if key in (ord('w'), ord('k'), curses.KEY_UP):
                self._move_player(0, -1); moved = True
            elif key in (ord('s'), ord('j'), curses.KEY_DOWN):
                self._move_player(0, 1); moved = True
            elif key in (ord('a'), ord('h'), curses.KEY_LEFT):
                self._move_player(-1, 0); moved = True
            elif key in (ord('d'), ord('l'), curses.KEY_RIGHT):
                self._move_player(1, 0); moved = True
            elif key == ord('.'):
                moved = True  # Wait
            elif key == ord('g'):
                self._pickup()
            elif key == ord('i'):
                self.render_inventory()
            elif key == ord('Q'):
                self._msg("Quitter!")
                self.game_over = True

            if moved:
                self.turn += 1
                self._monster_turn()

        # Game over screen
        self.render()
        p = self.player
        go_msg = f"{'GAME OVER' if p.hp <= 0 else 'VICTORY'} | Level {p.level} | Floor {self.floor} | Gold {p.gold} | Turns {self.turn}"
        try:
            self.stdscr.addstr(MAP_H + 5, 0, go_msg, curses.A_BOLD | self._color('player'))
            self.stdscr.addstr(MAP_H + 6, 0, "Press any key to exit...")
        except:
            pass
        self.stdscr.nodelay(False)
        self.stdscr.getch()


def main(stdscr):
    random.seed()
    game = Game(stdscr)
    game.run()


if __name__ == "__main__":
    curses.wrapper(main)
