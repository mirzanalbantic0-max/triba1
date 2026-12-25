from itertools import combinations
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
import numpy as np

rows, cols = 9, 9
igrac = 1
brojac = 0
trenutni_potez = []
trouglovi = []
sacuvani_trouglovi = []  
used_points = set()        

GRAY_COLOR = "#5a5d66"
BLOCKED_COLOR = "#2c2f38"  
RED_COLOR = "#ff2a1f"
BLUE_COLOR = "#00008B"
BG_COLOR = "#08090e"
LINE_COLOR = "#f59e0b"

fig, ax = plt.subplots(figsize=(10, 5.5), dpi=150)
fig.canvas.manager.set_window_title("triba")

fig.patch.set_facecolor(BG_COLOR)
ax.set_facecolor(BG_COLOR)

x_coords = np.arange(cols)
y_coords = np.arange(rows)[::-1]
xx, yy = np.meshgrid(x_coords, y_coords)
points_x = xx.ravel()
points_y = yy.ravel()
coords_all = np.column_stack((points_x, points_y))

is_taken = np.zeros(len(points_x), dtype=int)
scatter = ax.scatter(points_x, points_y, s=220, c=GRAY_COLOR, edgecolors="none", zorder=3)

left_x = -1.8
right_x = cols - 1 + 1.8
ax.plot([left_x, left_x], [-0.5, rows - 0.4], color=LINE_COLOR, linewidth=2.5)
ax.plot([right_x, right_x], [-0.5, rows - 0.4], color=LINE_COLOR, linewidth=2.5)

ax.set_xlim(left_x - 0.6, right_x + 0.6)
ax.set_ylim(-0.7, rows - 0.3)
ax.set_aspect("equal")
ax.axis("off")

BASE_MSG = "Levi klik: biraj tačku | Desni klik: poništi u potezu | R: reset"
status_text = ax.text(
    (cols - 1) / 2, -0.55, BASE_MSG, color="#9ca3af", fontsize=8.5, ha="center", va="center"
)

def refresh_colors():
    colors = np.where(
        is_taken == 1, RED_COLOR,
        np.where(is_taken == 2, BLUE_COLOR, GRAY_COLOR)
    )
    for idx in used_points:
        if is_taken[idx] == 0:
            colors[idx] = BLOCKED_COLOR
    scatter.set_color(colors)
    fig.canvas.draw_idle()

def find_nearest_point(event_x, event_y, max_dist=0.38):
    distances = np.hypot(points_x - event_x, points_y - event_y)
    idx = int(np.argmin(distances))
    return idx if distances[idx] <= max_dist else None

# --- NOVO: geometrijska pravila ---
def orient(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

def point_on_segment(p, a, b, eps=1e-9):
    if abs(orient(a, b, p)) > eps:
        return False
    return (
        min(a[0], b[0]) - eps <= p[0] <= max(a[0], b[0]) + eps
        and min(a[1], b[1]) - eps <= p[1] <= max(a[1], b[1]) + eps
    )

def segments_touch_or_cross(a, b, c, d, eps=1e-9):
    o1, o2 = orient(a, b, c), orient(a, b, d)
    o3, o4 = orient(c, d, a), orient(c, d, b)
    if (o1 * o2 < -eps and o3 * o4 < -eps):
        return True
    return (
        point_on_segment(c, a, b, eps)
        or point_on_segment(d, a, b, eps)
        or point_on_segment(a, c, d, eps)
        or point_on_segment(b, c, d, eps)
    )

def trougao_dozvoljen(indeksi):
    if any(i in used_points for i in indeksi):
        return False
    pts = [tuple(coords_all[i]) for i in indeksi]
    if abs(orient(pts[0], pts[1], pts[2])) <= 1e-9:
        return False
    edges_new = [(pts[0], pts[1]), (pts[1], pts[2]), (pts[2], pts[0])]
    for tri in sacuvani_trouglovi:
        edges_old = [(tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])]
        for a, b in edges_new:
            for c, d in edges_old:
                if segments_touch_or_cross(a, b, c, d):
                    return False
    return True

def blokiraj_tacku_na_stranicama(indeksi):
    pts = [tuple(coords_all[i]) for i in indeksi]
    edges = [(pts[0], pts[1]), (pts[1], pts[2]), (pts[2], pts[0])]
    for i in indeksi:
        used_points.add(i)
    for idx, p in enumerate(coords_all):
        pt = tuple(p)
        if any(point_on_segment(pt, a, b) for a, b in edges):
            used_points.add(idx)

def ima_li_poteza():
    slobodne = [i for i in range(len(points_x)) if i not in used_points]
    if len(slobodne) < 3:
        return False
    if len(slobodne) > 24:
        return True  # brzi prag da UI ne blokira na punoj tabli
    return any(trougao_dozvoljen(comb) for comb in combinations(slobodne, 3))

def nacrtaj_trougao(indeksi, igrac_id):
    coords = coords_all[indeksi]
    boja = RED_COLOR if igrac_id == 1 else BLUE_COLOR
    poly = Polygon(coords, closed=True, fill=False, edgecolor=boja, linewidth=2.2, zorder=2)
    ax.add_patch(poly)
    trouglovi.append(poly)
    sacuvani_trouglovi.append(tuple(tuple(p) for p in coords))
    blokiraj_tacku_na_stranicama(indeksi)

def on_click(event):
    global igrac, brojac

    if event.inaxes != ax or event.xdata is None or event.ydata is None:
        return
    idx = find_nearest_point(event.xdata, event.ydata)
    if idx is None:
        return

    if event.button == 1:
        if idx in used_points:
            status_text.set_text("Tačka je već iskorištena ili blokirana stranicom.")
            fig.canvas.draw_idle()
            return
        if is_taken[idx] == 0:
            is_taken[idx] = igrac
            trenutni_potez.append(idx)
            brojac += 1
        elif is_taken[idx] == igrac and idx in trenutni_potez:
            is_taken[idx] = 0
            trenutni_potez.remove(idx)
            brojac = max(0, brojac - 1)
        else:
            return

        if brojac >= 3:
            if trougao_dozvoljen(trenutni_potez):
                nacrtaj_trougao(trenutni_potez, igrac)
                trenutni_potez.clear()
                igrac = 2 if igrac == 1 else 1
                brojac = 0
                if not ima_li_poteza():
                    gubitnik = igrac
                    pobjednik = 2 if gubitnik == 1 else 1
                    status_text.set_text(f"Kraj! Igrač {gubitnik} nema potez — pobjeđuje Igrač {pobjednik}.")
                else:
                    status_text.set_text(f"Na redu je Igrač {igrac}. | {BASE_MSG}")
            else:
                for i in trenutni_potez:
                    is_taken[i] = 0
                trenutni_potez.clear()
                brojac = 0
                status_text.set_text("Neispravan trougao (sječe/dodiruje postojeći). Pokušaj ponovo.")

        refresh_colors()

    elif event.button == 3:
        if idx in trenutni_potez:
            trenutni_potez.remove(idx)
            brojac = max(0, brojac - 1)
            is_taken[idx] = 0
            refresh_colors()

def on_key(event):
    global igrac, brojac
    if event.key in ("r", "R"):
        is_taken[:] = 0
        trenutni_potez.clear()
        used_points.clear()
        sacuvani_trouglovi.clear()
        for poly in trouglovi:
            poly.remove()
        trouglovi.clear()
        igrac = 1
        brojac = 0
        status_text.set_text(BASE_MSG)
        refresh_colors()

fig.canvas.mpl_connect("button_press_event", on_click)
fig.canvas.mpl_connect("key_press_event", on_key)

plt.tight_layout(pad=0.2)
plt.show()