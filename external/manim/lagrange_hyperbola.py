"""The opening example of "The Method of Lagrange Multipliers", in space.

This is the moving picture for example-lagrange-hyperbola: the local extrema
of f(x,y) = x + y subject to g(x,y) = xy - 1 = 0.  It is built on the plan of
lagrange_circle_extrema.py, the video of example-lagrange-circle, so that the
two can be watched as a pair; but it comes before the method is stated, so it
shows only the two things the text asks the reader to notice in
fig-lagrange-hyperbola: at the two extrema the level curve of f is tangent to
the constraint curve, and the gradients of f and g are collinear.  The
multiplier is never named.

Renders to assets/videos/lagrange_hyperbola_manim.mp4:

    manim -qh --disable_caching -o lagrange_hyperbola_manim \
        assets/manim/lagrange_hyperbola.py HyperbolaExtrema

The layout is that of the circle video: the formulas in the top left, a flat
inset of the constraint curve below them, and the three-dimensional picture on
the right -- the plane z = x + y standing over the xy-plane, which carries the
hyperbola, the level lines and the gradient arrows, with dashed lines joining
the two extremal points of the blue curves to their feet on that plane.  The
values of f sit along the bottom.

The video runs in five acts:

1. the graph of f, the plane z = x + y;
2. the constraint curve, the hyperbola xy = 1, on the xy-plane, lifted to the
   two light blue curves on the plane -- the values f actually takes, whose
   low point and high point we are after;
3. one level line x + y = c slid down across the picture, on the xy-plane, on
   the plane above it (where it is the horizontal line at height c) and in the
   inset: it touches the hyperbola at (1,1) when c = 2, misses it until
   c = -2, and touches it again at (-1,-1);
4. a point running along each branch carrying grad f and grad g, in the
   picture and in the inset at once: at a general point they point different
   ways, at (1,1) they line up, and at (-1,-1) they are opposite;
5. both gradient pairs together, and a slow turn to close.

Design notes:

* Colours are the book's manim palette, as in the circle video and in the
  still figure this animates (prefigure-lagrange-hyperbola): everything about
  the constraint g is GREEN, the plane, the level lines of f and grad f are
  RED, the curves above the hyperbola are light blue (BLUE_B), and the two
  extremal points are YELLOW.

* The construction.  A branch is traced as (e^u, e^-u), and its mirror image
  in the origin, so along it f = 2 cosh u, or -2 cosh u on the other branch.
  The plane is drawn over the part of the square |x|, |y| <= 3.3 where
  |x + y| <= 4, a hexagon, ruled by the lines x + y = c for whole numbers c,
  which are the level lines lifted to their heights.

* The plane passes through the xy-plane, since f takes both signs.  The half
  above it is drawn brighter than the half below, and the line x + y = 0
  where the two planes cross is marked, which is what makes the picture read
  as a tilted sheet and not as a flat hexagon.  The xy-plane is drawn nearly
  clear, so that the blue curve below it is seen through it.

* The gradient arrows are drawn at 0.8 times their true length, flat in the
  xy-plane.  At (1,1) the two gradients are the same vector, so each arrow is
  set a hair to one side of the point, as in the still figure, and both are
  seen.

* The camera.  phi = 68 degrees and theta = -92 degrees look across the
  slope of the plane from the side of the negative y axis: the plane rises to
  the right and away, the two blue curves show their low point and their high
  point, and the gradient arrows, which lie along the direction <1,1>, are
  not much foreshortened.  The closing turn swings round to look up the
  slope, where the two tangent level lines run straight across the screen.
  A far focal distance makes the projection all but orthographic.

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
L = 3.3                                 # the half-width of the drawn xy-plane
Z_MAX = 4.0                             # the plane is drawn for |x + y| <= 4
U_MAX = 1.19                            # a branch is (e^u, e^-u), |u| <= U_MAX
A_PT = np.array([1.0, 1.0])             # the constrained local minimum
B_PT = np.array([-1.0, -1.0])           # the constrained local maximum
F_A, F_B = 2.0, -2.0


def f(x, y):
    return x + y


def gradf(x, y):
    return np.array([1.0, 1.0])


def gradg(x, y):
    return np.array([y, x])


def on_branch(u, sign):
    """The point (e^u, e^-u) of the branch in the first quadrant (sign = +1),
    or its mirror image in the origin on the other branch (sign = -1)."""
    return sign * np.array([np.exp(u), np.exp(-u)])


def line_ends(c):
    """The two ends of the line x + y = c inside the square |x|,|y| <= L."""
    lo, hi = max(-L, c - L), min(L, c + L)
    return np.array([lo, c - lo]), np.array([hi, c - hi])


XY_LEN, Z_LEN = 4.7, 4.0

CON = GREEN                             # the constraint g, and grad g
LEV = RED                               # the plane, its level lines, grad f
CURVE = BLUE_B                          # the curves above the hyperbola
EXTREME = YELLOW                        # the two constrained extrema

KG = 0.80                               # gradient arrows, relative to true size
HEAD_LEN, HEAD_HALF = 0.32, 0.13        # their heads, in data units
SIDE = 0.09 * np.array([-1.0, 1.0]) / np.sqrt(2.0)    # the hair's breadth by
                                        # which each arrow is set to one side

# ---- where things sit on the screen -----------------------------------------
PHI, THETA = 68 * DEGREES, -92 * DEGREES
# screen right and screen up, expressed in world coordinates, so the three
# dimensional construction can be pushed to the right of the frame
SR = np.array([-np.sin(THETA), np.cos(THETA), 0.0])
SU = np.array([-np.cos(PHI) * np.cos(THETA), -np.cos(PHI) * np.sin(THETA),
               np.sin(PHI)])
PLOT_AT = (2.45, 0.05)                  # where the origin should land

IS_ = 0.45                              # inset units per data unit
IC = np.array([-5.05, -1.05, 0.0])      # the centre of the inset


class HyperbolaExtrema(ThreeDScene):
    def construct(self):
        ax = ThreeDAxes(
            x_range=[-L, L, 1], y_range=[-L, L, 1],
            z_range=[-Z_MAX, Z_MAX, 1],
            x_length=XY_LEN, y_length=XY_LEN, z_length=Z_LEN,
            axis_config={"stroke_width": 2, "include_ticks": False,
                         "stroke_opacity": 0.5},
        )
        ax.shift(ORIGIN - ax.c2p(0, 0, 0))
        ax.shift(SR * PLOT_AT[0] + SU * PLOT_AT[1])

        def p3(x, y, z=0.0):
            return ax.c2p(x, y, z)

        names = VGroup(
            MathTex("x", font_size=32).move_to(p3(L + 0.5, 0, 0)),
            MathTex("y", font_size=32).move_to(p3(0, L + 0.5, 0)),
            MathTex("z", font_size=32).move_to(p3(0, 0, Z_MAX + 0.75)),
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
            p3(-L, -L), p3(L, -L), p3(L, L), p3(-L, L),
            stroke_width=1.5, stroke_color=GREY_D,
            fill_color=GREY_E, fill_opacity=0.35,
        )

        # ---- the plane z = x + y, drawn as a mesh ------------------------------
        def plane_pt(s, v):
            # the point of the plane at height s, a fraction v of the way along
            # the level line x + y = s inside the square
            d = v * (2 * L - abs(s))
            return p3((s + d) / 2, (s - d) / 2, s)

        upper = Surface(plane_pt, u_range=[0, Z_MAX], v_range=[-1, 1],
                        resolution=(4, 8), stroke_width=1.0)
        upper.set_style(fill_color=RED_E, fill_opacity=0.30,
                        stroke_color=RED_C, stroke_opacity=0.55)
        lower = Surface(plane_pt, u_range=[-Z_MAX, 0], v_range=[-1, 1],
                        resolution=(4, 8), stroke_width=1.0)
        lower.set_style(fill_color=RED_E, fill_opacity=0.12,
                        stroke_color=RED_C, stroke_opacity=0.30)
        surf = VGroup(lower, upper)
        # where the plane crosses the xy-plane
        crossing = Line(p3(-L, L), p3(L, -L), color=GREY_B, stroke_width=2)

        # ---- the hyperbola, and the curves it lifts to -------------------------
        def gbranch(sign):
            c = DashedVMobject(
                ParametricFunction(lambda u: p3(*on_branch(u, sign), 0.0),
                                   t_range=[-U_MAX, U_MAX]),
                num_dashes=30, dashed_ratio=0.55)
            return c.set_stroke(CON, 4.5)

        def lifted(sign):
            return ParametricFunction(
                lambda u: p3(*on_branch(u, sign), f(*on_branch(u, sign))),
                t_range=[-U_MAX, U_MAX], color=CURVE, stroke_width=6)

        g1, g3 = gbranch(+1), gbranch(-1)
        curve1, curve3 = lifted(+1), lifted(-1)

        # ---- the two extrema ---------------------------------------------------
        def extreme(pt):
            x, y = pt
            return (Dot3D(p3(x, y, f(x, y)), radius=0.085, color=EXTREME),
                    Dot3D(p3(x, y, 0.0), radius=0.055, color=EXTREME),
                    DashedLine(p3(x, y, 0.0), p3(x, y, f(x, y)),
                               color=EXTREME, stroke_width=2, dash_length=0.07))

        a_dot, a_foot, a_drop = extreme(A_PT)
        b_dot, b_foot, b_drop = extreme(B_PT)
        a_tag = MathTex("(1,1,2)", font_size=30, color=EXTREME)
        a_tag.move_to(p3(*A_PT, F_A) + SR * 0.80 - SU * 0.30)
        b_tag = MathTex("(-1,-1,-2)", font_size=30, color=EXTREME)
        b_tag.move_to(p3(*B_PT, F_B) - SR * 0.50 - SU * 0.98)

        # ---- the level line of f that is slid across ---------------------------
        ct = ValueTracker(3.7)

        def lvl_line(c, z=0.0, color=LEV, width=3.5):
            a, b = line_ends(c)
            return Line(p3(*a, z), p3(*b, z), color=color, stroke_width=width)

        live_lvl = always_redraw(lambda: lvl_line(ct.get_value()))
        live_top = always_redraw(lambda: lvl_line(
            ct.get_value(), z=ct.get_value(), color=RED_A, width=3.0))

        # ---- the gradients, on the xy-plane ------------------------------------
        ut = ValueTracker(-1.0)          # where the running point is
        state = {"sign": +1}

        def here():
            return on_branch(ut.get_value(), state["sign"])

        def flat_arrow(tail_xy, head_xy, colour):
            """An arrow lying flat in the xy-plane: a stroke for the shaft and
            a filled triangle for the head.  (Arrow3D is a thousand surface
            pieces, and a dozen of them a frame is hours of rendering.)"""
            a, b = np.array(tail_xy, float), np.array(head_xy, float)
            u = (b - a) / np.linalg.norm(b - a)
            n = np.array([-u[1], u[0]])
            base = b - HEAD_LEN * u
            shaft = Line(p3(*a), p3(*base), color=colour, stroke_width=6)
            head = Polygon(p3(*b), p3(*(base + HEAD_HALF * n)),
                           p3(*(base - HEAD_HALF * n)), color=colour,
                           fill_color=colour, fill_opacity=1, stroke_width=0)
            return VGroup(shaft, head)

        def arrow_at(pt, vec, colour, side):
            x, y = pt
            v = vec(x, y)
            t = pt + side * SIDE
            return flat_arrow(t, t + KG * v, colour)

        def runner():
            return (always_redraw(lambda: Dot3D(
                        p3(*here(), 0.0), radius=0.065, color=WHITE)),
                    always_redraw(lambda: arrow_at(here(), gradf, LEV, +1.0)),
                    always_redraw(lambda: arrow_at(here(), gradg, CON, -1.0)))

        # ---- the flat inset of the constraint curve ----------------------------
        def q2(x, y):
            return IC + IS_ * np.array([x, y, 0.0])

        ins_axes = VGroup(
            Line(q2(-L, 0), q2(L, 0), stroke_width=1.8, color=GREY_C),
            Line(q2(0, -L), q2(0, L), stroke_width=1.8, color=GREY_C),
        )

        def ins_branch(sign):
            c = DashedVMobject(
                ParametricFunction(lambda u: q2(*on_branch(u, sign)),
                                   t_range=[-U_MAX, U_MAX]),
                num_dashes=26, dashed_ratio=0.55)
            return c.set_stroke(CON, 3.5)

        ins_tag = MathTex("xy=1", font_size=25, color=CON)
        ins_tag.move_to(IC + DOWN * (L * IS_ + 0.32))
        inset = fixed(VGroup(ins_axes, ins_branch(+1), ins_branch(-1), ins_tag))

        ins_A = fixed(Dot(q2(*A_PT), radius=0.055, color=EXTREME))
        ins_B = fixed(Dot(q2(*B_PT), radius=0.055, color=EXTREME))

        def ins_line(c):
            a, b = line_ends(c)
            return Line(q2(*a), q2(*b), color=LEV, stroke_width=3)

        ins_lvl = ins_line(ct.get_value())

        def ins_lvl_update(m):
            a, b = line_ends(ct.get_value())
            m.put_start_and_end_on(q2(*a), q2(*b))

        ins_lvl.add_updater(ins_lvl_update)
        fixed(ins_lvl)

        ins_dot = Dot(q2(*here()), radius=0.06, color=WHITE)
        ins_f = Arrow(IC, IC + RIGHT, buff=0, color=LEV, stroke_width=4.5,
                      tip_length=0.16)
        ins_g = Arrow(IC, IC + RIGHT, buff=0, color=CON, stroke_width=4.5,
                      tip_length=0.16)

        def ins_arrow(pt, vec, side):
            t = pt + side * SIDE
            v = vec(*pt)
            return q2(*t), q2(*(t + KG * v))

        ins_dot.add_updater(lambda m: m.move_to(q2(*here())))
        ins_f.add_updater(lambda m: m.put_start_and_end_on(
            *ins_arrow(here(), gradf, +1.0)))
        ins_g.add_updater(lambda m: m.put_start_and_end_on(
            *ins_arrow(here(), gradg, -1.0)))
        ins_live = fixed(VGroup(ins_dot, ins_g, ins_f))

        # ---- the lettering -----------------------------------------------------
        self.set_camera_orientation(phi=PHI, theta=THETA, focal_distance=200)

        formulas = VGroup(
            MathTex(r"f(x,y) = x + y", font_size=27),
            MathTex(r"g(x,y) = xy - 1 = 0", font_size=27),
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
            MathTex(r"\text{local max: } f(-1,-1) = -2", font_size=26,
                    color=EXTREME),
            MathTex(r"\text{local min: } f(1,1) = 2", font_size=26,
                    color=EXTREME),
        ).arrange(RIGHT, buff=0.75)
        self.add_fixed_in_frame_mobjects(values)
        values.move_to([0.9, -3.28, 0])
        self.remove(values)

        notes = VGroup(
            MathTex(r"\text{at } (1,1):\ \nabla g = \nabla f", font_size=26,
                    color=GREY_A),
            MathTex(r"\text{at } (-1,-1):\ \nabla g = -\nabla f", font_size=26,
                    color=GREY_A),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.20)
        self.add_fixed_in_frame_mobjects(notes)
        notes.next_to(formulas, DOWN, aligned_edge=LEFT, buff=0.30)
        self.remove(notes)

        # ================= act one: the plane ==================================
        self.play(FadeIn(floor), Create(ax), FadeIn(names), run_time=1.2)
        cap1 = caption(r"\text{the graph of } f \text{ is the plane } "
                       r"z = x + y")
        self.play(FadeIn(formulas[0]), Create(surf), FadeIn(cap1),
                  run_time=2.2)
        self.play(Create(crossing), run_time=0.8)
        self.wait(1.4)
        if STOP_AFTER <= 1:
            return

        # ================= act two: the constraint, and the blue curves ========
        cap2 = caption(r"\text{the inputs } (x,y) \text{ are restricted to "
                       r"the hyperbola } xy = 1")
        self.play(FadeOut(cap1), run_time=0.4)
        self.play(FadeIn(cap2), FadeIn(formulas[1]), Create(g1), Create(g3),
                  FadeIn(inset), run_time=1.8)
        self.wait(1.4)

        cap3 = caption(r"\text{over the hyperbola, } f \text{ traces the two "
                       r"blue curves on the plane}")
        self.play(FadeOut(cap2), FadeIn(cap3), run_time=0.6)
        self.play(Create(curve1), Create(curve3), run_time=2.4)
        self.wait(1.0)

        cap4 = caption(r"\text{we want the low point of one and the high "
                       r"point of the other}")
        self.play(FadeOut(cap3), FadeIn(cap4), run_time=0.8)
        self.wait(1.6)
        if STOP_AFTER <= 2:
            return

        # ================= act three: a level line slid across =================
        cap5 = caption(r"\text{the level curves } f = c \text{ are the "
                       r"parallel lines } x + y = c")
        self.play(FadeOut(cap4), run_time=0.5)
        self.add(live_lvl, live_top)
        self.play(FadeIn(cap5), FadeIn(ins_lvl), run_time=0.6)
        self.wait(0.8)
        self.play(ct.animate.set_value(F_A), run_time=2.6,
                  rate_func=rate_functions.ease_in_out_sine)

        cap6 = caption(r"\text{at } c = 2 \text{ the line only touches the "
                       r"hyperbola, at } (1,1)\text{: a local minimum}")
        first = lvl_line(F_A)
        ins_first = fixed(ins_line(F_A))
        self.add(first)
        self.play(FadeOut(cap5), FadeIn(cap6), FadeIn(ins_first),
                  run_time=0.6)
        self.add_fixed_orientation_mobjects(a_tag)
        self.remove(a_tag)
        self.play(FadeIn(a_foot), Create(a_drop), FadeIn(a_dot),
                  FadeIn(a_tag), FadeIn(ins_A), FadeIn(values[1]),
                  run_time=1.5)
        self.wait(1.6)

        cap7 = caption(r"\text{below } c = 2 \text{ the line misses the "
                       r"hyperbola}")
        self.play(FadeOut(cap6), FadeIn(cap7), run_time=0.6)
        self.play(ct.animate.set_value(F_B), run_time=3.0,
                  rate_func=rate_functions.ease_in_out_sine)

        cap8 = caption(r"\text{at } c = -2 \text{ it touches again, at } "
                       r"(-1,-1)\text{: a local maximum}")
        last = lvl_line(F_B)
        ins_last = fixed(ins_line(F_B))
        self.add(last)
        self.play(FadeOut(cap7), FadeIn(cap8), FadeIn(ins_last), run_time=0.6)
        self.add_fixed_orientation_mobjects(b_tag)
        self.remove(b_tag)
        self.play(FadeIn(b_foot), Create(b_drop), FadeIn(b_dot),
                  FadeIn(b_tag), FadeIn(ins_B), FadeIn(values[0]),
                  run_time=1.5)
        self.wait(1.6)
        if STOP_AFTER <= 3:
            return
        self.play(ct.animate.set_value(-3.7), run_time=1.6,
                  rate_func=rate_functions.ease_in_out_sine)
        ins_lvl.clear_updaters()
        self.remove(live_lvl, live_top)
        self.play(FadeOut(ins_lvl), run_time=0.4)

        # ================= act four: the two gradients =========================
        cap9 = caption(r"\text{at a general point } \nabla f \text{ and } "
                       r"\nabla g \text{ point different ways}")
        # the two coordinate tags step aside while the gradients are on stage
        self.play(FadeOut(cap8), FadeOut(a_tag), FadeOut(b_tag), run_time=0.5)
        run_dot, vec_f, vec_g = runner()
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

        lab_f.add_updater(lambda m: tip_label(m, gradf, 0.16, -0.36))
        lab_g.add_updater(lambda m: tip_label(m, gradg, -0.10, 0.36))
        legend = VGroup(lab_f, lab_g)
        self.play(FadeIn(cap9), FadeIn(legend), run_time=0.9)
        self.wait(0.8)
        self.play(ut.animate.set_value(-0.40), run_time=1.8, rate_func=linear)
        self.wait(0.7)

        cap10 = caption(r"\text{at } (1,1) \text{ they line up}")
        self.play(FadeOut(cap9), FadeIn(cap10), run_time=0.6)
        self.play(ut.animate.set_value(0.0), run_time=1.6,
                  rate_func=rate_functions.ease_in_out_sine)
        self.play(FadeIn(notes[0]), run_time=0.7)
        self.wait(1.6)

        # leave a copy of the pair at (1,1), and start again on the other branch
        def pair(pt):
            return VGroup(arrow_at(pt, gradf, LEV, +1.0),
                          arrow_at(pt, gradg, CON, -1.0),
                          Dot3D(p3(*pt, 0.0), radius=0.065, color=WHITE))

        def ins_pair(pt):
            return fixed(VGroup(
                Arrow(*ins_arrow(pt, gradg, -1.0), buff=0, color=CON,
                      stroke_width=4.5, tip_length=0.16),
                Arrow(*ins_arrow(pt, gradf, +1.0), buff=0, color=LEV,
                      stroke_width=4.5, tip_length=0.16),
                Dot(q2(*pt), radius=0.06, color=WHITE)))

        pair_A, ins_pair_A = pair(A_PT), ins_pair(A_PT)
        self.add(pair_A, ins_pair_A)
        self.remove(run_dot, vec_f, vec_g)
        state["sign"] = -1
        ut.set_value(1.0)
        run_dot, vec_f, vec_g = runner()
        lab_f.clear_updaters()
        lab_g.clear_updaters()
        lab_f.add_updater(lambda m: tip_label(m, gradf, 0.30, 0.05))
        lab_g.add_updater(lambda m: tip_label(m, gradg, 0.28, -0.10))
        self.add(run_dot, vec_f, vec_g)

        cap11 = caption(r"\text{on the other branch they line up at } "
                        r"(-1,-1)\text{, pointing opposite ways}")
        self.play(FadeOut(cap10), FadeIn(cap11), run_time=0.6)
        self.wait(0.6)
        self.play(ut.animate.set_value(0.0), run_time=3.0,
                  rate_func=rate_functions.ease_in_out_sine)
        self.play(FadeIn(notes[1]), run_time=0.7)
        self.wait(1.8)
        if STOP_AFTER <= 4:
            return

        # ================= act five: both pairs, and a turn ====================
        cap12 = caption(r"\text{the level line is tangent to the hyperbola "
                        r"exactly where } \nabla f \text{ and } \nabla g "
                        r"\text{ are collinear}", size=27)
        for m in (run_dot, vec_f, vec_g, ins_dot, ins_f, ins_g, lab_f, lab_g):
            m.clear_updaters()
        self.play(FadeOut(cap11), FadeIn(cap12), FadeOut(lab_f),
                  FadeOut(lab_g), FadeIn(a_tag), FadeIn(b_tag), run_time=1.0)
        self.wait(1.4)
        self.move_camera(theta=THETA - 30 * DEGREES, run_time=5.0)
        self.wait(2.0)
