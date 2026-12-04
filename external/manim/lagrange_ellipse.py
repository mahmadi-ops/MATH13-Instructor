"""The extrema of f(x,y) = xy on an ellipse, by Lagrange multipliers.

This is the moving picture for example-lagrange-ellipse: maximize and minimize
f(x,y) = xy subject to x^2/8 + y^2/2 = 1.  It is built on the plan of
lagrange_circle_extrema.py, the video of example-lagrange-circle, and of
lagrange_hyperbola.py, so that the three can be watched as a set.

Renders to assets/videos/lagrange_ellipse_extrema_manim.mp4:

    manim -qh --disable_caching -o lagrange_ellipse_extrema_manim \
        assets/manim/lagrange_ellipse.py EllipseExtrema

The layout is that of the circle video: the formulas in the top left, a flat
inset of the constraint ellipse below them, and the three-dimensional picture
on the right -- the saddle z = xy standing over the xy-plane, which carries
the ellipse, the level curves and the gradient arrows, with dashed lines
joining the four extremal points of the blue curve to their feet on that
plane.  The values of f sit along the bottom.

The video runs in five acts:

1. the graph of f, the saddle z = xy: above the xy-plane over the first and
   third quadrants, below it over the second and fourth;
2. the constraint ellipse on the xy-plane, lifted to the light blue curve on
   the saddle -- the values f actually takes, which rise and fall twice on
   the way round, and whose highest and lowest points we are after;
3. the level curves of f, the hyperbolas xy = c, moving away from the axes:
   for c > 0 the last to touch the ellipse is xy = 2, at (2,1) and (-2,-1),
   the maximum; for c < 0 the last is xy = -2, at (-2,1) and (2,-1), the
   minimum;
4. a point running round the ellipse carrying grad f and grad g, in the
   picture and in the inset at once: at a general point they point different
   ways, and at the four extremal points they line up, the same way at the
   maxima (lambda = 2) and opposite ways at the minima (lambda = -2);
5. all four gradient pairs together, and a slow turn to close.

Design notes:

* Colours are the book's manim palette, as in the circle video and in the
  still figure this animates (prefigure-lagrange-ellipse): everything about
  the constraint g is GREEN, the saddle, the level curves of f and grad f are
  RED, the curve above the ellipse is light blue (BLUE_B), and the four
  extremal points are YELLOW.

* The construction.  The ellipse is traced as (2 sqrt 2 cos t, sqrt 2 sin t),
  so along it f = 4 sin t cos t = 2 sin 2t, which is 2 at t = pi/4 and 5pi/4
  and -2 at t = 3pi/4 and 7pi/4.  The saddle is drawn over an elliptical disc
  a little larger than the constraint ellipse, in four pieces, one over each
  quadrant: the two that lie above the xy-plane are drawn brighter than the
  two below, which is what lets the picture be read as a saddle.

* The gradient arrows are drawn at 0.6 times their true length, flat in the
  xy-plane, so grad f is visibly twice as long as grad g at the four extremal
  points.  Each arrow is set a hair to one side of the point, so that both
  are seen where they line up.

* The camera.  phi = 66 degrees; theta = -70 degrees looks from the side of
  the negative y axis, a little to the right, so the long axis of the ellipse
  runs across the screen and all four lobes of the saddle are seen.  A far
  focal distance makes the projection all but orthographic.

* The inset is built from flat mobjects fixed in the frame, driven by the
  same trackers as the three-dimensional picture.
"""

import os

from manim import *
import numpy as np

# For layout work only: STOP_AFTER=3 ends the scene after act three, so that
# `manim -s` saves that moment as a still.
STOP_AFTER = int(os.environ.get("STOP_AFTER", "99"))

# ---- the construction -------------------------------------------------------
S2 = np.sqrt(2.0)
EA, EB = 2.0 * S2, S2                   # the ellipse x^2/8 + y^2/2 = 1
XM, YM = 3.4, 2.4                       # the half-widths of the drawn xy-plane
Z_MAX = 3.4
R_SURF = 1.22                           # the saddle is drawn over the ellipse
                                        # scaled by this factor
C_MAX = 2.0                             # the extreme values are 2 and -2
MAX_PTS = [np.array([2.0, 1.0]), np.array([-2.0, -1.0])]
MIN_PTS = [np.array([-2.0, 1.0]), np.array([2.0, -1.0])]
T_MAX = [0.25 * PI, 1.25 * PI]          # their parameters on the ellipse
T_MIN = [0.75 * PI, 1.75 * PI]


def f(x, y):
    return x * y


def gradf(x, y):
    return np.array([y, x])


def gradg(x, y):
    return np.array([x / 4.0, y])


def on_ellipse(t):
    return np.array([EA * np.cos(t), EB * np.sin(t)])


XY_SCALE = 0.80                         # picture units per data unit, in x, y
X_LEN, Y_LEN, Z_LEN = 2 * XM * XY_SCALE, 2 * YM * XY_SCALE, 4.2

CON = GREEN                             # the constraint g, and grad g
LEV = RED                               # the saddle, its level curves, grad f
CURVE = BLUE_B                          # the curve above the ellipse
EXTREME = YELLOW                        # the four constrained extrema

KG = 0.60                               # gradient arrows, relative to true size
HEAD_LEN, HEAD_HALF = 0.28, 0.12        # their heads, in data units
SIDE = 0.07                             # the hair's breadth by which each
                                        # arrow is set to one side

# ---- where things sit on the screen -----------------------------------------
PHI, THETA = 66 * DEGREES, -70 * DEGREES
# screen right and screen up, expressed in world coordinates, so the three
# dimensional construction can be pushed to the right of the frame
SR = np.array([-np.sin(THETA), np.cos(THETA), 0.0])
SU = np.array([-np.cos(PHI) * np.cos(THETA), -np.cos(PHI) * np.sin(THETA),
               np.sin(PHI)])
PLOT_AT = (2.50, 0.20)                  # where the origin should land

IS_ = 0.44                              # inset units per data unit
IC = np.array([-5.05, -1.25, 0.0])      # the centre of the inset


class EllipseExtrema(ThreeDScene):
    def construct(self):
        ax = ThreeDAxes(
            x_range=[-XM, XM, 1], y_range=[-YM, YM, 1],
            z_range=[-Z_MAX, Z_MAX, 1],
            x_length=X_LEN, y_length=Y_LEN, z_length=Z_LEN,
            axis_config={"stroke_width": 2, "include_ticks": False,
                         "stroke_opacity": 0.5},
        )
        ax.shift(ORIGIN - ax.c2p(0, 0, 0))
        ax.shift(SR * PLOT_AT[0] + SU * PLOT_AT[1])

        def p3(x, y, z=0.0):
            return ax.c2p(x, y, z)

        names = VGroup(
            MathTex("x", font_size=32).move_to(p3(XM + 0.45, 0, 0)),
            MathTex("y", font_size=32).move_to(p3(0, YM + 0.55, 0)),
            MathTex("z", font_size=32).move_to(p3(0, 0, Z_MAX + 0.65)),
        )
        self.add_fixed_orientation_mobjects(*names)

        def fixed(m):
            """Pin a flat mobject to the frame, and hold it back until it is
            faded in."""
            self.add_fixed_in_frame_mobjects(m)
            self.remove(m)
            return m

        # ---- the xy-plane the construction stands on --------------------------
        floor = Polygon(
            p3(-XM, -YM), p3(XM, -YM), p3(XM, YM), p3(-XM, YM),
            stroke_width=1.5, stroke_color=GREY_D,
            fill_color=GREY_E, fill_opacity=0.35,
        )

        # ---- the saddle, in four pieces ----------------------------------------
        def saddle_pt(r, v):
            x, y = r * EA * np.cos(v), r * EB * np.sin(v)
            return p3(x, y, f(x, y))

        def lobe(k):
            piece = Surface(saddle_pt, u_range=[0.0, R_SURF],
                            v_range=[k * PI / 2, (k + 1) * PI / 2],
                            resolution=(6, 9), stroke_width=1.0)
            if k % 2 == 0:              # over the first and third quadrants
                piece.set_style(fill_color=RED_E, fill_opacity=0.30,
                                stroke_color=RED_C, stroke_opacity=0.55)
            else:                       # over the second and fourth
                piece.set_style(fill_color=RED_E, fill_opacity=0.12,
                                stroke_color=RED_C, stroke_opacity=0.30)
            return piece

        surf = VGroup(lobe(1), lobe(3), lobe(0), lobe(2))

        # ---- the constraint ellipse, and the curve it lifts to ------------------
        gellipse = DashedVMobject(
            ParametricFunction(lambda t: p3(*on_ellipse(t), 0.0),
                               t_range=[0, TAU]),
            num_dashes=64, dashed_ratio=0.55)
        gellipse.set_stroke(CON, 4.5)

        def lifted(t):
            x, y = on_ellipse(t)
            return p3(x, y, f(x, y))

        curve = ParametricFunction(lifted, t_range=[0, TAU],
                                   color=CURVE, stroke_width=6)

        # ---- the four extrema --------------------------------------------------
        def extreme(pt):
            x, y = pt
            return VGroup(
                Dot3D(p3(x, y, 0.0), radius=0.055, color=EXTREME),
                DashedLine(p3(x, y, 0.0), p3(x, y, f(x, y)),
                           color=EXTREME, stroke_width=2, dash_length=0.07),
                Dot3D(p3(x, y, f(x, y)), radius=0.085, color=EXTREME))

        maxima = VGroup(*[extreme(q) for q in MAX_PTS])
        minima = VGroup(*[extreme(q) for q in MIN_PTS])

        # ---- the level curves of f, moving away from the axes -------------------
        kt = ValueTracker(0.25)

        def hyp_pts(c, n=40):
            """The two branches of xy = c inside the drawn xy-plane."""
            a = abs(c)
            xs = np.geomspace(a / YM, XM, n)
            s = 1.0 if c > 0 else -1.0
            return ([np.array([x, s * a / x]) for x in xs],
                    [np.array([-x, -s * a / x]) for x in xs])

        def lvl_curve(c, to=None, width=3.5):
            to = to or (lambda q: p3(q[0], q[1], 0.0))
            grp = VGroup()
            for pts in hyp_pts(c):
                m = VMobject(color=LEV, stroke_width=width)
                m.set_points_smoothly([to(q) for q in pts])
                grp.add(m)
            return grp

        live_lvl = always_redraw(lambda: lvl_curve(kt.get_value()))

        # ---- the gradients, on the xy-plane -------------------------------------
        st = ValueTracker(0.04 * PI)     # the parameter on the ellipse

        def tail(pt, side):
            """The point, set a hair to one side, across the direction of
            grad f there."""
            v = gradf(*pt)
            n = np.array([-v[1], v[0]]) / np.linalg.norm(v)
            return pt + side * SIDE * n

        def flat_arrow(tail_xy, head_xy, colour):
            """An arrow lying flat in the xy-plane: a stroke for the shaft and
            a filled triangle for the head.  (Arrow3D is a thousand surface
            pieces, and a dozen of them a frame is hours of rendering.)"""
            a, b = np.array(tail_xy, float), np.array(head_xy, float)
            u = (b - a) / np.linalg.norm(b - a)
            n = np.array([-u[1], u[0]])
            base = b - HEAD_LEN * u
            shaft = Line(p3(*a), p3(*base), color=colour, stroke_width=7)
            head = Polygon(p3(*b), p3(*(base + HEAD_HALF * n)),
                           p3(*(base - HEAD_HALF * n)), color=colour,
                           fill_color=colour, fill_opacity=1, stroke_width=0)
            return VGroup(shaft, head)

        def arrow_at(pt, vec, colour, side):
            v = vec(*pt)
            t = tail(pt, side)
            return flat_arrow(t, t + KG * v, colour)

        def here():
            return on_ellipse(st.get_value())

        run_dot = always_redraw(lambda: Dot3D(
            p3(*here(), 0.0), radius=0.065, color=WHITE))
        vec_f = always_redraw(lambda: arrow_at(here(), gradf, LEV, +1.0))
        vec_g = always_redraw(lambda: arrow_at(here(), gradg, CON, -1.0))

        # ---- the flat inset of the constraint ellipse ----------------------------
        def q2(x, y):
            return IC + IS_ * np.array([x, y, 0.0])

        ins_axes = VGroup(
            Line(q2(-XM, 0), q2(XM, 0), stroke_width=1.8, color=GREY_C),
            Line(q2(0, -YM), q2(0, YM), stroke_width=1.8, color=GREY_C),
        )
        ins_ellipse = DashedVMobject(
            ParametricFunction(lambda t: q2(*on_ellipse(t)), t_range=[0, TAU]),
            num_dashes=52, dashed_ratio=0.55).set_stroke(CON, 3.5)
        ins_tag = MathTex(r"\tfrac{x^2}{8}+\tfrac{y^2}{2}=1", font_size=25,
                          color=CON)
        ins_tag.move_to(IC + DOWN * (YM * IS_ + 0.42))
        inset = fixed(VGroup(ins_axes, ins_ellipse, ins_tag))

        ins_max = fixed(VGroup(*[Dot(q2(*q), radius=0.055, color=EXTREME)
                                 for q in MAX_PTS]))
        ins_min = fixed(VGroup(*[Dot(q2(*q), radius=0.055, color=EXTREME)
                                 for q in MIN_PTS]))

        def ins_curve(c):
            return lvl_curve(c, to=lambda q: q2(q[0], q[1]), width=3)

        ins_lvl = always_redraw(lambda: ins_curve(kt.get_value()))
        fixed(ins_lvl)

        def ins_arrow(pt, vec, colour, side):
            """The same flat arrow, drawn in the inset."""
            t = tail(pt, side)
            a, b = t, t + KG * vec(*pt)
            u = (b - a) / np.linalg.norm(b - a)
            n = np.array([-u[1], u[0]])
            base = b - HEAD_LEN * u
            shaft = Line(q2(*a), q2(*base), color=colour, stroke_width=4.5)
            head = Polygon(q2(*b), q2(*(base + HEAD_HALF * n)),
                           q2(*(base - HEAD_HALF * n)), color=colour,
                           fill_color=colour, fill_opacity=1, stroke_width=0)
            return VGroup(shaft, head)

        ins_dot = Dot(q2(*here()), radius=0.06, color=WHITE)
        ins_dot.add_updater(lambda m: m.move_to(q2(*here())))
        ins_g = always_redraw(lambda: ins_arrow(here(), gradg, CON, -1.0))
        ins_f = always_redraw(lambda: ins_arrow(here(), gradf, LEV, +1.0))
        ins_live = fixed(VGroup(ins_g, ins_f, ins_dot))

        # ---- the lettering -----------------------------------------------------
        self.set_camera_orientation(phi=PHI, theta=THETA, focal_distance=200)

        formulas = VGroup(
            MathTex(r"f(x,y) = xy", font_size=27),
            MathTex(r"g(x,y) = \tfrac{x^2}{8} + \tfrac{y^2}{2} - 1 = 0",
                    font_size=27),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.20)
        self.add_fixed_in_frame_mobjects(formulas)
        formulas.to_corner(UL, buff=0.38)
        self.remove(formulas)

        def caption(s, size=28):
            m = MathTex(s, font_size=size)
            self.add_fixed_in_frame_mobjects(m)
            m.move_to([0.9, -3.72, 0])
            self.remove(m)
            return m

        values = VGroup(
            MathTex(r"\max:\ f(2,1) = f(-2,-1) = 2", font_size=26,
                    color=EXTREME),
            MathTex(r"\min:\ f(-2,1) = f(2,-1) = -2", font_size=26,
                    color=EXTREME),
        ).arrange(RIGHT, buff=0.75)
        self.add_fixed_in_frame_mobjects(values)
        values.move_to([0.9, -3.28, 0])
        self.remove(values)

        lam = MathTex(r"\nabla f = \lambda\,\nabla g", font_size=30)
        self.add_fixed_in_frame_mobjects(lam)
        lam.next_to(formulas, DOWN, aligned_edge=LEFT, buff=0.26)
        self.remove(lam)
        lam_max = MathTex(r"\text{at the maxima: } \lambda = 2", font_size=25,
                          color=GREY_A)
        self.add_fixed_in_frame_mobjects(lam_max)
        lam_max.next_to(lam, DOWN, aligned_edge=LEFT, buff=0.20)
        self.remove(lam_max)
        lam_min = MathTex(r"\text{at the minima: } \lambda = -2", font_size=25,
                          color=GREY_A)
        self.add_fixed_in_frame_mobjects(lam_min)
        lam_min.next_to(lam_max, DOWN, aligned_edge=LEFT, buff=0.16)
        self.remove(lam_min)

        # ================= act one: the saddle =================================
        self.play(FadeIn(floor), Create(ax), FadeIn(names), run_time=1.2)
        cap1 = caption(r"\text{the graph of } f \text{ is the saddle } z = xy")
        self.play(FadeIn(formulas[0]), Create(surf), FadeIn(cap1),
                  run_time=2.4)
        self.wait(1.6)
        if STOP_AFTER <= 1:
            return

        # ================= act two: the constraint, and the blue curve =========
        cap2 = caption(r"\text{the inputs } (x,y) \text{ are restricted to "
                       r"the ellipse } \tfrac{x^2}{8} + \tfrac{y^2}{2} = 1")
        self.play(FadeOut(cap1), run_time=0.4)
        self.play(FadeIn(cap2), FadeIn(formulas[1]), Create(gellipse),
                  FadeIn(inset), run_time=1.8)
        self.wait(1.4)

        cap3 = caption(r"\text{over the ellipse, } f \text{ traces the blue "
                       r"curve on the saddle}")
        self.play(FadeOut(cap2), FadeIn(cap3), run_time=0.6)
        self.play(Create(curve), run_time=2.6)
        self.wait(1.0)

        cap4 = caption(r"\text{we want the highest and lowest points of the "
                       r"blue curve}")
        self.play(FadeOut(cap3), FadeIn(cap4), run_time=0.8)
        self.wait(1.6)
        if STOP_AFTER <= 2:
            return

        # ================= act three: the level curves move outwards ===========
        cap5 = caption(r"\text{for } c > 0 \text{ the level curves } xy = c "
                       r"\text{ lie in the first and third quadrants}")
        self.play(FadeOut(cap4), run_time=0.5)
        self.add(live_lvl)
        self.play(FadeIn(cap5), FadeIn(ins_lvl), run_time=0.6)
        self.wait(0.6)
        self.play(kt.animate.set_value(C_MAX), run_time=2.8,
                  rate_func=rate_functions.ease_in_out_sine)

        cap6 = caption(r"xy = 2 \text{ is the last to touch the ellipse: the "
                       r"maximum, at } (2,1) \text{ and } (-2,-1)")
        top = lvl_curve(C_MAX)
        ins_top = fixed(ins_curve(C_MAX))
        self.add(top, ins_top)
        self.play(FadeOut(cap5), FadeIn(cap6), run_time=0.6)
        self.play(FadeIn(maxima), FadeIn(ins_max), FadeIn(values[0]),
                  run_time=1.5)
        self.wait(1.8)

        cap7 = caption(r"\text{for } c < 0 \text{ they lie in the second and "
                       r"fourth quadrants}")
        kt.set_value(-0.25)
        self.play(FadeOut(cap6), FadeIn(cap7), run_time=0.6)
        self.wait(0.4)
        self.play(kt.animate.set_value(-C_MAX), run_time=2.8,
                  rate_func=rate_functions.ease_in_out_sine)

        cap8 = caption(r"xy = -2 \text{ is the last to touch: the minimum, "
                       r"at } (-2,1) \text{ and } (2,-1)")
        bottom = lvl_curve(-C_MAX)
        ins_bottom = fixed(ins_curve(-C_MAX))
        self.add(bottom, ins_bottom)
        live_lvl.clear_updaters()
        ins_lvl.clear_updaters()
        self.remove(live_lvl, ins_lvl)
        self.play(FadeOut(cap7), FadeIn(cap8), run_time=0.6)
        self.play(FadeIn(minima), FadeIn(ins_min), FadeIn(values[1]),
                  run_time=1.5)
        self.wait(1.8)
        if STOP_AFTER <= 3:
            return

        # ================= act four: the two gradients =========================
        cap9 = caption(r"\text{at a general point } \nabla f \text{ and } "
                       r"\nabla g \text{ point different ways}")
        self.play(FadeOut(cap8), run_time=0.5)
        self.add(run_dot, vec_f, vec_g, ins_live)
        lab_f = MathTex(r"\nabla f", font_size=27, color=LEV)
        lab_g = MathTex(r"\nabla g", font_size=27, color=CON)
        self.add_fixed_orientation_mobjects(lab_f, lab_g)
        self.remove(lab_f, lab_g)

        def tip_label(m, vec, up, right):
            x, y = here()
            v = vec(x, y)
            m.move_to(p3(x + KG * v[0], y + KG * v[1], 0.0)
                      + SU * up + SR * right)

        lab_f.add_updater(lambda m: tip_label(m, gradf, 0.30, 0.10))
        lab_g.add_updater(lambda m: tip_label(m, gradg, -0.26, 0.20))
        legend = VGroup(lab_f, lab_g)
        self.play(FadeIn(cap9), FadeIn(legend), run_time=0.9)
        self.wait(0.8)
        self.play(st.animate.set_value(0.13 * PI), run_time=1.6,
                  rate_func=linear)
        self.wait(0.7)

        def pair(pt):
            return VGroup(arrow_at(pt, gradf, LEV, +1.0),
                          arrow_at(pt, gradg, CON, -1.0),
                          Dot3D(p3(*pt, 0.0), radius=0.065, color=WHITE))

        def ins_pair(pt):
            return fixed(VGroup(
                ins_arrow(pt, gradg, CON, -1.0),
                ins_arrow(pt, gradf, LEV, +1.0),
                Dot(q2(*pt), radius=0.06, color=WHITE)))

        def leave_pair(pt):
            self.add(pair(pt), ins_pair(pt))

        cap10 = caption(r"\text{at the four extremal points they line up: } "
                        r"\nabla f = \lambda\,\nabla g")
        self.play(FadeOut(cap9), FadeIn(cap10), run_time=0.6)
        self.play(st.animate.set_value(T_MAX[0]), run_time=1.6,
                  rate_func=rate_functions.ease_in_out_sine)
        self.play(FadeIn(lam), FadeIn(lam_max), run_time=0.7)
        self.wait(1.6)
        leave_pair(MAX_PTS[0])

        self.play(st.animate.set_value(T_MIN[0]), run_time=3.0,
                  rate_func=rate_functions.ease_in_out_sine)
        self.play(FadeIn(lam_min), run_time=0.7)
        self.wait(1.6)
        leave_pair(MIN_PTS[0])

        self.play(st.animate.set_value(T_MAX[1]), run_time=2.4,
                  rate_func=rate_functions.ease_in_out_sine)
        self.wait(0.8)
        leave_pair(MAX_PTS[1])
        self.play(st.animate.set_value(T_MIN[1]), run_time=2.4,
                  rate_func=rate_functions.ease_in_out_sine)
        self.wait(1.0)
        leave_pair(MIN_PTS[1])
        if STOP_AFTER <= 4:
            return

        # ================= act five: all four pairs, and a turn ================
        cap11 = caption(r"\text{tangency of the level curve and the ellipse "
                        r"is exactly } \nabla f = \lambda\,\nabla g")
        for m in (run_dot, vec_f, vec_g, ins_dot, ins_f, ins_g, lab_f, lab_g):
            m.clear_updaters()
        self.play(FadeOut(cap10), FadeIn(cap11), FadeOut(legend),
                  run_time=1.0)
        self.wait(1.4)
        self.move_camera(theta=THETA + 34 * DEGREES, run_time=5.0)
        self.wait(2.0)
