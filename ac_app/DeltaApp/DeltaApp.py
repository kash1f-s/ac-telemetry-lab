import ac
import acsys
import bisect       # finds where a number would fit in a sorted list
import math

label = 0
window = 0
background = 0
delta = 0
lap_label = 0
best_label = 0
last_label = 0
rings = []        # 61 ring images: 0/60 to 60/60 of a lap
ref_pos = []      # reference lap: positions
ref_t = []        # reference lap: times in seconds


def load_ref():
    """Read ref_lap.csv (position,time_ms per line) into the two lists."""
    with open("apps/python/DeltaApp/ref_lap.csv") as f:
        for line in f:
            p, t = line.split(",")
            ref_pos.append(float(p))
            ref_t.append(float(t) / 1000)


def interp(p):
    """Reference lap time at position p, like np.interp but by hand."""
    i = bisect.bisect_left(ref_pos, p)
    i = min(max(i, 1), len(ref_pos) - 1)     # stay inside the list at either end
    p0, p1 = ref_pos[i-1], ref_pos[i]
    t0, t1 = ref_t[i-1], ref_t[i]
    fraction = (p-p0)/(p1-p0)
    t = t0 + fraction*(t1-t0)
    return t

def fmt(ms):
    if ms <= 0:
        return "-:--.---"
    s = ms / 1000
    return "{}:{:06.3f}".format(int(s // 60), s % 60)

def acMain(ac_version):
    global label, window, background, lap_label, best_label, last_label
    load_ref()
    window = ac.newApp("DeltaApp")
    ac.setSize(window, 380, 130)
    ac.setTitle(window, "")                     # no title text
    ac.setIconPosition(window, 0, -10000)       # move the app icon off_screen
    ac.drawBorder(window, 0)                    # no border
    ac.setBackgroundOpacity(window, 1)          # background image fully visible
    ac.setBackgroundTexture(window, "apps/python/DeltaApp/background.png")
    ac.addRenderCallback(window, on_render)
    for n in range(61):
        rings.append(ac.newTexture("apps/python/DeltaApp/rings/ring_{:02d}.png".format(n)))

    label = ac.addLabel(window, "--")
    ac.setPosition(label, 153, 26)
    ac.setSize(label, 180, 40)
    ac.setFontAlignment(label, "center")        # centre text in label
    ac.setFontSize(label, 32)

    lap_label = ac.addLabel(window, "--")
    ac.setPosition(lap_label, 32, 44)
    ac.setSize(lap_label, 60, 40)
    ac.setFontAlignment(lap_label, "center")        
    ac.setFontSize(lap_label, 34)
    ac.setFontColor(lap_label, 0.08, 0.08, 0.09, 1)

    best_label = ac.addLabel(window, "--")
    ac.setPosition(best_label, 180, 102)
    ac.setSize(best_label, 70, 20)        
    ac.setFontSize(best_label, 12)
    ac.setFontColor(best_label, 0.92, 0.92, 0.92, 1)

    last_label = ac.addLabel(window, "--")
    ac.setPosition(last_label, 290, 102)
    ac.setSize(last_label, 70, 20)        
    ac.setFontSize(last_label, 12)
    ac.setFontColor(last_label, 0.92, 0.92, 0.92, 1)
    
    return "DeltaApp"

def on_render(deltaT):
    length = min(abs(delta), 1.0) * 98
    if delta > 0:
        ac.glColor4f(0.94, 0.27, 0.27, 1)                        
        ac.glQuad(243, 77, length, 5)   
    else:
        ac.glColor4f(0.24, 0.92, 0.47, 1)                        
        ac.glQuad(243-length, 77, length, 5)

    draw_ring(ac.getCarState(0, acsys.CS.NormalizedSplinePosition))   # lap progress ring

def draw_ring(progress):
    """Teal lap-progress ring: show the pre-drawn image for this fraction of the lap."""
    n = int(max(0.0, min(progress, 1.0)) * 60)     # 0 to 60
    ac.glColor4f(1, 1, 1, 1)                       # draw the image in its own colours
    ac.glQuadTextured(14, 14, 96, 96, rings[n])    # 96x96 box centred on the badge (62, 62)


def acUpdate(deltaT):
    global delta
    ac.setBackgroundOpacity(window, 0)
    pos = ac.getCarState(0, acsys.CS.NormalizedSplinePosition)   # track position, 0 to 1
    t_now = ac.getCarState(0, acsys.CS.LapTime) / 1000      # current lap time, seconds
    t_ref = interp(pos)           
    delta = t_now - t_ref
    if delta > 0:
        ac.setFontColor(label, 0.94, 0.27, 0.27, 1)
    else:
        ac.setFontColor(label, 0.24, 0.92, 0.47, 1)
    ac.setText(label, "{:+.2f}".format(delta))
    lap = ac.getCarState(0, acsys.CS.LapCount) + 1     # laps completed + 1 = the lap you're on
    best = ac.getCarState(0, acsys.CS.BestLap)         # milliseconds (0 if none yet)
    last = ac.getCarState(0, acsys.CS.LastLap)         # milliseconds
    ac.setText(lap_label, str(lap))
    ac.setText(best_label, fmt(best))
    ac.setText(last_label, fmt(last))